<div align="center">

# 头像框工坊 · Avatar Frame Studio

**从 24 款纪念头像框，到 100 个具体主题：可复现的微信方形透明头像框工作流**

[![GitHub](https://img.shields.io/badge/GitHub-sushuqiong%2Favatar--frame--studio-4f8a80?style=flat-square)](https://github.com/sushuqiong/avatar-frame-studio)
[![Frames](https://img.shields.io/badge/v11-100%20%2B%2024%20款-3c6e9e?style=flat-square)](#2026-12-04--名称与来源校订版)
[![Size](https://img.shields.io/badge/2048%C2%B2-RGBA_PNG-c4713f?style=flat-square)](#成品入口)
[![License](https://img.shields.io/badge/code-MIT-8f959b?style=flat-square)](#许可与素材边界)

</div>

![100 款名称与来源校订版总览](examples/v7/00_总览_100款.jpg)

## 2026-12-04 · 名称与来源校订版

100款名称逐款核对完成：47款改为由实际画面与来源素材直接支持的保守名称，53款保留。编号、顺序及100张PNG图像内容不变；北疆24款沿用原稿主题名，本轮不改。

命名不把装饰联想写成事实：来源无法确认的具体地点、口味、材质、动作、战绩或官方道具身份一律删除；角色参考、角色装扮与实物模型明确区分。逐款旧名、新名与校订理由见[`100头像框_名称校订表.csv`](examples/v7/100头像框_名称校订表.csv)。

### 清晰影像与原稿大窗精修

本轮在完整微信方形、四边连续、中央透明与真实图像底图之上，恢复前几版已经受到认可的主题装饰。画面仍不显示工程数字和文字，也不退回白底照片卡、矩形裁片与重复截图。

| 成品 | 数量 | 主要改动 |
|---|---:|---|
| 100 个具体主题 | 100 张 PNG | 清晰主图居中、最后合成；保留主题装饰；维持75%窄边与中央开窗 |
| 北疆纪念头像框 | 24 张 PNG | 撤掉外加摄影背景；原稿同色底；完整框体平滑扩展，实测开窗面积增加 |
| 公众号推广文案 | 1 份 DOCX | 十类、31 张新版配图，文案同步为“清晰实景居中” |

### 低重复，不等于删掉精彩细节

- 成品画面内不显示编号、参数、主题名、英文铭文或装饰性工程文字。
- 风景、城市与艺术作品由一张图连续展开，不再重复铺放多格截图。
- 人物、动物、食物与器物只保留一个清晰主景，不恢复旋转白卡和硬边贴片。
- 主题花纹、沿边小物、垂挂、编织、轨迹、珠饰与材质微纹理重新回来，并随具体主题变化。
- 若视觉差异检查报警，先查看实际图片，再改图；不靠放宽阈值通过。

详细规则与生产参数见 [`references/low-repetition.md`](skill/avatar-frame-studio/references/low-repetition.md)。

### 北疆 24 款

![北疆24款原稿同色大窗版](examples/v7/00_总览_24款.jpg)

雪山、铜锅、手抓饭、奶茶等精彩原稿元素完整保留。不再混入外部摄影背景，而是从原稿取色形成协调底衬，通过连续坐标映射扩大开窗，避免削掉顶部徽章。24 张原稿及逐张 SHA-256 记录完整保留，没有覆盖用户原图。

## 成品入口

| 内容 | 路径 |
|---|---|
| 100 款透明 PNG | [`examples/v7/100头像框_PNG/`](examples/v7/100头像框_PNG/) |
| 北疆 24 款透明 PNG | [`examples/v7/北疆纪念头像框_PNG/`](examples/v7/北疆纪念头像框_PNG/) |
| 100 款与北疆总览 | [`examples/v7/`](examples/v7/) |
| 公众号推广文案 | [`examples/v7/100款微信头像框_公众号推广文案_低重复精致版.docx`](examples/v7/100款微信头像框_公众号推广文案_低重复精致版.docx) |
| 名称校订表（47款） | [`examples/v7/100头像框_名称校订表.csv`](examples/v7/100头像框_名称校订表.csv) |
| 图片来源记录 | [`examples/v7/100头像框_图片来源.csv`](examples/v7/100头像框_图片来源.csv) |
| 在线图文与选款 | [GitHub Pages](https://sushuqiong.github.io/avatar-frame-studio/) |

> 公开仓库中的图像用于展示本次设计成果。来源记录不等于授权证明；公开传播、公众号群发或商用前，必须逐款复核原图页作者与许可。动漫、游戏主题不暗示官方合作，091 使用用户提供的灰原哀参考图。

## 可复现 Skill

### 安装

把 [`skill/avatar-frame-studio/`](skill/avatar-frame-studio/) 整个目录放到 `~/.workbuddy/skills/`，或使用 [`dist/avatar-frame-studio.skill`](dist/avatar-frame-studio.skill)。

### 两条生产路线

1. **原 24 款 AI 原图路线**：CSV 真值源 → 分段提示词 → 图生图 → 抠底与几何 mask → 预览 → 17 组判据。原有命令和阈值完整保留。
2. **真实图像清晰居中路线**：独立来源图像 → 连续风景或单一柔边主景 → 主题小物、花枝、挂饰、珠饰与精细刻线 → 完整方形 mask → 几何、融合、装饰差异与视觉差异检查。北疆路线保留完整原稿框体，以同色底和连续坐标映射扩大开窗，并实测面积提升。`photo_ring_low_repetition.py` 是扩展模块，不是旧脚本的即插即用替换。

独立几何检查：

```bash
python -m pip install pillow numpy
python skill/avatar-frame-studio/scripts/check_square_ring.py examples/v7/100头像框_PNG --count 100
python skill/avatar-frame-studio/scripts/check_square_ring.py examples/v7/北疆纪念头像框_PNG --count 24 --window-mode connected
```

## 原始 24 款方法复盘

下面保留最初 24 款纪念头像框的五轮反馈，不用新版本改写历史：

| 轮次 | 验收反馈（摘要） | 真正要改的层 |
|:---:|---|---|
| v1 | 不要降级工具链；主题元素更鲜明 | 工具链与主题元素 |
| v2 | 去掉文字和序号；贴近旅途纪念 | 文字层与具象静物 |
| v3 | 雪峰与人物剪影成为主视觉 | 提示词几何与自适应开窗 |
| v4 | 上半部太大；不需每款人物；大同小异 | 固定开窗、人物约束与差异化 |
| v5 | 色彩单调、内容单薄、模糊不精致 | 多色层次、细节密度、锐利边缘 |
| v7 | 真实图像与截图重复太多 | 单主体、不同职能的装饰、主图数量验收 |

最关键的经验仍是：先分清缺陷出在哪一层，再动手。配色、内容和人物问题要改原图；毛边与透明问题改后期；判据失真要先目视定位，不能刷绿报告。

## 目录结构

```text
avatar-frame-studio/
├── README.md
├── LICENSE                         代码与文本 MIT；不替代图像授权
├── docs/                           GitHub Pages：新版总览、100款选款与方法说明
├── examples/
│   ├── …                           原24款示例与复盘图
│   └── v7/                         100款PNG、北疆24款PNG、总览、来源和Word
├── skill/avatar-frame-studio/
│   ├── SKILL.md
│   ├── references/                 原流程文档 + 低重复规则
│   ├── scripts/                    原生产脚本 + 独立方形验收 + 摄影边带模块
│   └── assets/
├── dist/avatar-frame-studio.skill
└── scripts/publish_github.py
```

## 许可与素材边界

代码与原创方法文本采用 [MIT](LICENSE)。**第三方摄影、艺术作品、角色参考图及其权利不因仓库 MIT 而自动变成 MIT。** 每款来源见 CSV；未独立核验许可的素材不得仅凭“网上可下载”就用于商业传播。用户提供的参考图也仅按用户授权范围使用。
