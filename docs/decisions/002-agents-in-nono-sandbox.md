# ADR-002: Agents run as Deep Agents, with every tool in a nono sandbox

- **Status:** accepted (2026-12-25, owner)
- **Date:** 2026-12-25
- **Tracking:** `is-bi0.4`

## Context

Some steps in v3 are agents, not single model calls. They read through files, load skills as they need them, and change code: a fixer, for example, is a general-purpose agent that edits the model and runs `make test` on what it wrote. Such an agent needs file and shell tools, and the code it writes has to run somewhere.

The LangChain stack isolates nothing by default. LangChain and LangGraph run inside the harness's Python process, so a tool runs with the harness's permissions, its files, its network and its environment, including the OpenRouter key. LangChain's security policy leaves isolation to the application ("Consider further sandboxing the agent by running it in a container"). What the stack offers beyond that is either opt-in isolation or control that isn't isolation:

- `ShellToolMiddleware` runs on the host by default; its Docker and Codex policies don't document network or filesystem limits.
- Deep Agents' `FilesystemBackend(virtual_mode=True)` confines paths with checks in Python, not the kernel, and `LocalShellBackend` "provides no security".
- Remote sandbox backends (Modal, E2B, Daytona, LangSmith Sandboxes) cost money per use.
- Human-in-the-loop interrupts, call limits and guardrails limit what an agent tries, not what its code can reach.
- `langchain-sandbox` is archived and not for production.

Deep Agents (`deepagents` 0.7.56) does provide what our agents need besides isolation: file tools (`ls`, `read_file`, `write_file`, `edit_file`, `glob`, `grep`, `execute`), skills disclosed progressively (`SKILL.md` with frontmatter; only names and descriptions in the system prompt, the rest read on demand), subagents, and any LangChain chat model, including `ChatOpenRouter` (ADR-001). Its backends are pluggable: a sandbox implements `execute`, `upload_files`, `download_files` and `id`, and every file tool is built on `execute`, so a sandbox backend confines all of them.

[`langchain-nono`](https://github.com/nolabs-ai/langchain-nono) (0.4.0, Apache-2.0) is such a backend, built on [nono](https://github.com/always-further/nono). Each `execute()` forks, applies Landlock (Linux) or Seatbelt (macOS) in the child, and runs the command; the parent, which holds the agent loop and the API keys, stays outside. Network is blocked by default, the environment is cut down to a short safe list, and it adds an allowlisting proxy with credential injection, workspace snapshots with diff and rollback, and network audit events.

We tested it on this machine (Linux, Python 3.14) through Deep Agents' own backend calls and shell commands. Writing and running code in the workspace and reading a read-only mount worked. Writing to the read-only mount, reading a sibling directory, `~/.ssh` or `~/.bashrc`, writing to `/tmp`, reading a secret from the parent's environment, opening a socket, resolving DNS, and uploading to `../outside/` were all refused.

## Decision

1. **Every agent is a Deep Agent whose backend is `NonoSandbox`.** The agent loop and model calls run in the harness; every file operation and command runs in the sandbox. The sandbox needs no network, because the model is called from outside it.
2. **Each run's agents work in a scratch copy.** A writing agent gets read-write access to its scratch copy only. Skills, anchor readings and other inputs are mounted read-only. A reviewing agent gets the same sandbox with nothing writable but its own working directory.
3. **Network stays blocked** (`block_network=True`, no proxy). If a step ever needs outbound access, it goes through `ProxyConfig` with an allowlist, and keys through credential injection, never as plain environment variables.
4. **Commands get a memory limit as well as a timeout.** `langchain-nono` enforces only a timeout, so commands are wrapped with `prlimit` (or `ulimit`) to cap memory.
5. **A snapshot is taken before each writing attempt.** The snapshot diff is the record of what the agent changed, and the basis of the harness's own integrity checks (for example, that a fixer didn't weaken a test to make it pass). A failed attempt is rolled back from it.
6. **`deepagents` is pinned at a current 0.7.x through uv's `override-dependencies`**, since `langchain-nono` 0.4.0 declares `deepagents<0.7`. Backend calls (write, edit, read, grep, execute) were checked against 0.7.56. We'll offer the maintainer a pull request raising the bound.
7. **The escape tests are kept as a regression suite** and run with `make test`, so an upgrade of `langchain-nono`, `nono-py` or `deepagents` that loosens the sandbox fails the build.

## What the sandbox doesn't cover

- **Context injection.** Text in the inputs can still steer what an agent writes; Deep Agents says so ("Sandboxes isolate code execution ... but they don't protect against context injection"). That's handled by how we evaluate output, not by isolation.
- **Gaming the checks.** An agent can edit tests inside its scratch copy. Decision 5 makes that visible; the harness, not the agent, decides what counts as passing.
- **Host paths in output.** `grep` results show real host paths rather than workspace-relative ones. Harmless, but agents see where the workspace lives.
- **A small dependency.** `langchain-nono` has one main author and few users. Its core is a single Apache-2.0 file, so if it stalls we can vendor it.

## Options considered

- **Give models no shell; the harness runs model-written code in nono.** Rejected: agents that read files, load skills and edit code need tools.
- **Our own `NonoSandbox` on top of the `nono` CLI.** About 100 lines, but `langchain-nono` already does it, with snapshots and a proxy we'd otherwise write later.
- **Remote sandboxes (Modal, E2B, Daytona, LangSmith).** Strong isolation, but a running cost, and our work happens on one machine.
- **[OpenSandbox](https://github.com/opensandbox-group/OpenSandbox)** (AAIF / Linux Foundation project, Apache-2.0, server 1.3.1), with the community Deep Agents adapter [`langchain-sandbox-opensandbox`](https://github.com/AyushSonuu/langchain-sandbox-opensandbox) 0.1.2. Considered at the owner's request, because following AAIF's work is attractive, and tested on this machine (Docker, Python 3.14, `deepagents` 0.7.56). With a hardened config it refused every escape we tried: requests without the API key, mounts outside the allowlist, writes to read-only mounts, the host's home and Docker socket, parent environment secrets, internet, DNS and the host through the Docker bridge; a 512 MiB memory limit killed a 1 GiB allocation. It isolates more strongly than Landlock (namespaces, seccomp, AppArmor; gVisor or Kata available) and has CPU and memory limits built in. Deferred, not rejected, because for one machine it costs more to live with: a server and Docker images to run, about 15 seconds to create a sandbox against a fork per command, no workspace snapshots on Docker, commands running as root (files come back root-owned), an example config that is insecure by default (empty `allowed_host_paths` allows every path, ports published on every interface, no API key, egress mode `dns` filters only DNS), and an adapter bug (it passes file mode `0o644` where the SDK expects `644`, so files the agent writes can't be read by the host). Both are Deep Agents sandbox backends, so switching is mostly a constructor change, with the escape tests as the gate.
- **Docker per run (`DockerExecutionPolicy`, or a custom backend over `docker exec`).** Works, and Docker is installed, but heavier per call, its network and filesystem limits aren't documented for the middleware, and it lacks snapshots.
- **`FilesystemBackend(virtual_mode=True)` without a shell.** Path checks in Python aren't a kernel boundary, and agents couldn't run `make test`.

## When to revisit

Move to OpenSandbox (re-testing the hardened config and fixing the adapter's mode bug first) if:

- we run on more than one machine, or need a shared pool of sandboxes;
- we need isolation stronger than Landlock, for example for genuinely untrusted inputs;
- agents need browser or desktop sandboxes;
- `langchain-nono` stalls, or an official, maintained Deep Agents backend for OpenSandbox appears.
