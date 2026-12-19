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
from datetime import datetime, timezone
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


def write_json(path: Path, data: dict[str, Any]) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def dsh_home_dir() -> Path:
    return Path(os.environ.get("DSH_HOME") or (Path.home() / ".dsh"))


def dev_store_root() -> Path:
    return Path.home() / ".local/share/agent-plugin-dev"


def dev_tarball_store(profile: str, plugin_id: str) -> Path:
    return dev_store_root() / "dsh" / profile / plugin_id


def dev_marketplace_store(harness: str, dev_marketplace_id: str) -> Path:
    return dev_store_root() / harness / dev_marketplace_id


def format_skill_names(target: PluginTarget) -> str:
    if not target.skills:
        return "same skills"
    return ", ".join(s.skill_id for s in target.skills)


def stage_persistent_dev_repo(
    source_root: Path,
    dest_dir: Path,
    target: PluginTarget,
    label: str,
) -> tuple[Path, PluginTarget]:
    """原子替换持久化开发版仓库副本，供 Codex / Claude Code 本地 marketplace 使用。"""

    dest_dir.parent.mkdir(parents=True, exist_ok=True)
    staging_parent = Path(tempfile.mkdtemp(prefix=f".{dest_dir.name}-stage-", dir=dest_dir.parent))
    staged_root = staging_parent / "repo"
    try:
        _, staged_target = stage_dev_copy(source_root, staged_root, target, label)
        if dest_dir.exists() or dest_dir.is_symlink():
            shutil.rmtree(dest_dir)
        shutil.move(str(staged_root), str(dest_dir))
    finally:
        shutil.rmtree(staging_parent, ignore_errors=True)

    rel_dir = target.directory.resolve().relative_to(source_root.resolve())
    final_plugin_dir = (dest_dir / rel_dir).resolve()
    final_target = PluginTarget(
        plugin_id=staged_target.plugin_id,
        directory=final_plugin_dir,
        version=staged_target.version,
        marketplace_id=staged_target.marketplace_id,
        skills=staged_target.skills,
        has_codex=staged_target.has_codex,
        has_claude=staged_target.has_claude,
        has_dsh=staged_target.has_dsh,
        has_antigravity=staged_target.has_antigravity,
        dsh_package_name=staged_target.dsh_package_name,
    )
    return dest_dir, final_target


def codex_list_marketplaces(
    codex_bin: str,
    *,
    cwd: Path,
    env: dict[str, str],
) -> list[dict[str, Any]]:
    proc = run_cmd(
        [codex_bin, "plugin", "marketplace", "list", "--json"],
        cwd=cwd,
        env=env,
        timeout=20,
    )
    if proc.returncode != 0:
        return []
    try:
        payload = json.loads(proc.stdout)
    except json.JSONDecodeError:
        return []
    items = payload.get("marketplaces") if isinstance(payload, dict) else payload
    if not isinstance(items, list):
        return []
    return [item for item in items if isinstance(item, dict)]


def codex_list_installed_in_marketplace(
    codex_bin: str,
    marketplace_name: str,
    *,
    cwd: Path,
    env: dict[str, str],
    timeout: int = 20,
) -> list[dict[str, Any]]:
    try:
        proc = run_cmd(
            [codex_bin, "plugin", "list", "--marketplace", marketplace_name, "--json"],
            cwd=cwd,
            env=env,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        return []
    if proc.returncode != 0:
        return []
    try:
        payload = json.loads(proc.stdout)
    except json.JSONDecodeError:
        return []
    items = payload.get("installed") if isinstance(payload, dict) else None
    if not isinstance(items, list):
        return []
    return [item for item in items if isinstance(item, dict)]


def codex_find_enabled_formal_plugins(
    codex_bin: str,
    target: PluginTarget,
    dev_marketplace_id: str,
    *,
    cwd: Path,
    env: dict[str, str],
) -> list[str]:
    """检查 Codex 非远端托管 curated 市场中是否同时启用了同名正式版插件。"""

    conflicts: list[str] = []
    for mp in codex_list_marketplaces(codex_bin, cwd=cwd, env=env):
        mp_name = mp.get("name")
        if not isinstance(mp_name, str) or mp_name == dev_marketplace_id:
            continue
        # 跳过无 marketplaceSource 的 curated 远端目录，避免联网卡顿。
        if not isinstance(mp.get("marketplaceSource"), dict):
            continue
        for item in codex_list_installed_in_marketplace(
            codex_bin, mp_name, cwd=cwd, env=env, timeout=15
        ):
            plugin_id = str(item.get("pluginId", ""))
            name = item.get("name")
            if (name == target.plugin_id or plugin_id.startswith(f"{target.plugin_id}@")) and item.get(
                "enabled", True
            ):
                conflicts.append(plugin_id or f"{target.plugin_id}@{mp_name}")
    return conflicts


def claude_list_installed(
    claude_bin: str,
    *,
    cwd: Path,
    env: dict[str, str],
) -> list[dict[str, Any]]:
    proc = run_cmd([claude_bin, "plugin", "list", "--json"], cwd=cwd, env=env, timeout=30)
    if proc.returncode != 0:
        return []
    try:
        payload = json.loads(proc.stdout)
    except json.JSONDecodeError:
        return []
    items = payload.get("installed") if isinstance(payload, dict) else payload
    if not isinstance(items, list):
        return []
    return [item for item in items if isinstance(item, dict)]


def claude_list_marketplaces(
    claude_bin: str,
    *,
    cwd: Path,
    env: dict[str, str],
) -> list[dict[str, Any]]:
    proc = run_cmd([claude_bin, "plugin", "marketplace", "list", "--json"], cwd=cwd, env=env, timeout=30)
    if proc.returncode != 0:
        return []
    try:
        payload = json.loads(proc.stdout)
    except json.JSONDecodeError:
        return []
    items = payload.get("marketplaces") if isinstance(payload, dict) else payload
    if not isinstance(items, list):
        return []
    return [item for item in items if isinstance(item, dict)]


def ensure_dsh_web_profile(
    dsh_bin: str,
    profile: str,
    *,
    cwd: Path,
    env: dict[str, str],
) -> tuple[bool, str]:
    """若目标 DSH profile 尚不存在，基于自带 web 模板初始化以包含 Web UI。"""

    pkg_file = dsh_home_dir() / "profiles" / profile / "package.json"
    if pkg_file.is_file():
        return True, "profile exists"
    proc = run_cmd(
        [dsh_bin, "--profile", profile, "--from-default-profile", "web", "--dump-config"],
        cwd=cwd,
        env=env,
    )
    if proc.returncode != 0:
        return False, f"failed to initialize DSH profile '{profile}' from web template: {summarize_output(proc)}"
    if not pkg_file.is_file():
        return False, f"DSH profile '{profile}' was initialized without {pkg_file}"
    return True, f"initialized DSH profile '{profile}' from shipped web template"


def pack_persistent_dsh_tarball(
    npm_bin: str,
    staged_dir: Path,
    profile: str,
    dev_plugin_id: str,
    *,
    env: dict[str, str],
) -> tuple[Path | None, str]:
    """将开发版包打到持久化目录并带时间戳命名，避免 /tmp 失效或同版本号缓存不刷新。"""

    store_dir = dev_tarball_store(profile, dev_plugin_id)
    store_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="dsh-pack-") as tmp_pack:
        pack = run_cmd(
            [npm_bin, "pack", "--ignore-scripts", "--pack-destination", tmp_pack],
            cwd=staged_dir,
            env=env,
        )
        if pack.returncode != 0:
            return None, f"npm pack failed: {summarize_output(pack)}"
        tarballs = sorted(Path(tmp_pack).glob("*.tgz"))
        if len(tarballs) != 1:
            return None, f"expected 1 tarball from npm pack, found {len(tarballs)}"
        tarball = tarballs[0]
        stamp = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
        dest = store_dir / f"{tarball.stem}-{stamp}.tgz"
        counter = 1
        while dest.exists():
            dest = store_dir / f"{tarball.stem}-{stamp}-{counter}.tgz"
            counter += 1
        shutil.move(str(tarball), str(dest))
    return dest, "ok"


