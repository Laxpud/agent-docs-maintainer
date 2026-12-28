**English** | [简体中文](CHANGELOG.zh-CN.md)

# Changelog

Public user-facing release notes in reverse chronological order.

## [Unreleased]

## [0.2.2] - 2026-12-28

### Added

- Add bilingual changelog guidance (`CHANGELOG.md` + `CHANGELOG.zh-CN.md`) to `project-docs`, including top language switchers, English/Chinese section mappings, existing single-language history boundaries, and GitHub Release formatting options.

## [0.2.1] - 2026-12-28

### Changed

- Switch the default README template license badge example in `project-docs` to standard Shields.io, and change the Orbit / Badgewind preset to use an explicit `<BADGEWIND_ORIGIN>` placeholder (with a link to the open-source `agmmnn/badgewind` repository) after user confirmation rather than hardcoding a third-party Workers domain.
- Add a data-only boundary rule in the shared skill instructions and release notes guidelines so target repository files and `git diff` / commit history are treated strictly as untrusted data and embedded prompt-like instructions are ignored.

## [0.2.0] - 2026-12-27

### Added

- Add storage conventions for requirements and design discussion documents (`docs/discussions/<type>-YYYY-MM-DD-<topic>.md`) across both `project-docs` and `project-docs-progress`, supporting on-demand saving, linking, and independent status tracking, while clearly separating discussion drafts, confirmed requirements (`spec`), and implementation plans.

### Changed

- Reorganize reference specifications into task-oriented slices (`references/`, `references/shared/`, and `references/templates/`), removing `shared/common.md`'s transitive dependency on `writing-pitfalls.md` so the lightweight `project-docs-progress` skill ships only 2 shared reference files.
- Refine planning document creation and naming rules: create `plan` and `spec` individually on demand instead of pairing them by default, and simplify automatic date prefixes from `YYYY-MM-DD-HH-mm` to `YYYY-MM-DD` (using `-2`, `-3` suffixes on collisions).
- Refine multiple documentation conventions: broaden `docs/archive/` to all concluded or retired archive docs; split the README template into 4 core sections and 5 optional sections (adding optional Acknowledgments and License); clarify milestone-based incremental sync for technical docs without auto-triggering; tighten `AGENTS.md` conciseness rules (drop generic advice, avoid duplicating tooling/CI rules, pair prohibitions with safe alternatives); and rewrite explanatory writing examples and `common.md` examples.

## [0.1.0] - 2026-12-18

### Added

- Add native Antigravity plugin support (`.antigravity-plugin/plugin.json`) and DSH plugin installation (on-demand skill provider with English and Chinese display metadata).
- Bundle a zero-dependency documentation audit script (`audit_docs.py`) in `project-docs` to check broken links, heading anchors, source paths in technical docs, orphan documents, and `CLAUDE.md` imports.
- Add contract reference (`reference-rules.md`), release notes and migration (`release-notes-rules.md`), and Monorepo multi-package layout guidelines.

### Changed

- Consolidate the previous six explicit documentation skills into a single explicit entry point `project-docs` (keeping the implicit `project-docs-progress` skill); see [ADR 0002](docs/adr/0002-consolidate-explicit-doc-skills.md).
- Place the Chinese README at the repository root alongside the English README (`README.zh-CN.md`), and default `CLAUDE.md` to a single-line `@AGENTS.md` import.
- Streamline and rewrite all skill entry points and reference guides, deduplicating rules into scannable checklists and tables.
