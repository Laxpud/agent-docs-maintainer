#!/usr/bin/env python3
"""独立插件仓库通用的本地开发检查（L1）与多端隔离安装验证（L2）助手。

特性：
- 仅使用 Python 标准库，不依赖第三方包，可直接复用到其他独立插件仓库。
- 自动发现仓库中存在的构建/元数据/链接/DSH/Antigravity 检查项。
- 兼容 fish 管理的 PATH（默认仅在当前 PATH 缺失工具时按需查询 fish）。
- 所有 L2 实机试装均使用临时隔离目录、独立沙箱工作区或专用测试 profile，绝不改动日常配置。
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from typing import Any, Sequence


RESERVED_BRANCHES = frozenset({"main", "master"})
RESERVED_DSH_PROFILES = frozenset(
    {"default", "prod", "production", "main", "web", "headless"}
)
TOOL_ENV_OVERRIDES = {
    "git": "GIT_BIN",
    "node": "NODE_BIN",
    "npm": "NPM_BIN",
    "codex": "CODEX_BIN",
    "claude": "CLAUDE_BIN",
    "dsh": "DSH_BIN",
    "agy": "AGY_BIN",
}


@dataclass(frozen=True)
class SkillTarget:
    """单个技能的身份与相对路径。"""

    skill_id: str
    path: Path


@dataclass(frozen=True)
class PluginTarget:
    """单个独立插件的本地验证目标信息。"""

    plugin_id: str
    directory: Path
    version: str
    marketplace_id: str
    skills: tuple[SkillTarget, ...]
    has_codex: bool
    has_claude: bool
    has_dsh: bool
    has_antigravity: bool
    dsh_package_name: str | None

    @property
    def qualified_id(self) -> str:
        return f"{self.plugin_id}@{self.marketplace_id}"


@dataclass(frozen=True)
class CheckOutcome:
    """单条检查或单端试装的归一化结果。"""

    name: str
    status: str  # PASS | SKIP | FAIL
    detail: str


class ToolResolver:
    """按环境变量覆盖、当前 PATH 和可选 fish PATH 解析外部 CLI。"""

    def __init__(self, fish_mode: str = "auto") -> None:
        self.fish_mode = fish_mode
        self._fish_loaded = False
        self._fish_path_used = False
        self._base_path = os.environ.get("PATH", "")
        self._effective_path = self._base_path
        if fish_mode == "always":
            self._load_fish_path()

    @property
    def fish_path_used(self) -> bool:
        return self._fish_path_used

    def env(
        self,
        extra: dict[str, str] | None = None,
        *,
        prepend_paths: Sequence[str] = (),
    ) -> dict[str, str]:
        merged = os.environ.copy()
        path_parts = [p for p in prepend_paths if p]
        if self._effective_path:
            path_parts.extend(p for p in self._effective_path.split(":") if p)
        if path_parts:
            merged["PATH"] = ":".join(dict.fromkeys(path_parts))
        if extra:
            merged.update(extra)
        return merged

    def resolve(self, tool: str) -> str | None:
        # 1. 优先使用显式环境变量覆盖（如 CODEX_BIN / CLAUDE_BIN）。
        env_key = TOOL_ENV_OVERRIDES.get(tool)
        if env_key:
            override = os.environ.get(env_key, "").strip()
            if override:
                candidate = Path(override)
                if candidate.is_file() and os.access(candidate, os.X_OK):
                    return str(candidate)
                found_override = shutil.which(override, path=self._effective_path)
                if found_override:
                    return found_override

        # 2. 在当前有效 PATH 中查找。
        found = shutil.which(tool, path=self._effective_path)
        if found:
            return found

        # 3. 若缺失且允许自动回退，仅查询一次 fish 的 PATH（优先交互式 shell，以兼容 nvm.fish）。
        if self.fish_mode == "auto" and not self._fish_loaded:
            self._load_fish_path()
            return shutil.which(tool, path=self._effective_path)
        return None

    def _load_fish_path(self) -> None:
        self._fish_loaded = True
        fish_bin = shutil.which("fish", path=self._base_path)
        if not fish_bin:
            return
        existing = [p for p in self._effective_path.split(":") if p]
        for flag in ("-ic", "-lc"):
            try:
                proc = subprocess.run(
                    [fish_bin, flag, "string join : $PATH"],
                    stdin=subprocess.DEVNULL,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=5,
                    check=False,
                )
            except (OSError, subprocess.SubprocessError):
                continue
            if proc.returncode != 0:
                continue
            lines = [line.strip() for line in proc.stdout.splitlines() if line.strip()]
            if not lines:
                continue
            fish_entries = [p for p in lines[-1].split(":") if p]
            if not fish_entries:
                continue
            merged = list(existing)
            added = False
            for entry in fish_entries:
                if entry not in merged:
                    merged.append(entry)
                    added = True
            if added:
                self._effective_path = ":".join(merged)
                self._fish_path_used = True
                return


def read_json(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return data if isinstance(data, dict) else None


def load_repo_targets(root: Path, selected_ids: Sequence[str] | None = None) -> list[PluginTarget]:
    """从 plugin-catalog.json（或各端 manifest 回退）发现仓库内插件目标。"""

    catalog_data = read_json(root / "plugin-catalog.json")
    targets: list[PluginTarget] = []

    if catalog_data and isinstance(catalog_data.get("plugins"), list):
        marketplace_obj = catalog_data.get("marketplace")
        marketplace_id = (
            marketplace_obj.get("id")
            if isinstance(marketplace_obj, dict) and isinstance(marketplace_obj.get("id"), str)
            else root.name
        )
        for item in catalog_data["plugins"]:
            if not isinstance(item, dict) or not isinstance(item.get("id"), str):
                continue
            plugin_id = item["id"]
            directory = (root / str(item.get("directory", "."))).resolve()
            version = str(item.get("version", "0.0.0"))
            raw_skills = item.get("skills") if isinstance(item.get("skills"), list) else []
            skills = tuple(
                SkillTarget(skill_id=str(s["id"]), path=Path(str(s["path"])))
                for s in raw_skills
                if isinstance(s, dict) and isinstance(s.get("id"), str) and isinstance(s.get("path"), str)
            )
            platforms = item.get("platforms") if isinstance(item.get("platforms"), dict) else {}
            dsh_cfg = platforms.get("dsh") if isinstance(platforms.get("dsh"), dict) else None
            pkg_json = read_json(directory / "package.json")
            dsh_pkg_name = (
                dsh_cfg.get("packageName")
                if dsh_cfg and isinstance(dsh_cfg.get("packageName"), str)
                else (
                    pkg_json.get("name")
                    if pkg_json and isinstance(pkg_json.get("name"), str)
                    else None
                )
            )
            targets.append(
                PluginTarget(
                    plugin_id=plugin_id,
                    directory=directory,
                    version=version,
                    marketplace_id=marketplace_id,
                    skills=skills,
                    has_codex=("codex" in platforms) or (directory / ".codex-plugin/plugin.json").is_file(),
                    has_claude=("claude" in platforms) or (directory / ".claude-plugin/plugin.json").is_file(),
                    has_dsh=("dsh" in platforms) or (directory / "cordis.patch.yml").is_file(),
                    has_antigravity=(
                        ("antigravity" in platforms)
                        or (directory / ".antigravity-plugin/plugin.json").is_file()
                        or (directory / "plugin.json").is_file()
                    ),
                    dsh_package_name=dsh_pkg_name,
                )
            )
    else:
        # 回退模式：面向未使用 plugin-catalog.json 的精简独立插件仓库。
        codex_mf = read_json(root / ".codex-plugin/plugin.json")
        claude_mf = read_json(root / ".claude-plugin/plugin.json")
        agy_mf = read_json(root / ".antigravity-plugin/plugin.json") or read_json(root / "plugin.json")
        pkg_json = read_json(root / "package.json")
        codex_mp = read_json(root / ".agents/plugins/marketplace.json")
        claude_mp = read_json(root / ".claude-plugin/marketplace.json")

        plugin_id = next(
            (
                str(mf["name"])
                for mf in (codex_mf, claude_mf, agy_mf)
                if mf and isinstance(mf.get("name"), str)
            ),
            root.name,
        )
        version = next(
            (
                str(mf["version"])
                for mf in (codex_mf, claude_mf, agy_mf, pkg_json)
                if mf and isinstance(mf.get("version"), str)
            ),
            "0.0.0",
        )
        marketplace_id = next(
            (
                str(mp["name"])
                for mp in (codex_mp, claude_mp)
                if mp and isinstance(mp.get("name"), str)
            ),
            plugin_id,
        )
        skills_dir = root / "skills"
        skills = (
            tuple(
                SkillTarget(skill_id=entry.name, path=Path("skills") / entry.name)
                for entry in sorted(skills_dir.iterdir())
                if entry.is_dir() and (entry / "SKILL.md").is_file()
            )
            if skills_dir.is_dir()
            else ()
        )
        targets.append(
            PluginTarget(
                plugin_id=plugin_id,
                directory=root.resolve(),
                version=version,
                marketplace_id=marketplace_id,
                skills=skills,
                has_codex=codex_mf is not None,
                has_claude=claude_mf is not None,
                has_dsh=(root / "cordis.patch.yml").is_file(),
                has_antigravity=agy_mf is not None,
                dsh_package_name=(
                    str(pkg_json["name"]) if pkg_json and isinstance(pkg_json.get("name"), str) else None
                ),
            )
        )

    if selected_ids:
        wanted = set(selected_ids)
        filtered = [t for t in targets if t.plugin_id in wanted]
        missing = sorted(wanted - {t.plugin_id for t in filtered})
        if missing:
            raise ValueError(f"unknown plugin id(s): {', '.join(missing)}")
        return filtered
    return targets


def git_branch_info(root: Path, resolver: ToolResolver) -> tuple[str, bool]:
    """返回（当前分支名或 HEAD，工作区是否干净）。"""

    git_bin = resolver.resolve("git") or "git"
    branch_proc = subprocess.run(
        [git_bin, "rev-parse", "--abbrev-ref", "HEAD"],
        cwd=root,
        env=resolver.env(),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    branch = branch_proc.stdout.strip() if branch_proc.returncode == 0 else "UNKNOWN"
    status_proc = subprocess.run(
        [git_bin, "status", "--porcelain"],
        cwd=root,
        env=resolver.env(),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    is_clean = status_proc.returncode == 0 and not status_proc.stdout.strip()
    return branch, is_clean


def run_cmd(
    args: Sequence[str],
    *,
    cwd: Path,
    env: dict[str, str],
    timeout: int = 180,
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        list(args),
        cwd=cwd,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        check=False,
    )


def summarize_output(proc: subprocess.CompletedProcess[str]) -> str:
    combined = (proc.stderr.strip() or proc.stdout.strip()).splitlines()
    if not combined:
        return f"exit code {proc.returncode}"
    return " | ".join(line.strip() for line in combined[:3])


def validate_agy_directory(
    agy_bin: str,
    target_dir: Path,
    expected_skills: int,
    *,
    cwd: Path,
    env: dict[str, str],
    strict_warnings: bool = False,
) -> tuple[bool, str]:
    """调用 agy plugin validate --json，区分预期根 AGENTS.md 警告与异常告警。"""

    proc = run_cmd([agy_bin, "plugin", "validate", str(target_dir), "--json"], cwd=cwd, env=env)
    try:
        payload = json.loads(proc.stdout)
    except json.JSONDecodeError:
        return False, f"invalid JSON output from agy plugin validate: {summarize_output(proc)}"

    findings = payload.get("findings") if isinstance(payload.get("findings"), list) else []
    errors = [f for f in findings if isinstance(f, dict) and f.get("severity") == "error"]
    warnings = [f for f in findings if isinstance(f, dict) and f.get("severity") == "warning"]
    expected_agents_warnings = [
        w
        for w in warnings
        if w.get("file") == "AGENTS.md" and "never loaded" in str(w.get("message", ""))
    ]
    unexpected_warnings = [w for w in warnings if w not in expected_agents_warnings]

    if proc.returncode != 0 or errors:
        msgs = "; ".join(f"{e.get('file')}: {e.get('message')}" for e in errors) or summarize_output(proc)
        return False, f"agy validation error(s): {msgs}"

    components = payload.get("components") if isinstance(payload.get("components"), dict) else {}
    actual_skills = components.get("skills")
    if expected_skills > 0 and actual_skills != expected_skills:
        return False, f"skills count mismatch: agy found {actual_skills}, expected {expected_skills}"

    if strict_warnings and unexpected_warnings:
        msgs = "; ".join(f"{w.get('file')}: {w.get('message')}" for w in unexpected_warnings)
        return False, f"unexpected warning(s): {msgs}"

    notes = [f"skills={actual_skills}", "errors=0"]
    if expected_agents_warnings:
        notes.append("expected root AGENTS.md warning=1")
    if unexpected_warnings:
        notes.append(f"unexpected warnings={len(unexpected_warnings)}")
    return True, ", ".join(notes)


def cmd_doctor(args: argparse.Namespace, root: Path, resolver: ToolResolver) -> int:
    targets = load_repo_targets(root, args.plugins)
    branch, is_clean = git_branch_info(root, resolver)

    print(f"Repository : {root}")
    print(f"Git branch : {branch} ({'clean' if is_clean else 'dirty'})")
    if branch in RESERVED_BRANCHES:
        print("WARNING    : Currently on protected release branch; cut a feature branch before editing.")
    print("Plugins    :")
    for t in targets:
        platforms = [
            name
            for name, enabled in (
                ("codex", t.has_codex),
                ("claude", t.has_claude),
                ("dsh", t.has_dsh),
                ("antigravity", t.has_antigravity),
            )
            if enabled
        ]
        print(
            f"  - {t.plugin_id}@{t.version} (marketplace={t.marketplace_id}, "
            f"skills={len(t.skills)}, platforms={','.join(platforms)})"
        )

    print("Tools      :")
    for tool in ("python3", "git", "node", "npm", "codex", "claude", "dsh", "agy"):
        path = sys.executable if tool == "python3" else resolver.resolve(tool)
        status = path if path else "MISSING"
        print(f"  - {tool:<8}: {status}")
    if resolver.fish_path_used:
        print("Note       : Extended PATH via `fish -ic 'string join : $PATH'`.")

    if args.require_feature_branch and branch in RESERVED_BRANCHES:
        print(f"FAIL: --require-feature-branch rejected protected branch '{branch}'", file=sys.stderr)
        return 1
    return 0


def cmd_l1(args: argparse.Namespace, root: Path, resolver: ToolResolver) -> int:
    targets = load_repo_targets(root, args.plugins)
    branch, _ = git_branch_info(root, resolver)
    outcomes: list[CheckOutcome] = []

    if branch in RESERVED_BRANCHES:
        if args.require_feature_branch:
            outcomes.append(
                CheckOutcome("branch-guard", "FAIL", f"on protected branch '{branch}'; switch to a feature branch")
            )
        else:
            print(f"WARN [branch-guard]: currently on '{branch}' (feature branch recommended for development)")

    # 1. 仓库自带的 Python 构建/元数据/契约/链接检查（按存在性自动发现）。
    python_checks: list[tuple[str, Path, list[str]]] = [
        ("build-skills", root / "scripts/build_project_docs.py", [sys.executable, "scripts/build_project_docs.py"]),
        ("sync-metadata", root / "scripts/sync_plugin_metadata.py", [sys.executable, "scripts/sync_plugin_metadata.py"]),
        (
            "codex-install-contract",
            root / "scripts/check_codex_install.py",
            [sys.executable, "scripts/check_codex_install.py", "--all"],
        ),
        ("markdown-links", root / "scripts/check_markdown_links.py", [sys.executable, "scripts/check_markdown_links.py"]),
    ]
    for name, script_path, command in python_checks:
        if not script_path.is_file():
            continue
        proc = run_cmd(command, cwd=root, env=resolver.env())
        outcomes.append(
            CheckOutcome(name, "PASS" if proc.returncode == 0 else "FAIL", summarize_output(proc))
        )

    # 2. DSH JavaScript 语法与 npm 打包清单检查（若仓库包含 DSH 产物）。
    if (root / "dsh/index.js").is_file():
        node_bin = resolver.resolve("node")
        if not node_bin:
            outcomes.append(
                CheckOutcome("dsh-js-syntax", "SKIP", "node not found in PATH (run in fish or set NODE_BIN)")
            )
        else:
            proc = run_cmd([node_bin, "--check", "dsh/index.js"], cwd=root, env=resolver.env())
            outcomes.append(
                CheckOutcome(
                    "dsh-js-syntax",
                    "PASS" if proc.returncode == 0 else "FAIL",
                    "dsh/index.js syntax valid" if proc.returncode == 0 else summarize_output(proc),
                )
            )

    if any(t.has_dsh for t in targets) and (root / "package.json").is_file():
        npm_bin = resolver.resolve("npm")
        if not npm_bin:
            outcomes.append(
                CheckOutcome("dsh-npm-pack", "SKIP", "npm not found in PATH (run in fish or set NPM_BIN)")
            )
        else:
            proc = run_cmd(
                [npm_bin, "pack", "--dry-run", "--ignore-scripts"],
                cwd=root,
                env=resolver.env(prepend_paths=(str(Path(npm_bin).parent),)),
            )
            outcomes.append(
                CheckOutcome(
                    "dsh-npm-pack",
                    "PASS" if proc.returncode == 0 else "FAIL",
                    "npm pack dry-run succeeded" if proc.returncode == 0 else summarize_output(proc),
                )
            )

    # 3. Antigravity 官方插件校验器（对每个启用 Antigravity 的插件目录执行）。
    agy_targets = [t for t in targets if t.has_antigravity]
    if agy_targets:
        agy_bin = resolver.resolve("agy")
        for target in agy_targets:
            check_name = f"antigravity-validate:{target.plugin_id}"
            if not agy_bin:
                outcomes.append(CheckOutcome(check_name, "SKIP", "agy not found in PATH (set AGY_BIN)"))
                continue
            ok, detail = validate_agy_directory(
                agy_bin,
                target.directory,
                len(target.skills),
                cwd=root,
                env=resolver.env(),
                strict_warnings=args.strict_agy_warnings,
            )
            outcomes.append(CheckOutcome(check_name, "PASS" if ok else "FAIL", detail))

    # 4. Git 空白与冲突标记检查。
    git_bin = resolver.resolve("git")
    if git_bin:
        proc = run_cmd([git_bin, "diff", "--check"], cwd=root, env=resolver.env())
        outcomes.append(
            CheckOutcome(
                "git-diff-check",
                "PASS" if proc.returncode == 0 else "FAIL",
                "no whitespace/conflict marker issues" if proc.returncode == 0 else summarize_output(proc),
            )
        )

    return print_summary(outcomes, strict_tools=args.strict_tools)


def verify_installed_skills(install_path: Path, target: PluginTarget) -> list[str]:
    missing: list[str] = []
    for skill in target.skills:
        skill_file = install_path / skill.path / "SKILL.md"
        if not skill_file.is_file():
            missing.append(str(skill.path / "SKILL.md"))
    return missing


def run_l2_codex(
    root: Path,
    target: PluginTarget,
    resolver: ToolResolver,
    *,
    dry_run: bool,
    keep: bool,
) -> CheckOutcome:
    name = f"l2-codex:{target.plugin_id}"
    if not target.has_codex or not (root / ".agents/plugins/marketplace.json").is_file():
        return CheckOutcome(name, "SKIP", "Codex marketplace/manifest not configured")

    codex_bin = resolver.resolve("codex")
    if dry_run:
        display_bin = codex_bin or "codex"
        print(f"[DRY-RUN] {name}")
        print("  CODEX_HOME=$(mktemp -d -t codex-local-test-XXXXXX)")
        print(f"  {display_bin} plugin marketplace add {root} --json")
        print(f"  {display_bin} plugin add {target.qualified_id} --json")
        print(f"  {display_bin} plugin list --json")
        if not keep:
            print(f"  {display_bin} plugin remove {target.qualified_id} --json && rm -rf \"$CODEX_HOME\"")
        return CheckOutcome(name, "PASS", "dry-run preview printed")

    if not codex_bin:
        return CheckOutcome(name, "SKIP", "codex not found in PATH (run in fish or set CODEX_BIN)")

    tmp_dir = Path(tempfile.mkdtemp(prefix=f"codex-local-test-{target.plugin_id}-"))
    env = resolver.env({"CODEX_HOME": str(tmp_dir)})
    try:
        add_mp = run_cmd([codex_bin, "plugin", "marketplace", "add", str(root), "--json"], cwd=root, env=env)
        if add_mp.returncode != 0:
            return CheckOutcome(name, "FAIL", f"marketplace add failed: {summarize_output(add_mp)}")

        install = run_cmd([codex_bin, "plugin", "add", target.qualified_id, "--json"], cwd=root, env=env)
        if install.returncode != 0:
            return CheckOutcome(name, "FAIL", f"plugin add failed: {summarize_output(install)}")

        listed = run_cmd([codex_bin, "plugin", "list", "--json"], cwd=root, env=env)
        if listed.returncode != 0:
            return CheckOutcome(name, "FAIL", f"plugin list failed: {summarize_output(listed)}")

        try:
            payload = json.loads(listed.stdout)
        except json.JSONDecodeError:
            return CheckOutcome(name, "FAIL", f"invalid JSON from codex plugin list: {summarize_output(listed)}")

        installed = payload.get("installed") if isinstance(payload, dict) else None
        matches = [
            item
            for item in (installed or [])
            if isinstance(item, dict) and item.get("pluginId") == target.qualified_id
        ]
        if len(matches) != 1:
            return CheckOutcome(name, "FAIL", f"expected 1 installed entry for {target.qualified_id}, found {len(matches)}")
        entry = matches[0]
        if str(entry.get("version", "")) != target.version:
            return CheckOutcome(name, "FAIL", f"version mismatch: got {entry.get('version')!r}, expected {target.version!r}")
        source = entry.get("source") if isinstance(entry.get("source"), dict) else {}
        install_path_raw = source.get("path")
        if not isinstance(install_path_raw, str):
            return CheckOutcome(name, "FAIL", "installed Codex entry missing source.path")
        missing = verify_installed_skills(Path(install_path_raw), target)
        if missing:
            return CheckOutcome(name, "FAIL", f"missing installed skill(s): {', '.join(missing)}")

        if keep:
            print(f"  [KEEP] Codex isolated CODEX_HOME: {tmp_dir}")
            print(f"  [KEEP] Interactive smoke: env CODEX_HOME={tmp_dir} codex")
            print(f"  [KEEP] Cleanup: rm -rf {tmp_dir}")
            return CheckOutcome(name, "PASS", f"installed {target.qualified_id}@{target.version} (kept in {tmp_dir})")

        remove = run_cmd([codex_bin, "plugin", "remove", target.qualified_id, "--json"], cwd=root, env=env)
        if remove.returncode != 0:
            return CheckOutcome(name, "FAIL", f"plugin remove failed: {summarize_output(remove)}")
        return CheckOutcome(name, "PASS", f"isolated install/list/remove verified ({target.qualified_id}@{target.version})")
    finally:
        if not keep:
            shutil.rmtree(tmp_dir, ignore_errors=True)


def run_l2_claude(
    root: Path,
    target: PluginTarget,
    resolver: ToolResolver,
    *,
    dry_run: bool,
    keep: bool,
) -> CheckOutcome:
    name = f"l2-claude:{target.plugin_id}"
    if not target.has_claude or not (root / ".claude-plugin/marketplace.json").is_file():
        return CheckOutcome(name, "SKIP", "Claude marketplace/manifest not configured")

    claude_bin = resolver.resolve("claude")
    if dry_run:
        display_bin = claude_bin or "claude"
        print(f"[DRY-RUN] {name}")
        print(f"  # Fast zero-state session mount: {display_bin} --plugin-dir {target.directory}")
        print("  CLAUDE_CONFIG_DIR=$(mktemp -d -t claude-local-test-XXXXXX)")
        print(f"  {display_bin} plugin marketplace add {root}")
        print(f"  {display_bin} plugin install {target.qualified_id} --scope user")
        print(f"  {display_bin} plugin list --json")
        if not keep:
            print(f"  {display_bin} plugin uninstall {target.plugin_id} --scope user && rm -rf \"$CLAUDE_CONFIG_DIR\"")
        return CheckOutcome(name, "PASS", "dry-run preview printed")

    if not claude_bin:
        return CheckOutcome(name, "SKIP", "claude not found in PATH (run in fish or set CLAUDE_BIN)")

    tmp_dir = Path(tempfile.mkdtemp(prefix=f"claude-local-test-{target.plugin_id}-"))
    env = resolver.env(
        {"CLAUDE_CONFIG_DIR": str(tmp_dir)},
        prepend_paths=(str(Path(claude_bin).parent),),
    )
    try:
        add_mp = run_cmd([claude_bin, "plugin", "marketplace", "add", str(root)], cwd=root, env=env)
        if add_mp.returncode != 0:
            return CheckOutcome(name, "FAIL", f"marketplace add failed: {summarize_output(add_mp)}")

        install = run_cmd(
            [claude_bin, "plugin", "install", target.qualified_id, "--scope", "user"],
            cwd=root,
            env=env,
        )
        if install.returncode != 0:
            return CheckOutcome(name, "FAIL", f"plugin install failed: {summarize_output(install)}")

        listed = run_cmd([claude_bin, "plugin", "list", "--json"], cwd=root, env=env)
        if listed.returncode != 0:
            return CheckOutcome(name, "FAIL", f"plugin list failed: {summarize_output(listed)}")

        try:
            payload = json.loads(listed.stdout)
        except json.JSONDecodeError:
            return CheckOutcome(name, "FAIL", f"invalid JSON from claude plugin list: {summarize_output(listed)}")

        matches = [
            item
            for item in (payload if isinstance(payload, list) else [])
            if isinstance(item, dict) and item.get("id") == target.qualified_id
        ]
        if len(matches) != 1:
            return CheckOutcome(name, "FAIL", f"expected 1 installed entry for {target.qualified_id}, found {len(matches)}")
        entry = matches[0]
        if str(entry.get("version", "")) != target.version:
            return CheckOutcome(name, "FAIL", f"version mismatch: got {entry.get('version')!r}, expected {target.version!r}")
        install_path_raw = entry.get("installPath")
        if not isinstance(install_path_raw, str):
            return CheckOutcome(name, "FAIL", "installed Claude entry missing installPath")
        missing = verify_installed_skills(Path(install_path_raw), target)
        if missing:
            return CheckOutcome(name, "FAIL", f"missing installed skill(s): {', '.join(missing)}")

        if keep:
            print(f"  [KEEP] Claude isolated CLAUDE_CONFIG_DIR: {tmp_dir}")
            print(f"  [KEEP] Interactive smoke: env CLAUDE_CONFIG_DIR={tmp_dir} claude")
            print(f"  [KEEP] Fast zero-state mount: claude --plugin-dir {target.directory}")
            print(f"  [KEEP] Cleanup: rm -rf {tmp_dir}")
            return CheckOutcome(name, "PASS", f"installed {target.qualified_id}@{target.version} (kept in {tmp_dir})")

        uninstall = run_cmd(
            [claude_bin, "plugin", "uninstall", target.plugin_id, "--scope", "user"],
            cwd=root,
            env=env,
        )
        if uninstall.returncode != 0:
            return CheckOutcome(name, "FAIL", f"plugin uninstall failed: {summarize_output(uninstall)}")
        return CheckOutcome(name, "PASS", f"isolated install/list/uninstall verified ({target.qualified_id}@{target.version})")
    finally:
        if not keep:
            shutil.rmtree(tmp_dir, ignore_errors=True)


def run_l2_dsh(
    root: Path,
    target: PluginTarget,
    resolver: ToolResolver,
    *,
    profile: str,
    allow_reserved_profile: bool,
    dry_run: bool,
    keep: bool,
) -> CheckOutcome:
    name = f"l2-dsh:{target.plugin_id}"
    if not target.has_dsh or not target.dsh_package_name:
        return CheckOutcome(name, "SKIP", "DSH bundle not configured")

    # 拒绝操作常见生产/默认 profile，避免本地实验污染日常 DSH 环境。
    if profile.lower() in RESERVED_DSH_PROFILES and not allow_reserved_profile:
        return CheckOutcome(
            name,
            "FAIL",
            f"refusing reserved DSH profile '{profile}'; use a dedicated test profile like 'local-test' or 'dev'",
        )

    npm_bin = resolver.resolve("npm")
    dsh_bin = resolver.resolve("dsh")
    if dry_run:
        print(f"[DRY-RUN] {name}")
        print(f"  {npm_bin or 'npm'} pack --ignore-scripts --pack-destination <tmp-dir>")
        print(f"  {dsh_bin or 'dsh'} plugin --profile {profile} add <tmp-dir>/<package>.tgz")
        if not keep:
            print(f"  {dsh_bin or 'dsh'} plugin --profile {profile} remove {target.dsh_package_name}")
        return CheckOutcome(name, "PASS", f"dry-run preview printed (profile={profile})")

    if not npm_bin or not dsh_bin:
        missing = [tool for tool, found in (("npm", npm_bin), ("dsh", dsh_bin)) if not found]
        return CheckOutcome(name, "SKIP", f"missing CLI(s): {', '.join(missing)}")

    tmp_dir = Path(tempfile.mkdtemp(prefix=f"dsh-local-test-{target.plugin_id}-"))
    env = resolver.env()
    try:
        pack = run_cmd(
            [npm_bin, "pack", "--ignore-scripts", "--pack-destination", str(tmp_dir)],
            cwd=target.directory,
            env=env,
        )
        if pack.returncode != 0:
            return CheckOutcome(name, "FAIL", f"npm pack failed: {summarize_output(pack)}")
        tarballs = sorted(tmp_dir.glob("*.tgz"))
        if len(tarballs) != 1:
            return CheckOutcome(name, "FAIL", f"expected 1 tarball from npm pack, found {len(tarballs)}")
        tarball = tarballs[0]

        add_proc = run_cmd(
            [dsh_bin, "plugin", "--profile", profile, "add", str(tarball)],
            cwd=root,
            env=env,
        )
        if add_proc.returncode != 0:
            return CheckOutcome(name, "FAIL", f"dsh plugin add failed: {summarize_output(add_proc)}")

        if keep:
            print(f"  [KEEP] DSH profile '{profile}' has {target.dsh_package_name} installed from {tarball.name}")
            print(f"  [KEEP] Cleanup: dsh plugin --profile {profile} remove {target.dsh_package_name}")
            return CheckOutcome(name, "PASS", f"installed {target.dsh_package_name} into DSH profile '{profile}' (kept)")

        rem_proc = run_cmd(
            [dsh_bin, "plugin", "--profile", profile, "remove", target.dsh_package_name],
            cwd=root,
            env=env,
        )
        if rem_proc.returncode != 0:
            return CheckOutcome(name, "FAIL", f"dsh plugin remove failed: {summarize_output(rem_proc)}")
        return CheckOutcome(name, "PASS", f"isolated tarball add/remove verified in profile '{profile}'")
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


def run_l2_antigravity(
    root: Path,
    target: PluginTarget,
    resolver: ToolResolver,
    *,
    sandbox_dir: Path | None,
    dry_run: bool,
    keep: bool,
) -> CheckOutcome:
    name = f"l2-antigravity:{target.plugin_id}"
    if not target.has_antigravity:
        return CheckOutcome(name, "SKIP", "Antigravity manifest not configured")

    agy_bin = resolver.resolve("agy")
    keep_sandbox = keep or (sandbox_dir is not None)

    if sandbox_dir is not None:
        resolved_sandbox = sandbox_dir.expanduser().resolve()
        # 禁止把测试沙箱建在插件仓库内部或全局 ~/.gemini 目录内。
        if resolved_sandbox.is_relative_to(root.resolve()):
            return CheckOutcome(name, "FAIL", "--sandbox-dir must be outside the plugin repository")
        gemini_home = (Path.home() / ".gemini").resolve()
        if resolved_sandbox == gemini_home or resolved_sandbox.is_relative_to(gemini_home):
            return CheckOutcome(name, "FAIL", "--sandbox-dir must not point inside ~/.gemini")
    else:
        resolved_sandbox = None

    if dry_run:
        sandbox_label = str(resolved_sandbox) if resolved_sandbox else "<tmp-agy-sandbox>"
        mount_path = f"{sandbox_label}/.agents/plugins/{target.plugin_id}"
        print(f"[DRY-RUN] {name}")
        print(f"  ln -s {target.directory} {mount_path}")
        print(f"  {agy_bin or 'agy'} plugin validate {mount_path} --json")
        if keep_sandbox:
            print(f"  # Open {sandbox_label} in Antigravity IDE/App/CLI to test workspace-scoped plugin")
        else:
            print(f"  rm -rf {sandbox_label}")
        return CheckOutcome(name, "PASS", "dry-run preview printed (workspace sandbox; ~/.gemini untouched)")

    if not agy_bin:
        return CheckOutcome(name, "SKIP", "agy not found in PATH (set AGY_BIN)")

    if resolved_sandbox is not None:
        resolved_sandbox.mkdir(parents=True, exist_ok=True)
        sandbox = resolved_sandbox
    else:
        sandbox = Path(tempfile.mkdtemp(prefix=f"agy-local-test-{target.plugin_id}-"))

    mount_dir = sandbox / ".agents" / "plugins" / target.plugin_id
    try:
        mount_dir.parent.mkdir(parents=True, exist_ok=True)
        if mount_dir.is_symlink() or mount_dir.is_file():
            mount_dir.unlink()
        elif mount_dir.is_dir():
            return CheckOutcome(name, "FAIL", f"refusing to overwrite existing non-symlink directory: {mount_dir}")
        os.symlink(target.directory, mount_dir)

        readme = sandbox / "README.md"
        if not readme.exists():
            readme.write_text(
                f"# Temporary Antigravity Plugin Test Sandbox\n\n"
                f"Mounted plugin: `{target.plugin_id}@{target.version}` -> `{target.directory}`\n",
                encoding="utf-8",
            )

        ok, detail = validate_agy_directory(
            agy_bin,
            mount_dir,
            len(target.skills),
            cwd=sandbox,
            env=resolver.env(),
        )
        if not ok:
            return CheckOutcome(name, "FAIL", detail)

        if keep_sandbox:
            print(f"  [KEEP] Antigravity sandbox workspace: {sandbox}")
            print(f"  [KEEP] Mounted plugin symlink: {mount_dir} -> {target.directory}")
            print(f"  [KEEP] Open {sandbox} in Antigravity to verify skills & suggestedPrompts without touching ~/.gemini.")
            print(f"  [KEEP] Cleanup: rm -rf {sandbox}")
            return CheckOutcome(name, "PASS", f"workspace sandbox validated ({detail}; kept at {sandbox})")

        return CheckOutcome(name, "PASS", f"workspace sandbox mount validated ({detail}; ~/.gemini untouched)")
    finally:
        if not keep_sandbox:
            shutil.rmtree(sandbox, ignore_errors=True)


def cmd_l2(args: argparse.Namespace, root: Path, resolver: ToolResolver) -> int:
    targets = load_repo_targets(root, args.plugins)
    branch, _ = git_branch_info(root, resolver)
    outcomes: list[CheckOutcome] = []

    if branch in RESERVED_BRANCHES:
        if args.require_feature_branch:
            outcomes.append(
                CheckOutcome("branch-guard", "FAIL", f"on protected branch '{branch}'; switch to a feature branch")
            )
            return print_summary(outcomes, strict_tools=args.strict_tools)
        print(f"WARN [branch-guard]: currently on '{branch}' (feature branch recommended for local testing)")

    selected_harnesses = (
        ("codex", "claude", "dsh", "antigravity")
        if args.target == "all"
        else (args.target,)
    )

    for target in targets:
        if "codex" in selected_harnesses:
            outcomes.append(run_l2_codex(root, target, resolver, dry_run=args.dry_run, keep=args.keep))
        if "claude" in selected_harnesses:
            outcomes.append(run_l2_claude(root, target, resolver, dry_run=args.dry_run, keep=args.keep))
        if "dsh" in selected_harnesses:
            outcomes.append(
                run_l2_dsh(
                    root,
                    target,
                    resolver,
                    profile=args.dsh_profile,
                    allow_reserved_profile=args.allow_reserved_profile,
                    dry_run=args.dry_run,
                    keep=args.keep,
                )
            )
        if "antigravity" in selected_harnesses:
            outcomes.append(
                run_l2_antigravity(
                    root,
                    target,
                    resolver,
                    sandbox_dir=args.sandbox_dir,
                    dry_run=args.dry_run,
                    keep=args.keep,
                )
            )

    return print_summary(outcomes, strict_tools=args.strict_tools)


def print_summary(outcomes: Sequence[CheckOutcome], *, strict_tools: bool) -> int:
    for item in outcomes:
        print(f"{item.status:<4} [{item.name}]: {item.detail}")

    passed = sum(1 for item in outcomes if item.status == "PASS")
    skipped = sum(1 for item in outcomes if item.status == "SKIP")
    failed = sum(1 for item in outcomes if item.status == "FAIL")
    print(f"SUMMARY: {passed} passed, {skipped} skipped, {failed} failed")

    if failed > 0:
        return 1
    if strict_tools and skipped > 0:
        print("FAIL: --strict-tools rejected skipped check(s)", file=sys.stderr)
        return 1
    return 0


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Local development (L1) and isolated multi-harness install (L2) helper for independent plugin repositories."
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parents[1],
        help="plugin repository root (default: repo containing this script)",
    )
    parser.add_argument(
        "--plugin",
        action="append",
        dest="plugins",
        metavar="ID",
        help="select specific plugin id(s); default selects all plugins in the repository",
    )
    parser.add_argument(
        "--fish-path",
        choices=("auto", "always", "never"),
        default="auto",
        help="import PATH from `fish -ic` when tools are missing (default: auto)",
    )

    subparsers = parser.add_subparsers(dest="command", required=True)

    p_doctor = subparsers.add_parser("doctor", help="inspect git branch, plugin metadata, and CLI availability")
    p_doctor.add_argument(
        "--require-feature-branch",
        action="store_true",
        help="exit non-zero if currently checked out on main/master",
    )

    p_l1 = subparsers.add_parser("l1", help="run zero-side-effect static and contract checks")
    p_l1.add_argument("--require-feature-branch", action="store_true", help="fail if on main/master")
    p_l1.add_argument("--strict-tools", action="store_true", help="treat skipped checks (missing CLI) as failures")
    p_l1.add_argument(
        "--strict-agy-warnings",
        action="store_true",
        help="fail on unexpected agy warnings (root AGENTS.md warning remains allowed)",
    )

    p_l2 = subparsers.add_parser("l2", help="run isolated per-harness install/mount checks without touching daily configs")
    p_l2.add_argument(
        "--target",
        required=True,
        choices=("codex", "claude", "dsh", "antigravity", "all"),
        help="harness to verify",
    )
    p_l2.add_argument("--dry-run", action="store_true", help="print isolated commands without executing them")
    p_l2.add_argument(
        "--keep",
        action="store_true",
        help="keep isolated temp env / DSH profile install / Antigravity sandbox for manual L3 smoke testing",
    )
    p_l2.add_argument(
        "--dsh-profile",
        default="local-test",
        help="isolated DSH profile name (default: local-test; reserved daily names rejected)",
    )
    p_l2.add_argument(
        "--allow-reserved-profile",
        action="store_true",
        help="explicitly override reserved DSH profile protection",
    )
    p_l2.add_argument(
        "--sandbox-dir",
        type=Path,
        help="explicit external workspace directory for Antigravity sandbox mount (implies keeping sandbox)",
    )
    p_l2.add_argument("--require-feature-branch", action="store_true", help="fail if on main/master")
    p_l2.add_argument("--strict-tools", action="store_true", help="treat skipped targets (missing CLI) as failures")

    return parser.parse_args()


def main() -> int:
    args = parse_args()
    root = args.root.resolve()
    resolver = ToolResolver(fish_mode=args.fish_path)
    try:
        if args.command == "doctor":
            return cmd_doctor(args, root, resolver)
        if args.command == "l1":
            return cmd_l1(args, root, resolver)
        if args.command == "l2":
            return cmd_l2(args, root, resolver)
        return 2
    except (OSError, ValueError) as error:
        print(f"FAIL: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