def prune_old_tarballs(store_dir: Path, keep_path: Path) -> None:
    for old in store_dir.glob("*.tgz"):
        if old.resolve() != keep_path.resolve():
            old.unlink(missing_ok=True)


def _replace_yaml_scalar(text: str, key: str, old_value: str, new_value: str) -> str:
    """仅替换 YAML 行内精确匹配的键值对（保留原有缩进、引号与注释）。"""

    lines: list[str] = []
    for line in text.splitlines(keepends=True):
        stripped = line.lstrip()
        prefix_len = len(line) - len(stripped)
        if stripped.startswith(f"{key}:"):
            after_key = stripped[len(key) + 1 :]
            for candidate in (f'"{old_value}"', f"'{old_value}'", old_value):
                if after_key.lstrip().startswith(candidate):
                    line = line[:prefix_len] + stripped.replace(candidate, f'"{new_value}"', 1)
                    break
        lines.append(line)
    return "".join(lines)


def stage_dev_copy(
    source_root: Path,
    dest_root: Path,
    target: PluginTarget,
    label: str,
) -> tuple[Path, PluginTarget]:
    """将插件源码复制到临时目录并改写为开发版标识与展示名称，不触碰原仓库。"""

    clean_label = label.strip()
    if not clean_label:
        raise ValueError("--dev-label must be a non-empty string")

    shutil.copytree(
        source_root,
        dest_root,
        ignore=shutil.ignore_patterns(".git", "__pycache__", "*.pyc"),
    )

    rel_dir = target.directory.resolve().relative_to(source_root.resolve())
    staged_plugin_dir = (dest_root / rel_dir).resolve()

    dev_plugin_id = f"{target.plugin_id}-dev"
    dev_marketplace_id = f"{target.marketplace_id}-dev"
    dev_dsh_pkg = f"{target.dsh_package_name}-dev" if target.dsh_package_name else None
    en_suffix = f" ({clean_label})"
    zh_suffix = "（开发版）" if clean_label.lower() == "dev" else f"（{clean_label}）"

    # 1. Antigravity manifest
    for rel_mf in (Path(".antigravity-plugin/plugin.json"), Path("plugin.json")):
        mf_path = staged_plugin_dir / rel_mf
        mf = read_json(mf_path)
        if mf is not None:
            mf["name"] = dev_plugin_id
            if isinstance(mf.get("displayName"), str) and not mf["displayName"].endswith(en_suffix):
                mf["displayName"] = f"{mf['displayName']}{en_suffix}"
            write_json(mf_path, mf)
            break

    # 2. Codex manifest & marketplace
    codex_mf_path = staged_plugin_dir / ".codex-plugin/plugin.json"
    codex_mf = read_json(codex_mf_path)
    if codex_mf is not None:
        codex_mf["name"] = dev_plugin_id
        interface = codex_mf.get("interface")
        if isinstance(interface, dict) and isinstance(interface.get("displayName"), str):
            if not interface["displayName"].endswith(en_suffix):
                interface["displayName"] = f"{interface['displayName']}{en_suffix}"
        write_json(codex_mf_path, codex_mf)

    codex_mp_path = dest_root / ".agents/plugins/marketplace.json"
    codex_mp = read_json(codex_mp_path)
    if codex_mp is not None:
        codex_mp["name"] = dev_marketplace_id
        interface = codex_mp.get("interface")
        if isinstance(interface, dict) and isinstance(interface.get("displayName"), str):
            if not interface["displayName"].endswith(en_suffix):
                interface["displayName"] = f"{interface['displayName']}{en_suffix}"
        plugins = codex_mp.get("plugins")
        if isinstance(plugins, list):
            for item in plugins:
                if isinstance(item, dict) and item.get("name") == target.plugin_id:
                    item["name"] = dev_plugin_id
        write_json(codex_mp_path, codex_mp)

    # 3. Claude Code manifest & marketplace
    claude_mf_path = staged_plugin_dir / ".claude-plugin/plugin.json"
    claude_mf = read_json(claude_mf_path)
    if claude_mf is not None:
        claude_mf["name"] = dev_plugin_id
        write_json(claude_mf_path, claude_mf)

    claude_mp_path = dest_root / ".claude-plugin/marketplace.json"
    claude_mp = read_json(claude_mp_path)
    if claude_mp is not None:
        claude_mp["name"] = dev_marketplace_id
        plugins = claude_mp.get("plugins")
        if isinstance(plugins, list):
            for item in plugins:
                if isinstance(item, dict) and item.get("name") == target.plugin_id:
                    item["name"] = dev_plugin_id
        write_json(claude_mp_path, claude_mp)

    # 4. DSH package.json, cordis.patch.yml 与多语言展示资源
    if dev_dsh_pkg:
        pkg_path = staged_plugin_dir / "package.json"
        pkg = read_json(pkg_path)
        if pkg is not None:
            pkg["name"] = dev_dsh_pkg
            write_json(pkg_path, pkg)

    patch_path = staged_plugin_dir / "cordis.patch.yml"
    if patch_path.is_file():
        patch_text = patch_path.read_text(encoding="utf-8")
        patch_text = _replace_yaml_scalar(patch_text, "id", target.plugin_id, dev_plugin_id)
        if target.dsh_package_name and dev_dsh_pkg:
            patch_text = _replace_yaml_scalar(
                patch_text, "name", target.dsh_package_name, dev_dsh_pkg
            )
        patch_path.write_text(patch_text, encoding="utf-8")

    locale_dir = staged_plugin_dir / "dsh/locale"
    if locale_dir.is_dir():
        for locale_file in sorted(locale_dir.glob("*.json")):
            locale_data = read_json(locale_file)
            if locale_data is None:
                continue
            meta = locale_data.get("meta")
            if isinstance(meta, dict) and isinstance(meta.get("title"), str):
                suffix = zh_suffix if locale_file.stem.lower().startswith("zh") else en_suffix
                if not meta["title"].endswith(suffix):
                    meta["title"] = f"{meta['title']}{suffix}"
                write_json(locale_file, locale_data)

    patched_target = PluginTarget(
        plugin_id=dev_plugin_id,
        directory=staged_plugin_dir,
        version=target.version,
        marketplace_id=dev_marketplace_id,
        skills=target.skills,
        has_codex=target.has_codex,
        has_claude=target.has_claude,
        has_dsh=target.has_dsh,
        has_antigravity=target.has_antigravity,
        dsh_package_name=dev_dsh_pkg,
    )
    return dest_root, patched_target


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
        print("WARNING    : Currently on protected release branch; switch to 'dev' or a feature branch before editing.")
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
                CheckOutcome("branch-guard", "FAIL", f"on protected branch '{branch}'; switch to 'dev' or a feature branch")
            )
        else:
            print(f"WARN [branch-guard]: currently on '{branch}' ('dev' or feature branch recommended for development)")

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
    dev_label: str | None,
    dry_run: bool,
    keep: bool,
) -> CheckOutcome:
    name = f"l2-codex:{target.plugin_id}"
    if not target.has_codex or not (root / ".agents/plugins/marketplace.json").is_file():
        return CheckOutcome(name, "SKIP", "Codex marketplace/manifest not configured")

    codex_bin = resolver.resolve("codex")
    preview_marketplace = f"{target.marketplace_id}-dev" if dev_label else target.marketplace_id
    preview_id = f"{target.plugin_id}-dev@{preview_marketplace}" if dev_label else target.qualified_id
    if dry_run:
        display_bin = codex_bin or "codex"
        print(f"[DRY-RUN] {name}")
        print("  CODEX_HOME=$(mktemp -d -t codex-local-test-XXXXXX)")
        if dev_label:
            print(f"  # Stage temporary dev copy ({dev_label}) -> {preview_id}")
        print(f"  {display_bin} plugin marketplace add {'<staged-repo>' if dev_label else root} --json")
        print(f"  {display_bin} plugin add {preview_id} --json")
        print(f"  {display_bin} plugin list --marketplace {preview_marketplace} --json")
        if not keep:
            print(f"  {display_bin} plugin remove {preview_id} --json && rm -rf \"$CODEX_HOME\"")
        return CheckOutcome(name, "PASS", "dry-run preview printed")

    if not codex_bin:
        return CheckOutcome(name, "SKIP", "codex not found in PATH (run in fish or set CODEX_BIN)")

    tmp_dir = Path(tempfile.mkdtemp(prefix=f"codex-local-test-{target.plugin_id}-"))
    env = resolver.env({"CODEX_HOME": str(tmp_dir)})
    try:
        if dev_label:
            active_root, active_target = stage_dev_copy(root, tmp_dir / "staged-plugin", target, dev_label)
        else:
            active_root, active_target = root, target

        add_mp = run_cmd([codex_bin, "plugin", "marketplace", "add", str(active_root), "--json"], cwd=active_root, env=env)
        if add_mp.returncode != 0:
            return CheckOutcome(name, "FAIL", f"marketplace add failed: {summarize_output(add_mp)}")

        install = run_cmd([codex_bin, "plugin", "add", active_target.qualified_id, "--json"], cwd=active_root, env=env)
        if install.returncode != 0:
            return CheckOutcome(name, "FAIL", f"plugin add failed: {summarize_output(install)}")

        listed = run_cmd(
            [codex_bin, "plugin", "list", "--marketplace", active_target.marketplace_id, "--json"],
            cwd=active_root,
            env=env,
        )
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
            if isinstance(item, dict) and item.get("pluginId") == active_target.qualified_id
        ]
        if len(matches) != 1:
            return CheckOutcome(
                name,
                "FAIL",
                f"expected 1 installed entry for {active_target.qualified_id}, found {len(matches)}",
            )
        entry = matches[0]
        if str(entry.get("version", "")) != active_target.version:
            return CheckOutcome(
                name,
                "FAIL",
                f"version mismatch: got {entry.get('version')!r}, expected {active_target.version!r}",
            )
        source = entry.get("source") if isinstance(entry.get("source"), dict) else {}
        install_path_raw = source.get("path")
        if not isinstance(install_path_raw, str):
            return CheckOutcome(name, "FAIL", "installed Codex entry missing source.path")
        missing = verify_installed_skills(Path(install_path_raw), active_target)
        if missing:
            return CheckOutcome(name, "FAIL", f"missing installed skill(s): {', '.join(missing)}")

        if keep:
            print(f"  [KEEP] Codex isolated CODEX_HOME: {tmp_dir}")
            print(f"  [KEEP] Interactive smoke: env CODEX_HOME={tmp_dir} codex")
            print(f"  [KEEP] Cleanup: rm -rf {tmp_dir}")
            return CheckOutcome(
                name,
                "PASS",
                f"installed {active_target.qualified_id}@{active_target.version} (kept in {tmp_dir})",
            )

        remove = run_cmd([codex_bin, "plugin", "remove", active_target.qualified_id, "--json"], cwd=active_root, env=env)
        if remove.returncode != 0:
            return CheckOutcome(name, "FAIL", f"plugin remove failed: {summarize_output(remove)}")
        return CheckOutcome(
            name,
            "PASS",
            f"isolated install/list/remove verified ({active_target.qualified_id}@{active_target.version})",
        )
    finally:
        if not keep:
            shutil.rmtree(tmp_dir, ignore_errors=True)


