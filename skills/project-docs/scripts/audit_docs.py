#!/usr/bin/env python3
"""零依赖项目文档审计脚本：检查断链/锚点、技术文档源码路径、孤儿文档与 CLAUDE.md 引用。"""

from __future__ import annotations

import argparse
from collections import deque
from dataclasses import asdict, dataclass
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import unicodedata
from urllib.parse import unquote, urlsplit


# 跳过常见的依赖与构建产物目录（在非 Git 仓库回退遍历时使用）。
SKIP_DIRS = {
    ".git",
    "node_modules",
    ".venv",
    "venv",
    "__pycache__",
    "dist",
    "build",
    ".next",
    ".nuxt",
    "target",
    ".tox",
    ".mypy_cache",
    ".pytest_cache",
}

FENCE_RE = re.compile(r"^\s{0,3}(`{3,}|~{3,})(.*)$")
HEADING_RE = re.compile(r"^\s{0,3}(#{1,6})\s+(.+?)\s*#*\s*$")
INLINE_CODE_RE = re.compile(r"(`+)(.+?)\1")
HTML_ANCHOR_RE = re.compile(r"""\b(?:id|name)=["']([^"']+)["']""")
LINK_RE = re.compile(
    r'!?\[[^\]\n]*\]\(<?(?P<inline>[^\s<>)]*)>?(?:\s+"[^"\n]*")?\)'
    r"|^\s{0,3}\[[^\]\n]+\]:\s*<?(?P<reference>[^\s<>]+)>?"
    r'|\b(?:href|src)=["\'](?P<html>[^"\']+)["\']'
)
# 识别带 @path 引入指令的行（跳过普通注释与正文中的邮箱地址）。
CLAUDE_IMPORT_RE = re.compile(r"^\s*@([^\s]+)\s*$")
# 疑似退化的 Git 软链内容（例如 Windows 未开 core.symlinks 时检出的单行路径）。
DEGRADED_SYMLINK_RE = re.compile(r"^(?:\./|\.\./)*AGENTS\.md$")
# 仅把带明显路径分隔符且不含通配符/占位符的反引号片段视为候选源码路径。
PLACEHOLDER_CHARS = set("*?<>|{}()[]\"'$,;")


@dataclass(frozen=True)
class Finding:
    severity: str  # "error" | "warning"
    category: str  # "link" | "anchor" | "tech_path" | "orphan" | "guidance"
    file: str
    line: int | None
    message: str


def iter_lines_outside_fences(text: str):
    """按行遍历围栏代码块之外的内容，返回 (行号, 原始行)。"""
    fence: str | None = None
    for line_no, raw_line in enumerate(text.splitlines(), start=1):
        match = FENCE_RE.match(raw_line)
        if match:
            marker, tail = match.groups()
            if fence is None:
                fence = marker
            elif marker[0] == fence[0] and len(marker) >= len(fence) and not tail.strip():
                fence = None
            continue
        if fence is not None:
            continue
        yield line_no, raw_line


def strip_inline_code(line: str) -> str:
    """移除行内代码片段，避免将文档示例中的 Markdown 语法误判为真实链接。"""
    return INLINE_CODE_RE.sub("", line)


def github_slug(heading: str) -> str:
    """按 GitHub 标题锚点规则生成 slug，兼容中英文与数字。"""
    # 去掉标题内的行内链接标签，只保留可读文字。
    text = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", heading)
    text = re.sub(r"<[^>]+>", "", text)
    text = text.replace("`", "").strip().lower()
    chars: list[str] = []
    for ch in text:
        if ch == " " or ch == "-":
            chars.append("-")
        elif ch == "_":
            chars.append("_")
        else:
            cat = unicodedata.category(ch)
            if cat[0] in ("L", "N"):
                chars.append(ch)
    return "".join(chars)


def extract_anchors(text: str) -> set[str]:
    """收集文档内全部 Markdown 标题锚点与显式 HTML id/name 锚点。"""
    anchors: set[str] = set()
    slug_counts: dict[str, int] = {}
    for _, line in iter_lines_outside_fences(text):
        heading = HEADING_RE.match(line)
        if heading:
            base = github_slug(heading.group(2))
            if base:
                count = slug_counts.get(base, 0)
                slug_counts[base] = count + 1
                anchors.add(base if count == 0 else f"{base}-{count}")
        for html_match in HTML_ANCHOR_RE.finditer(strip_inline_code(line)):
            anchor = html_match.group(1).strip()
            if anchor:
                anchors.add(anchor)
                anchors.add(anchor.lower())
    return anchors


