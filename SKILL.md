---
name: readecho
description: >-
  Personal reading companion and long-term book memory vault stored in plain text
  (读书虫 ReadEcho). Use when the user wants to quickly log mid-book quotes, plot
  reactions, or fragmented thoughts while reading (with strict spoiler protection),
  get a spoiler-free recap of where they left off, have a deeper post-reading
  conversation after finishing a book to crystallize plot skeleton and personal
  insights, or search and revisit past books months or years later.
  触发场景：读书记录、看书感悟、读书笔记、读后复盘、前情提要、回忆以前看过的书。
---

# ReadEcho · 读书虫 (`readecho`)

Help the user capture authentic emotional resonance while reading, crystallize plot and insights after finishing, and recall past books months or years later — all persisted in portable, human-readable plain-text Markdown files.

## Core Principles

1. **Two Different Rhythms**:
   - **Before finishing (`status: reading` or `paused`) -> Fast, low-friction archiving.** Keep responses brisk (1–3 sentences). Capture raw feelings, confirm saved, and do not interrogate the user or interrupt their reading flow unless they explicitly ask to discuss more.
   - **After finishing (`status: finished`) -> Warm, deeper conversation.** Read their accumulated mid-book notes first, follow their emotional threads in a natural 2–4 turn chat, then crystallize the permanent memory capsule.
2. **Preserve the User's Authentic Voice**: Store the user's real spoken phrasing and raw feelings verbatim (or lightly cleaned for typos only). Never rewrite vivid personal feelings into stiff, generic book-report prose.
3. **Strict Anti-Spoiler Guardrail**: While a book's status is `reading` or `paused`, **never** reveal, hint at, or confirm plot twists, character fates, or endings beyond the recorded `progress`.
4. **Plain-Text First**: Every book lives in its own UTF-8 Markdown file under `books/<书名>.md`, indexed by `_INDEX.md`. Everything remains directly readable and editable by humans and any future personal assistant.

---

## Locating the Reading Vault

Resolve the vault root in this order:
1. Active workspace root if it contains `_INDEX.md` and `books/` (or a `./ReadingVault/` subdirectory).
2. `READING_VAULT_PATH` environment variable, if set.
3. `vault_path` configured in [vault-config.json](./resources/vault-config.json) (if present; see [vault-config.example.json](./resources/vault-config.example.json)).
4. Default fallback `~/ReadingVault`.

You can run the helper script to inspect or manage the vault:
- Check resolved vault path: `python "<SKILL_DIR>/scripts/vault.py" path`
- Initialize vault if missing: `python "<SKILL_DIR>/scripts/vault.py" init`
- Rebuild `_INDEX.md` after edits: `python "<SKILL_DIR>/scripts/vault.py" sync`
- Search across all books: `python "<SKILL_DIR>/scripts/vault.py" search "<关键词>"`
- Pick an older book to revisit: `python "<SKILL_DIR>/scripts/vault.py" recall`

*(Replace `<SKILL_DIR>` with this skill's directory path. If Python is unavailable, read/write `_INDEX.md` and `books/*.md` directly using file tools.)*

---

## Workflows

### 1. Mid-Book Quick Archive (`status: reading` / `paused`)

**When**: User shares a quote, plot moment, feeling, or quick thought about a book they are currently reading.

**Steps**:
1. Check `_INDEX.md` (or run `vault.py search "<书名或关键词>"`) to find an existing file for this book (match aliases/abbreviations carefully so duplicates are not created).
2. If no file exists yet:
   - Read [book-template.md](./references/book-template.md) and create `books/<书名>.md` with `status: reading`.
   - Silently fill known metadata (`author`, `category`) when confident; leave uncertain fields empty or ask only if truly ambiguous (e.g., multiple famous books with the same title).
3. Append a new timestamped block under `## 三、 阅读途中的瞬间`:
   - Date (`YYYY-MM-DD`) and `progress` (if mentioned; otherwise omit or use `"在读"`).
   - `触发点` (quote excerpt or concise plot anchor up to what they read).
   - `当时感悟` (user's exact feelings/words).
   - Lightweight `#情绪` / `#主题` tags if natural.
4. Update `progress` (if changed), `last_updated`, and `themes` in YAML frontmatter.
5. Run `vault.py sync` (or update `_INDEX.md`) so the index reflects the new state.
6. **Reply concisely (1–3 sentences)**:
   - Confirm where it was logged (book title + progress).
   - Briefly mirror or validate their emotion in 1 sentence.
   - **Stop there** — unless the user explicitly asks a question or invites deeper discussion. Never spoil future chapters.

---

### 2. Spoiler-Free Recap (断点前情提要)

**When**: User hasn't read for a while and asks where they left off or what happened earlier in an unfinished book.

**Steps**:
1. Read the book's Markdown file (`books/<书名>.md`), checking `progress` and Section III (`阅读途中的瞬间`).
2. Summarize key characters and plot events **strictly up to `progress`**.
3. Surface 1–2 of the user's own past reactions from Section III ("你上次看到这里时还吐槽……") so both memory and emotional context snap back immediately.

---

### 3. Post-Reading Conversation & Crystallization (读完深聊与沉淀)

**When**: User says they finished a book (`看完了` / `读完了` / `合上书了`), or asks to wrap up a book.

**Steps**:
1. Load [interview-guide.md](./references/interview-guide.md) and read the **entire** `books/<书名>.md` file (including any mid-book notes, or create the file if they didn't log mid-book notes).
2. **Open along their own thoughts**:
   - Mention 1–2 concrete notes or mood shifts from their mid-book timeline (if present).
   - Ask **1–2 warm, focused questions** following *their* emotional thread — never dump a 10-item checklist.
3. **Have a natural 2–4 turn conversation** (respect user signals if they want to wrap up sooner). Aim to uncover:
   - What hit hardest by the end (or how their view of a character/idea shifted).
   - One scene, image, or sentence they want to remember a year from now.
   - Any personal life resonance or cross-book connection.
4. **Crystallize into the book file**:
   - Write `## 一、 记忆骨架（防忘速览）`: 200–350 Chinese characters covering the plot spine, major turning points, and core character map (or thesis + argument skeleton for nonfiction) so a 30-second skim a year later restores full context.
   - Write `## 二、 读后沉淀（记忆锚点）`: one-year anchor image/quote, emotional arc from reading notes + conversation, and personal resonance.
   - If the final conversation produced memorable new insights, optionally log a `读完后记` entry at the end of Section III.
   - Update YAML frontmatter: `status: finished`, `progress: "已读完"`, `finished_at: YYYY-MM-DD`, `last_updated: YYYY-MM-DD`, `themes: [...]`, and `hook: "<一句勾起回忆的话>"`.
5. Run `vault.py sync` and verify `_INDEX.md` and `books/<书名>.md` look complete and accurate.

---

### 4. Recall & Cross-Book Retrieval (一年后唤醒与随时调用)

**When**: User wants to find a half-remembered book, revisit a specific book, look up books matching a current life mood/question, or do a memory refresher.

**Steps**:
1. Read `_INDEX.md` first (or run `vault.py search "<关键词>"` / `vault.py recall`) rather than reading every file in `books/`.
2. Read the relevant `books/*.md` file(s) for full context.
3. Present the recalled memory warmly:
   - For **direct lookup / thematic query**: connect their past feelings, quotes, and plot/thesis skeleton across matching books.
   - For **memory refresher ("考考我 / 重温老书")**: optionally share their `hook` or one mid-book `当时感悟` first as a cue, letting them recall before revealing `## 一、 记忆骨架`.