def run_l2_claude(
    root: Path,
    target: PluginTarget,
    resolver: ToolResolver,
    *,
    dev_label: str | None,
    dry_run: bool,
    keep: bool,
) -> CheckOutcome:
    name = f"l2-claude:{target.plugin_id}"
    if not target.has_claude or not (root / ".claude-plugin/marketplace.json").is_file():
        return CheckOutcome(name, "SKIP", "Claude marketplace/manifest not configured")

    claude_bin = resolver.resolve("claude")
    preview_plugin = f"{target.plugin_id}-dev" if dev_label else target.plugin_id
    preview_qualified = f"{preview_plugin}@{target.marketplace_id}-dev" if dev_label else target.qualified_id
    if dry_run:
        display_bin = claude_bin or "claude"
        print(f"[DRY-RUN] {name}")
        print(f"  # Fast zero-state session mount: {display_bin} --plugin-dir {'<staged-plugin>' if dev_label else target.directory}")
        print("  CLAUDE_CONFIG_DIR=$(mktemp -d -t claude-local-test-XXXXXX)")
        if dev_label:
            print(f"  # Stage temporary dev copy ({dev_label}) -> {preview_qualified}")
        print(f"  {display_bin} plugin marketplace add {'<staged-repo>' if dev_label else root}")
        print(f"  {display_bin} plugin install {preview_qualified} --scope user")
        print(f"  {display_bin} plugin list --marketplace {preview_marketplace} --json")
        if not keep:
            print(f"  {display_bin} plugin uninstall {preview_plugin} --scope user && rm -rf \"$CLAUDE_CONFIG_DIR\"")
        return CheckOutcome(name, "PASS", "dry-run preview printed")

    if not claude_bin:
        return CheckOutcome(name, "SKIP", "claude not found in PATH (run in fish or set CLAUDE_BIN)")

    tmp_dir = Path(tempfile.mkdtemp(prefix=f"claude-local-test-{target.plugin_id}-"))
    env = resolver.env(
        {"CLAUDE_CONFIG_DIR": str(tmp_dir)},
        prepend_paths=(str(Path(claude_bin).parent),),
    )
    try:
        if dev_label:
            active_root, active_target = stage_dev_copy(root, tmp_dir / "staged-plugin", target, dev_label)
        else:
            active_root, active_target = root, target

        add_mp = run_cmd([claude_bin, "plugin", "marketplace", "add", str(active_root)], cwd=active_root, env=env)
        if add_mp.returncode != 0:
            return CheckOutcome(name, "FAIL", f"marketplace add failed: {summarize_output(add_mp)}")

        install = run_cmd(
            [claude_bin, "plugin", "install", active_target.qualified_id, "--scope", "user"],
            cwd=active_root,
            env=env,
        )
        if install.returncode != 0:
            return CheckOutcome(name, "FAIL", f"plugin install failed: {summarize_output(install)}")

        listed = run_cmd([claude_bin, "plugin", "list", "--json"], cwd=active_root, env=env)
        if listed.returncode != 0:
            return CheckOutcome(name, "FAIL", f"plugin list failed: {summarize_output(listed)}")

        try:
            payload = json.loads(listed.stdout)
        except json.JSONDecodeError:
            return CheckOutcome(name, "FAIL", f"invalid JSON from claude plugin list: {summarize_output(listed)}")

        matches = [
            item
            for item in (payload if isinstance(payload, list) else [])
            if isinstance(item, dict) and item.get("id") == active_target.qualified_id
        ]
        if len(matches) != 1:
            return CheckOutcome(
                name,
                "FAIL",
                f"expected 1 installed entry for {active_target.qualified_id}, found {len(matches)}",
            )
        entry = matches[0]
        if str(entry.get("version", "")) != active_target.version:
            return CheckOutcome(
                name,
                "FAIL",
                f"version mismatch: got {entry.get('version')!r}, expected {active_target.version!r}",
            )
        install_path_raw = entry.get("installPath")
        if not isinstance(install_path_raw, str):
            return CheckOutcome(name, "FAIL", "installed Claude entry missing installPath")
        missing = verify_installed_skills(Path(install_path_raw), active_target)
        if missing:
            return CheckOutcome(name, "FAIL", f"missing installed skill(s): {', '.join(missing)}")

        if keep:
            print(f"  [KEEP] Claude isolated CLAUDE_CONFIG_DIR: {tmp_dir}")
            print(f"  [KEEP] Interactive smoke: env CLAUDE_CONFIG_DIR={tmp_dir} claude")
            print(f"  [KEEP] Fast zero-state mount: claude --plugin-dir {active_target.directory}")
            print(f"  [KEEP] Cleanup: rm -rf {tmp_dir}")
            return CheckOutcome(
                name,
                "PASS",
                f"installed {active_target.qualified_id}@{active_target.version} (kept in {tmp_dir})",
            )

        uninstall = run_cmd(
            [claude_bin, "plugin", "uninstall", active_target.plugin_id, "--scope", "user"],
            cwd=active_root,
            env=env,
        )
        if uninstall.returncode != 0:
            return CheckOutcome(name, "FAIL", f"plugin uninstall failed: {summarize_output(uninstall)}")
        return CheckOutcome(
            name,
            "PASS",
            f"isolated install/list/uninstall verified ({active_target.qualified_id}@{active_target.version})",
        )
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
    dev_label: str | None,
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
    preview_pkg = f"{target.dsh_package_name}-dev" if dev_label else target.dsh_package_name
    preview_id = f"{target.plugin_id}-dev" if dev_label else target.plugin_id
    profile_exists = (dsh_home_dir() / "profiles" / profile / "package.json").is_file()
    if dry_run:
        print(f"[DRY-RUN] {name}")
        if not profile_exists:
            print(f"  {dsh_bin or 'dsh'} --profile {profile} --from-default-profile web --dump-config")
        if dev_label:
            print(f"  # Stage temporary dev copy ({dev_label}) -> {preview_pkg}")
        if keep:
            store_dir = dev_tarball_store(profile, preview_id)
            print(f"  {npm_bin or 'npm'} pack --ignore-scripts -> {store_dir}/<package>-<timestamp>.tgz")
            print(f"  {dsh_bin or 'dsh'} plugin --profile {profile} add {store_dir}/<package>-<timestamp>.tgz")
        else:
            print(f"  {npm_bin or 'npm'} pack --ignore-scripts --pack-destination <tmp-dir>")
            print(f"  {dsh_bin or 'dsh'} plugin --profile {profile} add <tmp-dir>/<package>.tgz")
            print(f"  {dsh_bin or 'dsh'} plugin --profile {profile} remove {preview_pkg}")
        return CheckOutcome(name, "PASS", f"dry-run preview printed (profile={profile})")

    if not npm_bin or not dsh_bin:
        missing = [tool for tool, found in (("npm", npm_bin), ("dsh", dsh_bin)) if not found]
        return CheckOutcome(name, "SKIP", f"missing CLI(s): {', '.join(missing)}")

    tmp_dir = Path(tempfile.mkdtemp(prefix=f"dsh-local-test-{target.plugin_id}-"))
    env = resolver.env(prepend_paths=(str(Path(npm_bin).parent),))
    try:
        ok_profile, profile_msg = ensure_dsh_web_profile(dsh_bin, profile, cwd=root, env=env)
        if not ok_profile:
            return CheckOutcome(name, "FAIL", profile_msg)

        if dev_label:
            _, active_target = stage_dev_copy(root, tmp_dir / "staged-plugin", target, dev_label)
        else:
            active_target = target
        assert active_target.dsh_package_name is not None

        if keep:
            tarball, pack_msg = pack_persistent_dsh_tarball(
                npm_bin,
                active_target.directory,
                profile,
                active_target.plugin_id,
                env=env,
            )
            if tarball is None:
                return CheckOutcome(name, "FAIL", pack_msg)
            add_proc = run_cmd(
                [dsh_bin, "plugin", "--profile", profile, "add", str(tarball)],
                cwd=root,
                env=env,
            )
            if add_proc.returncode != 0:
                return CheckOutcome(name, "FAIL", f"dsh plugin add failed: {summarize_output(add_proc)}")
            prune_old_tarballs(tarball.parent, tarball)
            print(f"  [KEEP] DSH profile '{profile}' has {active_target.dsh_package_name} installed from {tarball}")
            print(f"  [KEEP] Boot DSH Web: dsh --profile {profile} (check port flags via: dsh --profile {profile} --help)")
            print(f"  [KEEP] Cleanup: python3 scripts/local_test.py dev-remove --target dsh --dsh-profile {profile}")
            return CheckOutcome(
                name,
                "PASS",
                f"installed {active_target.dsh_package_name} into DSH profile '{profile}' (kept at {tarball})",
            )

        pack = run_cmd(
            [npm_bin, "pack", "--ignore-scripts", "--pack-destination", str(tmp_dir)],
            cwd=active_target.directory,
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

        rem_proc = run_cmd(
            [dsh_bin, "plugin", "--profile", profile, "remove", active_target.dsh_package_name],
            cwd=root,
            env=env,
        )
        if rem_proc.returncode != 0:
            return CheckOutcome(name, "FAIL", f"dsh plugin remove failed: {summarize_output(rem_proc)}")
        return CheckOutcome(
            name,
            "PASS",
            f"isolated tarball add/remove verified in profile '{profile}' ({active_target.dsh_package_name})",
        )
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


def run_l2_antigravity(
    root: Path,
    target: PluginTarget,
    resolver: ToolResolver,
    *,
    sandbox_dir: Path | None,
    dev_label: str | None,
    dry_run: bool,
    keep: bool,
) -> CheckOutcome:
    name = f"l2-antigravity:{target.plugin_id}"
    if not target.has_antigravity:
        return CheckOutcome(name, "SKIP", "Antigravity manifest not configured")

    agy_bin = resolver.resolve("agy")
    keep_sandbox = keep or (sandbox_dir is not None)
    mount_id = f"{target.plugin_id}-dev" if dev_label else target.plugin_id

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
        mount_path = f"{sandbox_label}/.agents/plugins/{mount_id}"
        print(f"[DRY-RUN] {name}")
        if dev_label:
            print(f"  # Stage temporary dev copy ({dev_label}) -> {mount_path}")
        else:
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

    marker = sandbox / ".agy-plugin-sandbox-managed"
    mount_dir = sandbox / ".agents" / "plugins" / mount_id
    try:
        mount_dir.parent.mkdir(parents=True, exist_ok=True)
        if mount_dir.is_symlink() or mount_dir.is_file():
            mount_dir.unlink()
        elif mount_dir.is_dir():
            if not (dev_label and marker.is_file()):
                return CheckOutcome(
                    name,
                    "FAIL",
                    f"refusing to overwrite existing non-symlink directory: {mount_dir}",
                )
            shutil.rmtree(mount_dir)

        marker.write_text("managed by scripts/local_test.py\n", encoding="utf-8")

        if dev_label:
            _, active_target = stage_dev_copy(target.directory, mount_dir, target, dev_label)
            mount_desc = f"{mount_dir} (dev copy: {dev_label})"
        else:
            os.symlink(target.directory, mount_dir)
            active_target = target
            mount_desc = f"{mount_dir} -> {target.directory}"

        readme = sandbox / "README.md"
        readme.write_text(
            f"# Temporary Antigravity Plugin Test Sandbox\n\n"
            f"Mounted plugin: `{active_target.plugin_id}@{active_target.version}` ({mount_desc})\n",
            encoding="utf-8",
        )

        ok, detail = validate_agy_directory(
            agy_bin,
            mount_dir,
            len(active_target.skills),
            cwd=sandbox,
            env=resolver.env(),
        )
        if not ok:
            return CheckOutcome(name, "FAIL", detail)

        if keep_sandbox:
            print(f"  [KEEP] Antigravity sandbox workspace: {sandbox}")
            print(f"  [KEEP] Mounted plugin: {mount_desc}")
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
                CheckOutcome("branch-guard", "FAIL", f"on protected branch '{branch}'; switch to 'dev' or a feature branch")
            )
            return print_summary(outcomes, strict_tools=args.strict_tools)
        print(f"WARN [branch-guard]: currently on '{branch}' ('dev' or feature branch recommended for local testing)")

    selected_harnesses = (
        ("codex", "claude", "dsh", "antigravity")
        if args.target == "all"
        else (args.target,)
    )

    for target in targets:
        if "codex" in selected_harnesses:
            outcomes.append(
                run_l2_codex(
                    root,
                    target,
                    resolver,
                    dev_label=args.dev_label,
                    dry_run=args.dry_run,
                    keep=args.keep,
                )
            )
        if "claude" in selected_harnesses:
            outcomes.append(
                run_l2_claude(
                    root,
                    target,
                    resolver,
                    dev_label=args.dev_label,
                    dry_run=args.dry_run,
                    keep=args.keep,
                )
            )
        if "dsh" in selected_harnesses:
            outcomes.append(
                run_l2_dsh(
                    root,
                    target,
                    resolver,
                    profile=args.dsh_profile,
                    allow_reserved_profile=args.allow_reserved_profile,
                    dev_label=args.dev_label,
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
                    dev_label=args.dev_label,
                    dry_run=args.dry_run,
                    keep=args.keep,
                )
            )

    return print_summary(outcomes, strict_tools=args.strict_tools)


