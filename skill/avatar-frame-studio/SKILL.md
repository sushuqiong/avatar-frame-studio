---
name: avatar-frame-studio
description: 批量设计与生产「游戏风格微信/社交头像框」的完整可复现工作流：需求拆解、24 款差异化规格表、英文提示词工程、图生图批量生成、真实照片边带、低重复构图、透明 PNG 后期精修、叠戴预览与总览，以及自动量化校验与迭代防回归。适用于设计或制作微信头像框、旅行/节日纪念头像框、游戏风装饰框、100款具体主题与2048² RGBA透明PNG批量交付；也适用于框体过大、单色平涂、内容单薄、模糊毛边、人物不准确、各款雷同、同一截图或徽章反复出现、四边装饰眼花缭乱，以及净版删减后需要恢复花枝、挂饰、珠饰、星芒与主题小物。当需求方说「做头像框」「改头像框」「减少重复」「人物只出现一次」「头像框太大/太素/太糊」「把之前的装饰加回来」，或提到纪念 / 节日 / 旅行 / 动漫 / 游戏主题头像框，以及名称与画面不符、命名过度联想时使用。
---

# 头像框批量生产工作流

本 Skill 有两条互补路线：

- **原始 24 款 AI 原图路线**：把一句感性需求变成 24 张 2048×2048 RGBA 透明 PNG、叠戴预览和总览，保留五轮迭代的全部参数与 17 组判据。
- **真实图像清晰居中路线**：适用于 100 个具体主题或已有北疆原稿的改造。先读 `references/low-repetition.md`。画面内不出现编号、参数或铭文；风景用单张图连续成景，人物与实物只保留一个居中清晰柔边主图，且最后合成不被装饰遮挡；同时恢复主题花纹、沿边小物、花环、垂挂、轨迹、珠饰与精细刻线。北疆保留完整原稿框体，不做裁片拼贴。

两条路线共享完整方形、中央透明、白底目检、来源记录和失败先定位的原则；真实图像扩展模块不能当作旧 `build_frames.py` 的即插即用替换。

## 八条核心原则

1. **单一真值源**：所有规格只写在 `scripts/frames_meta.csv`，提示词、后期、校验、预览全部从它读取。改设计只改 CSV + 模板，绝不逐张手改图片或提示词。
2. **轮廓尺度是硬约束**：丰富度只能来自「细带内的细节密度 + 色彩层次」，绝不来自放大框体。一旦需求方说「太大」，后续任何改进都不得让顶部装饰带变宽。已有原稿若需保留完整徽章，应以连续坐标映射扩大开窗并实测面积，不得简单垫底色。
3. **不要相信 `background=transparent`**：实测 AI 图生图返回白底或灰白棋盘格 RGB，还常带平台水印。透明是后期链算出来的，不是模型给的。
4. **校验是护栏，不是打分**：判据要能区分「真缺陷」与「合法设计」。当验收标准变化时，先目视定位，再决定是修图还是重标定判据；禁止靠放宽阈值让报告变绿。
5. **提示词出的问题只能重出原图**：配色单调、内容空、人物画错，后期链无能为力。不要试图用 PS 式后期补。
6. **批量必须前台分批串行**：后台并发 Agent 会在上下文压缩时被回收，且 `output_dir` 串号。每批 5–6 张，生成完立即归位并核对。
7. **丰富但低重复**：头像框画面内无工程数字和文字；同一图像不做重复局部拼贴；人物或实物仅一个柔边主景；原稿不裁成矩形贴片。装饰恢复必须呼应具体主题，不能再次删成极简，也不能把同一小物机械复制满四边。目录编号只用于文件检索。
8. **名称受画面与来源约束**：逐款核对主体与来源页，文件名、图注、总览、索引和预览共用同一名称真值源。不写无法确认的具体地点、口味、材质、动作、战绩或官方道具身份；角色参考、角色装扮与实物模型不得混称。改名只改活动名称及关联路径，不能悄悄重绘已认可的图像。

## 快速开始（原始24款路线）

