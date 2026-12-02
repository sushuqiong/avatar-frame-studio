<div align="center">

# 头像框工坊 · Avatar Frame Studio

**把一句「越美观温馨越好」变成 24 张通过自动校验的 2048² 透明头像框**

[![Public](https://img.shields.io/badge/Public-仓库-4f8a80?style=flat-square)](https://github.com/sushuqiong/avatar-frame-studio)
[![Frames](https://img.shields.io/badge/24-款头像框-3c6e9e?style=flat-square)](#24-款成品)
[![Size](https://img.shields.io/badge/2048%C2%B2-RGBA_PNG-c4713f?style=flat-square)](#交付规格)
[![Verify](https://img.shields.io/badge/verify-0_BAD-8f959b?style=flat-square)](#自动校验)
[![License](https://img.shields.io/badge/license-MIT-8f959b?style=flat-square)](#许可)

</div>

![四款代表作：雪岭 / 暖锅 / 星河 / 晨光](docs/assets/hero.jpg)

---

这是一个**可复现的 WorkBuddy Skill + 一次真实交付的完整复盘**。

起点是一句很感性的需求：想做一套多主题纪念微信头像框，题材涵盖山景、暖食、雪趣与合影，要「快乐、充满希望、越美观温馨越好」，参考游戏头像框图鉴风格。

终点是 24 张 2048×2048 RGBA 透明 PNG、24 张叠戴预览、1 张无标签总览，以及一套能把整套流程重跑出来的 Skill。中间经过 **5 轮真实验收反馈**，每一轮都改到了不同的一层：提示词、真值源、后期链、校验判据。

> 在线站点：[GitHub Pages 图文版](https://sushuqiong.github.io/avatar-frame-studio/)（五轮迭代时间线 / 24 款画廊 / 技术架构 / 踩坑解法 / 复现指南）

---

## 目录

- [成品长什么样](#成品长什么样)
- [为什么要写这个](#为什么要写这个)
- [方法论：四层流水线](#方法论四层流水线)
- [亮点](#亮点)
- [两个「看着像 bug、其实不是」](#两个看着像-bug其实不是)
- [踩坑手册](#踩坑手册)
- [Skill 用法](#skill-用法)
- [24 款成品](#24-款成品)
- [量化数据](#量化数据)
- [目录结构](#目录结构)

---

## 成品长什么样

![24 款总览](docs/assets/overview.jpg)

四张代表作（点击看大图）：

| 01 晨岭初晓 | 07 暖锅初沸 | 19 湖映星河 | 23 明日更好 |
|:---:|:---:|:---:|:---:|
| ![雪峰](examples/01_晨岭初晓.png) | ![暖锅](examples/07_暖锅初沸.png) | ![湖景](examples/19_湖映星河.png) | ![日出](examples/23_明日更好.png) |

细边框 + 顶部一枚 12–15% 小徽章 + 居中 62–66% 大开窗；冰蓝／暖金／柔粉三色系，每款主体、冠形、点缀、配色层次两两不同；画面与总览**没有任何文字或编号**。

---

## 为什么要写这个

因为「好看」没法直接验收。五轮验收反馈把模糊的审美拆成了可量化的维度：

| 轮次 | 验收反馈（摘要） | 真正要改的层 |
|:---:|---|---|
| v1 | 「不要降级工具链」「主题元素要更鲜明」 | 工具链不降级 + 主题元素 |
| v2 | 「去掉文字和序号」「主题更贴近旅途纪念」 | 文字层关闭 + 具象静物 |
| v3 | 「让主题元素成为一眼可见的主视觉（雪峰与人物剪影放大到顶部 1/3）」 | 提示词几何 + 自适应开窗 |
| v4 | 「做得太大尤其上半部分」「不需每款都有人物」「人物造型不像可爱女生」「大同小异」 | 固定开窗 + 人物约束 + 24 款差异化 |
| v5 | 「色彩太单调」「内容偏单薄」「有些效果很奇怪，感觉很模糊、不精致」 | 多色层次 + 细节密度 + 锐利边缘 + 去柔光 |

完整反馈、改动与结果数据见 [`skill/avatar-frame-studio/references/iteration-log.md`](skill/avatar-frame-studio/references/iteration-log.md)。

**最关键的一条经验**：先分清缺陷出在哪一层，再动手。

- 配色单调 / 内容空 / 人物画错 → 出在 **AI 原图**，只能重出，后期链救不了；
- 抠底不干净 / 毛边 / 柔光雾 → 出在 **后期链**；
- 数值报警但图看着没问题 → 出在 **校验判据**，要重标定而不是改图。

三层搞混，会白白重出 24 张，或者靠放宽阈值把报告「刷绿」。

---

## 方法论：四层流水线

```mermaid
flowchart LR
  A["① 真值源<br/>frames_meta.csv<br/>24 行 × 13 字段"] --> B["② 提示词<br/>9 段模板 + 查表<br/>~9800 字符/款"]
  B --> C["③ 图生图<br/>1024² + 256 参考图<br/>分批串行 / 逐张归位"]
  C --> D["④ 后期链<br/>抠底 → mask → 去噪硬化<br/>→ 2048² RGBA"]
  D --> E["⑤ 校验<br/>17 组判据 + 编排<br/>+ 静态防回归"]
  E -. 反馈重出 .-> B
```

| 层 | 关键决策 | 具体参数 |
|---|---|---|
| ① 真值源 | 所有规格只写一处，杜绝逐张手改 | `focus / crown / nodes / accent` 四列**两两不同**；色系 8/8/8；人物只在 19–24 |
| ② 提示词 | 分段式 + 特征词，可静态防回归 | `[GEOMETRY]` / `[DETAIL DENSITY]` / `[STYLE]` / `[SHARPNESS]` / `[PEOPLE]` / `[STRICTLY FORBIDDEN]` |
| ③ 出图 | 固定小尺寸 + 独立目录 + mtime 归位 | `size=1024x1024`、`quality=high`、`revise=false`；2048 配参考图会触发 5 MB 限制 |
| ④ 后期 | 透明是算出来的，不是模型给的 | `soft_alpha()` 三重抠底 → 4× 超采样环带 mask → `clean_edges()` → 外圈雾清零；`GLOW_ALPHA=0` |
| ⑤ 校验 | 护栏而非打分 | RGBA / 2048² / 开窗全透明 / 色彩丰富度 / 锐利度 / 无文字水印 / 编排 / 白黑名单 |

详细展开见 [`references/workflow.md`](skill/avatar-frame-studio/references/workflow.md)。

---

## 亮点

1. **单一真值源 + 静态防回归**：改设计只改 CSV 与模板；`config.load_meta()` 与 `verify.py` 双重断言，废弃话术（`TOP THIRD`、`MANDATORY`、`ONE dominant color family ONLY`…）进了黑名单，迭代不会悄悄退回旧版本。
2. **「丰富度」与「尺度」解耦**：v4 因「太大」把轮廓收到最小，v5 用细节密度和多色层次把它做饱满，提示词里写死 `Richness must come from FINE DETAIL and COLOR LAYERING inside the existing slim silhouette, never from making anything bigger.`
3. **三角形校验法**：防「太大」（`cover ≤ 0.25`、顶部集中度 ≥ 1.25）、防「单薄」（`cover ≥ 0.09`）、防「单调与模糊」（色箱 ≥ 14、半透明中间调 < 0.02）同时成立，改任意一边都会报警。
4. **透明 PNG 的工程化处理**：`background=transparent` 实测不可靠，三重判据抠底 + 右下角水印清理 + 几何 mask + RGB/alpha 分离放大，把「模糊毛边」定位到「锐化了 alpha」这一行代码。
5. **可复现，不是截图教程**：`scripts/` 是跑通的生产代码，已做端到端冒烟测试（单张原图 → 2048 RGBA → 中心透明）。`references/` 有 6 份文档、20+ 条踩坑记录。
6. **如实记录取舍**：19/21 是完整全身人物，20/22/23/24 是顶部小徽章里的实心半身——要全身就得下移开窗、加重上半部，与「收小」冲突，按需求优先级取舍，没有偷偷放宽尺度。

---

## 两个「看着像 bug、其实不是」

### 1. 黑色预览底上的「墨渍黑斑」

![黑底 vs 白底](docs/assets/pitfall-transparency.jpg)

v5 样张在黑色预览底上散布大量黑斑，一度以为模型画坏。实测暗色像素绝对占比只有 **0.7%–2.9%**，是雪峰与边框的深色描边；合成白底后完全干净锐利。**判透明 PNG 必须先合成白底再看。**

### 2. 原图的棋盘格与柔光晕

![AI 原图 vs 抠底成品](docs/assets/pitfall-raw-vs-final.jpg)

AI 图生图返回的不是透明图，而是灰白棋盘格底 + 一圈外扩柔光晕。成品的干净透明来自后期链，不是模型给的。这也是为什么 `background="transparent"` 不能信。

---

## 踩坑手册（精选）

| 现象 | 根因 | 解法 |
|---|---|---|
| 参考图被画成 4×4 图鉴 | 参考图本身就是图鉴截图 | 裁单框 → 去深蓝 UI 底 → 256 风格板；注明「非布局参考」 |
| 顶部人物剪影整段消失 | 固定中心方孔 `0.21–0.79` 切掉 `y≈0.21–0.41` | v3 逐张 BFS 自适应开窗；v4 改固定 `0.20/0.28/0.80/0.85` |
| 开窗上沿毛边 | 模型画了波浪/云朵下凹开窗，与圆角方 mask 错位 | 提示词硬写 `REGULAR ROUNDED SQUARE`，重出原图 |
| 框外一圈粉雾 + 磨砂噪点 | 模型柔光 + 后期又叠高斯外柔光 | `GLOW_ALPHA=0`、`clean_edges()` 去噪 + alpha 硬化 |
| 浅色细装饰被整片抠掉 | `soft_alpha()` 色距阈值过松（42/42） | 收紧到 `dist<26 & sat<22` |
| 24 款全被画上人物 | 人物描述误写进通用模板段 | 改条件式，细节收进 CSV `motif4` |
| 人物是近白线稿、成品里看不见 | 近白低饱和被抠底清理 | 强制 `MEDIUM-TONE, clearly COLORED` 实心填充 |
| 后台批量中断 / 串号 | 并发 Agent 被回收、共用 `output_dir` | 前台分批串行，逐张 `place.py` 归位 |
| 归位报 safe-delete 锁超时 | 归位脚本先清空目录 | 不删旧文件，写独立 `v5.png` 并刷新 mtime |
| 柔粉边框被判「残留实底」 | 判据统计任意最高频单色 | 只统计中性/低饱和背景色 |

完整 20+ 条见 [`references/pitfalls.md`](skill/avatar-frame-studio/references/pitfalls.md)。

---

## Skill 用法

### 安装

把 [`skill/avatar-frame-studio/`](skill/avatar-frame-studio/) 整个目录放到 `~/.workbuddy/skills/`，或直接下载 [`dist/avatar-frame-studio.skill`](dist/avatar-frame-studio.skill) 导入。

### 触发

说「做一套微信头像框」「改一下头像框（太大 / 太素 / 太糊 / 有文字 / 人物不对）」「重出一批纪念头像框」时会自动命中。描述里覆盖了 20+ 个典型缺陷关键词。

### 复现

```bash
cd avatar-frame-studio
python -m pip install pillow numpy
mkdir -p _tmp
cp assets/prompts.example.json _tmp/prompts.json
cp assets/ref_single_256.jpg     _tmp/ref_single_256.jpg
python scripts/config.py                       # 自检 24 行 / 8:8:8

# 生成 24 张 AI 原图并逐张归位（见 references/workflow.md）
# python scripts/place.py 01 "<localPath>"

python scripts/build_frames.py 01 02 03 04 05 06
python scripts/build_frames.py 07 08 09 10 11 12
python scripts/build_frames.py 13 14 15 16 17 18
python scripts/build_frames.py 19 20 21 22 23 24
python scripts/make_preview.py
python scripts/verify.py                        # 目标 EXIT=0 / 0 BAD
```

默认输出到 `output/`；用 `FRAME_WORK_DIR` / `FRAME_OUT_DIR` / `FRAME_FONT` / `FRAME_REF_IMAGES` 覆盖路径，无需改代码。

### 资源导航

| 文件 | 内容 |
|---|---|
| [`SKILL.md`](skill/avatar-frame-studio/SKILL.md) | 触发描述、六条原则、十步流程、硬约束表 |
| [`workflow.md`](skill/avatar-frame-studio/references/workflow.md) | 端到端命令、ImageGen 参数、分批与归位 |
| [`prompt-engineering.md`](skill/avatar-frame-studio/references/prompt-engineering.md) | 9 段模板、三色系层次、防回归白黑名单 |
| [`postprocess.md`](skill/avatar-frame-studio/references/postprocess.md) | 抠底、mask、去噪硬化、症状 → 改哪里 |
| [`verification.md`](skill/avatar-frame-studio/references/verification.md) | 17 组判据表、重标定流程、误判速查 |
| [`pitfalls.md`](skill/avatar-frame-studio/references/pitfalls.md) | 20+ 条真实事故 |
| [`iteration-log.md`](skill/avatar-frame-studio/references/iteration-log.md) | 五轮反馈与改动数据 |

---

## 24 款成品

四个系列，每系列 6 款、覆盖三个色系。

| # | 名称 | 系列 | # | 名称 | 系列 |
|:--:|---|:--:|:--:|---|:--:|
| 01 | 晨岭初晓 | 晨岭初晓 | 13 | 雪落有声 | 雪趣小物 |
| 02 | 雪线之上 | 晨岭初晓 | 14 | 堆雪成趣 | 雪趣小物 |
| 03 | 暖窗待晓 | 晨岭初晓 | 15 | 风也温柔 | 雪趣小物 |
| 04 | 粉雪晨光 | 晨岭初晓 | 16 | 滑向晴天 | 雪趣小物 |
| 05 | 金辉漫岭 | 晨岭初晓 | 17 | 满心欢喜 | 雪趣小物 |
| 06 | 山径有光 | 晨岭初晓 | 18 | 脚印成行 | 雪趣小物 |
| 07 | 暖锅初沸 | 暖食小聚 | 19 | 湖映星河 | 结伴合影 👥 |
| 08 | 围炉正好 | 暖食小聚 | 20 | 极光将至 | 结伴合影 👥 |
| 09 | 谷香盈碗 | 暖食小聚 | 21 | 晚风轻软 | 结伴合影 👥 |
| 10 | 雪夜暖炙 | 暖食小聚 | 22 | 灯火可亲 | 结伴合影 👥 |
| 11 | 暖盏温香 | 暖食小聚 | 23 | 明日更好 | 结伴合影 👥 |
| 12 | 同席之暖 | 暖食小聚 | 24 | 一路向暖 | 结伴合影 👥 |

👥 = 只有这 6 款含一组可爱女生剪影（多种发型、A 字裙、无五官）。

## 交付规格

- 24 张 `2048×2048` RGBA 透明 PNG（`output/` 或指定输出目录）
- 24 张叠戴预览 JPG、1 张 6×4 无标签总览 JPG
- 共 **49 文件**，只有 `preview` 一个子目录，无备份目录、无异常后缀
- 画面与总览**零文字、零编号**；编号只保留在文件名

## 量化数据

| 指标 | v4（收小版） | v5（当前） |
|---|---|---|
| 量化色箱数 | 单色平涂 | 19–59 |
| 有色像素占比 | — | 0.61–0.99 |
| 亮度标准差 | — | 38–69 |
| 可见装饰占比 | 0.08–0.22 | 0.110–0.207 |
| 半透明糊边 | 明显 | 0.24%–0.81% |
| 外圈雾 | 有 | 0.0000 |
| 顶部装饰集中度 | 1.46–1.91 | 1.46–1.91（尺度未放宽） |
| 交付体积 | 29 MB | 72 MB（细节密度上升） |
| 校验 | `EXIT=0 / 0 BAD` | `EXIT=0 / 0 BAD` |

---

## 目录结构

```
avatar-frame-studio/
├── README.md                    本文件（图文并茂）
├── LICENSE                      MIT
├── docs/                        GitHub Pages 站点源
│   ├── index.html               单页展示站
│   └── assets/                  24 款缩略图 + 对照图
├── examples/                    高清代表作 + 总览 + 叠戴预览示例
├── skill/avatar-frame-studio/   可安装的 WorkBuddy Skill
│   ├── SKILL.md
│   ├── references/              6 份技术文档
│   ├── scripts/                 8 个跑通的生产脚本 + CSV + 模板
│   └── assets/                  提示词快照 + 256 风格参考图
├── dist/avatar-frame-studio.skill   打包好的 Skill
└── scripts/publish_github.py    本仓库的发布脚本（Git Data API）
```

## 许可

MIT。示例成品图为 AI 辅助设计的通用装饰图形（已去除一切可识别信息），可自由用于学习与二次创作。

<div align="center">

**[在线图文站点](https://sushuqiong.github.io/avatar-frame-studio/)** · **[Skill 源码](skill/avatar-frame-studio/)** · **[踩坑手册](skill/avatar-frame-studio/references/pitfalls.md)**

</div>
