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

The author and the fixer work in a scratch copy (scratch.py), which the
sandbox grants read-write and Claude Code takes as its working directory.
They get the file tools, the commands that read files (Claude Code lists and
searches through Bash), and one command besides: the bundle's bin/make-test, which
runs `make test` in the scratch copy within the make test time and memory
limit, and refuses a run past the author's budget. Hitting a limit is a
failing run the agent sees, never an infrastructure failure. Directories the
bundle holds for reading with tools, such as a product's sources, are named
in the prompt rather than inlined.

argv(), prompt() and parse() are pure; run() is the thin part that executes.
"""

import hashlib
import json
import os
import shlex
import shutil
import signal
import subprocess
import sys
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
MAKE_TEST = "bin/make-test"  # in the bundle: the one command an author or fixer may run
FILE_TOOLS = ("Read", "Edit")  # Claude Code's file tools; Edit also writes new files
# Claude Code lists and searches files through Bash, so reading files takes
# these commands too. The sandbox, not this list, bounds what they reach.
READ_COMMANDS = ("ls", "find", "grep", "cat", "head", "tail", "wc")
MAKE_TEST_COUNT = "make-test-runs"  # in the call's directory: runs so far

# Everything the sandboxed process may see in its environment. Nothing else of
# the host's environment passes into the call.
PASSED_ENV = ("PATH", "HOME", "LANG", "LC_ALL", "TERM")


class InfraError(Exception):
    """The call couldn't be made: a sandbox error, a missing tool, exhausted
    API retries. It says nothing about the model, and halts the run."""


@dataclass(frozen=True)
class Workspace:
    """An author's or fixer's scratch copy and its one command. doc is the
    author's write-up, relative to the scratch copy, which make test checks;
    budget is the author's number of make test runs. browse names bundle
    directories the agent reads with its tools instead of in the prompt."""

    scratch: Path
    timeout_s: int
    memory_mb: int
    doc: str | None = None
    budget: int | None = None
    browse: tuple[str, ...] = ()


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
    workspace: Workspace | None = None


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


def bundle_files(bundle: Path, skip: tuple[str, ...] = ()) -> list[Path]:
    """Every regular file of the bundle but the system prompt and those under
    `skip`, in path order."""
    def kept(p: Path) -> bool:
        rel = p.relative_to(bundle)
        return rel.as_posix() != SYSTEM_PROMPT and not any(rel.is_relative_to(d) for d in skip)
    return sorted(p for p in bundle.rglob("*") if p.is_file() and kept(p))


def prompt(bundle: Path, workspace: Workspace | None = None) -> str:
    """The bundle as one message: each file under its path in the bundle. An
    author or fixer is first told where its scratch copy and its command are,
    and the directories it reads with its tools are named, not inlined."""
    out = []
    skip: tuple[str, ...] = ()
    if workspace:
        skip = (*workspace.browse, Path(MAKE_TEST).parent.as_posix())
        out.append(
            f"Your scratch copy is {workspace.scratch}: read and edit files there with your tools.\n"
            f"Your one command is {bundle / MAKE_TEST}, which runs make test in the scratch copy. "
            "Run it exactly as written, with nothing before or after it.\n"
        )
        for d in workspace.browse:
            out.append(f'<directory path="{d}">Read it with your tools at {bundle / d}.</directory>\n')
    out.append("Your bundle follows, one file at a time, each under its path.\n")
    for p in bundle_files(bundle, skip):
        rel = p.relative_to(bundle).as_posix()
        out.append(f'<file path="{rel}">\n{p.read_text().rstrip()}\n</file>\n')
    return "\n".join(out)


def make_test_script(ws: Workspace, venv: Path) -> str:
    """bin/make-test: make test in the scratch copy, within the limits, and
    refused past the budget. It counts runs in the file $ANNEAL_MAKE_TEST_COUNT
    names, in the call's directory, which the agent's tools can't edit."""
    from anneal import maketest
    q = shlex.quote
    make = "make test" + (f" DOC={q(ws.doc)}" if ws.doc else "")
    exports = " ".join(f"{k}={q(v)}" for k, v in maketest.uv_env(venv).items())
    budget = ""
    if ws.budget is not None:
        budget = (f'if [ "$n" -gt {ws.budget} ]; then\n'
                  f'  echo "make test: your budget of {ws.budget} runs is spent; this run didn\'t happen."\n'
                  f"  exit 3\nfi\n")
    return (
        "#!/bin/sh\n"
        "# make test for this call, within its time and memory limit"
        + (" and its budget" if ws.budget is not None else "") + ".\n"
        'n=$(( $(cat "$ANNEAL_MAKE_TEST_COUNT" 2>/dev/null || echo 0) + 1 ))\n'
        + budget +
        'echo "$n" > "$ANNEAL_MAKE_TEST_COUNT"\n'
        f"cd {q(str(ws.scratch))} || exit 3\n"
        f"export {exports}\n"
        'export UV_CACHE_DIR="$TMPDIR/make-test-cache"\n'
        f"ulimit -v {ws.memory_mb * 1024}\n"
        f"timeout -k 5 {ws.timeout_s} {make}\n"
        "rc=$?\n"
        'if [ "$rc" -eq 124 ] || [ "$rc" -eq 137 ]; then\n'
        f'  echo "make test: stopped at its time limit of {ws.timeout_s}s"\n'
        "fi\n"
        'exit "$rc"\n'
    )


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
                 auth: str = "api-key", proxy_port: int | None = None,
                 allows: list[Path] = ()) -> list[str]:
    """nono around a program: the bundle and `reads` read-only, the call's
    directory and `allows` (a scratch copy) read-write, network only to the
    model API through the proxy."""
    argv = [nono, "run", "--silent", "--profile", str(PROFILE), "--allow-cwd",
            "--read", str(bundle), "--allow", str(call_dir)]
    for a in allows:
        argv += ["--allow", str(a)]
    for r in reads:
        argv += ["--read", str(r)]
    argv += ["--credential", AUTHS[auth][1], "--allow-domain", API_HOST]
    if proxy_port is not None:
        argv += ["--proxy-port", str(proxy_port)]
    return argv + ["--"] + program


