# 风格 × 布局 样张与选型

同一份大纲（`examples/pre-submit.md`，23 个节点、3 层）在同一画布 960×540 pt 上的实拍。
所有样张都是脚本直接渲染的 PNG，不是设计稿。

## 五种风格

| 风格 | 样张 | 一句话 |
|---|---|---|
| `pill` | `style-pill.png` | 默认。深色根板 + 彩色胶囊 + 浅色卡片，最像"汇报页里的思维导图" |
| `card` | `style-card.png` | 白卡片 + 左竖色条，信息密度上限最高，长文案不挤 |
| `block` | `style-block.png` | 直角 + 粗线 + 纯白，海报/封面/打印周边 |
| `outline` | `style-outline.png` | 空心描边 + 细直线，论文插图、Word/LaTeX Figure |
| `mono` | `style-mono.png` | 灰阶 + 彩色色条，黑白印刷与色彩预算紧张时用 |

![五种风格](styles-sheet.png)

## 四种布局

| 布局 | 样张 | 什么时候用 |
|---|---|---|
| `two-sided` | `layout-two-sided.png` | 总览页：左右对称，视觉重心在中间 |
| `tree` | `layout-tree.png` | 清单/流程；右侧留白放批注、截图、二维码 |
| `org` | `layout-org.png` | 分类体系、模块结构、层级目录 |
| `timeline` | `layout-timeline.png` | 并列栏目（3–5 列）、阶段清单、"投稿前检查"式对照 |

![四种布局](layouts-sheet.png)

## 交叉组合（任意风格 × 任意布局都成立）

![组合样张](combos-sheet.png)

上排：`timeline + card + ocean`（栏目式三卡片）、`org + block + forest`（方框组织图）。
下排：`tree + outline + ink`（论文插图）、`two-sided + mono + paper`（黑白印刷）。

## 选型决策树

1. **出图给谁看？**
   - 投影/汇报 → `pill` 或 `card`（浅色主题）
   - 印刷/论文 → `outline`（彩印）或 `mono`（黑白）
   - 海报/封面/社交图 → `block`
2. **内容多不多？**
   - 叶子普遍 ≥ 14 字 → `card`（横向留白更宽）
   - 叶子短、层级深 → `pill`
3. **要不要留白？**
   - 右侧要放别的东西 → `tree`
   - 上下关系比左右关系重要 → `org` / `timeline`
4. **颜色怎么定？** 一张 deck 只用一套主题；深色页才用 `graphite`。

## 深色主题下的注意事项（实测）

`graphite` 不是"把浅色主题反过来"，每种风格在深底上会变成另一种东西，选之前先知道：

| 组合 | 实拍效果 | 适合 |
|---|---|---|
| `outline + graphite` | 深底 + 发光细线，像 dark-mode 示意图 | 投屏/网页，**不要用于印刷** |
| `block + graphite` | 黑块 + 霓虹粗边，赛博海报感；二三级是**空心**（填充=背景色）而非白块 | 封面、社媒头图 |
| `card + graphite` | 深色卡片 + 彩色竖色条，最稳的深色组合 | 深色 deck 的内容页 |
| `mono + graphite` | 全部压成深灰，色条几乎看不出颜色 | 不建议；黑白稿请用浅色主题 |

想要"白块 + 彩色粗边"的 `block` 海报，必须配浅色主题（`paper`/`ocean`/`forest`/`sunset`）。

## 真正的禁忌

- 同一页混两种风格（根用 `block`、叶子用 `pill`）：脚本不支持，也不该做——一张图只有一条形状语法。
- 一级分支超过 6 个还硬用 `timeline`：列会挤成细条，改用 `org`。
- `mono` 配 `ink`：两者都接近单色，色条失去辨识作用；`mono` 配 `paper`/`ocean` 更清楚。
- 深色底 + `outline` 拿去印刷：细描边在纸上会断线，印刷请换浅色主题。
- `block` 的 2 pt 粗边在极小尺寸（宽度 < 600 px 的缩略图）会糊成一块，缩略图场景改用 `pill`。
