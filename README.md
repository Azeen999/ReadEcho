# 读书虫 ReadEcho

> **让读过的书不再一年就忘** —— 面向个人 AI 助手的纯文本阅读记忆 Skill。

我们每年都会读很多书，看的时候常有很深的触动——扣人心弦的剧情、击中内心的句子、突然冒出的联想。但合上书半年、一年之后，往往只剩下一句“好像挺好看的”，既想不起当时为什么感动，连剧情脉络也模糊了。

**读书虫 ReadEcho** 把阅读变成一场持续生长的纯文本记忆工程：
- **未读完时**：以**快速归档**为主，随手记下触发点与原汁原味的当下感悟，不打断阅读心流，并严格开启**防剧透保护**。
- **读完书后**：AI 顺着你攒下的感悟碎片和你多聊两句，把零散情绪织成**30 秒记忆骨架 + 一句话记忆钩子 + 核心锚点**。
- **多年以后**：所有记忆都沉淀在独立的 Markdown 纯文本库（`ReadingVault`）中，不绑定任何封闭 App，未来任何超级个人助手都能随时检索、唤醒与跨书串联。

---

## 核心特性

1. **两种截然不同的对话节奏**
   - **在读 (`reading` / `paused`)**：快速接住情绪并归档，不审问、不长篇大论、绝不剧透后续内容。
   - **读完 (`finished`)**：通读你的过程时间线，顺着你的感受进行 2～4 轮轻松复盘，再生成防忘记忆档案。
2. **断点前情提要**
   - 一本书隔了两周没看？让助手只回顾截至当前记录进度的剧情与你上次的吐槽，严守不剧透红线。
3. **纯文本双层架构（省 Token、永久可迁移）**
   - `_INDEX.md`：轻量全局书目表，记录书名、状态、进度、主题标签与一句话记忆钩子。
   - `books/<书名>.md`：每本书一个独立 UTF-8 Markdown 文件，随时可被人类直接阅读，也可被 AI 按需精准加载。
4. **跨时间回忆与零依赖脚本**
   - 附带纯 Python 标准库脚本 [`scripts/vault.py`](./scripts/vault.py)，支持索引同步（`sync`）、关键词检索（`search`）与老书回忆抽查（`recall`）。

---

## 目录结构

```text
readecho/
├── SKILL.md                         # Skill 核心指令与对话工作流
├── README.md                        # 项目说明
├── references/
│   ├── book-template.md             # 单本书 Markdown 档案模板
│   └── interview-guide.md           # 读后深聊与回忆唤醒指南
├── resources/
│   └── vault-config.example.json    # 自定义书库路径配置示例
├── scripts/
│   └── vault.py                     # 零依赖书库索引与检索脚本
└── examples/
    └── ReadingVault-demo/           # 示例纯文本书库
        ├── README.md
        ├── _INDEX.md
        └── books/
            ├── 牛奶狂潮.md           # 在读快速归档示例
            └── 中国脱口秀演义.md     # 读完记忆档案示例
```

---

## 快速开始

### 1. 安装 Skill

将本仓库克隆到你的 Agent 技能目录（以 Antigravity 全局技能目录为例）：

```bash
git clone https://github.com/Azeen999/ReadEcho.git ~/.gemini/config/skills/readecho
```

如果是项目级使用，也可以放在工作区的 `.agents/skills/readecho/`。

### 2. 配置或初始化书库（ReadingVault）

你可以把读书笔记库放在任意独立位置（如文档目录、云同步盘或 Obsidian 库），建议与 Skill 本身分离存放：

```bash
# 方式一：初始化到默认路径 ~/ReadingVault
python scripts/vault.py init

# 方式二：初始化到指定目录，并配置 resources/vault-config.json
python scripts/vault.py --vault /path/to/ReadingVault init
```

如需固定自定义路径，复制 `resources/vault-config.example.json` 为 `resources/vault-config.json` 并修改其中的 `vault_path` 即可（该配置文件默认已加入 `.gitignore`，不会泄露本地路径）。

### 3. 日常使用方式（直接和助手说话）

- **读中速记**：*“最近在看《牛奶狂潮》，我才知道原来维他奶公司一开始是做豆奶的……”*
- **断点续读**：*“《牛奶狂潮》好久没看了，前面讲到哪了？”*
- **读完复盘**：*“我看完了《中国脱口秀演义》，洛宾老师真是中国脱口秀事业发展的见证者……”*
- **一年后唤醒**：*“我之前读过哪本讲商业竞争与饮食历史的书来着？”* / *“帮我随机回忆一本以前读过的书”*

---

## 示例书库（Demo）

查看 [`examples/ReadingVault-demo/`](./examples/ReadingVault-demo/_INDEX.md) 了解实际归档效果：
- [`牛奶狂潮.md`](./examples/ReadingVault-demo/books/牛奶狂潮.md)：展示**在读中**的轻量归档格式（保留原汁原味的口语感悟，骨架部分留白待读完生成）。
- [`中国脱口秀演义.md`](./examples/ReadingVault-demo/books/中国脱口秀演义.md)：展示**读完后**形成的记忆骨架、记忆钩子与读后感悟档案。

也可以直接在仓库根目录用 Demo 书库试跑脚本：

```bash
python scripts/vault.py --vault examples/ReadingVault-demo search "豆奶"
python scripts/vault.py --vault examples/ReadingVault-demo recall --status finished
```
