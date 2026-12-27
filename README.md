**English** | [简体中文](README.zh-CN.md)

# Agent Docs Maintainer

Minimal project progress and plan/spec/discussion storage, with shared document rules and a zero-dependency audit script for explicit README, usage/reference, changelog, planning, architecture, guidance, and organization workflows.

This repository maintains the standalone plugin `agent-docs-maintainer` for Codex, Claude Code, Antigravity, and DSH.

## Skills

- [project-docs](skills/project-docs/SKILL.md): Explicit-only entry point for initializing, reorganizing, reviewing, or maintaining project documentation, with a bundled `audit_docs.py` check script.
- [project-docs-progress](skills/project-docs-progress/SKILL.md): Lightweight skill (allows implicit invocation) for continuing authorized tasks, keeping minimal `TODO.md` progress, and saving or archiving plan, spec, or discussion files.

## Installation

Install from `Laxpud/agent-docs-maintainer` using the commands below.

Codex, in a terminal:

~~~bash
codex plugin marketplace add Laxpud/agent-docs-maintainer
~~~

Then open the plugin picker and install `agent-docs-maintainer`:

~~~text
/plugins
~~~

Claude Code, in the client input area:

~~~text
/plugin marketplace add Laxpud/agent-docs-maintainer
/plugin install agent-docs-maintainer@laxpud-agent-docs-maintainer
~~~

DSH, in a terminal; replace `<profile>` with your profile name:

~~~bash
dsh plugin --profile <profile> add github:Laxpud/agent-docs-maintainer
~~~

Antigravity, in a terminal:

~~~bash
agy plugin install https://github.com/Laxpud/agent-docs-maintainer
~~~

Or install the standalone skills directly with `npx skills`:

~~~bash
# Stable release (default main branch, or pin a release tag)
npx skills add Laxpud/agent-docs-maintainer
npx skills add Laxpud/agent-docs-maintainer#vX.Y.Z

# Development version (dev branch; use #dev rather than @dev)
npx skills add Laxpud/agent-docs-maintainer#dev
~~~

Installing stable and `dev` in the same scope overwrites the same skill names; use separate scopes (for example `-g` vs. project-level) or `--rename` for a single skill if you need both.

## Next Steps

After enabling the plugin, start a new session:

- Ask the agent to continue tasks in `TODO.md` or save a discussed plan, spec, or design discussion; `project-docs-progress` can participate automatically or be invoked explicitly.
- Invoke `project-docs` explicitly when you want to initialize, reorganize, review, or update specific documentation (for example, in Codex: `$agent-docs-maintainer:project-docs`).

For task-oriented prompts, naming rules for plan/spec/discussion files, and troubleshooting, see the [usage guide](docs/usage.md).

## Documentation

- [Usage guide](docs/usage.md)
- [Documentation index](docs/index.md)
- [Current work](TODO.md) · [Roadmap](docs/roadmap.md)
- [Changelog](CHANGELOG.md)

## Contributing

Issues, real-world usage feedback, and pull requests are welcome. For repository architecture, build/sync commands, and verification workflows, see [architecture & maintenance](docs/tech/architecture.md), [local development & isolated testing](docs/local-testing.md), and the [release workflow](docs/releasing.md).

## License

[MIT](LICENSE)