```bash
# 1. 把本 Skill 目录当作工作区根，依赖 Python 3.10+ / Pillow / numpy
cd avatar-frame-studio
python -m pip install pillow numpy

# 2. 放置运行时真值快照与风格参考图
mkdir -p _tmp
cp assets/prompts.example.json _tmp/prompts.json
cp assets/ref_single_256.jpg     _tmp/ref_single_256.jpg

# 3. 自检（应输出 24 行、色系 8/8/8、提示词约 9800 字符）
python scripts/config.py

# 4. 生成 24 张 AI 原图，逐张归位到 _tmp/raw/pNN/（见 references/workflow.md）
#    python scripts/place.py 01 "<ImageGen 返回的 localPath>"

# 5. 后期链，分批跑避免内存峰值
python scripts/build_frames.py 01 02 03 04 05 06
python scripts/build_frames.py 07 08 09 10 11 12
python scripts/build_frames.py 13 14 15 16 17 18
python scripts/build_frames.py 19 20 21 22 23 24

# 6. 预览与总览
python scripts/make_preview.py

# 7. 全量校验，目标 EXIT=0 / 0 BAD
python scripts/verify.py
```

默认输出到 `output/`（24 PNG + `preview/` + `00_总览_24款.jpg`）。可用环境变量覆盖，无需改代码：

| 变量 | 含义 | 默认值 |
|---|---|---|
| `FRAME_WORK_DIR` | 工作区根 | 本 Skill 包目录 |
| `FRAME_OUT_DIR` | 成品输出目录 | `<WORK>/output` |
| `FRAME_FONT` | 中文粗体字体路径 | `C:/Windows/Fonts/msyhbd.ttc` |
| `FRAME_REF_IMAGES` | 原始风格参考图，`os.pathsep` 分隔 | 空 |

## 十步工作流

| 步 | 动作 | 要点 |
|---|---|---|
| 1 | **需求结构化** | 把「越美观温馨越好」拆成可验证维度：数量、尺寸、色系、主题、情绪、是否含文字、交付目录。用选项确认，不要猜 |
| 2 | **分析参考图** | 参考图常是 4×4 图鉴截图而非单框。先裁单框、去深蓝 UI 底，做成 256×256 风格板 `ref_single_256.jpg`。 |
| 3 | **建规格表** | `frames_meta.csv` 24 行，每行写死 `focus`（主体）、`crown`（冠形）、`nodes`（点缀）、`accent`（配色细节）、`motif4`（人物约束）。断言四列两两不同。 |
| 4 | **写提示词模板** | 分段式英文模板：`[GEOMETRY]` / `[DETAIL DENSITY]` / `[STYLE]` / `[SHARPNESS]` / `[PEOPLE]` / `[THEME]` / `[GENERIC MOTIF RULES]` / `[STRICTLY FORBIDDEN]` / `[REFERENCE NOTE]`。每段都有可静态检查的特征词。 |
| 5 | **出 2–3 张样张** | 覆盖不同色系与人物款。**合成到白底**再看（透明 PNG 在黑底预览会把深色描边显示成「墨渍黑斑」）。合格样张直接留用，不浪费。 |
| 6 | **批量重出** | 固定 `size=1024x1024` + 256 参考图（2048 配参考图会触发 5 MB 限制），`quality=high`、`revise=false`。前台分批串行，逐张 `place.py` 归位。 |
| 7 | **后期精修** | `soft_alpha()` 抠底 → 几何环带 mask → `clean_edges()` 去噪硬化 → 外圈雾清零 → 细描边。详见 `references/postprocess.md`。 |
| 8 | **预览与总览** | 渐变雪山占位头像 + 24 张叠戴 JPG + 6×4 无标签总览。 |
| 9 | **全量校验** | 17 组判据逐张 + 编排 + 静态防回归。失败先目视定位，再决定修图或重标定。详见 `references/verification.md`。 |
| 10 | **交付核查** | 49 文件、只有 `preview` 一个子目录、无备份目录、无异常后缀、时间戳为本轮。 |

详细命令、ImageGen 参数、分批与归位脚本见 **`references/workflow.md`**。

## 硬约束（改动前先读「为什么」）