def discover_files(root: Path) -> list[Path]:
    """优先通过 git ls-files 列出仓库文档与指导文件；非 Git 仓库回退到目录遍历。"""
    try:
        probe = subprocess.run(
            ["git", "rev-parse", "--is-inside-work-tree"],
            cwd=root,
            capture_output=True,
            text=True,
            check=False,
        )
        if probe.returncode == 0 and probe.stdout.strip() == "true":
            listed = subprocess.run(
                ["git", "ls-files", "--cached", "--others", "--exclude-standard"],
                cwd=root,
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=True,
            )
            files: list[Path] = []
            for rel in listed.stdout.splitlines():
                if not rel:
                    continue
                candidate = root / Path(rel)
                if candidate.is_file() or candidate.is_symlink():
                    files.append(candidate)
            return sorted(set(files))
    except (OSError, subprocess.SubprocessError):
        pass

    files = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        base = Path(dirpath)
        for name in sorted(filenames):
            files.append(base / name)
    return files


def is_markdown(path: Path) -> bool:
    return path.suffix.lower() in {".md", ".markdown"}


def filter_by_scope(root: Path, files: list[Path], scopes: list[str]) -> list[Path]:
    if not scopes:
        return files
    scope_paths = [(root / s).resolve() for s in scopes]
    matched: list[Path] = []
    for path in files:
        # 对软链不解引用其最终目标，按所在路径判断是否落入范围。
        logical = (root / path.relative_to(root))
        resolved_parent = logical.parent.resolve()
        logical_abs = resolved_parent / logical.name
        for sp in scope_paths:
            if logical_abs == sp or sp in logical_abs.parents:
                matched.append(path)
                break
    return matched


