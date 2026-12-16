---
name: mindmap
description: 从大纲（Markdown / JSON / 缩进文本）生成思维导图，一次产出矢量 SVG、高清 PNG、可编辑 PPTX（原生形状，不是图片）和交互 HTML；内置 6 套配色 × 5 种视觉风格 × 4 种布局，可按场合换形状、配色与排布。当用户说要画思维导图 / 脑图 / mind map、把大纲或文章结构画成图、把导图放进 PPT，或者需要"一页看懂某个主题的全貌"时使用。
---

# Mindmap：一页画清一个主题

一套几何引擎，四种出口：**SVG（矢量）/ PNG（高清位图）/ PPTX（原生可编辑形状）/ HTML（离线缩放平移视图）**。
纯本地、无网络、结果可复现；**6 套配色 × 5 种视觉风格 × 4 种布局**可自由组合。

## 什么时候用

- 「把这份大纲 / 这篇文章 / 这个方案画成思维导图」
- 「做一张总览图，放到 PPT 里讲」
- 需要**可编辑**的导图（PPTX 里每个节点是真形状，能改字、换色、挪位置），而不是一张截图
- 需要同一份内容同时给：幻灯片（PPTX/PNG）+ 网页/文档（SVG/HTML）

不适用：流程图、时序图、架构图（那是 mermaid 的活）；纯表格（用 xlsx）。

## 最快路径

```bash
# 1) 写大纲（也可以是已有的 md，取标题层级 + 列表层级）
# 2) 出图
python scripts/mindmap.py outline.md -o out/demo --theme paper --canvas slide \
       --kicker "MIND MAP / 01" --title "标题写在这里" --formats svg,png,pptx
```

输出：`out/demo.svg`、`out/demo.png`、`out/demo.pptx`。终端会打印节点数、层深、画布尺寸。

> 依赖：`pip install -r requirements.txt`（只有 Pillow 与 python-pptx）。
> Windows 下先 `set PYTHONIOENCODING=utf-8`，避免中文文件名/输出乱码。

## 四种布局怎么选

| 布局 | 长相 | 适合 |
|---|---|---|
| `two-sided`（默认） | 根在中间，左右各挂一半分支 | 主题总览、论文框架、汇报首页 |
| `tree` | 根在左侧，全部向右展开 | 流程/清单式主题；右侧留白放批注或图 |
| `org` | 根在顶部，向下分层 | 分类体系、组织/模块结构、层级目录 |
| `timeline` | 根在顶部，一级分支排成几列、各列向下串成竖条 | 并列栏目、阶段清单、三到五列对照（"投稿前检查""三步法"） |

`timeline` 会自动把列间距撑开铺满画布，列数 2–5 最好；一级分支超过 6 个会挤，改用 `org`。

## 五种视觉风格（形状语法，与配色正交）

同一份大纲、同一套配色，换 `--style` 就换一套"长相"：

| 风格 | 形状 / 描边 / 装饰 | 连线 | 适合 |
|---|---|---|---|
| `pill`（默认） | 深色根板 + 彩色胶囊 + 同色系浅色卡片，柔和投影，圆角 17/11/9 | 正交细折线，2.0/1.7/1.5 pt | 汇报页、PPT 首图、通用 |
| `card` | 近白卡片 + 左侧竖色条（4.6 pt），一级淡色底、叶子纯白（深色主题下为底色） | 正交折线，1.8/1.5/1.3 pt | 信息密度高、像 Notion/Linear 卡片，长文案好读 |
| `block` | 全直角矩形；一级实色块，二三级底色 + 2 pt 同色粗边；无投影 | 正交折线，2.8/2.4/2.0 pt | 瑞士/包豪斯海报感，打印、黑白周边、强对比 |
| `outline` | 不填充、只有彩色描边，文字用墨色；圆角 9 / 胶囊 | 细直线（1.1/1.0/0.9 pt） | 论文插图、Word/LaTeX 里当 Figure，浅色不抢正文 |
| `mono` | 灰阶填充 + 彩色竖色条，颜色只留在色条上 | 近中性灰折线 | 黑白印刷、内部文档、颜色预算紧的场合 |

组合口诀：**正式汇报 `pill` / `card`；海报和封面 `block`；论文配图 `outline`；要印黑白 `mono`。**
风格只改形状语法，不改内容层级：任何风格都能配任何布局、任何配色。

![五种风格](references/styles-sheet.png)

![四种布局](references/layouts-sheet.png)

## 六套配色

`paper` 纸白（默认，中性深墨 + 六色分支）、`ocean` 海雾（冷调）、`forest` 苔原（自然绿）、
`sunset` 暖沙（柔和暖色）、`ink` 墨（近单色，学术/印刷最稳）、`graphite` 石墨（深色底，投屏/封面）。

选色原则：正式汇报用 `paper` / `ink`；深色封面页或投影环境用 `graphite`；其余按内容气质挑，
**一张 deck 里只用一套**，别在相邻页换色系。

## 视觉长什么样

