# 读书虫 ReadEcho `v1.1`

> **让读过的书不再一年就忘** —— 面向电脑与手机个人 AI 助手（如 Antigravity、Muse 等）的纯文本阅读记忆 Skill。

我们每年都会读很多书，看的时候常有很深的触动——扣人心弦的剧情、击中内心的句子、突然冒出的联想。但合上书半年、一年之后，往往只剩下一句“好像挺好看的”，既想不起当时为什么感动，连剧情脉络也模糊了。

**读书虫 ReadEcho v1.1** 把阅读变成一场跨设备、纯文本、长期生长的个人记忆工程：
- **未读完时**：以**快速归档**为主，支持文字、语音口述与书页拍照摘录，保留原汁原味的当下感悟，严格开启**防剧透保护**。
- **读完书后**：因为阅读周期长、前半段易忘，AI 会先**按书的结构原型帮你轻梳理全书**，再顺着感悟聊 2～3 轮，记录 **0–10 评分（6 分及格）** 与记忆骨架，并按需生成**极简藏书票卡片（默认不含私人评语）**。
- **克制推书**：默认静默不推书；啃完硬核大部头（如《性学三论》）或低分书绝不硬推；仅在意犹未尽且存在强关联桥梁（如原书明确提及的书）时顺口轻提 1～2 本。
- **跨端不锁死**：纯 Markdown 文本库（`ReadingVault`），不强依赖 Python 脚本，支持 PC 本地 / 私有云仓库或网盘连接器 / 手机云端工作区合并 / 纯对话卡片 4 级自适应。

---

## v1.1 核心特性

1. **因书制宜的读完引导复盘（先帮记忆预热，再引导留痕）**
   - 自动识别 5 种常见书籍原型：**板块/论点型**（如《性学三论》）、**线性故事/成长型**（如《德米安》）、**群像/行业编年史型**（如《中国脱口秀演义》）、**散文/短篇集**、**传记/人物志**。
   - 情绪同频 + 防幻觉护栏（冷门/新书绝不硬编章节）。
2. **0–10 分个人评分机制（6 分及格）**
   - 支持整数或一位小数（如 `8.5`、`5.5`），同时记入单书 YAML 元数据、正文打分理由以及 `_INDEX.md` 索引表，支持按分数段检索高分宝藏或避雷记录。
3. **默认静默的强关联推书闸门**
   - 拒绝按标签机械推书；啃完硬书或 `< 6` 分书绝不打扰；只在意犹未尽且有真实关联线索（如书内提及的作品）时轻提 1～2 本。
4. **极简藏书票存图（样式 A，默认不含私人评语）**
   - 按需生成 3:4 竖版暖纸色纪念卡（优先 PNG，无 Pillow 环境自动零依赖降级为高清 SVG），只放书名、作者、一句客观记忆钩子/书中原句、标签、评分与日期，隐私友好且耐看。
5. **PC + 手机（如 Muse）四级跨端存储适配**
   - 详见 [`references/storage-adapters.md`](./references/storage-adapters.md)：支持本地同步盘、私有 GitHub 书库/网盘连接器、助手云端工作区导出合并包以及零权限纯聊天兜底。

---

## 目录结构

```text
ReadEcho/
├── SKILL.md                         # Skill 核心指令与对话工作流 (v1.1)
├── README.md                        # 项目说明
├── references/
│   ├── book-template.md             # 单本书 Markdown 档案模板（含 rating 与 card）
│   ├── interview-guide.md           # 5 类书型引导复盘、评分、推书闸门与存图指南
│   └── storage-adapters.md          # PC + 手机跨端存储适配与导出合并协议
├── resources/
│   └── vault-config.example.json    # 自定义书库路径配置示例
├── scripts/
│   └── vault.py                     # 可选零依赖脚本（init / sync / search / recall / card）
└── examples/
    └── ReadingVault-demo/           # 示例纯文本书库
        ├── README.md
        ├── _INDEX.md
        ├── books/
        │   ├── 牛奶狂潮.md           # 在读快速归档示例
        │   └── 中国脱口秀演义.md     # 已读完 + 8.5 评分档案示例
        └── cards/
            └── 中国脱口秀演义.svg    # 极简样式 A 藏书票示例（不含私人评语）
```

---

## 快速开始

### 1. 安装 Skill

**桌面端（Antigravity / 支持 `SKILL.md` 的 Agent）**：

```bash
git clone https://github.com/Azeen999/ReadEcho.git ~/.gemini/config/skills/readecho
```

如果是项目级使用，也可以放在工作区的 `.agents/skills/readecho/`。

**手机端（如 Meta Muse 等个人助手）**：
- 将 `SKILL.md` 与 `references/` 导入助手自定义技能或对话指令中，并按 [`references/storage-adapters.md`](./references/storage-adapters.md) 连接私有 GitHub 书库 / 网盘连接器，或使用「导出合并包」定期同步回主库（手机端无需 Python）。

### 2. 配置或初始化书库（ReadingVault）

建议把读书笔记库与 Skill 分离存放在你的文档目录、云同步盘（OneDrive / iCloud / Obsidian）或私有 GitHub 仓库中：

```bash
# 初始化到默认路径 ~/ReadingVault
python scripts/vault.py init

# 或指定同步目录
python scripts/vault.py --vault /path/to/ReadingVault init
```

如需固定自定义路径，复制 `resources/vault-config.example.json` 为 `resources/vault-config.json` 并修改 `vault_path`（该文件已加入 `.gitignore`）。

### 3. 日常使用方式（直接和助手说话）

- **读中速记**：*“最近在看《牛奶狂潮》，我才知道原来维他奶公司一开始是做豆奶的……”*
- **断点续读**：*“《牛奶狂潮》好久没看了，前面讲到哪了？”*
- **读完复盘 + 打分**：*“我看完了《性学三论》”* / *“我看完了《德米安》”*
- **极简存图**：*“帮我给《中国脱口秀演义》生成一张读书卡”*
- **一年后唤醒**：*“列出我打过 8 分以上的书”* / *“帮我随机回忆一本以前读过的书”*

---

## 示例书库与极简卡片（Demo）

查看 [`examples/ReadingVault-demo/_INDEX.md`](./examples/ReadingVault-demo/_INDEX.md) 了解实际归档效果：
- [`牛奶狂潮.md`](./examples/ReadingVault-demo/books/牛奶狂潮.md)：**在读中**轻量归档示例。
- [`中国脱口秀演义.md`](./examples/ReadingVault-demo/books/中国脱口秀演义.md)：**已读完 + 8.5 评分**档案示例。
- [`中国脱口秀演义.svg`](./examples/ReadingVault-demo/cards/中国脱口秀演义.svg)：**极简样式 A 藏书票示例**（零依赖 SVG，默认不印私人评语）。

<p align="center">
  <img src="./examples/ReadingVault-demo/cards/中国脱口秀演义.svg" alt="中国脱口秀演义 极简读书卡" width="320" />
</p>

也可以直接在仓库根目录用 Demo 书库试跑命令行脚本：

```bash
python scripts/vault.py --vault examples/ReadingVault-demo sync
python scripts/vault.py --vault examples/ReadingVault-demo search --min-rating 8
python scripts/vault.py --vault examples/ReadingVault-demo card "中国脱口秀演义"
```
