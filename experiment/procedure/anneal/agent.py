"""One agent call: a skill and a bundle in, validated JSON out (build-protocol.md#who-does-what).

The script assembles a bundle directory; this module runs one call on it. The
call is Claude Code, headless, inside a nono sandbox:

- read-only access to the bundle and to Claude Code's own install;
- read and write access to the call's own directory, and nothing else;
- network only through nono's proxy, to the model API alone. The proxy injects
  the credential, so the sandbox holds only a placeholder.

Two credentials work, chosen by what the host's environment holds:

- api-key (ANTHROPIC_API_KEY, which wins if both are set): Claude Code runs
  bare, which reads nothing of the host's: no CLAUDE.md, memory, hooks,
  settings or keychain.
- subscription (CLAUDE_CODE_OAUTH_TOKEN, from `claude setup-token`): bare
  mode refuses OAuth, so the same isolation comes from flags instead: no
  setting sources, no MCP servers, no slash commands, auto-memory off, and a
  fresh config directory per call. The proxy listens on a fixed port so
  Claude Code can be pointed at the route that injects the token.

Each call records which one it used.

The system prompt is the call's skills and its output schema, written into the
bundle, so the bundle hash covers everything the agent is given. The bundle's
other files go in on stdin, each under its path. Tool-less roles (reviewer,
architect, checker, chronicler) get no tools at all.

argv(), prompt() and parse() are pure; run() is the thin part that executes.
"""

import hashlib
import json
import os
import shutil
import subprocess
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

import jsonschema

API_HOST = "api.anthropic.com"
AUTHS = {  # auth mode: (host variable holding the secret, nono credential route)
    "api-key": ("ANTHROPIC_API_KEY", "anthropic"),
    "subscription": ("CLAUDE_CODE_OAUTH_TOKEN", "anthropic-oauth"),
}
PROFILE = Path(__file__).with_name("nono-profile.json")  # nono's default, less /tmp writes and user tools
SYSTEM_PROMPT = "system-prompt.md"  # in the bundle; never part of the stdin prompt

# Everything the sandboxed process may see in its environment. Nothing else of
# the host's environment passes into the call.
PASSED_ENV = ("PATH", "HOME", "LANG", "LC_ALL", "TERM")


class InfraError(Exception):
    """The call couldn't be made: a sandbox error, a missing tool, exhausted
    API retries. It says nothing about the model, and halts the run."""


@dataclass(frozen=True)
class Call:
    """One agent call. `skills` are SKILL.md paths, the role's first; the
    output schema is the role's."""

    call_id: str
    role: str
    model: str
    skills: tuple[Path, ...]
    schema: Path
    bundle: Path
    timeout_s: int
    token_cap: int
    persona: str | None = None


@dataclass
class Result:
    """status: ok, invalid (output isn't JSON or fails the schema), timeout,
    over-cap (output tokens past the cap) or api-error."""

    status: str
    output: dict | None = None
    error: str = ""
    usage: dict = field(default_factory=dict)
    cost_usd: float | None = None


# --- pure parts ---------------------------------------------------------------


def system_prompt(skills: list[str], schema: str) -> str:
    """The skills in order, then the output schema the role's skill names."""
    parts = [s.rstrip() + "\n" for s in skills]
    parts.append("# output.schema.json\n\n```json\n" + schema.rstrip() + "\n```\n")
    return "\n---\n\n".join(parts)


def bundle_files(bundle: Path) -> list[Path]:
    """Every regular file of the bundle but the system prompt, in path order."""
    return sorted(
        p for p in bundle.rglob("*")
        if p.is_file() and p.relative_to(bundle).as_posix() != SYSTEM_PROMPT
    )


def prompt(bundle: Path) -> str:
    """The bundle as one message: each file under its path in the bundle."""
    out = ["Your bundle follows, one file at a time, each under its path.\n"]
    for p in bundle_files(bundle):
        rel = p.relative_to(bundle).as_posix()
        out.append(f'<file path="{rel}">\n{p.read_text().rstrip()}\n</file>\n')
    return "\n".join(out)


def bundle_hash(bundle: Path) -> str:
    """sha256 over each file's path and content hash, the system prompt included."""
    h = hashlib.sha256()
    for p in sorted(q for q in bundle.rglob("*") if q.is_file()):
        rel = p.relative_to(bundle).as_posix()
        h.update(f"{rel}\0{hashlib.sha256(p.read_bytes()).hexdigest()}\n".encode())
    return h.hexdigest()


