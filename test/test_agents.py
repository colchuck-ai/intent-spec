"""A Deep Agent's tools run in the sandbox, not in the harness."""

import os
import uuid
from pathlib import Path

import pytest
from langchain_core.language_models.fake_chat_models import FakeMessagesListChatModel
from langchain_core.messages import AIMessage

from intent_spec.agents import deep_agent
from intent_spec.models import chat_model
from intent_spec.sandbox import make_sandbox

pytestmark = pytest.mark.skipif(not Path("/usr/bin/prlimit").exists(), reason="needs Linux with prlimit")


class ScriptedModel(FakeMessagesListChatModel):
    """Replays fixed responses, tool calls included; ignores the tools it's given."""

    def bind_tools(self, tools, **kwargs):
        return self


def call(name, **args):
    return {"name": name, "args": args, "id": f"call_{uuid.uuid4().hex[:8]}", "type": "tool_call"}


def test_agent_tools_run_in_sandbox(tmp_path):
    (tmp_path / "workspace").mkdir()
    outside = tmp_path / "outside.txt"
    sandbox = make_sandbox(tmp_path / "workspace")
    model = ScriptedModel(
        responses=[
            AIMessage("", tool_calls=[call("write_file", file_path="/hello.py", content="print('hi from agent')\n")]),
            AIMessage("", tool_calls=[call("execute", command="python3 hello.py")]),
            AIMessage("", tool_calls=[call("execute", command=f"echo x > {outside}; env")]),
            AIMessage("done"),
        ]
    )
    os.environ["INTENT_SPEC_AGENT_SECRET"] = secret = uuid.uuid4().hex
    try:
        result = deep_agent(model, sandbox).invoke({"messages": [("user", "go")]})
    finally:
        del os.environ["INTENT_SPEC_AGENT_SECRET"]
    assert (sandbox.workspace / "hello.py").read_text() == "print('hi from agent')\n"
    outputs = [m.content for m in result["messages"] if m.type == "tool"]
    assert "hi from agent" in outputs[1]
    assert "Permission denied" in outputs[2]
    assert secret not in outputs[2]
    assert not outside.exists()
    assert result["messages"][-1].content == "done"


def test_skill_must_be_mounted(tmp_path):
    (tmp_path / "workspace").mkdir()
    skills = tmp_path / "skills"
    skills.mkdir()
    with pytest.raises(ValueError, match="read_only"):
        deep_agent(ScriptedModel(responses=[]), make_sandbox(tmp_path / "workspace"), skills=[str(skills)])


def test_skills_listed_from_read_only_mount(tmp_path):
    (tmp_path / "workspace").mkdir()
    skill = tmp_path / "skills" / "greet"
    skill.mkdir(parents=True)
    (skill / "SKILL.md").write_text("---\nname: greet\ndescription: Say hello the house way.\n---\n\nSay 'ahoy'.\n")
    sandbox = make_sandbox(tmp_path / "workspace", read_only=[tmp_path / "skills"])
    seen = []

    class Recording(ScriptedModel):
        def _generate(self, messages, *args, **kwargs):
            seen.extend(messages)
            return super()._generate(messages, *args, **kwargs)

    deep_agent(Recording(responses=[AIMessage("ok")]), sandbox, skills=[str(tmp_path / "skills")]).invoke(
        {"messages": [("user", "hi")]}
    )
    system = "\n".join(str(m.content) for m in seen if m.type == "system")
    assert "Say hello the house way." in system
    assert "ahoy" not in system  # the body is read on demand, not put in the prompt


@pytest.mark.live
@pytest.mark.skipif(not os.environ.get("OPENROUTER_API_KEY"), reason="OPENROUTER_API_KEY not set")
def test_live_agent_writes_and_runs(tmp_path):
    (tmp_path / "workspace").mkdir()
    sandbox = make_sandbox(tmp_path / "workspace")
    model = chat_model("anthropic/claude-haiku-5.5", provider="anthropic", max_tokens=2000, timeout=60)
    agent = deep_agent(model, sandbox, system_prompt="You work in a sandbox. Use your tools; be brief.")
    agent.invoke(
        {"messages": [("user", "Write /fib.py printing the 10th Fibonacci number (55), run it, then stop.")]},
        {"recursion_limit": 20},
    )
    assert (sandbox.workspace / "fib.py").exists()
    assert sandbox.execute("python3 fib.py").output.strip() == "55"
