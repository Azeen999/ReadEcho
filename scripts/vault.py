#!/usr/bin/env python3
"""Helper utility for ReadEcho (读书虫 v1.1).

Manages the plain-text ReadingVault: resolves the vault path, initializes
directories, rebuilds _INDEX.md from books/*.md frontmatter (with 0-10 rating),
searches/filters across books, surfaces older books for recall, and renders
minimalist Style A bookplate cards (zero-dependency SVG + optional Pillow PNG).
"""

from __future__ import annotations

import argparse
import html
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

PASSING_RATING = 6.0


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


def _parse_rating(val: str) -> float | None:
    cleaned = _strip_quotes(val).strip()
    if not cleaned or cleaned.lower() in ("null", "~", "none", "-"):
        return None
    m = re.match(r"^(\d+(?:\.\d+)?)\s*(?:/\s*10)?$", cleaned)
    if not m:
        return None
    num = float(m.group(1))
    if 0.0 <= num <= 10.0:
        return round(num, 1)
    return None


def _format_rating(rating: float | None) -> str:
    if rating is None:
        return ""
    if rating.is_integer():
        return str(int(rating))
    return f"{rating:.1f}"


def _format_rating_cell(rating: float | None) -> str:
    if rating is None:
        return "-"
    num = _format_rating(rating)
    if rating < PASSING_RATING:
        return f"{num}/10 (未及格)"
    return f"{num}/10"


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
        "rating": None,
        "started_at": "",
        "finished_at": "",
        "last_updated": "",
        "themes": [],
        "aliases": [],
        "verdict": "",
        "hook": "",
        "card": "",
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
            if key == "rating":
                meta["rating"] = _parse_rating(val)
            elif val == "" and key in ("themes", "aliases"):
                meta[key] = []
                current_list_key = key
            elif val in ("null", "~", ""):
                meta[key] = ""
            elif key in ("themes", "aliases"):
                meta[key] = _parse_list(val)
            else:
                meta[key] = _strip_quotes(val)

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
        "| 书名 | 作者 | 状态 | 进度 | 评分 | 感悟数 | 主题标签 | 一句话记忆钩子 | 档案 |",
        "| :--- | :--- | :--- | :--- | :---: | :---: | :--- | :--- | :--- |",
    ])
    for b in books:
        title = _escape_cell(b.get("title", ""))
        author = _escape_cell(b.get("author", "")) or "-"
        status_code = b.get("status", "reading")
        status_str = STATUS_LABELS.get(status_code, status_code)
        progress = _escape_cell(b.get("progress", "")) or ("已读完" if status_code == "finished" else "-")
        rating_cell = _format_rating_cell(b.get("rating"))
        moments = str(b.get("moments_count", 0))
        themes = ", ".join(b.get("themes", [])) or "-"
        hook = _escape_cell(b.get("hook", "")) or "-"
        rel_link = f"[{b['file']}](./books/{b['file']})"
        lines.append(
            f"| 《{title}》 | {author} | {status_str} | {progress} | {rating_cell} | {moments} | {_escape_cell(themes)} | {hook} | {rel_link} |"
        )
    lines.append("")
    return "\n".join(lines)


def _char_width(ch: str) -> int:
    return 2 if ord(ch) > 127 else 1


_BREAK_AFTER = set("，。；！？、,;.!?")
_NO_START = set("，。；！？、,;.!?”》）】」』")


