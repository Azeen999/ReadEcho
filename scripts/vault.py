#!/usr/bin/env python3
"""Helper utility for the reading-memory skill.

Manages the plain-text ReadingVault: resolves the vault path, initializes
directories, rebuilds _INDEX.md from books/*.md frontmatter, searches across
books, and surfaces older books for memory recall.
"""

from __future__ import annotations

import argparse
import json
import os
import random
import re
import sys
from datetime import datetime
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

SKILL_DIR = Path(__file__).resolve().parent.parent
CONFIG_FILE = SKILL_DIR / "resources" / "vault-config.json"
DEFAULT_FALLBACK_VAULT = Path.home() / "ReadingVault"

STATUS_LABELS = {
    "reading": "在读",
    "finished": "已读完",
    "paused": "暂搁",
}


def resolve_vault_path(explicit_vault: str | None = None) -> Path:
    """Resolve the ReadingVault path using workspace, env, config, or fallback."""
    if explicit_vault:
        return Path(explicit_vault).expanduser().resolve()

    cwd = Path.cwd()
    if (cwd / "_INDEX.md").is_file() and (cwd / "books").is_dir():
        return cwd
    if (cwd / "ReadingVault" / "_INDEX.md").is_file():
        return cwd / "ReadingVault"

    env_path = os.environ.get("READING_VAULT_PATH")
    if env_path:
        return Path(env_path).expanduser().resolve()

    if CONFIG_FILE.is_file():
        try:
            data = json.loads(CONFIG_FILE.read_text(encoding="utf-8-sig"))
            cfg_path = data.get("vault_path")
            if cfg_path:
                return Path(cfg_path).expanduser().resolve()
        except (OSError, json.JSONDecodeError):
            pass

    return DEFAULT_FALLBACK_VAULT


def _strip_quotes(val: str) -> str:
    val = val.strip()
    if len(val) >= 2 and (
        (val[0] == '"' and val[-1] == '"') or (val[0] == "'" and val[-1] == "'")
    ):
        return val[1:-1]
    return val


def _parse_list(val: str) -> list[str]:
    val = val.strip()
    if not (val.startswith("[") and val.endswith("]")):
        return [_strip_quotes(val)] if val else []
    inner = val[1:-1].strip()
    if not inner:
        return []
    return [_strip_quotes(item) for item in re.split(r"[,，]", inner) if _strip_quotes(item)]


def parse_book_file(md_path: Path) -> dict:
    """Parse YAML-style frontmatter and basic stats from a book Markdown file."""
    text = md_path.read_text(encoding="utf-8-sig")
    meta: dict = {
        "file": md_path.name,
        "path": str(md_path),
        "title": md_path.stem,
        "author": "",
        "category": "other",
        "status": "reading",
        "progress": "",
        "started_at": "",
        "finished_at": "",
        "last_updated": "",
        "themes": [],
        "aliases": [],
        "hook": "",
        "moments_count": 0,
    }

    fm_match = re.match(r"^---\s*\r?\n(.*?)\r?\n---\s*(?:\r?\n|$)", text, re.DOTALL)
    body = text
    if fm_match:
        fm_block = fm_match.group(1)
        body = text[fm_match.end() :]
        current_list_key: str | None = None
        for raw_line in fm_block.splitlines():
            stripped = raw_line.strip()
            if not stripped or stripped.startswith("#"):
                continue
            if current_list_key and stripped.startswith("- "):
                item = _strip_quotes(stripped[2:])
                if item:
                    meta[current_list_key].append(item)
                continue
            current_list_key = None
            if ":" not in stripped:
                continue
            key, raw_val = stripped.split(":", 1)
            key = key.strip()
            val = raw_val.strip()
            if val == "" and key in ("themes", "aliases"):
                meta[key] = []
                current_list_key = key
            elif val in ("null", "~", ""):
                meta[key] = ""
            elif key in ("themes", "aliases"):
                meta[key] = _parse_list(val)
            else:
                meta[key] = _strip_quotes(val)

    # Count timestamped mid-book entries (### YYYY-MM-DD ...)
    meta["moments_count"] = len(re.findall(r"^###\s+\d{4}-\d{2}-\d{2}", body, re.MULTILINE))
    return meta


def load_books(vault: Path) -> list[dict]:
    """Load and parse all Markdown files in vault/books/."""
    books_dir = vault / "books"
    if not books_dir.is_dir():
        return []
    books = [parse_book_file(p) for p in sorted(books_dir.glob("*.md"))]
    books.sort(key=lambda b: (b.get("last_updated") or "", b.get("title") or ""), reverse=True)
    return books


def _escape_cell(text: str) -> str:
    return (text or "").replace("|", "\\|").replace("\n", " ").strip()


def build_index_markdown(books: list[dict]) -> str:
    """Render _INDEX.md content from parsed book metadata."""
    counts = {"reading": 0, "finished": 0, "paused": 0}
    for b in books:
        st = b.get("status", "reading")
        counts[st] = counts.get(st, 0) + 1

    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
    lines = [
        "# 个人阅读记忆索引 (`_INDEX.md`)",
        "",
        f"> 总计 **{len(books)}** 本：在读 **{counts['reading']}** 本 · 已读完 **{counts['finished']}** 本 · 暂搁 **{counts['paused']}** 本（最后同步：{now_str}）",
        "",
    ]

    if not books:
        lines.extend([
            "目前书库还是空的。只要在对话中提到你正在看的一本书或一段感悟，就会自动在这里建档。",
            "",
        ])
        return "\n".join(lines)

    lines.extend([
        "| 书名 | 作者 | 状态 | 进度 | 感悟数 | 主题标签 | 一句话记忆钩子 | 档案 |",
        "| :--- | :--- | :--- | :--- | :---: | :--- | :--- | :--- |",
    ])
    for b in books:
        title = _escape_cell(b.get("title", ""))
        author = _escape_cell(b.get("author", "")) or "-"
        status_code = b.get("status", "reading")
        status_str = STATUS_LABELS.get(status_code, status_code)
        progress = _escape_cell(b.get("progress", "")) or ("已读完" if status_code == "finished" else "-")
        moments = str(b.get("moments_count", 0))
        themes = ", ".join(b.get("themes", [])) or "-"
        hook = _escape_cell(b.get("hook", "")) or "-"
        rel_link = f"[{b['file']}](./books/{b['file']})"
        lines.append(
            f"| 《{title}》 | {author} | {status_str} | {progress} | {moments} | {_escape_cell(themes)} | {hook} | {rel_link} |"
        )
    lines.append("")
    return "\n".join(lines)


