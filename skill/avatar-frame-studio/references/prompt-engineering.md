# 提示词工程

模板：`scripts/prompt_template.txt`；真值源：`scripts/frames_meta.csv` + `config.COLOR_MAP` / `SERIES_MAP`；快照：`assets/prompts.example.json`。

## 一、分段式模板结构

长提示词（约 9800 字符）用带方括号的段落组织，每段都有**可静态检查的特征词**。分段的好处：改风格时只动对应段；防回归白名单能精确断言「新版约束确实进了每条提示词」。

| 段 | 作用 | 关键特征词（白名单） |
|---|---|---|
| 开头 | 锁定「单个资产」：`ONE single game-style avatar frame`，禁 4×4 图鉴 / UI 截图 / 不透明底 | `ONE single` |
| `[GEOMETRY]` | 居中 62–66% 圆角方开窗、**顶部仅 12–15% 小徽章**、5–7% 细带、整体轻量 | `SMALL TOP CREST`、`12-15 percent`、`REGULAR ROUNDED SQUARE` |
| `[DETAIL DENSITY]` | 2–3 层发丝细描边、内斜面高光、细带内微纹（冰晶/日芒/花瓣）、四角发丝卷草、徽章内 2–3 个呼应小元素、珠光点 | `DETAIL DENSITY` |
| `[STYLE]` | 主色 + 2–3 协调点缀色 + 明暗渐变 + 高光；主体必须**实心中等明度彩色** | `LAYERED multi-color` |
| `[SHARPNESS]` | 禁噪点/磨砂/柔光/虚焦/外发光/羽化边；框外必须干净中性底 | `VECTOR-CLEAN`、`SHARPNESS` |
| `[PEOPLE]` | 人物只在 `PEOPLE IN THIS FRAME` 明确要求时出现，且只出现一组、无五官 | `PEOPLE IN THIS FRAME` |
| `[THEME]` | 9 个占位符注入每款差异 | `{CROWN} {ACCENT} {FOCUS} {NODES} {MOTIF4}` |
| `[GENERIC MOTIF RULES]` | 小主题徽章而非大场景；弱化金属卷草；明确禁用易被误读的繁复纹样 | `WEAKEN METAL SCROLLWORK` |
| `[STRICTLY FORBIDDEN]` | 一长串硬禁项：文字数字水印、深蓝/黑底、近白主体、波浪开窗、厚卷草、满幅横幅、胶囊人形… | `NO text at all` |
| `[REFERENCE NOTE]` | 说明 `image1` 只是材质/配色参考，**不是布局与尺度参考** | — |

## 二、几何：把「精致细巧」写成可验证数字

```
A LARGE CENTERED rounded-square hollow cut-out about 62-66 percent ...
Only ONE SMALL TOP CREST ... TOP 12-15 percent of the canvas height
and no more than about 35 percent of the canvas width ...
A very SLIM 5-7 percent band on all four sides ...
keep about 60-68 percent clean negative space ...
Richness must come from FINE DETAIL and COLOR LAYERING inside the existing
slim silhouette, never from making anything bigger.
```

最后一句是 v5 的关键：**丰富度与尺度解耦**。v4 曾写「70% 留白 / 装饰 ≤20% / 四角几乎全裸」，结果验收反馈「内容偏单薄」；v5 保留小轮廓，把预算转给细节密度。

开窗形状必须写死 `REGULAR ROUNDED SQUARE`，并明令禁 `wavy, scalloped, cloud-shaped, arched, dipped, pinched`。模型一旦画成波浪/云朵下凹开窗，后期固定圆角方 mask 会错位切出毛边。

## 三、配色：从「单色平涂」到「层次多色」

v4 的 `COLOR_MAP` 写死 `ONE dominant family ONLY`、模板禁止 `any color outside the ONE dominant family`，24 款全是单色平涂 → 验收反馈「色彩太单调」。

v5 改为三段式描述（`config.py`）：

- **主色基调**：`glacier blue and frost white as the clear dominant base`
- **点缀色**：`PLUS warm champagne-gold hairline accents, a touch of soft mint-green and pale blush-pink`
- **明暗与高光**：`deeper slate-teal in the shading, and crisp pearl-white highlights`
- 收尾强调 `a harmonious multi-color palette, NOT a single flat color`

模板 `[STYLE]` 同时禁止 `muddy rainbow mixing`，避免从「单色」滑到「杂乱彩虹」。三色系分别对应冰晶 / 日芒 / 花瓣微纹，细带纹理也跟着换。

实测量化结果（24 张）：8×8×8 色箱数 19–59、有色像素占比 0.61–0.99、亮度标准差 38–69，远高于单色平涂。

## 四、人物约束：条件式，不能写进通用段

曾犯过一个隐蔽错误：把「一组可爱女生」的详细描述写进 `[STYLE]` 通用段，结果 **24 条 prompts 全都含 `CUTE GIRLISH`**，无人款也被诱导画人。

正确做法：