def read_text_safe(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None


def audit_links_and_graph(
    root: Path,
    md_files: list[Path],
    anchor_cache: dict[Path, set[str]],
) -> tuple[list[Finding], dict[Path, set[Path]]]:
    """检查本地相对链接与标题锚点，同时构建 Markdown 文档引用图。"""
    findings: list[Finding] = []
    graph: dict[Path, set[Path]] = {p.resolve(): set() for p in md_files if not p.is_symlink()}
    root_resolved = root.resolve()

    def get_anchors(target: Path) -> set[str]:
        resolved = target.resolve()
        if resolved not in anchor_cache:
            content = read_text_safe(resolved)
            anchor_cache[resolved] = extract_anchors(content) if content is not None else set()
        return anchor_cache[resolved]

    for source in md_files:
        if source.is_symlink():
            continue
        rel_source = source.relative_to(root).as_posix()
        content = read_text_safe(source)
        if content is None:
            continue
        source_resolved = source.resolve()

        for line_no, raw_line in iter_lines_outside_fences(content):
            cleaned = strip_inline_code(raw_line)
            for match in LINK_RE.finditer(cleaned):
                group = next(k for k, v in match.groupdict().items() if v is not None)
                raw_target = match.group(group).strip()
                if not raw_target:
                    continue
                parts = urlsplit(raw_target)
                if parts.scheme or parts.netloc:
                    continue

                rel_path = unquote(parts.path)
                fragment = unquote(parts.fragment)

                if not rel_path:
                    # 文档内自引用锚点。
                    if fragment:
                        anchors = get_anchors(source)
                        if fragment not in anchors and fragment.lower() not in anchors:
                            findings.append(Finding(
                                "error",
                                "anchor",
                                rel_source,
                                line_no,
                                f"missing same-file anchor: #{fragment}",
                            ))
                    continue

                destination = (source.parent / rel_path).resolve()
                try:
                    destination.relative_to(root_resolved)
                except ValueError:
                    findings.append(Finding(
                        "error",
                        "link",
                        rel_source,
                        line_no,
                        f"link escapes repository: {raw_target}",
                    ))
                    continue

                if not destination.exists():
                    findings.append(Finding(
                        "error",
                        "link",
                        rel_source,
                        line_no,
                        f"missing link target: {raw_target}",
                    ))
                    continue

                if destination.is_file() and is_markdown(destination):
                    graph.setdefault(source_resolved, set()).add(destination)
                    if fragment:
                        anchors = get_anchors(destination)
                        if fragment not in anchors and fragment.lower() not in anchors:
                            findings.append(Finding(
                                "error",
                                "anchor",
                                rel_source,
                                line_no,
                                f"missing target anchor {raw_target}",
                            ))

    return findings, graph


def audit_tech_paths(root: Path, md_files: list[Path]) -> list[Finding]:
    """核对 docs/tech/ 文档中反引号包裹的仓库源码路径是否依然存在。"""
    findings: list[Finding] = []
    root_resolved = root.resolve()
    top_level_dirs = {
        entry.name for entry in root.iterdir()
        if entry.is_dir() and not entry.name.startswith(".") and entry.name not in SKIP_DIRS
    }

    for source in md_files:
        if source.is_symlink():
            continue
        rel = source.relative_to(root)
        parts = rel.parts
        if len(parts) < 3 or parts[0] != "docs" or parts[1] != "tech":
            continue
        content = read_text_safe(source)
        if content is None:
            continue
        rel_source = rel.as_posix()

        for line_no, raw_line in iter_lines_outside_fences(content):
            for match in INLINE_CODE_RE.finditer(raw_line):
                token = match.group(2).strip()
                if not token or " " in token or "/" not in token:
                    continue
                if any(ch in PLACEHOLDER_CHARS for ch in token) or "..." in token:
                    continue
                if token.startswith(("/", "-", "@", "~")) or "://" in token:
                    continue

                # 仅核对相对前缀或首段命中仓库真实顶层目录的候选路径，避免误报 MIME 类型或示例。
                if token.startswith(("./", "../")):
                    candidate = (source.parent / token).resolve()
                    try:
                        candidate.relative_to(root_resolved)
                    except ValueError:
                        continue
                    if not candidate.exists():
                        findings.append(Finding(
                            "error",
                            "tech_path",
                            rel_source,
                            line_no,
                            f"stale relative source path in tech doc: `{token}`",
                        ))
                else:
                    first_segment = token.split("/", 1)[0]
                    if first_segment not in top_level_dirs:
                        continue
                    candidate = (root / token).resolve()
                    alt_candidate = (source.parent / token).resolve()
                    if not candidate.exists() and not alt_candidate.exists():
                        findings.append(Finding(
                            "error",
                            "tech_path",
                            rel_source,
                            line_no,
                            f"stale source path in tech doc: `{token}`",
                        ))

    return findings


def audit_orphans(root: Path, all_md_files: list[Path], graph: dict[Path, set[Path]]) -> list[Finding]:
    """从常见入口文档出发做可达性遍历，报告未被任何入口链接的孤儿文档。"""
    findings: list[Finding] = []
    seeds: set[Path] = set()
    all_resolved: dict[Path, str] = {}

    for path in all_md_files:
        if path.is_symlink():
            continue
        rel = path.relative_to(root)
        resolved = path.resolve()
        all_resolved[resolved] = rel.as_posix()

        # 根级 Markdown、固定导航入口、技能入口与指导文件均视为合法入口。
        if len(rel.parts) == 1:
            seeds.add(resolved)
        elif rel.as_posix() in {"docs/index.md", "docs/README.md", "docs/README.cn.md", "docs/README.zh-CN.md", "docs/roadmap.md"}:
            seeds.add(resolved)
        elif rel.name in {"AGENTS.md", "CLAUDE.md", "SKILL.md"}:
            seeds.add(resolved)
        elif rel.parts[0] == ".github":
            seeds.add(resolved)

    visited: set[Path] = set(seeds)
    queue: deque[Path] = deque(seeds)
    while queue:
        current = queue.popleft()
        for neighbor in graph.get(current, ()):
            if neighbor not in visited:
                visited.add(neighbor)
                queue.append(neighbor)

    for resolved, rel_posix in sorted(all_resolved.items(), key=lambda item: item[1]):
        if resolved not in visited:
            findings.append(Finding(
                "warning",
                "orphan",
                rel_posix,
                None,
                "unreferenced Markdown document (not reachable from root or index entrypoints)",
            ))
    return findings


def audit_guidance(root: Path, all_files: list[Path]) -> list[Finding]:
    """校验各目录 CLAUDE.md 的 @AGENTS.md 引入或软链有效性，识别退化软链与循环。"""
    findings: list[Finding] = []
    root_resolved = root.resolve()

    for path in all_files:
        if path.name != "CLAUDE.md":
            continue
        rel_posix = path.relative_to(root).as_posix()
        sibling_agents = path.parent / "AGENTS.md"

        if path.is_symlink():
            try:
                resolved = path.resolve(strict=True)
            except OSError:
                findings.append(Finding(
                    "error",
                    "guidance",
                    rel_posix,
                    None,
                    f"broken or cyclic symlink: {os.readlink(path)}",
                ))
                continue
            try:
                resolved.relative_to(root_resolved)
            except ValueError:
                findings.append(Finding(
                    "error",
                    "guidance",
                    rel_posix,
                    None,
                    f"symlink escapes repository: {os.readlink(path)}",
                ))
                continue
            if resolved.name != "AGENTS.md":
                findings.append(Finding(
                    "warning",
                    "guidance",
                    rel_posix,
                    None,
                    f"symlink target is not AGENTS.md: {os.readlink(path)}",
                ))
            continue

        content = read_text_safe(path)
        if content is None:
            continue
        stripped = content.strip()
        if DEGRADED_SYMLINK_RE.fullmatch(stripped):
            findings.append(Finding(
                "error",
                "guidance",
                rel_posix,
                1,
                f"possible degraded Git symlink ({stripped!r}); use `@AGENTS.md` import or restore symlink",
            ))
            continue

        imports: list[tuple[int, str]] = []
        for line_no, raw_line in iter_lines_outside_fences(content):
            match = CLAUDE_IMPORT_RE.match(raw_line)
            if match:
                imports.append((line_no, match.group(1)))

        if imports:
            for line_no, target_rel in imports:
                target = (path.parent / target_rel).resolve()
                try:
                    target.relative_to(root_resolved)
                except ValueError:
                    findings.append(Finding(
                        "error",
                        "guidance",
                        rel_posix,
                        line_no,
                        f"@import escapes repository: @{target_rel}",
                    ))
                    continue
                if not target.is_file():
                    findings.append(Finding(
                        "error",
                        "guidance",
                        rel_posix,
                        line_no,
                        f"missing @import target: @{target_rel}",
                    ))
                    continue
                if target == path.resolve():
                    findings.append(Finding(
                        "error",
                        "guidance",
                        rel_posix,
                        line_no,
                        f"self-referential @import cycle: @{target_rel}",
                    ))
                    continue
                # 检测两跳互指循环（CLAUDE.md -> AGENTS.md -> CLAUDE.md）。
                target_text = read_text_safe(target)
                if target_text is not None:
                    for _, tline in iter_lines_outside_fences(target_text):
                        tmatch = CLAUDE_IMPORT_RE.match(tline)
                        if tmatch and (target.parent / tmatch.group(1)).resolve() == path.resolve():
                            findings.append(Finding(
                                "error",
                                "guidance",
                                rel_posix,
                                line_no,
                                f"cyclic @import between {rel_posix} and {target.relative_to(root).as_posix()}",
                            ))
        elif sibling_agents.is_file():
            findings.append(Finding(
                "warning",
                "guidance",
                rel_posix,
                None,
                "same-directory AGENTS.md exists, but CLAUDE.md neither imports `@AGENTS.md` nor symlinks to it",
            ))

    return findings


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Audit project Markdown docs for broken links/anchors, stale tech paths, orphans, and CLAUDE.md references."
    )
    parser.add_argument(
        "root",
        nargs="?",
        type=Path,
        default=Path("."),
        help="target repository root (default: current directory)",
    )
    parser.add_argument(
        "--scope",
        action="append",
        default=[],
        metavar="PATH",
        help="restrict checks to one or more files/directories relative to root (skips global orphan check)",
    )
    parser.add_argument("--json", action="store_true", help="emit structured JSON report")
    parser.add_argument("--strict", action="store_true", help="exit with status 1 when warnings are present")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    root = args.root.resolve()
    if not root.is_dir():
        print(f"FAIL: directory does not exist: {root}", file=sys.stderr)
        return 2

    all_files = discover_files(root)
    scoped_files = filter_by_scope(root, all_files, args.scope)
    md_files = [p for p in scoped_files if is_markdown(p)]

    anchor_cache: dict[Path, set[str]] = {}
    link_findings, graph = audit_links_and_graph(root, md_files, anchor_cache)
    tech_findings = audit_tech_paths(root, md_files)
    guidance_findings = audit_guidance(root, scoped_files)
    orphan_findings = [] if args.scope else audit_orphans(root, md_files, graph)

    findings = link_findings + tech_findings + guidance_findings + orphan_findings
    errors = [f for f in findings if f.severity == "error"]
    warnings = [f for f in findings if f.severity == "warning"]

    if args.json:
        payload = {
            "root": str(root),
            "scannedMarkdownFiles": len(md_files),
            "scope": args.scope,
            "errorCount": len(errors),
            "warningCount": len(warnings),
            "findings": [asdict(f) for f in findings],
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        for item in findings:
            loc = f"{item.file}:{item.line}" if item.line is not None else item.file
            print(f"[{item.severity.upper()}][{item.category}] {loc}: {item.message}")
        summary = (
            f"Scanned {len(md_files)} Markdown files: "
            f"{len(errors)} error(s), {len(warnings)} warning(s)"
        )
        if args.scope:
            summary += " (global orphan check skipped due to --scope)"
        print(summary)

    if errors or (args.strict and warnings):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
