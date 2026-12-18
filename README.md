# Agent Docs Maintainer

[简体中文](docs/README.cn.md)

Minimal project progress and plan/spec storage, with shared document rules and a zero-dependency audit script for explicit README, usage/reference, changelog, planning, architecture, guidance, and organization workflows.

This repository maintains the standalone plugin `agent-docs-maintainer` for Codex, Claude Code, Antigravity, and DSH.

## Skills

- [project-docs](skills/project-docs/SKILL.md)
- [project-docs-progress](skills/project-docs-progress/SKILL.md)

Edit sources/project-docs/ and run python3 scripts/build_project_docs.py --write. Root skills/ is generated; each installed skill includes its own referenced guides and scripts.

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

## Maintenance

See the [documentation index](docs/index.md) for usage, design, and review material. Local development and isolated testing: [docs/local-testing.md](docs/local-testing.md); release workflow: [docs/releasing.md](docs/releasing.md); public changes: [CHANGELOG.md](CHANGELOG.md).

plugin-catalog.json is the metadata source. Generated Codex/Claude/Antigravity manifests, local authoring marketplaces, and DSH manifest, patch, locales, and skill index point to this repository root. Run these commands from the repository root:

~~~bash
python3 scripts/local_test.py l1
python3 scripts/build_project_docs.py
python3 scripts/sync_plugin_metadata.py --write
python3 scripts/sync_plugin_metadata.py
python3 scripts/check_codex_install.py --all
python3 scripts/check_markdown_links.py
node --check dsh/index.js
npm pack --dry-run --ignore-scripts
agy plugin validate .
~~~

## License

[MIT](LICENSE)
