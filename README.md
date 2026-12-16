# mindmap-skill

从一份大纲（Markdown / JSON / 缩进文本）生成思维导图，**一次排版、四路输出**：
矢量 **SVG**、高清 **PNG**、**原生可编辑 PPTX**（每个节点是真形状，不是截图）、离线交互 **HTML**。

内置 **6 套配色 × 5 种视觉风格 × 4 种布局**：形状语法、色彩、排布互相独立，可任意组合。
纯本地运行，只依赖 Pillow 与 python-pptx，不联网、不随机，同一份输入每次得到同一张图。

![五种风格](references/styles-sheet.png)

## 为什么不是又一个导图网页

- **直接进 PPT**：`--formats pptx` 产出的每一页里，节点是圆角矩形/矩形形状（文字写在形状里，能改字、换色、挪位置），
  连线是自由曲线形状，阴影是 OOXML 原生 `outerShdw`——不是把图片塞进幻灯片。
- **一份几何、四种出口**：看图、进 PPT、进网页共用同一套坐标，不会出现"PNG 好看、PPT 里错位"。
- **审美可控**：5 种形状语法（胶囊 / 卡片 / 色块 / 线框 / 单色）和 4 种排布，按场合挑，不靠随机配色。
- **离线 HTML**：内嵌同一份 SVG，滚轮缩放、拖动平移、双击复位，不加载任何 CDN。

## 安装

```bash
pip install -r requirements.txt      # Pillow>=10, python-pptx>=0.6.23
python scripts/mindmap.py --list-styles
python scripts/mindmap.py --list-themes
```

Windows 下建议先 `set PYTHONIOENCODING=utf-8`。

**当作 Agent Skill 用**：本目录本身就是一份技能（入口是 [`SKILL.md`](SKILL.md)），把整目录拷进
`~/.claude/skills/mindmap`（Claude Code）或 `~/.dsh/skills/mindmap`（DeepSeek Harness）即可被自动调用。
不装也行，直接跑命令行同样可用。

## 快速开始

```bash
# 默认：胶囊风格 + 纸白配色 + 双侧展开
python scripts/mindmap.py examples/pre-submit.md -o out/demo \
       --canvas slide --kicker "MIND MAP / 01" --title "投稿前一页检查" \
       --formats svg,png,pptx
```

输出 `out/demo.svg`、`out/demo.png`、`out/demo.pptx`，终端打印节点数、层深与画布尺寸。

## 五种视觉风格（`--style`）

同一份大纲、同一套配色，换 `--style` 就换一套"长相"：

| 风格 | 形状 / 描边 / 装饰 | 连线 | 适合 |
|---|---|---|---|
| `pill`（默认） | 深色根板 + 彩色胶囊 + 同色系浅色卡片，柔和投影，圆角 17/11/9 | 正交细折线，2.0/1.7/1.5 pt | 汇报页、PPT 首图、通用 |
| `card` | 近白卡片 + 左侧竖色条（4.6 pt），一级淡色底、叶子纯白（深色主题下为底色） | 正交折线，1.8/1.5/1.3 pt | 信息密度高、像 Notion/Linear 卡片，长文案好读 |
| `block` | 全直角矩形；一级实色块，二三级底色 + 2 pt 同色粗边；无投影 | 正交折线，2.8/2.4/2.0 pt | 瑞士/包豪斯海报感，打印、强对比 |
| `outline` | 不填充、只有彩色描边，文字用墨色；圆角 9 / 胶囊 | 细直线（1.1/1.0/0.9 pt） | 论文插图、Word/LaTeX 里的 Figure |
| `mono` | 灰阶填充 + 彩色竖色条，颜色只留在色条上 | 近中性灰折线 | 黑白印刷、内部文档、颜色预算紧的场合 |

组合口诀：**正式汇报 `pill`/`card`；海报封面 `block`；论文配图 `outline`；印黑白 `mono`。**

## 四种布局（`--layout`）

| 布局 | 长相 | 适合 |
|---|---|---|
| `two-sided`（默认） | 根在中间，左右各挂一半分支 | 主题总览、论文框架、汇报首页 |
| `tree` | 根在左侧，全部向右展开 | 流程/清单式主题；右侧留白放批注 |
| `org` | 根在顶部，向下分层 | 分类体系、组织/模块结构、层级目录 |
| `timeline` | 根在顶部，一级分支排成几列、各列向下串成竖条 | 并列栏目、阶段清单、"投稿前检查""三步法" |

`timeline` 会自动把列间距撑开铺满画布，列数 2–5 最好；一级分支超过 6 个会挤，改用 `org`。

![四种布局](references/layouts-sheet.png)

## 六套配色（`--theme`）

`paper` 纸白（默认）、`ocean` 海雾（冷调）、`forest` 苔原（自然绿）、`sunset` 暖沙（柔和暖色）、
`ink` 墨（近单色，学术/印刷最稳）、`graphite` 石墨（深色底，投屏/封面）。
一张 deck 里只用一套，别在相邻页换色系。

## 实际成品