def _wrap_cjk(text: str, max_units: int, max_lines: int) -> list[str]:
    """Wrap mixed CJK/ASCII text cleanly, preferring natural punctuation breaks."""
    cleaned = re.sub(r"\s+", " ", (text or "").strip())
    if not cleaned:
        return []
    lines: list[str] = []
    cur: list[str] = []
    cur_w = 0
    for ch in cleaned:
        w = _char_width(ch)
        if cur_w + w > max_units and cur:
            if ch in _NO_START:
                cur.append(ch)
                lines.append("".join(cur).strip())
                cur = []
                cur_w = 0
                continue
            # Prefer breaking after the last natural punctuation if past 55% width
            split_idx = -1
            acc_w = 0
            for idx, c in enumerate(cur):
                acc_w += _char_width(c)
                if c in _BREAK_AFTER and acc_w >= max_units * 0.55:
                    split_idx = idx
            if split_idx != -1:
                lines.append("".join(cur[: split_idx + 1]).strip())
                rem = cur[split_idx + 1 :] + [ch]
                cur = rem
                cur_w = sum(_char_width(c) for c in cur)
            else:
                lines.append("".join(cur).strip())
                cur = [ch]
                cur_w = w
        else:
            cur.append(ch)
            cur_w += w
    if cur:
        lines.append("".join(cur).strip())

    if len(lines) > max_lines:
        lines = lines[:max_lines]
        last = lines[-1]
        if len(last) > 1:
            lines[-1] = last[:-1].rstrip() + "…"
    return lines


def _get_card_comment(book: dict, explicit_comment: str | None = None) -> str:
    if explicit_comment is not None:
        raw = explicit_comment.strip()
    else:
        raw = (book.get("verdict") or book.get("hook") or "").strip()
    if not raw:
        return ""
    if (raw[0] in '“"「『' and raw[-1] in '”"」』'):
        return raw
    return f"“{raw}”"


def _estimate_line_px(text: str, font_size: int, letter_spacing: float = 0.0) -> float:
    if not text:
        return 0.0
    width = sum(font_size if ord(ch) > 127 else font_size * 0.56 for ch in text)
    return width + max(len(text) - 1, 0) * letter_spacing


def _title_typography(title: str) -> tuple[int, float, int, int]:
    """Return (font_size, letter_spacing, max_units, line_height) adapted to title length."""
    units = sum(_char_width(ch) for ch in (title or "").strip())
    if units <= 8:
        return (44, 4.0, 16, 54)
    if units <= 14:
        return (38, 3.0, 18, 48)
    if units <= 20:
        return (32, 2.0, 22, 42)
    return (28, 1.5, 24, 38)