默认 `--style pill`：深色板做根、一级是整颗彩色胶囊、叶子是同色系浅色卡片，连线是**横平竖直的细折线**
（转角 4 pt），节点带柔和投影；页眉是「小字 kicker + 26 pt 标题 + 一条细线」。字体优先 HarmonyOS Sans SC。
其余四套风格的形状规则与取值依据见 `references/design-notes.md`，样张与搭配建议见 `references/style-gallery.md`。

## 命令行

```
python scripts/mindmap.py <input> [-o 前缀] [--layout L] [--theme T] [--style S]
       [--formats ...] [--canvas slide|auto|a4] [--title ...] [--kicker ...] [--note ...]
       [--header left|center] [--scale 1.0] [--stats] [--list-themes] [--list-styles]
```

- `--layout two-sided|tree|org|timeline`：布局，默认 `two-sided`
- `--theme paper|ocean|forest|sunset|ink|graphite`：配色，默认 `paper`
- `--style pill|card|block|outline|mono`：视觉风格，默认 `pill`
- `--canvas slide`：960×540 pt（16:9，直接对应 PPT 一页）；会**自动撑开层距**把图铺满画布，
  不会缩成中间一条
- `--canvas auto`：画布贴合内容（适合导出 SVG 插图进 Word/网页）
- `--canvas a4`：A4 横版（打印/PDF）
- `--header center`：页眉居中（双侧导图配居中页眉最稳；单侧树图配左对齐）
- `--formats svg,png,pptx,html`：任意组合；`html` 是**离线**交互视图（内嵌同一份 SVG，
  滚轮缩放 / 拖动平移 / 双击复位），不加载任何 CDN
- `--scale`：整体缩放系数，`0.9` 常用于给页眉页脚留白
- `--list-themes` / `--list-styles`：打印可选配色 / 风格

常用组合：

```bash
# 汇报首页：默认胶囊 + 纸白
python scripts/mindmap.py outline.md -o out/a --theme paper --style pill
# 论文插图：线框 + 墨色 + 单侧树（画布贴合内容）
python scripts/mindmap.py outline.md -o out/b --theme ink --style outline --layout tree --canvas auto
# 海报 / 封面：直角色块 + 森林绿 + 自上而下
python scripts/mindmap.py outline.md -o out/c --theme forest --style block --layout org
# 栏目对照：卡片 + 海雾 + 时间轴
python scripts/mindmap.py outline.md -o out/d --theme ocean --style card --layout timeline
```

## 大纲怎么写（决定成图好不好看）

1. **一个根**：`# 标题` 就是根；其下 `##` 为一级分支，`-` 列表按缩进分层（每 2 空格一层）。
2. **节点短**：一级分支 ≤ 8 字，叶子 ≤ 18 字；超过会被折行，折成三行就不如拆成两个节点。
3. **每支 2–4 个孩子**，全图 20–60 个节点最舒服；> 60 会提示太多，改用 `tree` 或分两张。
4. **同级同粒度**：同一层不要一半是名词短语、一半是整句。
5. 需要强调的数字/术语直接写进去（`p < 0.01`、`n = 3`），本工具不解析 Markdown 语法，
   但会剥掉 `**`、`[]()`、`- [ ]` 这类标记。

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

也接受 `.json`（`{"text": "...", "children": [...]}` 或 `{"root": {...}}`）和 `.txt` 缩进大纲。

## 放进已有 PPT

两条路，按"要不要可编辑"选：

1. **要可编辑**（推荐）：`--formats pptx` 生成单页 pptx，在 PowerPoint 里打开该页 → 全选复制 →
   粘贴进目标 deck。节点、连线都是原生形状，可直接改字换色。
2. **要快**：生成 PNG，插入目标 deck 的一页：
   ```bash
   python scripts/insert_into_pptx.py --deck 目标.pptx --image out/demo.png --out 新.pptx
   ```
   自动加 16:9 空白页、等比居中、可选 `--title` 在顶部加标题，不动原有页面。

## 自检清单（交付前）

- [ ] 根节点一行放下（没被折成两行）
- [ ] 没有哪条分支只剩一个孤零零的叶子
- [ ] 文字没贴边（PNG 里看左右留白是否均匀）
- [ ] 深色主题用的是 `graphite`，浅色页别混用
- [ ] 风格与场合匹配：汇报别用 `outline`（太素）、论文别用 `block`（太重）、黑白稿用 `mono`
- [ ] PPTX 打开后节点文字可选中、可编辑（不是图片）
- [ ] 图注/页眉与 deck 其余页的字体层级一致

## 文件

- `scripts/mindmap.py`：主程序（解析 → 排版 → 四种渲染）
- `scripts/insert_into_pptx.py`：把 PNG 插进已有 deck
- `examples/`：可直接跑的示例大纲（`pre-submit.md` 双侧、`research-workflow.md` 长分支、
  `thesis-defense.md` 组织结构、`weekly-plan.md` 短清单，树图最好用短的那些）
- `references/design-notes.md`：字号/间距/风格/布局的取值依据（改样式前先读）
- `references/style-gallery.md`：五种风格 × 四种布局的样张、选型建议与禁忌
- `references/styles-sheet.png`、`layouts-sheet.png`、`combos-sheet.png`：对照总览
- `references/style-*.png`、`layout-*.png`：单张原图
