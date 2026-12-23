---
name: readecho
version: 1.1.0
description: >-
  Personal reading companion and long-term book memory vault stored in plain text
  (读书虫 ReadEcho v1.1). Use when the user wants to quickly log mid-book quotes,
  voice thoughts, or page photos while reading (strictly spoiler-free), get a
  spoiler-free recap of where they left off, have a book-shape-aware guided
  post-reading review with 0-10 scoring and optional minimalist bookplate card,
  merge cross-device reading notes, or search and revisit past books later.
  触发场景：读书记录、看书感悟、读书笔记、读完复盘、给书打分、生成读书卡片、前情提要、回忆以前看过的书。
---

# ReadEcho · 读书虫 (`readecho` v1.1)

Help the user capture authentic moments while reading, re-illuminate the full book after finishing to co-author lasting memories and a 0–10 rating, optionally save a minimalist bookplate card, and retrieve past books across PC and mobile assistants — all stored in portable plain-text Markdown.

## Core Principles

1. **Two Distinct Rhythms**:
   - **Before finishing (`status: reading` / `paused`) -> Fast, low-friction archiving.** Reply concisely (1–3 sentences). Capture raw voice/thoughts cleanly without interrupting flow.
   - **After finishing (`status: finished`) -> Memory scaffolding first, then guided reflection.** Because reading spans weeks, first lay out a brief bird's-eye refresher matched to the book's structure so earlier chapters come back to mind, then chat 2–3 turns, score 0–10, and crystallize the permanent record.
2. **Preserve the User's Authentic Voice**: Keep the user's real phrasing verbatim (for voice-to-text transcripts, only add punctuation/paragraphs — never turn personal feelings into stiff essay prose).
3. **Strict Anti-Spoiler Guardrail**: While `status` is `reading` or `paused`, **never** reveal, hint at, or confirm unread plot twists, character fates, or endings beyond `progress`.
4. **Cross-Device Plain-Text First (No Hard Script Dependency)**: Every book lives in `books/<书名>.md`, indexed by `_INDEX.md`, with optional minimalist cards in `cards/`. `scripts/vault.py` is an **optional desktop accelerator**; on mobile or script-free agents (e.g., Muse), perform every read/write/sync/SVG card step directly without requiring Python.

---

## Cross-Device Storage Adaptation

Before reading or writing, detect what storage capability the current environment supports (full protocol in [storage-adapters.md](./references/storage-adapters.md)):

1. **Local / Synced Folder (Desktop or Obsidian/OneDrive/iCloud)**: Check workspace `./_INDEX.md` + `./books/`, `./ReadingVault/`, `READING_VAULT_PATH`, [vault-config.json](./resources/vault-config.json), or fallback `~/ReadingVault`.
2. **Cloud Single Source of Truth (Mobile + PC seamless)**: If connected to a user-owned private GitHub repo, Google Drive, or Notion connector, read/write the exact same `_INDEX.md` and `books/<书名>.md` files there.
3. **Agent Cloud Workspace / Memory + Merge (e.g., standalone Muse VM)**: Persist in the assistant's workspace using the exact same Markdown structure, and support exporting a standard merge bundle whenever the user wants to sync back to their main vault.
4. **Zero-Tool Chat Fallback**: If the current mobile app has no file or connector write access, never error out — output a ready-to-copy standard Markdown block so the user can save it to Notes/Obsidian and merge later.

Optional desktop CLI helper (`scripts/vault.py`):
- `python "<SKILL_DIR>/scripts/vault.py" path` / `init` / `sync`
- `python "<SKILL_DIR>/scripts/vault.py" search "<关键词>" [--min-rating 8] [--max-rating 5.9]`
- `python "<SKILL_DIR>/scripts/vault.py" recall [--status finished] [--min-rating 7]`
- `python "<SKILL_DIR>/scripts/vault.py" card "<书名>" [--format auto|svg|png]`

---

## Workflows

### 1. Mid-Book Quick Archive (`status: reading` / `paused`)

**When**: User shares a quote, plot reaction, voice ramble, or book-page photo for an unfinished book.

**Steps**:
1. Check `_INDEX.md` (or `vault.py search`) with fuzzy/alias matching so duplicates are not created.
2. If new, create `books/<书名>.md` from [book-template.md](./references/book-template.md) with `status: reading` and `rating: null`. Silently fill confident metadata (`author`, `category`); leave uncertain fields blank.
3. Append a timestamped entry under `## 三、 阅读途中的瞬间`:
   - For **book-page photos**: extract the referenced passage into `触发点`.
   - For **voice transcripts**: tidy punctuation only; keep authentic phrasing intact in `当时感悟`.