| `block · forest · org` | `card · ocean · timeline` |
|---|---|
| ![色块组织图](docs/showcase/08-block-forest-org.png) | ![卡片栏目](docs/showcase/11-card-ocean-timeline.png) |
| `outline · ink · tree` | `mono · paper · two-sided` |
| ![线框树图](docs/showcase/09-outline-ink-tree.png) | ![单色印刷](docs/showcase/10-mono-paper.png) |

更多组合见 [`references/style-gallery.md`](references/style-gallery.md)（样张 + 选型 + 实测禁忌）
与 [`references/design-notes.md`](references/design-notes.md)（字号/间距/连线取值依据）。

## 放进已有 PPT

1. **可编辑（推荐）**：`--formats pptx` 生成单页 pptx → 在 PowerPoint 打开该页 → 全选复制 → 粘贴进目标 deck。
2. **要快**：生成 PNG 后插页：
   ```bash
   python scripts/insert_into_pptx.py --deck 目标.pptx --image out/demo.png --out 新.pptx [--title "标题"]
   ```
   自动加 16:9 空白页、等比居中，不改动原有页面。

## 命令行

```
python scripts/mindmap.py <input> [-o 前缀] [--layout L] [--theme T] [--style S]
       [--formats svg,png,pptx,html] [--canvas slide|auto|a4] [--title ...] [--kicker ...]
       [--note ...] [--header left|center] [--scale 1.0] [--stats] [--list-themes] [--list-styles]
```

- `--canvas slide`：960×540 pt（16:9，对应 PPT 一页），自动撑开层距铺满画布，不会缩成中间一条
- `--canvas auto`：画布贴合内容（适合导出 SVG 插图进 Word/网页）；`a4`：A4 横版
- `--header center`：页眉居中；`--formats`：任意组合，`html` 为离线交互视图
- `--scale`：整体缩放系数（`0.9` 常用于给页眉页脚留白）

常用组合：

```bash
# 汇报首页：胶囊 + 纸白
python scripts/mindmap.py examples/weekly-plan.md -o out/a --theme paper --style pill
# 论文插图：线框 + 墨色 + 单侧树（画布贴合内容）
python scripts/mindmap.py examples/weekly-plan.md -o out/b --theme ink --style outline --layout tree --canvas auto
# 海报 / 封面：直角色块 + 森林绿 + 自上而下
python scripts/mindmap.py examples/thesis-defense.md -o out/c --theme forest --style block --layout org
# 栏目对照：卡片 + 海雾 + 时间轴
python scripts/mindmap.py examples/pre-submit.md -o out/d --theme ocean --style card --layout timeline
```

## 大纲怎么写

```markdown
# 论文框架

## 问题
- 现有方法在长尾上失效
- 标注成本高

## 方法
- 两阶段蒸馏
  - 教师：全量
  - 学生：抽样
```

- `# 标题` 是根，`##` 是一级分支，`-` 列表按缩进分层（每 2 空格一层）；也接受 `.json`（`{"text": ..., "children": [...]}` 或 `{"root": {...}}`）和 `.txt` 缩进大纲。
- 节点短：一级 ≤ 8 字、叶子 ≤ 18 字；超过会被折行，折成三行不如拆成两个节点。
- 每支 2–4 个孩子、全图 20–60 个节点最舒服；同级同粒度。
- 会剥掉 `**`、`[]()`、`- [ ]` 标记；`outline` 风格与 `tree` 布局配短标签最好看。

## 目录结构

```
SKILL.md                    技能入口（给 AI 读的用法说明）
scripts/mindmap.py          主程序：解析 → 排版 → 四种渲染
scripts/insert_into_pptx.py 把 PNG 插进已有 deck
examples/                   可直接跑的示例大纲
references/                 设计依据、选型指南与样张图
docs/showcase/              README 用的成品图
requirements.txt            Pillow + python-pptx
```

## 已知局限

- `tree` + 长叶子是最弱组合：会压小字号、左侧留白过多；优先短标签或改 `two-sided`。
- 字体按 HarmonyOS Sans SC → 微软雅黑 → 等线 → 黑体（Windows）/ 苹方（macOS）/ Noto Sans CJK（Linux）顺序回退，缺失字体不会自动下载；PNG/SVG 的字形取决于系统字体。
- 生成 PPTX 时只做结构回读校验，不渲染预览；要看效果先出 PNG。
- 深色主题只有 `graphite`；`mono` + `graphite` 不建议（色条在深底上失去层级）。
- 不解析复杂 Markdown 语法，也不支持跨层级的自由锚点/图片节点。

## English

Generate mind maps from an outline and export **SVG + PNG + native editable PPTX + offline interactive HTML** in one pass.
Six colour themes × five node styles (`pill`, `card`, `block`, `outline`, `mono`) × four layouts (`two-sided`, `tree`, `org`, `timeline`) combine freely.
The PPTX contains real shapes and freeform connectors with editable text, not a screenshot. Pure local, deterministic, only Pillow + python-pptx.
See [`SKILL.md`](SKILL.md) for the skill entry point and [`references/style-gallery.md`](references/style-gallery.md) for the style/layout gallery.

## License

[MIT](LICENSE)