def _render_card_svg(book: dict, comment: str | None = None) -> str:
    """Render an ultra-compact editorial SVG card: adaptive tracked left title, right big score, softened left comment, bottom tags + date."""
    title = book.get("title", "未命名书籍")
    author = book.get("author", "")
    date_raw = book.get("finished_at") or book.get("last_updated") or datetime.now().strftime("%Y-%m-%d")
    date_str = date_raw.replace("-", ".")
    body_text = _get_card_comment(book, comment)
    tags = [f"#{t}" for t in (book.get("themes") or [])[:3]]
    tags_str = "   ".join(tags)

    rating = book.get("rating")
    rating_num = _format_rating(rating) if rating is not None else ""
    rating_color = "#9B4A42" if (rating is not None and rating < PASSING_RATING) else "#1E1D1B"

    title_size, title_ls, title_max_units, title_line_h = _title_typography(title)
    title_lines = _wrap_cjk(title, max_units=title_max_units, max_lines=2)
    body_lines = _wrap_cjk(body_text, max_units=52, max_lines=3)

    width = 680
    left_x = 48
    right_x = width - 48
    font_stack = "'PingFang SC', 'Hiragino Sans GB', 'Microsoft YaHei', 'Noto Sans CJK SC', 'Source Han Sans SC', sans-serif"
    serif_stack = "'Songti SC', 'Noto Serif SC', 'STSong', 'SimSun', Georgia, serif"

    # Left hero block (adaptive title + author)
    title_start_y = 112
    after_title_y = title_start_y + (len(title_lines) - 1) * title_line_h
    if author:
        author_y = after_title_y + 34
        hero_bottom_y = author_y
    else:
        author_y = None
        hero_bottom_y = after_title_y + 14

    # Right hero score optically aligned with title + author block
    score_y = max(hero_bottom_y + 2, 148)

    body_start_y = max(hero_bottom_y, score_y) + 46
    body_line_h = 33
    if body_lines:
        after_body_y = body_start_y + (len(body_lines) - 1) * body_line_h
    else:
        after_body_y = max(hero_bottom_y, score_y) + 8

    bottom_y = after_body_y + 38
    height = bottom_y + 48

    parts = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        f'  <rect width="{width}" height="{height}" fill="#FAF8F5"/>',
        f'  <rect x="20" y="20" width="{width - 40}" height="{height - 40}" rx="14" fill="none" stroke="#E8E2D9" stroke-width="1.8"/>',
        f'  <text x="{left_x}" y="54" font-family="{font_stack}" font-size="14" letter-spacing="3.5" fill="#A69F95">READECHO</text>',
    ]

    for idx, line in enumerate(title_lines):
        ty = title_start_y + idx * title_line_h
        parts.append(
            f'  <text x="{left_x}" y="{ty}" font-family="{serif_stack}" font-size="{title_size}" font-weight="600" letter-spacing="{title_ls}" fill="#1E1D1B">{html.escape(line)}</text>'
        )

    if author_y is not None:
        author_label = f"——{author}"
        title_max_px = max((_estimate_line_px(ln, title_size, title_ls) for ln in title_lines), default=0.0)
        author_px = _estimate_line_px(author_label, 19, 0.0)
        author_right_x = int(min(max(left_x + title_max_px, left_x + author_px), 425))
        parts.append(
            f'  <text x="{author_right_x}" y="{author_y}" text-anchor="end" font-family="{font_stack}" font-size="19" fill="#7A736A">{html.escape(author_label)}</text>'
        )

    if rating_num:
        parts.append(
            f'  <text x="{right_x}" y="{score_y}" text-anchor="end" font-family="{font_stack}">'
            f'<tspan font-size="92" font-weight="700" fill="{rating_color}">{html.escape(rating_num)}</tspan>'
            f'<tspan font-size="25" font-weight="400" fill="#9E978D" dx="6">/ 10</tspan>'
            f"</text>"
        )
    else:
        status_label = STATUS_LABELS.get(book.get("status", "reading"), "在读")
        parts.append(
            f'  <text x="{right_x}" y="{score_y - 12}" text-anchor="end" font-family="{serif_stack}" font-size="40" font-weight="600" fill="#6E685F">{html.escape(status_label)}</text>'
        )

    for idx, line in enumerate(body_lines):
        by = body_start_y + idx * body_line_h
        parts.append(
            f'  <text x="{left_x}" y="{by}" font-family="{font_stack}" font-size="21" fill="#6E6962">{html.escape(line)}</text>'
        )

    if tags_str:
        parts.append(
            f'  <text x="{left_x}" y="{bottom_y}" font-family="{font_stack}" font-size="17" fill="#9E978D">{html.escape(tags_str)}</text>'
        )
    parts.append(
        f'  <text x="{right_x}" y="{bottom_y}" text-anchor="end" font-family="{font_stack}" font-size="16" letter-spacing="1" fill="#9E978D">{html.escape(date_str)}</text>'
    )

    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def _find_cjk_font() -> str | None:
    candidates = [
        r"C:\Windows\Fonts\msyh.ttc",
        r"C:\Windows\Fonts\simhei.ttf",
        r"C:\Windows\Fonts\simsun.ttc",
        r"C:\Windows\Fonts\Deng.ttf",
        "/System/Library/Fonts/PingFang.ttc",
        "/System/Library/Fonts/STHeiti Medium.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
    ]
    for path in candidates:
        if Path(path).is_file():
            return path
    return None


