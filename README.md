<div align="center">

# 头像框工坊 · Avatar Frame Studio

**从 24 款纪念头像框，到 100 个具体主题：可复现的微信方形透明头像框工作流**

[![GitHub](https://img.shields.io/badge/GitHub-sushuqiong%2Favatar--frame--studio-4f8a80?style=flat-square)](https://github.com/sushuqiong/avatar-frame-studio)
[![Frames](https://img.shields.io/badge/v7-100%20%2B%2024%20款-3c6e9e?style=flat-square)](#2026-12-04--v7低重复精致版)
[![Size](https://img.shields.io/badge/2048%C2%B2-RGBA_PNG-c4713f?style=flat-square)](#交付规格)
[![License](https://img.shields.io/badge/code-MIT-8f959b?style=flat-square)](#许可与素材边界)

</div>

![100 款低重复精致版总览](examples/v7/00_总览_100款.jpg)

## 2026-12-04 · v7低重复精致版

本轮保留完整微信方形、四边连续、中央透明与 75% 窄边，集中修复“同一截图在全景背景、照片卡和分格中反复出现”的问题。

| 成品 | 数量 | 主要改动 |
|---|---:|---|
| 100 个具体主题 | 100 张 PNG | 每款至多一个主体主图窗口；人物参考图只出现一次；以不同主题小饰件补足细节 |
| 北疆纪念头像框 | 24 张 PNG | 每款只保留一个原稿主饰件，不再同时叠加同系列顶部徽章与底部浮雕 |
| 公众号推广文案 | 1 份 DOCX | 十类、31 张新版配图，文案同步为“一个视觉主角” |

### 一个主角，不等于极简

- 主体款只保留一处人物、动物、食物或物品主图，不再反复裁切同一张脸。
- 风景款可有少量不同景别，但局部照片区域至多 3 个。
- 胶片、拼贴和斜切不再用 6–18 个相似图块铺满四边。
- 保留两款不同的主题小饰件、细线、展签、玻璃、金属或霓虹材质。
- 若视觉差异检查报警，先查看最接近的一对实际图片，再改图；不靠放宽阈值通过。

详细规则与生产参数见 [`references/low-repetition.md`](skill/avatar-frame-studio/references/low-repetition.md)。

### 北疆 24 款

![北疆24款低重复精致版](examples/v7/00_总览_24款.jpg)

雪山、湖泊、极光、草原、铜锅、手抓饭、奶茶等主题继续使用独立来源图像；原稿的徽章、浮雕、冰晶或金属局部每款只选一件作为主饰件。24 张原稿及逐张 SHA-256 记录在交付目录中完整保留，没有覆盖用户原图。

## 成品入口

| 内容 | 路径 |
|---|---|
| 100 款透明 PNG | [`examples/v7/100头像框_PNG/`](examples/v7/100头像框_PNG/) |
| 北疆 24 款透明 PNG | [`examples/v7/北疆纪念头像框_PNG/`](examples/v7/北疆纪念头像框_PNG/) |
| 100 款与北疆总览 | [`examples/v7/`](examples/v7/) |
| 公众号推广文案 | [`examples/v7/100款微信头像框_公众号推广文案_低重复精致版.docx`](examples/v7/100款微信头像框_公众号推广文案_低重复精致版.docx) |
| 图片来源记录 | [`examples/v7/100头像框_图片来源.csv`](examples/v7/100头像框_图片来源.csv)、[`examples/v7/北疆_图片来源.csv`](examples/v7/北疆_图片来源.csv) |
| 在线图文与选款 | [GitHub Pages](https://sushuqiong.github.io/avatar-frame-studio/) |

> 公开仓库中的图像用于展示本次设计成果。来源记录不等于授权证明；公开传播、公众号群发或商用前，必须逐款复核原图页作者与许可。动漫、游戏主题不暗示官方合作，091 使用用户提供的灰原哀参考图。

## 可复现 Skill

### 安装

把 [`skill/avatar-frame-studio/`](skill/avatar-frame-studio/) 整个目录放到 `~/.workbuddy/skills/`，或使用 [`dist/avatar-frame-studio.skill`](dist/avatar-frame-studio.skill)。

### 两条生产路线

1. **原 24 款 AI 原图路线**：CSV 真值源 → 分段提示词 → 图生图 → 抠底与几何 mask → 预览 → 17 组判据。原有命令和阈值完整保留。
2. **v7 真实图像边带路线**：独立来源图像 → 单主体构图 → 不同主题小饰件 → 完整方形 mask → 主图数量与几何检查。`photo_ring_low_repetition.py` 是扩展模块，不是旧脚本的即插即用替换。

独立几何检查：

```bash
python -m pip install pillow numpy
python skill/avatar-frame-studio/scripts/check_square_ring.py examples/v7/100头像框_PNG --count 100
python skill/avatar-frame-studio/scripts/check_square_ring.py examples/v7/北疆纪念头像框_PNG --count 24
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