def cmd_path(args: argparse.Namespace) -> int:
    vault = resolve_vault_path(args.vault)
    print(str(vault))
    return 0


def cmd_init(args: argparse.Namespace) -> int:
    vault = resolve_vault_path(args.vault)
    books_dir = vault / "books"
    books_dir.mkdir(parents=True, exist_ok=True)

    index_file = vault / "_INDEX.md"
    if not index_file.exists():
        index_file.write_text(build_index_markdown(load_books(vault)), encoding="utf-8")

    readme_file = vault / "README.md"
    if not readme_file.exists():
        readme_file.write_text(
            "# ReadingVault（个人阅读记忆文本库）\n\n"
            "这是一个纯文本、跨助手通用的个人读书记忆仓库。\n\n"
            "- `_INDEX.md`：全部书目的轻量索引，方便人眼浏览与 AI 快速检索。\n"
            "- `books/*.md`：每本书独立的记忆档案，包含读中碎片时间线、读后 30 秒防忘速览与核心感悟。\n",
            encoding="utf-8",
        )

    print(f"Initialized ReadingVault at: {vault}")
    return 0


def cmd_sync(args: argparse.Namespace) -> int:
    vault = resolve_vault_path(args.vault)
    if not (vault / "books").is_dir():
        (vault / "books").mkdir(parents=True, exist_ok=True)
    books = load_books(vault)
    index_path = vault / "_INDEX.md"
    index_path.write_text(build_index_markdown(books), encoding="utf-8")
    print(f"Synced {len(books)} book(s) into {index_path}")
    return 0


def cmd_search(args: argparse.Namespace) -> int:
    vault = resolve_vault_path(args.vault)
    books = load_books(vault)
    query = (args.query or "").strip().lower()
    status_filter = args.status

    matches = []
    for b in books:
        if status_filter and b.get("status") != status_filter:
            continue
        p = Path(b["path"])
        content = p.read_text(encoding="utf-8-sig")
        if not query:
            matches.append((b, []))
            continue
        hit_lines = []
        for idx, line in enumerate(content.splitlines(), start=1):
            if query in line.lower():
                hit_lines.append((idx, line.strip()))
        if hit_lines:
            matches.append((b, hit_lines[:5]))

    if not matches:
        print("No matching books found.")
        return 0

    for b, snippets in matches:
        status_str = STATUS_LABELS.get(b.get("status", ""), b.get("status", ""))
        themes = ", ".join(b.get("themes", []))
        print(f"《{b['title']}》 [{status_str}] ({b['file']})")
        if b.get("hook"):
            print(f"  记忆钩子: {b['hook']}")
        if themes:
            print(f"  主题: {themes}")
        for ln, text in snippets:
            print(f"  L{ln}: {text[:120]}")
    return 0


def cmd_recall(args: argparse.Namespace) -> int:
    vault = resolve_vault_path(args.vault)
    books = load_books(vault)
    if args.status != "all":
        books = [b for b in books if b.get("status") == args.status]
    if not books:
        print("No books eligible for recall yet.")
        return 0

    sample_n = min(args.count, len(books))
    chosen = random.sample(books, sample_n)
    for b in chosen:
        p = Path(b["path"])
        text = p.read_text(encoding="utf-8-sig")
        quotes = re.findall(r"-\s+\*\*当时感悟\*\*[:：]\s*(.+)", text)
        print(f"《{b['title']}》 ({b['file']})")
        print(f"  状态: {STATUS_LABELS.get(b.get('status', ''), b.get('status', ''))} | 最后更新: {b.get('last_updated') or '未知'}")
        if b.get("hook"):
            print(f"  记忆钩子: {b['hook']}")
        if quotes:
            print(f"  当年感悟片段: {random.choice(quotes)}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="ReadingVault plain-text helper")
    parser.add_argument("--vault", help="Explicit ReadingVault directory path")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("path", help="Print resolved ReadingVault path")
    sub.add_parser("init", help="Initialize ReadingVault structure")
    sub.add_parser("sync", help="Rebuild _INDEX.md from books/*.md")

    p_search = sub.add_parser("search", help="Search books by keyword/theme")
    p_search.add_argument("query", nargs="?", default="", help="Search keyword")
    p_search.add_argument("--status", choices=["reading", "finished", "paused"], help="Filter by status")

    p_recall = sub.add_parser("recall", help="Pick book(s) for memory recall")
    p_recall.add_argument("--status", default="finished", choices=["finished", "reading", "paused", "all"])
    p_recall.add_argument("--count", type=int, default=1)

    args = parser.parse_args()
    handlers = {
        "path": cmd_path,
        "init": cmd_init,
        "sync": cmd_sync,
        "search": cmd_search,
        "recall": cmd_recall,
    }
    return handlers[args.command](args)


if __name__ == "__main__":
    raise SystemExit(main())