- 通用段只写条件：`People appear ONLY when the PEOPLE IN THIS FRAME line explicitly asks for them ... When that line says NO people, draw no human figure of any kind.`
- 人物细节全部收进 CSV 的 `motif4`，只有 19–24 含 `CUTE GIRLISH`，其余 18 款写 `NO people in this frame`。
- `verify.py` 第 17 项静态断言「人物描述只出现在 19–24」。

人物描述要点（踩过坑后定型）：

```
a small group of CUTE GIRLISH silhouettes with NO facial features drawn ...
varied distinct hairstyles (high ponytail, twin buns, short bob, long straight hair),
A-line skirts or flared winter-coat hems, slim shoulders, varied heights,
flat single-color filled shapes, NEVER blobby tube bodies or stick figures
```

另外必须加 **中等明度实心** 约束：

> the crest motif and any figures must be SOLID FILLED in clearly MEDIUM-TONE, clearly COLORED shades ... NEVER near-white, NEVER neutral gray, NEVER outline-only line art

原因：19 号曾把人物画成近白线稿（RGB 中位 `[221,225,229]`、饱和度 7），`soft_alpha()` 把近白低饱和像素当背景清掉，成品里人物消失。

合影款还要追加 `[PLACEMENT NOTE]`：人物组整体位于画面顶部 26% 以内、只出现一组、完整不重复。固定开窗上边界在 28%，画低了会被裁成半身。

## 五、防回归白名单 / 黑名单

`config.load_meta()` 检查 CSV；`verify.py` 第 14 项检查 `_tmp/prompts.json` 与模板。两边都要更新。

**白名单（每条提示词必须含）**

```
SMALL TOP CREST, 12-15 percent, NO text at all,
WEAKEN METAL SCROLLWORK, PEOPLE IN THIS FRAME,
LAYERED multi-color, VECTOR-CLEAN, REGULAR ROUNDED SQUARE,
SHARPNESS, DETAIL DENSITY
```

**黑名单（任何一条都不得出现）**

```
TOP THIRD                          # v3 顶部 1/3 大冠饰
LARGE TOP-CROWN HERO               # v3
MANDATORY / are MANDATORY          # v3 每款强制人物
top-crown zone
faceless capsule / capsule silhouette   # 胶囊人形
Chinese text will be added later   # v1 文字层
tri-color / pure minimal / hairline ring   # 早期极简款
About 17 percent decoration coverage
at least 75 percent negative space # v4 过度留白
ONE dominant color family ONLY     # v4 单色平涂
never mix theme colors
at least 70 percent negative space
total visible decoration no more than about 20 percent
Cold-white soft outer glow        # v4 外柔光
NO dense border pattern
Four corners almost bare
overall, with                     # v4 accent 单色话术
NO people in this frame           # 仅合影款禁止；无人款必须含
```

注意最后一条是**条件式**：`verify.py` 里对 19–24 断言不含 `NO people in this frame`，对 01–18 断言含它。

**为什么需要快照**：静态检查读 `_tmp/prompts.json`，而实际出图用的是 `_tmp/prompts.json` 里的字符串。任何增量重出（追加 tighten 段落）都必须同步写回快照，否则会出「实际提示词已改、校验仍按旧快照」的错位。

## 六、增量收紧的正确姿势

重出少数几张时，不要改模板（会波及 24 张），而是**在完整原提示词末尾追加一段**：

```python
new_prompt = prompts[k].rstrip() + "\n\n" + tighten_text.rstrip()
prompts[k] = new_prompt
json.dump(prompts, ..., ensure_ascii=False, indent=2)
```

实战中用过的两段收紧说明：

- **07/23 厚金边 + 大徽章 + 棋盘格残留**：追加「细带、纯中性背景、无外扩暖金晕染、徽章宽度 ≤35%」。
- **20/22/23/24 人物画坏**：追加「实心中等色、恰好一组、全身裙摆、人物组整体位于顶部 26% 内、只出现一组」。

追加后重新逐条断言白名单/黑名单/人物分布，全部通过才出图。

## 七、提示词写不动时的判断顺序

| 症状 | 该改哪里 |
|---|---|
| 所有款长得像 | CSV 的 `focus/crown/nodes/accent` 不够差异化；加断言强制两两不同 |
| 画面有文字/数字 | 通用段加 `NO text at all`，并写「nothing will ever be added in post-processing」 |
| 出整张 4×4 图鉴 | 开头 `ONE single ... NOT a 4x4 grid` + `[REFERENCE NOTE]` 说明参考图非布局 |
| 背景是深蓝/黑 | `[STRICTLY FORBIDDEN]` 加 `any dark navy / deep blue / near-black panel` |
| 人物被画成胶囊/火柴人 | `motif4` 写发型、裙摆、肩宽、四种身高；禁 `blobby tube bodies` |
| 主体近白看不见 | 加 `MEDIUM-TONE, clearly COLORED` 实心约束 |
| 边缘模糊/磨砂噪点 | `[SHARPNESS]` 段 + 后期 `clean_edges()` 双管齐下 |
| 开窗是波浪/云朵 | `[GEOMETRY]` 强化 `REGULAR ROUNDED SQUARE` 并列出禁用形状 |