def auth_mode(env) -> str:
    """api-key when the host holds an API key, else subscription when it holds
    a subscription token."""
    for mode, (var, _) in AUTHS.items():
        if env.get(var):
            return mode
    raise InfraError("neither ANTHROPIC_API_KEY nor CLAUDE_CODE_OAUTH_TOKEN is set: nono's proxy injects one into each call")


def sandbox_argv(nono: str, bundle: Path, call_dir: Path, reads: list[Path], program: list[str],
                 auth: str = "api-key", proxy_port: int | None = None) -> list[str]:
    """nono around a program: the bundle and `reads` read-only, the call's
    directory read-write, network only to the model API through the proxy."""
    argv = [nono, "run", "--silent", "--profile", str(PROFILE), "--allow-cwd",
            "--read", str(bundle), "--allow", str(call_dir)]
    for r in reads:
        argv += ["--read", str(r)]
    argv += ["--credential", AUTHS[auth][1], "--allow-domain", API_HOST]
    if proxy_port is not None:
        argv += ["--proxy-port", str(proxy_port)]
    return argv + ["--"] + program


def claude_argv(claude: str, model: str, bundle: Path, auth: str = "api-key") -> list[str]:
    """Claude Code headless with no tools, the system prompt from the bundle,
    reading nothing of the host's (bare where the credential allows it)."""
    isolation = ["--bare"] if auth == "api-key" else ["--setting-sources", "", "--strict-mcp-config"]
    return [
        claude, "-p", *isolation, "--disable-slash-commands", "--no-session-persistence",
        "--model", model, "--tools", "",
        "--system-prompt-file", str(bundle / SYSTEM_PROMPT),
        "--output-format", "stream-json", "--verbose",
    ]


def free_port() -> int:
    """A loopback port no one is listening on, for the call's proxy."""
    import socket
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def call_env(call_dir: Path, token_cap: int, auth: str = "api-key", proxy_port: int | None = None) -> dict[str, str]:
    """The sandboxed process's environment. HOME stays the host's, for nono's
    own state, but the sandbox can't read it: Claude Code's config and temp
    files live in the call's directory. nono adds the proxy and the
    placeholder key itself."""
    env = {k: os.environ[k] for k in PASSED_ENV if k in os.environ}
    env.update({
        "CLAUDE_CONFIG_DIR": str(call_dir / "home" / ".claude"),
        "CLAUDE_CODE_TMPDIR": str(call_dir / "tmp"),
        "TMPDIR": str(call_dir / "tmp"),
        "CLAUDE_CODE_MAX_OUTPUT_TOKENS": str(token_cap),
        "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1",
        "CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1",
        "DISABLE_AUTOUPDATER": "1",
    })
    if auth == "subscription":
        # nono sets the base URL for its built-in routes only.
        env["ANTHROPIC_BASE_URL"] = f"http://127.0.0.1:{proxy_port}/{AUTHS[auth][1]}"
    return env


def strip_fence(text: str) -> str:
    """The JSON inside a single ```json fence, if the whole text is one."""
    t = text.strip()
    if t.startswith("```") and t.endswith("```"):
        t = t.split("\n", 1)[1] if "\n" in t else ""
        t = t.rsplit("```", 1)[0]
    return t.strip()


def parse(transcript: str, schema: dict, token_cap: int) -> Result:
    """The call's result from Claude Code's stream-json transcript."""
    final = None
    for line in transcript.splitlines():
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(msg, dict) and msg.get("type") == "result":
            final = msg
    if final is None:
        return Result("api-error", error="the transcript has no result")
    usage = final.get("usage") or {}
    res = Result("ok", usage=usage, cost_usd=final.get("total_cost_usd"))
    if final.get("is_error"):
        res.status = "api-error"
        res.error = f"{final.get('api_error_status')}: {final.get('result')}"
        return res
    if (usage.get("output_tokens") or 0) > token_cap:
        res.status, res.error = "over-cap", f"{usage['output_tokens']} output tokens, cap {token_cap}"
        return res
    try:
        output = json.loads(strip_fence(final.get("result") or ""))
    except json.JSONDecodeError as e:
        res.status, res.error = "invalid", f"output isn't JSON: {e}"
        return res
    errors = sorted(jsonschema.Draft202012Validator(schema).iter_errors(output), key=lambda e: list(e.absolute_path))
    if errors:
        res.status = "invalid"
        res.error = "; ".join(f"/{'/'.join(map(str, e.absolute_path))}: {e.message}" for e in errors[:10])
        res.output = output if isinstance(output, dict) else None
        return res
    res.output = output
    return res


# --- shell --------------------------------------------------------------------