def claude_argv(claude: str, model: str, bundle: Path, auth: str = "api-key",
                workspace: Workspace | None = None) -> list[str]:
    """Claude Code headless with the system prompt from the bundle, reading
    nothing of the host's (bare where the credential allows it). Tool-less
    roles get no tools; an author or fixer gets the file tools, the commands
    that read files and the bundle's make test, with anything else denied
    rather than asked."""
    isolation = ["--bare"] if auth == "api-key" else ["--setting-sources", "", "--strict-mcp-config"]
    if workspace is None:
        tools = ["--tools", ""]
    else:
        reads = [r for c in READ_COMMANDS for r in (f"Bash({c})", f"Bash({c} *)")]
        allowed = [*FILE_TOOLS, *reads, f"Bash({bundle / MAKE_TEST})"]
        tools = ["--tools", ",".join([*FILE_TOOLS, "Bash"]), "--permission-mode", "dontAsk",
                 "--allowedTools", *allowed, "--add-dir", str(bundle)]
    return [
        claude, "-p", *isolation, "--disable-slash-commands", "--no-session-persistence",
        "--model", model, *tools,
        "--system-prompt-file", str(bundle / SYSTEM_PROMPT),
        "--output-format", "stream-json", "--verbose",
    ]


def free_port() -> int:
    """A loopback port no one is listening on, for the call's proxy."""
    import socket
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def call_env(call_dir: Path, token_cap: int, auth: str = "api-key", proxy_port: int | None = None,
             workspace: Workspace | None = None) -> dict[str, str]:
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
    if workspace is not None:
        env["ANNEAL_MAKE_TEST_COUNT"] = str(call_dir / MAKE_TEST_COUNT)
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


def prepare(call: Call, venv: Path) -> None:
    """Write the system prompt into the bundle: the call's skills and schema;
    and for an author or fixer, its make test command."""
    text = system_prompt([s.read_text() for s in call.skills], call.schema.read_text())
    (call.bundle / SYSTEM_PROMPT).write_text(text)
    if call.workspace is not None:
        if not call.workspace.scratch.is_dir():
            raise InfraError(f"{call.workspace.scratch}: the call's scratch copy doesn't exist")
        script = call.bundle / MAKE_TEST
        script.parent.mkdir(parents=True, exist_ok=True)
        script.write_text(make_test_script(call.workspace, venv))
        script.chmod(0o755)