4. Update `progress`, `last_updated`, and `themes` in frontmatter, then sync `_INDEX.md`.
5. **Reply in 1–3 sentences**: confirm archived book + progress, briefly echo their feeling, and **stop** (no interrogation, no spoilers).

---

### 2. Spoiler-Free Recap (断点前情提要)

**When**: User paused a book and forgot earlier characters or events.

**Steps**:
1. Read `books/<书名>.md`, checking `progress` and `## 三、 阅读途中的瞬间`.
2. Recap key characters and plot **strictly up to `progress`** and remind them of 1–2 past reactions they logged.

---

### 3. Guided Post-Reading Review, Scoring & Card (读完引导复盘、评分与存图)

**When**: User finishes a book (`看完了` / `读完了` / `刚合上书`).

**Steps**:
1. Load [interview-guide.md](./references/interview-guide.md) and read the full `books/<书名>.md` (or create it if no mid-book notes exist).
2. **Step A — Tone-Matched Opening + Book-Shape Scaffolding**:
   - Identify the book's structural archetype (section/argument book, linear story, ensemble/industry chronicle, essay/short-story collection, or biography) and emotional tone.
   - Lay out a crisp 100–150 character bird's-eye refresher of the book's structure or arc, weaving in any earlier mid-book notes so earlier chapters snap back into focus.
   - **Anti-hallucination guardrail**: Never fabricate chapters or plot points for obscure/new books; silently search if web access exists, or transparently invite the user to sketch the main threads from their own notes.
3. **Step B — Structure-Anchored Chat (2–3 turns) + 0–10 Rating**:
   - Ask 1–2 concrete, easy-to-answer questions anchored to the structure/arc just laid out.
   - Near wrap-up, naturally ask for a **0–10 rating** (`6` 分及格，整数或一位小数均可，如 `7.5`、`8.5`) and a brief reason.
4. **Step C — Co-Authored Crystallization**:
   - Present a concise draft of the finalized memory skeleton, rating + rationale, personal verdict, and one-line `hook` for quick confirmation, then write into `books/<书名>.md`:
     - `## 一、 记忆骨架（防忘速览）`: 200–350 Chinese chars (mirror core sections for section-based books; plot arc + character map for narrative books).
     - `## 二、 读后沉淀（记忆锚点）`: `个人评分` (`X / 10`，注明及格/未及格) + 打分理由 + 一句话总评 + 一年后锚点。
     - Frontmatter: `status: finished`, `progress: "已读完"`, `rating: <score>`, `finished_at`, `last_updated`, `themes`, `hook`.
   - Sync `_INDEX.md`.
5. **Step D — Ultra-Restrained Recommendation Gate (默认静默)**:
   - **Silent by default.** Never recommend similar books by generic tags, never recommend after heavy/draining theory or trauma books (e.g., 《性学三论》), and never recommend for failing scores (`< 6`).
   - Only lightly mention 1–2 books if **all three** hold: user is visibly enthusiastic (`意犹未尽`), the book is not high-drain heavy theory, AND there is a **direct organic bridge** (e.g., a book explicitly mentioned/cited inside the book just read, or a direct companion work). Always exclude books already in `_INDEX.md`.
   - If the user explicitly asks for recommendations anytime, respond thoughtfully.
6. **Step E — Optional Compact Share Card (按需极简分享卡)**:
   - Only when asked (or after a gentle one-line offer on completion), generate a **compact, score-first share card** (`cards/<书名>.png` via `vault.py card` if Pillow is available, otherwise zero-dependency `cards/<书名>.svg`) with tight dynamic height (no huge empty whitespace).
   - **Layout priority (ultra-compact share card)**: top-left `READECHO`; main row with **left-aligned adaptive-size tracked title & author** paired against a **large right-aligned 0–10 rating**; no heavy divider line; **softened left-aligned short remark (`verdict`, or `hook` fallback)**; bottom row with **left-aligned tags and right-aligned date**.

---

### 4. Recall & Cross-Device Merge (跨时间调用与跨端合并)

**When**: User searches past books (by topic, mood, rating e.g. `8分以上` / `不及格`, or half-remembered plot), wants a memory refresher, or pastes notes exported from another device/app.

**Steps**:
1. **Recall**: Scan `_INDEX.md` first (or run `vault.py search` / `vault.py recall`), then load matching `books/*.md`. For memory refreshers, optionally cue with the `hook` or an old mid-book quote before revealing `记忆骨架`.
2. **Cross-Device Merge**: When the user pastes a mobile export bundle or raw highlights/notes, match target book(s) in `_INDEX.md`, deduplicate entries by date + content, append cleanly to `## 三、 阅读途中的瞬间`, and sync `_INDEX.md`.
