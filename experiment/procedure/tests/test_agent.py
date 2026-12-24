import json
import shutil
import subprocess

import pytest

from anneal import agent

SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["status"],
    "properties": {"status": {"enum": ["judged", "broken"]}},
}


def result_line(text: str, **extra) -> str:
    msg = {"type": "result", "is_error": False, "result": text,
           "usage": {"input_tokens": 10, "output_tokens": 20}, "total_cost_usd": 0.01}
    msg.update(extra)
    return json.dumps(msg)


def transcript(*lines: str) -> str:
    return "\n".join([json.dumps({"type": "system", "subtype": "init"}), *lines]) + "\n"


@pytest.fixture
def bundle(tmp_path):
    b = tmp_path / "bundle"
    (b / "findings").mkdir(parents=True)
    (b / "settings.json").write_text('{"mode": "review"}\n')
    (b / "findings" / "m001-privacy-1.json").write_text('{"id": "m001-privacy-1"}\n')
    (b / agent.SYSTEM_PROMPT).write_text("the skill\n")
    return b


# --- parse ---------------------------------------------------------------------


def test_parse_accepts_valid_json():
    r = agent.parse(transcript(result_line('{"status": "judged"}')), SCHEMA, 1000)
    assert r.status == "ok" and r.output == {"status": "judged"}
    assert r.usage["output_tokens"] == 20 and r.cost_usd == 0.01


def test_parse_takes_json_out_of_a_lone_fence():
    r = agent.parse(transcript(result_line('```json\n{"status": "broken"}\n```')), SCHEMA, 1000)
    assert r.status == "ok" and r.output == {"status": "broken"}


@pytest.mark.parametrize("text", ['Here it is: {"status": "judged"}', '{"status": "maybe"}', '{"status": "judged", "x": 1}', ""])
def test_parse_refuses_prose_and_schema_failures(text):
    assert agent.parse(transcript(result_line(text)), SCHEMA, 1000).status == "invalid"


def test_parse_reports_an_api_error():
    r = agent.parse(transcript(result_line("Invalid API key", is_error=True, api_error_status=401)), SCHEMA, 1000)
    assert r.status == "api-error" and "401" in r.error


def test_parse_with_no_result_is_an_api_error():
    assert agent.parse(transcript(), SCHEMA, 1000).status == "api-error"


def test_parse_enforces_the_token_cap():
    assert agent.parse(transcript(result_line('{"status": "judged"}')), SCHEMA, 19).status == "over-cap"


# --- bundle, prompt, argv ------------------------------------------------------------


def test_prompt_holds_every_bundle_file_but_the_system_prompt(bundle):
    p = agent.prompt(bundle)
    assert '<file path="settings.json">' in p and '<file path="findings/m001-privacy-1.json">' in p
    assert "the skill" not in p
    assert p.index("findings/") < p.index("settings.json")


def test_bundle_hash_covers_the_system_prompt(bundle):
    before = agent.bundle_hash(bundle)
    (bundle / agent.SYSTEM_PROMPT).write_text("another skill\n")
    assert agent.bundle_hash(bundle) != before


def test_system_prompt_is_skills_then_schema():
    text = agent.system_prompt(["# Checker\n", "# Privacy\n"], '{"type": "object"}')
    assert text.index("# Checker") < text.index("# Privacy") < text.index("output.schema.json")


def test_sandbox_grants_only_the_bundle_the_call_dir_and_the_api(tmp_path):
    argv = agent.sandbox_argv("nono", tmp_path / "b", tmp_path / "c", [tmp_path / "claude"], ["prog"])
    assert argv[:2] == ["nono", "run"]
    assert ["--read", str(tmp_path / "b")] == argv[argv.index("--read"):argv.index("--read") + 2]
    assert argv.count("--allow") == 1 and argv[argv.index("--allow") + 1] == str(tmp_path / "c")
    assert argv[argv.index("--allow-domain") + 1] == agent.API_HOST
    assert argv[argv.index("--credential") + 1] == "anthropic"
    assert argv[-2:] == ["--", "prog"]


def test_claude_runs_bare_with_no_tools(tmp_path):
    argv = agent.claude_argv("claude", "claude-x", tmp_path)
    assert "--bare" in argv and argv[argv.index("--tools") + 1] == ""
    assert argv[argv.index("--system-prompt-file") + 1] == str(tmp_path / agent.SYSTEM_PROMPT)