| 参数 | 值 | 为什么 |
|---|---|---|
| `CANVAS` | 2048 | 微信头像框高清交付尺寸 |
| AI 出图尺寸 | 1024×1024 + 256 参考图 | 2048 配参考图触发 `Image exceeds the 5242880-byte size limit` |
| `DEFAULT_BOX` | `(0.20, 0.28, 0.80, 0.85)` | 模型稳定把框顶线画在 y≈0.28；上边界低于 0.28 会切掉顶部小徽章与框顶线 |
| `INNER_RATIO` | 0.64 | 居中大开窗，保证「上半部不重」 |
| 顶部徽章 | 画面高度 12–15%，宽度 ≤35%（合影款 ≤40%） | 防回退成 v3 的满幅大冠饰 |
| 配图比例 | 三色系 8/8/8，每系列覆盖 3 色 | 防整批偏色 |
| 人物分布 | 仅 19–24「结伴合影」含人物 | 验收方明确「不需要每个头像框都有人物」 |
| `TEXT_OVERLAY` | `False` | 验收方明确「文字和序号当头像框很突兀」；文件名保留 `01_` 前缀即可 |
| `GLOW_ALPHA` | 0 | 外柔光是「模糊、奇怪」的直接来源 |

**提示词防回归**：`config.load_meta()` 与 `verify.py` 第 14 项都用白名单/黑名单做静态检查。重出任何一张后必须同步更新 `_tmp/prompts.json` 快照，否则校验会失败。黑名单包含 `TOP THIRD`、`LARGE TOP-CROWN HERO`、`MANDATORY`、`faceless capsule`、`ONE dominant color family ONLY`、`at least 70 percent negative space`、`Cold-white soft outer glow` 等跨版本废弃话术。完整名单见 `references/prompt-engineering.md`。

## 资源导航

| 文件 | 何时读 |
|---|---|
| `references/low-repetition.md` | 真实人物／实物只出现一次，或减少同一截图、徽章的重复时 |
| `references/workflow.md` | 准备实际跑一遍、需要 ImageGen 参数/分批/归位细节时 |
| `references/prompt-engineering.md` | 要改风格、换主题、新增款数、写新的防回归名单时 |
| `references/postprocess.md` | 出现抠底不干净、毛边、雾边、噪点、开窗错位时 |
| `references/verification.md` | 校验报错、要新增判据、或改动后需重标定阈值时 |
| `references/pitfalls.md` | 遇到任何「奇怪效果」先查这里，20+ 条真实事故与解法 |
| `references/iteration-log.md` | 想理解每个设计决策的来由、或需求给出新的主观反馈时 |
| `scripts/check_square_ring.py` | 独立验收完整方形、四边连续、中央透明与 2048² RGBA |
| `scripts/photo_ring_low_repetition.py` | 真实图像居中清晰主图与低重复边带；需调用方提供主题与素材 |
| `assets/prompts.example.json` | 24 条完整提示词快照，复现起点 |
| `assets/ref_single_256.jpg` | 256×256 图生图风格参考图 |

## 验收标准

- `python scripts/verify.py` → `EXIT=0`、`0 BAD`，报告写到 `_tmp/verify_report.txt`。
- 24 张 PNG 全部 RGBA / 2048² / 开窗中心 `alpha=0` / 无文字数字水印。
- 根目录 24 PNG + 1 总览 JPG，`preview/` 24 JPG，共 49 文件。
- 总览目视确认：款间主体与配色有差异、无黑底、无大片实色底板、无文字。

## 已知边界

- 人物款里部分为**顶部小徽章中的实心半身剪影**：模型反复把人物下缘画在画面 30–37%，固定开窗上边界 0.28 会裁掉下半身。若要全身必须下移开窗、加重上半部，与「收小」诉求冲突。按需求优先级取舍，不要偷偷放宽尺度。
- 后期链假设模型把开窗画成**标准圆角方形**。若原图出现波浪/云朵/拱形下凹开窗，几何 mask 会错位切出毛边，应重出原图并在提示词中强化 `REGULAR ROUNDED SQUARE`。
- 本套脚本在 Windows + Python 3.13 / Pillow 13 / numpy 2.5 下验证；字体路径需按 `FRAME_FONT` 适配。