def _render_card_png(book: dict, out_path: Path, comment: str | None = None) -> bool:
    """Render an ultra-compact editorial PNG card using optional Pillow."""
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        return False

    font_path = _find_cjk_font()

    def load_font(size: int):
        if font_path:
            try:
                return ImageFont.truetype(font_path, size=size)
            except OSError:
                pass
        return ImageFont.load_default()

    title = book.get("title", "未命名书籍")
    author = book.get("author", "")
    date_raw = book.get("finished_at") or book.get("last_updated") or datetime.now().strftime("%Y-%m-%d")
    date_str = date_raw.replace("-", ".")
    body_text = _get_card_comment(book, comment)
    tags_str = "   ".join([f"#{t}" for t in (book.get("themes") or [])[:3]])

    rating = book.get("rating")
    rating_num = _format_rating(rating) if rating is not None else ""
    rating_color = "#9B4A42" if (rating is not None and rating < PASSING_RATING) else "#1E1D1B"

    title_size, title_ls, title_max_units, title_line_h = _title_typography(title)
    title_lines = _wrap_cjk(title, max_units=title_max_units, max_lines=2)
    body_lines = _wrap_cjk(body_text, max_units=52, max_lines=3)

    width = 680
    left_x = 48
    right_x = width - 48
    title_start_y = 78
    after_title_y = title_start_y + len(title_lines) * title_line_h
    author_y = after_title_y + 2 if author else None
    hero_bottom_y = (author_y + 28) if author_y is not None else (after_title_y + 14)
    body_start_y = max(hero_bottom_y, 166) + 22
    body_line_h = 33
    after_body_y = (body_start_y + len(body_lines) * body_line_h) if body_lines else (max(hero_bottom_y, 166) + 8)
    bottom_y = after_body_y + 16
    height = bottom_y + 56

    img = Image.new("RGB", (width, height), "#FAF8F5")
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle([(20, 20), (width - 20, height - 20)], radius=14, outline="#E8E2D9", width=2)

    f_meta = load_font(14)
    f_title = load_font(title_size)
    f_author = load_font(19)
    f_score_num = load_font(88)
    f_score_den = load_font(25)
    f_body = load_font(21)
    f_tags = load_font(17)
    f_date = load_font(16)

    def draw_tracked(x_pos: int, y_pos: int, text: str, font, fill: str, spacing: float):
        cx = float(x_pos)
        for ch in text:
            draw.text((int(cx), y_pos), ch, font=font, fill=fill)
            cb = draw.textbbox((0, 0), ch, font=font)
            cx += (cb[2] - cb[0]) + spacing

    draw.text((left_x, 38), "READECHO", font=f_meta, fill="#A69F95")

    for idx, line in enumerate(title_lines):
        draw_tracked(left_x, title_start_y + idx * title_line_h, line, f_title, "#1E1D1B", title_ls)

    if author_y is not None:
        author_label = f"——{author}"
        title_max_px = 0.0
        for ln in title_lines:
            lw = sum((draw.textbbox((0, 0), ch, font=f_title)[2] - draw.textbbox((0, 0), ch, font=f_title)[0]) for ch in ln)
            lw += max(len(ln) - 1, 0) * title_ls
            title_max_px = max(title_max_px, lw)
        a_bbox = draw.textbbox((0, 0), author_label, font=f_author)
        aw = a_bbox[2] - a_bbox[0]
        author_right_x = int(min(max(left_x + title_max_px, left_x + aw), 425))
        draw.text((author_right_x - aw, author_y), author_label, font=f_author, fill="#7A736A")

    if rating_num:
        den_text = "/ 10"
        n_bbox = draw.textbbox((0, 0), rating_num, font=f_score_num)
        den_bbox = draw.textbbox((0, 0), den_text, font=f_score_den)
        nw, nh = n_bbox[2] - n_bbox[0], n_bbox[3] - n_bbox[1]
        dw, dh = den_bbox[2] - den_bbox[0], den_bbox[3] - den_bbox[1]
        gap = 8
        score_top_y = max(68, body_start_y - 24 - nh)
        draw.text((right_x - dw, score_top_y + nh - dh + 4), den_text, font=f_score_den, fill="#9E978D")
        draw.text((right_x - dw - gap - nw, score_top_y), rating_num, font=f_score_num, fill=rating_color)
    else:
        status_label = STATUS_LABELS.get(book.get("status", "reading"), "在读")
        f_st = load_font(38)
        st_bbox = draw.textbbox((0, 0), status_label, font=f_st)
        draw.text((right_x - (st_bbox[2] - st_bbox[0]), 94), status_label, font=f_st, fill="#6E685F")

    for idx, line in enumerate(body_lines):
        draw.text((left_x, body_start_y + idx * body_line_h), line, font=f_body, fill="#6E6962")

    if tags_str:
        draw.text((left_x, bottom_y), tags_str, font=f_tags, fill="#9E978D")
    d_bbox = draw.textbbox((0, 0), date_str, font=f_date)
    draw.text((right_x - (d_bbox[2] - d_bbox[0]), bottom_y + 1), date_str, font=f_date, fill="#9E978D")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, format="PNG")
    return True