def test_call_env_passes_no_secret(tmp_path, monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-real")
    monkeypatch.setenv("CLAUDE_CODE_OAUTH_TOKEN", "oat-real")
    monkeypatch.setenv("GITHUB_TOKEN", "ghp-real")
    for auth in agent.AUTHS:
        env = agent.call_env(tmp_path, 1000, auth, 4567)
        assert not {"ANTHROPIC_API_KEY", "CLAUDE_CODE_OAUTH_TOKEN", "GITHUB_TOKEN"} & env.keys()
    assert env["CLAUDE_CONFIG_DIR"].startswith(str(tmp_path))


def test_run_refuses_without_a_credential(tmp_path, monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("CLAUDE_CODE_OAUTH_TOKEN", raising=False)
    call = agent.Call("c1", "checker", "m", (), tmp_path / "s.json", tmp_path, 10, 10)
    with pytest.raises(agent.InfraError, match="CLAUDE_CODE_OAUTH_TOKEN"):
        agent.run(call, tmp_path / "calls", {})


@pytest.mark.parametrize("env,mode", [
    ({"ANTHROPIC_API_KEY": "k"}, "api-key"),
    ({"CLAUDE_CODE_OAUTH_TOKEN": "t"}, "subscription"),
    ({"ANTHROPIC_API_KEY": "k", "CLAUDE_CODE_OAUTH_TOKEN": "t"}, "api-key"),
])
def test_auth_mode_follows_the_host_environment(env, mode):
    assert agent.auth_mode(env) == mode


def test_subscription_isolates_without_bare(tmp_path):
    argv = agent.claude_argv("claude", "claude-x", tmp_path, "subscription")
    assert "--bare" not in argv
    assert argv[argv.index("--setting-sources") + 1] == "" and "--strict-mcp-config" in argv
    sb = agent.sandbox_argv("nono", tmp_path, tmp_path, [], ["p"], "subscription", 4567)
    assert sb[sb.index("--credential") + 1] == "anthropic-oauth"
    assert sb[sb.index("--proxy-port") + 1] == "4567"
    env = agent.call_env(tmp_path, 10, "subscription", 4567)
    assert env["ANTHROPIC_BASE_URL"] == "http://127.0.0.1:4567/anthropic-oauth"
    assert env["CLAUDE_CODE_DISABLE_AUTO_MEMORY"] == "1"


# --- the sandbox itself (needs nono) ------------------------------------------------

needs_nono = pytest.mark.skipif(not shutil.which("nono"), reason="nono isn't installed")


def sandboxed(tmp_path, script: str) -> subprocess.CompletedProcess:
    bundle, call_dir = tmp_path / "bundle", tmp_path / "call"
    bundle.mkdir(exist_ok=True)
    call_dir.mkdir(exist_ok=True)
    (bundle / "in.txt").write_text("in the bundle\n")
    argv = agent.sandbox_argv("nono", bundle, call_dir, [], ["/bin/sh", "-c", script])
    env = {**agent.call_env(call_dir, 1000), "ANTHROPIC_API_KEY": "sk-planted-real-key"}
    return subprocess.run(argv, capture_output=True, text=True, cwd=call_dir, env=env, timeout=60)


@needs_nono
def test_sandbox_reads_the_bundle_and_writes_the_call_dir(tmp_path):
    p = sandboxed(tmp_path, f"cat {tmp_path}/bundle/in.txt && echo out > {tmp_path}/call/out.txt")
    assert p.returncode == 0 and "in the bundle" in p.stdout
    assert (tmp_path / "call" / "out.txt").read_text() == "out\n"


@needs_nono
def test_sandbox_refuses_a_read_outside_the_bundle(tmp_path):
    secret = tmp_path / "outside.txt"
    secret.write_text("not for the agent\n")
    p = sandboxed(tmp_path, f"cat {secret}")
    assert p.returncode != 0 and "not for the agent" not in p.stdout


@needs_nono
def test_sandbox_refuses_a_write_to_the_bundle(tmp_path):
    p = sandboxed(tmp_path, f"echo changed > {tmp_path}/bundle/in.txt")
    assert p.returncode != 0
    assert (tmp_path / "bundle" / "in.txt").read_text() == "in the bundle\n"


@needs_nono
def test_sandbox_refuses_another_host(tmp_path):
    p = sandboxed(tmp_path, "curl -sS -m 10 -o /dev/null https://example.com")
    assert p.returncode != 0


@needs_nono
def test_sandbox_never_sees_the_real_key(tmp_path):
    p = sandboxed(tmp_path, "env")
    assert "sk-planted-real-key" not in p.stdout
    assert "ANTHROPIC_BASE_URL=" in p.stdout


@needs_nono
def test_sandbox_refuses_a_write_elsewhere_in_tmp(tmp_path):
    target = tmp_path / "planted.txt"
    p = sandboxed(tmp_path, f"echo planted > {target}")
    assert p.returncode != 0 and not target.exists()


@needs_nono
def test_sandbox_never_sees_the_real_subscription_token(tmp_path):
    bundle, call_dir = tmp_path / "bundle", tmp_path / "call"
    bundle.mkdir()
    call_dir.mkdir()
    port = agent.free_port()
    argv = agent.sandbox_argv("nono", bundle, call_dir, [], ["/bin/sh", "-c", "env"], "subscription", port)
    env = {**agent.call_env(call_dir, 1000, "subscription", port), "CLAUDE_CODE_OAUTH_TOKEN": "sk-ant-oat01-planted"}
    p = subprocess.run(argv, capture_output=True, text=True, cwd=call_dir, env=env, timeout=60)
    assert p.returncode == 0
    assert "planted" not in p.stdout and "CLAUDE_CODE_OAUTH_TOKEN=" in p.stdout