def tool(name: str, expected: str | None) -> tuple[str, str]:
    """A tool's path and its version, refusing one that differs from the pinned version."""
    path = shutil.which(name)
    if not path:
        raise InfraError(f"{name} isn't installed")
    out = subprocess.run([path, "--version"], capture_output=True, text=True)
    version = (out.stdout.split() or [""])[1 if name == "nono" else 0]
    if expected is not None and version != expected:
        raise InfraError(f"{name} is {version}, but config.json pins {expected}")
    return path, version


def prepare(call: Call) -> None:
    """Write the system prompt into the bundle: the call's skills and schema."""
    text = system_prompt([s.read_text() for s in call.skills], call.schema.read_text())
    (call.bundle / SYSTEM_PROMPT).write_text(text)


def run(call: Call, calls_dir: Path, tools: dict, attempt: int = 1) -> Result:
    """Run one call and record it under calls_dir/<call_id>[-<attempt>]/:
    call.json (what ran, on what, and how it ended), transcript.jsonl,
    stderr.txt and, when valid, output.json."""
    auth = auth_mode(os.environ)
    secret_var = AUTHS[auth][0]
    port = free_port() if auth == "subscription" else None
    nono, nono_v = tool("nono", tools.get("nono"))
    claude, claude_v = tool("claude", tools.get("agent_harness"))
    install = Path(os.path.realpath(claude))

    call_dir = calls_dir / (call.call_id if attempt == 1 else f"{call.call_id}-{attempt}")
    if call_dir.exists():
        raise InfraError(f"{call_dir} exists already: a call is never run twice into one record")
    for d in (call_dir / "home", call_dir / "tmp"):
        d.mkdir(parents=True)
    prepare(call)
    schema = json.loads(call.schema.read_text())

    argv = sandbox_argv(nono, call.bundle, call_dir, [install.parent],
                        claude_argv(claude, call.model, call.bundle, auth), auth, port)
    record = {
        "call": call.call_id, "attempt": attempt, "role": call.role, "persona": call.persona,
        "model": call.model, "skills": [str(s) for s in call.skills], "schema": str(call.schema),
        "bundle": str(call.bundle), "bundle_hash": bundle_hash(call.bundle),
        "tools": {"nono": nono_v, "agent_harness": claude_v}, "auth": auth,
        "argv": argv, "timeout_s": call.timeout_s, "token_cap": call.token_cap,
        "started": datetime.now(timezone.utc).isoformat(),
    }
    host_env = {**call_env(call_dir, call.token_cap, auth, port), secret_var: os.environ[secret_var]}
    t0 = time.monotonic()
    try:
        proc = subprocess.run(argv, input=prompt(call.bundle), capture_output=True, text=True,
                              cwd=call_dir, env=host_env, timeout=call.timeout_s)
        transcript, stderr = proc.stdout, proc.stderr
        result = parse(transcript, schema, call.token_cap)
        if result.status == "api-error" and proc.returncode != 0 and not transcript.strip():
            raise InfraError(f"the sandboxed call exited {proc.returncode} with no transcript: {stderr.strip()[:500]}")
    except subprocess.TimeoutExpired as e:
        transcript = (e.stdout or b"").decode() if isinstance(e.stdout, bytes) else (e.stdout or "")
        stderr = (e.stderr or b"").decode() if isinstance(e.stderr, bytes) else (e.stderr or "")
        result = Result("timeout", error=f"past {call.timeout_s}s")
    finally:
        record["seconds"] = round(time.monotonic() - t0, 1)

    (call_dir / "transcript.jsonl").write_text(transcript)
    (call_dir / "stderr.txt").write_text(stderr)
    if result.output is not None and result.status == "ok":
        (call_dir / "output.json").write_text(json.dumps(result.output, indent=2) + "\n")
    record.update({"status": result.status, "error": result.error, "usage": result.usage, "cost_usd": result.cost_usd})
    (call_dir / "call.json").write_text(json.dumps(record, indent=2) + "\n")
    shutil.rmtree(call_dir / "tmp", ignore_errors=True)
    shutil.rmtree(call_dir / "home", ignore_errors=True)
    return result


def run_with_retry(call: Call, calls_dir: Path, tools: dict) -> Result:
    """An invalid, timed-out or over-cap call runs once more on the same bundle
    (build-protocol.md#when-an-agent-call-fails). An API error left after
    Claude Code's own retries is an infrastructure failure."""
    result = run(call, calls_dir, tools)
    if result.status in ("invalid", "timeout", "over-cap"):
        result = run(call, calls_dir, tools, attempt=2)
    if result.status == "api-error":
        raise InfraError(f"call {call.call_id}: {result.error}")
    return result