def _find_book(books: list[dict], target: str) -> dict | None:
    needle = target.strip().lower().removesuffix(".md")
    for b in books:
        stem = Path(b["file"]).stem.lower()
        title = (b.get("title") or "").lower()
        aliases = [a.lower() for a in (b.get("aliases") or [])]
        if needle in (stem, title) or needle in aliases:
            return b
    for b in books:
        if needle in (b.get("title") or "").lower() or needle in b["file"].lower():
            return b
    return None


def cmd_path(args: argparse.Namespace) -> int:
    vault = resolve_vault_path(args.vault)
    print(str(vault))
    return 0


def cmd_init(args: argparse.Namespace) -> int:
    vault = resolve_vault_path(args.vault)
    (vault / "books").mkdir(parents=True, exist_ok=True)
    (vault / "cards").mkdir(parents=True, exist_ok=True)

    index_file = vault / "_INDEX.md"
    if not index_file.exists():
        index_file.write_text(build_index_markdown(load_books(vault)), encoding="utf-8")

    readme_file = vault / "README.md"
    if not readme_file.exists():
        readme_file.write_text(
            "# ReadingVault（个人阅读记忆文本库）\n\n"
            "这是一个纯文本、跨助手通用的个人读书记忆仓库（ReadEcho v1.1）。\n\n"
            "- `_INDEX.md`：全部书目的轻量索引（含 0–10 评分、进度与记忆钩子）。\n"
            "- `books/*.md`：每本书独立的记忆档案，包含读中碎片时间线、读后记忆骨架与核心感悟。\n"
            "- `cards/`：按需生成的极简藏书票纪念卡（SVG / PNG，默认不含私人评语）。\n",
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
        rating = b.get("rating")
        if args.min_rating is not None and (rating is None or rating < args.min_rating):
            continue
        if args.max_rating is not None and (rating is None or rating > args.max_rating):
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
        rating_cell = _format_rating_cell(b.get("rating"))
        rating_badge = f" | 评分: {rating_cell}" if rating_cell != "-" else ""
        themes = ", ".join(b.get("themes", []))
        print(f"《{b['title']}》 [{status_str}{rating_badge}] ({b['file']})")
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
    if args.min_rating is not None:
        books = [b for b in books if b.get("rating") is not None and b["rating"] >= args.min_rating]
    if not books:
        print("No books eligible for recall yet.")
        return 0

    sample_n = min(args.count, len(books))
    chosen = random.sample(books, sample_n)
    for b in chosen:
        p = Path(b["path"])
        text = p.read_text(encoding="utf-8-sig")
        quotes = re.findall(r"-\s+\*\*当时感悟\*\*[:：]\s*(.+)", text)
        rating_cell = _format_rating_cell(b.get("rating"))
        print(f"《{b['title']}》 ({b['file']})")
        print(
            f"  状态: {STATUS_LABELS.get(b.get('status', ''), b.get('status', ''))}"
            f" | 评分: {rating_cell}"
            f" | 最后更新: {b.get('last_updated') or '未知'}"
        )
        if b.get("hook"):
            print(f"  记忆钩子: {b['hook']}")
        if quotes:
            print(f"  当年感悟片段: {random.choice(quotes)}")
    return 0


def cmd_card(args: argparse.Namespace) -> int:
    vault = resolve_vault_path(args.vault)
    books = load_books(vault)
    book = _find_book(books, args.book)
    if not book:
        print(f"Book not found: {args.book}", file=sys.stderr)
        return 1

    stem = Path(book["file"]).stem
    cards_dir = vault / "cards"
    cards_dir.mkdir(parents=True, exist_ok=True)

    comment_override = args.comment if args.comment is not None else args.quote
    fmt = args.format
    if fmt == "png":
        out_path = Path(args.out).resolve() if args.out else (cards_dir / f"{stem}.png")
        if _render_card_png(book, out_path, comment=comment_override):
            print(f"Generated PNG card: {out_path}")
            return 0
        print("Pillow is not installed; install with `pip install pillow` or use `--format svg`.", file=sys.stderr)
        return 1

    if fmt == "auto":
        png_path = Path(args.out).resolve() if (args.out and args.out.lower().endswith(".png")) else (cards_dir / f"{stem}.png")
        if _render_card_png(book, png_path, comment=comment_override):
            print(f"Generated PNG card: {png_path}")
            return 0

    svg_path = Path(args.out).resolve() if (args.out and args.out.lower().endswith(".svg")) else (cards_dir / f"{stem}.svg")
    svg_path.parent.mkdir(parents=True, exist_ok=True)
    svg_path.write_text(_render_card_svg(book, comment=comment_override), encoding="utf-8")
    print(f"Generated SVG card: {svg_path}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="ReadEcho v1.1 plain-text ReadingVault helper")
    parser.add_argument("--vault", help="Explicit ReadingVault directory path")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("path", help="Print resolved ReadingVault path")
    sub.add_parser("init", help="Initialize ReadingVault structure")
    sub.add_parser("sync", help="Rebuild _INDEX.md from books/*.md")

    p_search = sub.add_parser("search", help="Search books by keyword, status, or rating")
    p_search.add_argument("query", nargs="?", default="", help="Search keyword")
    p_search.add_argument("--status", choices=["reading", "finished", "paused"], help="Filter by status")
    p_search.add_argument("--min-rating", type=float, help="Minimum rating (0-10)")
    p_search.add_argument("--max-rating", type=float, help="Maximum rating (0-10)")

    p_recall = sub.add_parser("recall", help="Pick book(s) for memory recall")
    p_recall.add_argument("--status", default="finished", choices=["finished", "reading", "paused", "all"])
    p_recall.add_argument("--min-rating", type=float, help="Minimum rating (0-10)")
    p_recall.add_argument("--count", type=int, default=1)

    p_card = sub.add_parser("card", help="Generate compact score-first book share card")
    p_card.add_argument("book", help="Book title, filename, or alias")
    p_card.add_argument("--format", default="auto", choices=["auto", "svg", "png"])
    p_card.add_argument("--comment", help="Optional short remark to display below the score")
    p_card.add_argument("--quote", help="Alias for --comment")
    p_card.add_argument("--out", help="Optional explicit output file path")

    args = parser.parse_args()
    handlers = {
        "path": cmd_path,
        "init": cmd_init,
        "sync": cmd_sync,
        "search": cmd_search,
        "recall": cmd_recall,
        "card": cmd_card,
    }
    return handlers[args.command](args)


if __name__ == "__main__":
    raise SystemExit(main())