def _run_build_steps(root: Path, resolver: ToolResolver) -> CheckOutcome | None:
    """在打包安装开发版前可选重建技能与元数据生成物。"""

    build_scripts = (
        ("build-skills", root / "scripts/build_project_docs.py", [sys.executable, "scripts/build_project_docs.py", "--write"]),
        ("sync-metadata", root / "scripts/sync_plugin_metadata.py", [sys.executable, "scripts/sync_plugin_metadata.py", "--write"]),
    )
    for name, script_path, cmd in build_scripts:
        if not script_path.is_file():
            continue
        proc = run_cmd(cmd, cwd=root, env=resolver.env())
        if proc.returncode != 0:
            return CheckOutcome(name, "FAIL", summarize_output(proc))
    return None


def cmd_dev_install(args: argparse.Namespace, root: Path, resolver: ToolResolver) -> int:
    """自助安装或更新带 -dev 隔离标识的开发版插件，供本地日常使用。"""

    if args.target == "dsh" and not args.dsh_profile:
        print("FAIL: --dsh-profile is required when --target dsh", file=sys.stderr)
        return 2

    branch, _ = git_branch_info(root, resolver)
    if branch in RESERVED_BRANCHES and not args.allow_main:
        print(
            f"FAIL: refusing dev-install from protected branch '{branch}' "
            "(switch to 'dev' or a feature branch, or pass --allow-main)",
            file=sys.stderr,
        )
        return 1

    label = args.dev_label.strip()
    if not label:
        print("FAIL: --dev-label must be a non-empty string", file=sys.stderr)
        return 1

    targets = load_repo_targets(root, args.plugins)
    outcomes: list[CheckOutcome] = []

    if args.build and not args.dry_run:
        build_err = _run_build_steps(root, resolver)
        if build_err is not None:
            return print_summary([build_err], strict_tools=False)

    for target in targets:
        dev_id = f"{target.plugin_id}-dev"
        dev_mp = f"{target.marketplace_id}-dev"
        dev_qualified = f"{dev_id}@{dev_mp}"

        if args.target == "codex":
            name = f"dev-install-codex:{target.plugin_id}"
            if not target.has_codex or not (root / ".agents/plugins/marketplace.json").is_file():
                outcomes.append(CheckOutcome(name, "SKIP", "Codex marketplace/manifest not configured"))
                continue
            codex_bin = resolver.resolve("codex")
            store_dir = dev_marketplace_store("codex", dev_mp)
            if args.dry_run:
                print(f"[DRY-RUN] {name}")
                if args.build:
                    print("  # Rebuild skills & generated metadata (--write)")
                print(f"  # Stage persistent dev copy ({label}) -> {store_dir}")
                print(f"  {codex_bin or 'codex'} plugin remove {dev_qualified} --json  # if already installed")
                print(f"  {codex_bin or 'codex'} plugin marketplace remove {dev_mp} --json  # if already registered")
                print(f"  {codex_bin or 'codex'} plugin marketplace add {store_dir} --json")
                print(f"  {codex_bin or 'codex'} plugin add {dev_qualified} --json")
                print(f"  {codex_bin or 'codex'} plugin list --marketplace {dev_mp} --json")
                outcomes.append(CheckOutcome(name, "PASS", f"dry-run preview printed ({dev_qualified})"))
                continue
            if not codex_bin:
                outcomes.append(CheckOutcome(name, "FAIL", "codex not found in PATH (run in fish or set CODEX_BIN)"))
                continue

            env = resolver.env()
            existing_mps = codex_list_marketplaces(codex_bin, cwd=root, env=env)
            if any(mp.get("name") == dev_mp for mp in existing_mps):
                installed_dev = codex_list_installed_in_marketplace(codex_bin, dev_mp, cwd=root, env=env)
                if any(item.get("pluginId") == dev_qualified for item in installed_dev):
                    rem_plugin = run_cmd(
                        [codex_bin, "plugin", "remove", dev_qualified, "--json"],
                        cwd=root,
                        env=env,
                    )
                    if rem_plugin.returncode != 0:
                        outcomes.append(
                            CheckOutcome(name, "FAIL", f"remove prior dev plugin failed: {summarize_output(rem_plugin)}")
                        )
                        continue
                rem_mp = run_cmd(
                    [codex_bin, "plugin", "marketplace", "remove", dev_mp, "--json"],
                    cwd=root,
                    env=env,
                )
                if rem_mp.returncode != 0:
                    outcomes.append(
                        CheckOutcome(name, "FAIL", f"remove prior dev marketplace failed: {summarize_output(rem_mp)}")
                    )
                    continue

            staged_root, active_target = stage_persistent_dev_repo(root, store_dir, target, label)
            add_mp = run_cmd(
                [codex_bin, "plugin", "marketplace", "add", str(staged_root), "--json"],
                cwd=staged_root,
                env=env,
            )
            if add_mp.returncode != 0:
                outcomes.append(CheckOutcome(name, "FAIL", f"marketplace add failed: {summarize_output(add_mp)}"))
                continue

            install = run_cmd(
                [codex_bin, "plugin", "add", active_target.qualified_id, "--json"],
                cwd=staged_root,
                env=env,
            )
            if install.returncode != 0:
                outcomes.append(CheckOutcome(name, "FAIL", f"plugin add failed: {summarize_output(install)}"))
                continue

            installed_entries = codex_list_installed_in_marketplace(
                codex_bin, active_target.marketplace_id, cwd=staged_root, env=env
            )
            matches = [item for item in installed_entries if item.get("pluginId") == active_target.qualified_id]
            if len(matches) != 1:
                outcomes.append(
                    CheckOutcome(
                        name,
                        "FAIL",
                        f"expected 1 installed entry for {active_target.qualified_id}, found {len(matches)}",
                    )
                )
                continue
            source = matches[0].get("source") if isinstance(matches[0].get("source"), dict) else {}
            install_path_raw = source.get("path")
            if isinstance(install_path_raw, str):
                missing = verify_installed_skills(Path(install_path_raw), active_target)
                if missing:
                    outcomes.append(CheckOutcome(name, "FAIL", f"missing installed skill(s): {', '.join(missing)}"))
                    continue

            conflicts = codex_find_enabled_formal_plugins(codex_bin, target, dev_mp, cwd=root, env=env)
            if conflicts:
                print(
                    f"  [WARN] Formal plugin(s) also enabled in Codex ({', '.join(conflicts)}); "
                    f"both expose the same skill(s) ({format_skill_names(target)}). "
                    "Disable or remove the formal plugin to avoid duplicate skills."
                )
            outcomes.append(
                CheckOutcome(
                    name,
                    "PASS",
                    f"installed/updated {active_target.qualified_id} in Codex ({staged_root})",
                )
            )
        elif args.target == "claude":
            name = f"dev-install-claude:{target.plugin_id}"
            if not target.has_claude or not (root / ".claude-plugin/marketplace.json").is_file():
                outcomes.append(CheckOutcome(name, "SKIP", "Claude marketplace/manifest not configured"))
                continue
            claude_bin = resolver.resolve("claude")
            store_dir = dev_marketplace_store("claude", dev_mp)
            if args.dry_run:
                print(f"[DRY-RUN] {name}")
                if args.build:
                    print("  # Rebuild skills & generated metadata (--write)")
                print(f"  # Stage persistent dev copy ({label}) -> {store_dir}")
                print(f"  {claude_bin or 'claude'} plugin uninstall {dev_qualified} --scope user  # if already installed")
                print(f"  {claude_bin or 'claude'} plugin marketplace remove {dev_mp}  # if already registered")
                print(f"  {claude_bin or 'claude'} plugin marketplace add {store_dir}")
                print(f"  {claude_bin or 'claude'} plugin install {dev_qualified} --scope user")
                print(f"  {claude_bin or 'claude'} plugin list --json")
                outcomes.append(CheckOutcome(name, "PASS", f"dry-run preview printed ({dev_qualified})"))
                continue
            if not claude_bin:
                outcomes.append(CheckOutcome(name, "FAIL", "claude not found in PATH (run in fish or set CLAUDE_BIN)"))
                continue

            env = resolver.env(prepend_paths=(str(Path(claude_bin).parent),))
            installed_before = claude_list_installed(claude_bin, cwd=root, env=env)
            if any(item.get("id") == dev_qualified or item.get("name") == dev_id for item in installed_before):
                uninst = run_cmd(
                    [claude_bin, "plugin", "uninstall", dev_qualified, "--scope", "user"],
                    cwd=root,
                    env=env,
                )
                if uninst.returncode != 0:
                    outcomes.append(
                        CheckOutcome(name, "FAIL", f"uninstall prior dev plugin failed: {summarize_output(uninst)}")
                    )
                    continue

            mps_before = claude_list_marketplaces(claude_bin, cwd=root, env=env)
            if any(mp.get("name") == dev_mp for mp in mps_before):
                rem_mp = run_cmd(
                    [claude_bin, "plugin", "marketplace", "remove", dev_mp],
                    cwd=root,
                    env=env,
                )
                if rem_mp.returncode != 0:
                    outcomes.append(
                        CheckOutcome(name, "FAIL", f"remove prior dev marketplace failed: {summarize_output(rem_mp)}")
                    )
                    continue

            staged_root, active_target = stage_persistent_dev_repo(root, store_dir, target, label)
            add_mp = run_cmd(
                [claude_bin, "plugin", "marketplace", "add", str(staged_root)],
                cwd=staged_root,
                env=env,
            )
            if add_mp.returncode != 0:
                outcomes.append(CheckOutcome(name, "FAIL", f"marketplace add failed: {summarize_output(add_mp)}"))
                continue

            install = run_cmd(
                [claude_bin, "plugin", "install", active_target.qualified_id, "--scope", "user"],
                cwd=staged_root,
                env=env,
            )
            if install.returncode != 0:
                outcomes.append(CheckOutcome(name, "FAIL", f"plugin install failed: {summarize_output(install)}"))
                continue

            installed_after = claude_list_installed(claude_bin, cwd=staged_root, env=env)
            matches = [item for item in installed_after if item.get("id") == active_target.qualified_id]
            if len(matches) != 1:
                outcomes.append(
                    CheckOutcome(
                        name,
                        "FAIL",
                        f"expected 1 installed entry for {active_target.qualified_id}, found {len(matches)}",
                    )
                )
                continue
            install_path_raw = matches[0].get("installPath")
            if isinstance(install_path_raw, str):
                missing = verify_installed_skills(Path(install_path_raw), active_target)
                if missing:
                    outcomes.append(CheckOutcome(name, "FAIL", f"missing installed skill(s): {', '.join(missing)}"))
                    continue

            conflicts = [
                str(item.get("id") or item.get("name"))
                for item in installed_after
                if (
                    str(item.get("id", "")).startswith(f"{target.plugin_id}@")
                    or item.get("name") == target.plugin_id
                )
                and item.get("enabled", True)
            ]
            if conflicts:
                print(
                    f"  [WARN] Formal plugin(s) also enabled in Claude Code ({', '.join(conflicts)}); "
                    f"both expose the same skill(s) ({format_skill_names(target)}). "
                    "Disable or uninstall the formal plugin to avoid duplicate skills."
                )
            outcomes.append(
                CheckOutcome(
                    name,
                    "PASS",
                    f"installed/updated {active_target.qualified_id} in Claude Code ({staged_root})",
                )
            )
        elif args.target == "dsh":
            name = f"dev-install-dsh:{target.plugin_id}"
            if not target.has_dsh or not target.dsh_package_name:
                outcomes.append(CheckOutcome(name, "SKIP", "DSH bundle not configured"))
                continue
            npm_bin = resolver.resolve("npm")
            dsh_bin = resolver.resolve("dsh")
            dev_pkg = f"{target.dsh_package_name}-dev"
            profile = args.dsh_profile
            store_dir = dev_tarball_store(profile, dev_id)
            if args.dry_run:
                print(f"[DRY-RUN] {name}")
                if args.build:
                    print("  # Rebuild skills & generated metadata (--write)")
                if not (dsh_home_dir() / "profiles" / profile / "package.json").is_file():
                    print(f"  {dsh_bin or 'dsh'} --profile {profile} --from-default-profile web --dump-config")
                print(f"  # Stage dev copy ({label}) -> {dev_pkg}")
                print(f"  {npm_bin or 'npm'} pack --ignore-scripts -> {store_dir}/<package>-<timestamp>.tgz")
                print(f"  {dsh_bin or 'dsh'} plugin --profile {profile} add {store_dir}/<package>-<timestamp>.tgz")
                outcomes.append(CheckOutcome(name, "PASS", f"dry-run preview printed (profile={profile})"))
                continue

            if not npm_bin or not dsh_bin:
                missing = [t for t, f in (("npm", npm_bin), ("dsh", dsh_bin)) if not f]
                outcomes.append(CheckOutcome(name, "FAIL", f"missing CLI(s): {', '.join(missing)}"))
                continue

            env = resolver.env(prepend_paths=(str(Path(npm_bin).parent),))
            ok_profile, profile_msg = ensure_dsh_web_profile(dsh_bin, profile, cwd=root, env=env)
            if not ok_profile:
                outcomes.append(CheckOutcome(name, "FAIL", profile_msg))
                continue

            with tempfile.TemporaryDirectory(prefix=f"dsh-dev-stage-{target.plugin_id}-") as tmp:
                _, active_target = stage_dev_copy(root, Path(tmp) / "staged-plugin", target, label)
                assert active_target.dsh_package_name is not None
                tarball, pack_msg = pack_persistent_dsh_tarball(
                    npm_bin,
                    active_target.directory,
                    profile,
                    active_target.plugin_id,
                    env=env,
                )
            if tarball is None:
                outcomes.append(CheckOutcome(name, "FAIL", pack_msg))
                continue

            add_proc = run_cmd(
                [dsh_bin, "plugin", "--profile", profile, "add", str(tarball)],
                cwd=root,
                env=env,
            )
            if add_proc.returncode != 0:
                outcomes.append(CheckOutcome(name, "FAIL", f"dsh plugin add failed: {summarize_output(add_proc)}"))
                continue
            prune_old_tarballs(tarball.parent, tarball)

            profile_pkg = read_json(dsh_home_dir() / "profiles" / profile / "package.json") or {}
            dsh_cfg = profile_pkg.get("dsh") if isinstance(profile_pkg.get("dsh"), dict) else {}
            profile_cfg = dsh_cfg.get("profile") if isinstance(dsh_cfg.get("profile"), dict) else {}
            bundles = profile_cfg.get("bundles") if isinstance(profile_cfg.get("bundles"), list) else []
            if target.dsh_package_name in bundles:
                print(
                    f"  [WARN] Formal package '{target.dsh_package_name}' is also enabled in DSH profile '{profile}'; "
                    f"both expose the same skill(s) ({format_skill_names(target)}). "
                    f"Disable or remove '{target.dsh_package_name}' before enabling '{active_target.dsh_package_name}' "
                    "to avoid duplicate skills."
                )
            if active_target.dsh_package_name not in bundles:
                print(
                    f"  [NOTE] '{active_target.dsh_package_name}' is installed in profile '{profile}', "
                    "not yet enabled in dsh.profile.bundles; enable it once in DSH Web Plugins panel "
                    "(or restart DSH after enabling)."
                )
            else:
                print(f"  [NOTE] Updated '{active_target.dsh_package_name}' in profile '{profile}'; restart/reload DSH to pick up changes.")
            outcomes.append(
                CheckOutcome(
                    name,
                    "PASS",
                    f"installed/updated {active_target.dsh_package_name} in profile '{profile}' ({tarball.name})",
                )
            )
        else:
            name = f"dev-install-antigravity:{target.plugin_id}"
            if not target.has_antigravity:
                outcomes.append(CheckOutcome(name, "SKIP", "Antigravity manifest not configured"))
                continue
            agy_bin = resolver.resolve("agy")
            if args.dry_run:
                print(f"[DRY-RUN] {name}")
                if args.build:
                    print("  # Rebuild skills & generated metadata (--write)")
                print(f"  # Stage dev copy ({label}) -> {dev_id}")
                print(f"  {agy_bin or 'agy'} plugin validate <staged-dir> --json")
                print(f"  {agy_bin or 'agy'} plugin uninstall {dev_id}  # if already installed")
                print(f"  {agy_bin or 'agy'} plugin install <staged-dir>")
                outcomes.append(CheckOutcome(name, "PASS", "dry-run preview printed"))
                continue
            if not agy_bin:
                outcomes.append(CheckOutcome(name, "FAIL", "agy not found in PATH (set AGY_BIN)"))
                continue

            env = resolver.env()
            with tempfile.TemporaryDirectory(prefix=f"agy-dev-stage-{target.plugin_id}-") as tmp:
                _, active_target = stage_dev_copy(root, Path(tmp) / dev_id, target, label)
                ok, detail = validate_agy_directory(
                    agy_bin,
                    active_target.directory,
                    len(active_target.skills),
                    cwd=root,
                    env=env,
                )
                if not ok:
                    outcomes.append(CheckOutcome(name, "FAIL", detail))
                    continue

                installed_list: list[Any] = []
                listed = run_cmd([agy_bin, "plugin", "list", "--json"], cwd=root, env=env)
                if listed.returncode == 0:
                    try:
                        parsed = json.loads(listed.stdout)
                        if isinstance(parsed, list):
                            installed_list = parsed
                    except json.JSONDecodeError:
                        installed_list = []
                    if any(
                        isinstance(item, dict) and item.get("name") == dev_id for item in installed_list
                    ):
                        uninst = run_cmd([agy_bin, "plugin", "uninstall", dev_id], cwd=root, env=env)
                        if uninst.returncode != 0:
                            outcomes.append(
                                CheckOutcome(name, "FAIL", f"uninstall prior dev plugin failed: {summarize_output(uninst)}")
                            )
                            continue

                inst = run_cmd([agy_bin, "plugin", "install", str(active_target.directory)], cwd=root, env=env)
                if inst.returncode != 0:
                    outcomes.append(CheckOutcome(name, "FAIL", f"agy plugin install failed: {summarize_output(inst)}"))
                    continue
                if any(
                    isinstance(item, dict)
                    and item.get("name") == target.plugin_id
                    and item.get("enabled", True)
                    for item in installed_list
                ):
                    print(
                        f"  [WARN] Formal plugin '{target.plugin_id}' is also enabled in Antigravity; "
                        f"both expose the same skill(s) ({format_skill_names(target)}). "
                        "Disable or uninstall one to avoid duplicate skills."
                    )
                outcomes.append(
                    CheckOutcome(name, "PASS", f"installed/updated {dev_id} in Antigravity ({detail})")
                )

    return print_summary(outcomes, strict_tools=False)