def run(call: Call, calls_dir: Path, tools: dict, attempt: int = 1, venv: Path | None = None) -> Result:
    """Run one call and record it under calls_dir/<call_id>[-<attempt>]/:
    call.json (what ran, on what, and how it ended), transcript.jsonl,
    stderr.txt and, when valid, output.json. venv is the environment synced
    from uv.lock that an author's or fixer's make test uses; by default the
    one anneal runs in."""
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
    ws = call.workspace
    reads, allows, cwd = [install.parent], [], call_dir
    if ws is not None:
        from anneal import maketest
        venv = Path(venv or sys.prefix)
        if not (venv / "pyvenv.cfg").is_file():
            raise InfraError(f"{venv} isn't a virtual environment")
        reads += [venv, maketest.python_home(venv)]
        allows, cwd = [ws.scratch], ws.scratch
    prepare(call, venv)
    schema = json.loads(call.schema.read_text())

    argv = sandbox_argv(nono, call.bundle, call_dir, reads,
                        claude_argv(claude, call.model, call.bundle, auth, ws), auth, port, allows)
    record = {
        "call": call.call_id, "attempt": attempt, "role": call.role, "persona": call.persona,
        "model": call.model, "skills": [str(s) for s in call.skills], "schema": str(call.schema),
        "bundle": str(call.bundle), "bundle_hash": bundle_hash(call.bundle),
        "tools": {"nono": nono_v, "agent_harness": claude_v}, "auth": auth,
        "argv": argv, "timeout_s": call.timeout_s, "token_cap": call.token_cap,
        "started": datetime.now(timezone.utc).isoformat(),
    }
    if ws is not None:
        record["workspace"] = {"scratch": str(ws.scratch), "doc": ws.doc, "budget": ws.budget,
                               "make_test_timeout_s": ws.timeout_s, "make_test_memory_mb": ws.memory_mb,
                               "browse": list(ws.browse), "venv": str(venv)}
    host_env = {**call_env(call_dir, call.token_cap, auth, port, ws), secret_var: os.environ[secret_var]}
    t0 = time.monotonic()
    # Its own session, so a timeout kills Claude Code and every make test it started.
    proc = subprocess.Popen(argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            text=True, cwd=cwd, env=host_env, start_new_session=True)
    try:
        transcript, stderr = proc.communicate(prompt(call.bundle, ws), timeout=call.timeout_s)
        result = parse(transcript, schema, call.token_cap)
        if result.status == "api-error" and proc.returncode != 0 and not transcript.strip():
            raise InfraError(f"the sandboxed call exited {proc.returncode} with no transcript: {stderr.strip()[:500]}")
    except subprocess.TimeoutExpired:
        os.killpg(proc.pid, signal.SIGKILL)
        transcript, stderr = proc.communicate()
        result = Result("timeout", error=f"past {call.timeout_s}s")
    finally:
        record["seconds"] = round(time.monotonic() - t0, 1)

    (call_dir / "transcript.jsonl").write_text(transcript)
    (call_dir / "stderr.txt").write_text(stderr)
    if result.output is not None and result.status == "ok":
        (call_dir / "output.json").write_text(json.dumps(result.output, indent=2) + "\n")
    record.update({"status": result.status, "error": result.error, "usage": result.usage, "cost_usd": result.cost_usd})
    if ws is not None:
        count = call_dir / MAKE_TEST_COUNT
        record["make_test_runs"] = int(count.read_text().strip() or 0) if count.is_file() else 0
    (call_dir / "call.json").write_text(json.dumps(record, indent=2) + "\n")
    shutil.rmtree(call_dir / "tmp", ignore_errors=True)
    shutil.rmtree(call_dir / "home", ignore_errors=True)
    return result


def run_with_retry(call: Call, calls_dir: Path, tools: dict, venv: Path | None = None,
                   reset=None) -> Result:
    """An invalid, timed-out or over-cap call runs once more on the same bundle
    (build-protocol.md#when-an-agent-call-fails). An API error left after
    Claude Code's own retries is an infrastructure failure. For an author or
    fixer, reset() rebuilds its scratch copy first, so the retry starts where
    the first try did."""
    result = run(call, calls_dir, tools, venv=venv)
    if result.status in ("invalid", "timeout", "over-cap"):
        if call.workspace is not None:
            if reset is None:
                raise ValueError("an author's or fixer's retry needs reset() to rebuild its scratch copy")
            reset()
        result = run(call, calls_dir, tools, attempt=2, venv=venv)
    if result.status == "api-error":
        raise InfraError(f"call {call.call_id}: {result.error}")
    return result