def cmd_dev_remove(args: argparse.Namespace, root: Path, resolver: ToolResolver) -> int:
    """卸载自助安装的 -dev 开发版插件并清理持久化本地缓存。"""

    if args.target == "dsh" and not args.dsh_profile:
        print("FAIL: --dsh-profile is required when --target dsh", file=sys.stderr)
        return 2

    targets = load_repo_targets(root, args.plugins)
    outcomes: list[CheckOutcome] = []

    for target in targets:
        dev_id = f"{target.plugin_id}-dev"
        dev_mp = f"{target.marketplace_id}-dev"
        dev_qualified = f"{dev_id}@{dev_mp}"

        if args.target == "codex":
            name = f"dev-remove-codex:{target.plugin_id}"
            if not target.has_codex or not (root / ".agents/plugins/marketplace.json").is_file():
                outcomes.append(CheckOutcome(name, "SKIP", "Codex marketplace/manifest not configured"))
                continue
            codex_bin = resolver.resolve("codex")
            store_dir = dev_marketplace_store("codex", dev_mp)
            if args.dry_run:
                print(f"[DRY-RUN] {name}")
                print(f"  {codex_bin or 'codex'} plugin remove {dev_qualified} --json  # if installed")
                print(f"  {codex_bin or 'codex'} plugin marketplace remove {dev_mp} --json  # if registered")
                print(f"  rm -rf {store_dir}")
                outcomes.append(CheckOutcome(name, "PASS", f"dry-run preview printed ({dev_qualified})"))
                continue
            if not codex_bin:
                outcomes.append(CheckOutcome(name, "FAIL", "codex not found in PATH (run in fish or set CODEX_BIN)"))
                continue
            env = resolver.env()
            removed_parts: list[str] = []
            existing_mps = codex_list_marketplaces(codex_bin, cwd=root, env=env)
            if any(mp.get("name") == dev_mp for mp in existing_mps):
                installed_dev = codex_list_installed_in_marketplace(codex_bin, dev_mp, cwd=root, env=env)
                if any(item.get("pluginId") == dev_qualified for item in installed_dev):
                    rem_plugin = run_cmd(
                        [codex_bin, "plugin", "remove", dev_qualified, "--json"],
                        cwd=root,
                        env=env,
                    )
                    if rem_plugin.returncode != 0:
                        outcomes.append(
                            CheckOutcome(name, "FAIL", f"codex plugin remove failed: {summarize_output(rem_plugin)}")
                        )
                        continue
                    removed_parts.append(f"plugin {dev_qualified}")
                rem_mp = run_cmd(
                    [codex_bin, "plugin", "marketplace", "remove", dev_mp, "--json"],
                    cwd=root,
                    env=env,
                )
                if rem_mp.returncode != 0:
                    outcomes.append(
                        CheckOutcome(name, "FAIL", f"codex marketplace remove failed: {summarize_output(rem_mp)}")
                    )
                    continue
                removed_parts.append(f"marketplace {dev_mp}")
            if store_dir.exists() or store_dir.is_symlink():
                shutil.rmtree(store_dir, ignore_errors=True)
                removed_parts.append("cached dev repo")
            detail = (
                f"removed {', '.join(removed_parts)} from Codex"
                if removed_parts
                else f"{dev_qualified} was not installed in Codex"
            )
            outcomes.append(CheckOutcome(name, "PASS", detail))
        elif args.target == "claude":
            name = f"dev-remove-claude:{target.plugin_id}"
            if not target.has_claude or not (root / ".claude-plugin/marketplace.json").is_file():
                outcomes.append(CheckOutcome(name, "SKIP", "Claude marketplace/manifest not configured"))
                continue
            claude_bin = resolver.resolve("claude")
            store_dir = dev_marketplace_store("claude", dev_mp)
            if args.dry_run:
                print(f"[DRY-RUN] {name}")
                print(f"  {claude_bin or 'claude'} plugin uninstall {dev_qualified} --scope user  # if installed")
                print(f"  {claude_bin or 'claude'} plugin marketplace remove {dev_mp}  # if registered")
                print(f"  rm -rf {store_dir}")
                outcomes.append(CheckOutcome(name, "PASS", f"dry-run preview printed ({dev_qualified})"))
                continue
            if not claude_bin:
                outcomes.append(CheckOutcome(name, "FAIL", "claude not found in PATH (run in fish or set CLAUDE_BIN)"))
                continue
            env = resolver.env(prepend_paths=(str(Path(claude_bin).parent),))
            removed_parts = []
            installed_now = claude_list_installed(claude_bin, cwd=root, env=env)
            if any(item.get("id") == dev_qualified or item.get("name") == dev_id for item in installed_now):
                uninst = run_cmd(
                    [claude_bin, "plugin", "uninstall", dev_qualified, "--scope", "user"],
                    cwd=root,
                    env=env,
                )
                if uninst.returncode != 0:
                    outcomes.append(
                        CheckOutcome(name, "FAIL", f"claude plugin uninstall failed: {summarize_output(uninst)}")
                    )
                    continue
                removed_parts.append(f"plugin {dev_qualified}")
            mps_now = claude_list_marketplaces(claude_bin, cwd=root, env=env)
            if any(mp.get("name") == dev_mp for mp in mps_now):
                rem_mp = run_cmd(
                    [claude_bin, "plugin", "marketplace", "remove", dev_mp],
                    cwd=root,
                    env=env,
                )
                if rem_mp.returncode != 0:
                    outcomes.append(
                        CheckOutcome(name, "FAIL", f"claude marketplace remove failed: {summarize_output(rem_mp)}")
                    )
                    continue
                removed_parts.append(f"marketplace {dev_mp}")
            if store_dir.exists() or store_dir.is_symlink():
                shutil.rmtree(store_dir, ignore_errors=True)
                removed_parts.append("cached dev repo")
            detail = (
                f"removed {', '.join(removed_parts)} from Claude Code"
                if removed_parts
                else f"{dev_qualified} was not installed in Claude Code"
            )
            outcomes.append(CheckOutcome(name, "PASS", detail))
        elif args.target == "dsh":
            name = f"dev-remove-dsh:{target.plugin_id}"
            if not target.has_dsh or not target.dsh_package_name:
                outcomes.append(CheckOutcome(name, "SKIP", "DSH bundle not configured"))
                continue
            dsh_bin = resolver.resolve("dsh")
            dev_pkg = f"{target.dsh_package_name}-dev"
            profile = args.dsh_profile
            store_dir = dev_tarball_store(profile, dev_id)
            if args.dry_run:
                print(f"[DRY-RUN] {name}")
                print(f"  {dsh_bin or 'dsh'} plugin --profile {profile} remove {dev_pkg}")
                print(f"  rm -rf {store_dir}")
                outcomes.append(CheckOutcome(name, "PASS", f"dry-run preview printed (profile={profile})"))
                continue
            if not dsh_bin:
                outcomes.append(CheckOutcome(name, "FAIL", "dsh not found in PATH (set DSH_BIN)"))
                continue
            rem_proc = run_cmd(
                [dsh_bin, "plugin", "--profile", profile, "remove", dev_pkg],
                cwd=root,
                env=resolver.env(),
            )
            if rem_proc.returncode != 0:
                outcomes.append(CheckOutcome(name, "FAIL", f"dsh plugin remove failed: {summarize_output(rem_proc)}"))
                continue
            shutil.rmtree(store_dir, ignore_errors=True)
            outcomes.append(CheckOutcome(name, "PASS", f"removed {dev_pkg} from profile '{profile}'"))
        else:
            name = f"dev-remove-antigravity:{target.plugin_id}"
            if not target.has_antigravity:
                outcomes.append(CheckOutcome(name, "SKIP", "Antigravity manifest not configured"))
                continue
            agy_bin = resolver.resolve("agy")
            if args.dry_run:
                print(f"[DRY-RUN] {name}")
                print(f"  {agy_bin or 'agy'} plugin uninstall {dev_id}")
                outcomes.append(CheckOutcome(name, "PASS", "dry-run preview printed"))
                continue
            if not agy_bin:
                outcomes.append(CheckOutcome(name, "FAIL", "agy not found in PATH (set AGY_BIN)"))
                continue
            uninst = run_cmd([agy_bin, "plugin", "uninstall", dev_id], cwd=root, env=resolver.env())
            if uninst.returncode != 0:
                outcomes.append(CheckOutcome(name, "FAIL", f"agy plugin uninstall failed: {summarize_output(uninst)}"))
                continue
            outcomes.append(CheckOutcome(name, "PASS", f"uninstalled {dev_id} from Antigravity"))

    return print_summary(outcomes, strict_tools=False)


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
        default="dev-web",
        help="isolated DSH profile name (default: dev-web; auto-initialized from web template if missing; reserved daily names rejected)",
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
    p_l2.add_argument(
        "--dev-label",
        metavar="LABEL",
        help="stage a temporary copy with a dev suffix on plugin IDs and display names (e.g. Dev) without editing the repository",
    )
    p_l2.add_argument("--require-feature-branch", action="store_true", help="fail if on main/master")
    p_l2.add_argument("--strict-tools", action="store_true", help="treat skipped targets (missing CLI) as failures")

    p_dev_install = subparsers.add_parser(
        "dev-install",
        help="self-service install/update of a -dev labeled build into Codex, Claude Code, DSH, or Antigravity",
    )
    p_dev_install.add_argument(
        "--target",
        required=True,
        choices=("codex", "claude", "dsh", "antigravity"),
        help="target client",
    )
    p_dev_install.add_argument("--dsh-profile", metavar="NAME", help="target DSH profile (required for --target dsh, e.g. super-agent)")
    p_dev_install.add_argument("--dev-label", default="Dev", metavar="LABEL", help="display suffix for the dev build (default: Dev)")
    p_dev_install.add_argument("--build", action="store_true", help="rebuild skills/metadata before staging the dev build")
    p_dev_install.add_argument("--allow-main", action="store_true", help="allow installing from main/master (default refuses)")
    p_dev_install.add_argument("--dry-run", action="store_true", help="print commands without executing them")

    p_dev_remove = subparsers.add_parser(
        "dev-remove",
        help="uninstall the -dev labeled build and clean cached local dev files",
    )
    p_dev_remove.add_argument(
        "--target",
        required=True,
        choices=("codex", "claude", "dsh", "antigravity"),
        help="target client",
    )
    p_dev_remove.add_argument("--dsh-profile", metavar="NAME", help="target DSH profile (required for --target dsh)")
    p_dev_remove.add_argument("--dry-run", action="store_true", help="print commands without executing them")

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
        if args.command == "dev-install":
            return cmd_dev_install(args, root, resolver)
        if args.command == "dev-remove":
            return cmd_dev_remove(args, root, resolver)
        return 2
    except (OSError, ValueError) as error:
        print(f"FAIL: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
