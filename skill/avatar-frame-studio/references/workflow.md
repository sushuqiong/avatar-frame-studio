# 端到端复现流程

本文件是 `SKILL.md` 十步工作流的展开版。所有路径相对工作区根（默认即 Skill 包目录）。

## 目录约定

```
avatar-frame-studio/
├── SKILL.md
├── scripts/     config.py, prompt_template.txt, frames_meta.csv,
│                build_frames.py, make_preview.py, verify.py,
│                place.py, make_styleboard.py
├── assets/      prompts.example.json, ref_single_256.jpg
├── _tmp/        （运行时生成）prompts.json, windows.json,
│                verify_report.txt, ref_single_256.jpg, raw/pNN/*.png
└── output/      （运行时生成）24 PNG + preview/ + 00_总览_24款.jpg
```

## 1. 环境

Python 3.10+，依赖 `Pillow`、`numpy`。不需要 cv2 / ffmpeg / ImageMagick。中文字体用于旧文字层几何模板（不渲染文字），Windows 默认 `C:/Windows/Fonts/msyhbd.ttc`。

```bash
python -m pip install pillow numpy
mkdir -p _tmp
cp assets/prompts.example.json _tmp/prompts.json
cp assets/ref_single_256.jpg     _tmp/ref_single_256.jpg
python scripts/config.py            # 自检：24 行 / 8:8:8 / 提示词 ~9800 字符
```

`config.py` 用 `FRAME_WORK_DIR` / `FRAME_OUT_DIR` / `FRAME_FONT` / `FRAME_REF_IMAGES` 四个环境变量覆盖路径，改交付位置不必改代码。

## 2. 处理参考图（关键，容易踩坑）

用户给的「参考图」很可能是**游戏头像框 4×4 头像框图鉴截图**，不是单个框，还带深蓝 UI 底。直接当单框参考会让模型输出整张图鉴。

1. `make_styleboard.py` 把 4 张截图按网格裁成单框，去掉深蓝底，拼成风格板。
2. 再从风格板裁一个最典型的单框，缩成 **256×256** 的 `ref_single_256.jpg`。
3. 这个 256 图只作「材质 / 配色 / 光照」参考，提示词 `[REFERENCE NOTE]` 必须写明 **NOT a layout or scale reference**，否则模型会照着放大冠饰。

如果要换自己的参考图，设置 `FRAME_REF_IMAGES`（`os.pathsep` 分隔）后重跑风格板；也可以直接替换 `assets/ref_single_256.jpg`。

## 3. 规格表 `frames_meta.csv`

24 行是**唯一真值源**。`config.load_meta()` 会做这些断言，任一不满足直接报错：

| 断言 | 目的 |
|---|---|
| 编号 `01..24` 连续 | 防缺款/串号 |
| `focus` / `crown` / `nodes` / `accent` 各 24 个互不相同 | 防「大同小异」 |
| 色系 8/8/8，且每个系列都覆盖 3 种色系 | 防整批偏色 |
| `has_friends == 1` 当且仅当系列为「结伴合影」 | 防每款都有人物 |
| 无人款 `motif4` 含 `NO people`；合影款含 `CUTE GIRLISH` | 防人物画错 |
| 任何字段不含 v3/旧版废弃话术 | 防回归 |
| `accent` 不含 `overall, with` | 防退回 v4 单色平涂 |

字段含义：

| 字段 | 作用 |
|---|---|
| `id, name` | 编号与中文名，决定输出文件名 `01_晨岭初晓.png` |
| `series, color` | 查 `SERIES_MAP` / `COLOR_MAP` |
| `crown` | 顶部小徽章的**外形**（拱形雪檐 / 圆形锅盖 / 六角雪花冠 / 极光缎带…） |
| `accent` | 本款专属**配色层次**（阴影面色 + 高光色 + 点缀色 + 珠光点） |
| `focus` | 小徽章里的**主体**，必须写成 `ONE small ... emblem` |
| `nodes` | 细带 / 四角 / 底部中央的**发丝级小点缀** |
| `motif4` | 人物约束，无人款写 `NO people in this frame ... do not draw any human figure` |

新增款数时改 `config.TOTAL`、CSV 行数，以及 `verify.py` 里 24 相关的编排检查。

## 4. 组装提示词

```python
from config import load_meta, build_prompt
rows = load_meta()
prompts = {r["id"]: build_prompt(r) for r in rows}
# 写 _tmp/prompts.json（UTF-8, ensure_ascii=False, indent=2）
```

`build_prompt()` 用 `str.format` 把 CSV 字段与色系查表填进 `prompt_template.txt` 的占位符：`{SERIES} {COLOR} {CROWN} {ACCENT} {FOCUS} {NODES} {MOTIF4} {TEXTURE} {GLOW}`。**不要逐张手改提示词**——那会让快照与真值源脱节。

增量收紧某几张时（例如修 07/23 的厚金边），做法是 **追加**一段 `tighten` 文本到原提示词末尾，并同步写回 `_tmp/prompts.json` 对应键，而不是重写模板。这样其余 22 张不受影响，静态防回归检查也能对上。

## 5. 样张（必做）

挑 2–3 张覆盖不同色系与人物款，例如 `01`（冰雪蓝·雪峰）、`07`（暖金·暖锅）、`19`（结伴合影）。

**判样前必须合成到白底**：

```python
from PIL import Image
im = Image.open("output/01_晨岭初晓.png").convert("RGBA")
bg = Image.new("RGB", im.size, (255, 255, 255))
bg.paste(im, mask=im.getchannel("A"))
bg.save("_tmp/diag/01_white.jpg", quality=90)
```

透明 PNG 在黑色预览底上会把深色描边显示成「墨渍黑斑」，曾导致误判为生成缺陷。实测暗色像素绝对占比仅 0.7%–2.9%，白底对照完全干净。

合格样张**直接留用**，不重复生成。

## 6. 图生图批量生成

`ImageGen` 是 deferred tool：先加载 schema，再调用。

| 参数 | 值 | 说明 |
|---|---|---|
| `prompt` | `_tmp/prompts.json` 里对应键的**完整字符串** | 约 9800 字符，不得截断/摘要 |
| `image1` | `_tmp/ref_single_256.jpg` 绝对路径 | 风格参考 |
| `size` | `1024x1024` | **不要用 2048**，配参考图触发 5 MB 限制 |
| `quality` | `high` | |
| `background` | `transparent` | 实测不可靠，仍按不透明处理 |
| `revise` | `false` | 禁止平台改写提示词 |
| `output_dir` | 每张独立目录 `_tmp/raw_vN/pNNvN` | 防串号 |

**执行策略**：前台分批串行，每批 5–6 张，批内一张生成完、检查完、归位完再做下一张。后台并发 Agent 会在上下文压缩时被回收，且多 Agent 共用一个 `output_dir` 会串号。

**归位**（`place.py`）：

```bash
python scripts/place.py 01 "<ImageGen 返回的 localPath>"
```

它把图复制成 `_tmp/raw/pNN/v5.png` 并刷新 mtime；`find_raw()` 取目录内 mtime 最新的图，因此新图自动生效。**不要删除目录里的旧文件**——Windows 上批量删除会触发 safe-delete 锁超时，曾导致 11 号归位失败。

归位后核查 24 个目录的最新文件都是本轮新图：

```python
for i in range(1, 25):
    d = Path(f"_tmp/raw/p{i:02d}")
    newest = max((p for p in d.iterdir() if p.suffix in (".png",".jpg",".webp")),
                 key=lambda p: p.stat().st_mtime)
    assert newest.name == "v5.png"
```

## 7. 后期链

分批跑，避免一次 24 张在 2048² 上触发内存峰值 / SIGTERM：

```bash
python scripts/build_frames.py 01 02 03 04 05 06
python scripts/build_frames.py 07 08 09 10 11 12
python scripts/build_frames.py 13 14 15 16 17 18
python scripts/build_frames.py 19 20 21 22 23 24
```

每批都会更新 `_tmp/windows.json`（24 条固定 `DEFAULT_BOX`）。详见 `references/postprocess.md`。

## 8. 预览与总览

```bash
python scripts/make_preview.py
```

生成渐变雪山剪影占位头像、24 张 `output/preview/*_预览.jpg`、1 张 6×4 `output/00_总览_24款.jpg`。**总览不叠加任何编号/名称标签**（用户明确要求画面零文字），编号只保留在文件名。

## 9. 全量校验

```bash
python scripts/verify.py > _tmp/verify_stdout.txt 2>&1; echo $?
```

目标 `EXIT=0`、`0 BAD`。脚本计算量较大，单次运行可能需要数分钟，别用默认短超时。报告写在 `_tmp/verify_report.txt`。

失败时按这个顺序处理：

1. `ViewImage` 看成品，必要时**合成白底**再看。
2. 看对应原图，判断缺陷来自 AI 原图还是后期链。
3. AI 原图问题 → 追加收紧段落、重出该张、同步 `prompts.json`、重建该张成品。
4. 后期链问题 → 改 `build_frames.py`、重建全部。
5. 判据本身过时 → 量化 24 张分布 + 目视边界款，再重标定阈值，并写清「为什么不是放水」。

## 10. 交付核查

```bash
find output -maxdepth 1 -type f | wc -l          # 25 = 24 PNG + 1 总览
find output/preview -maxdepth 1 -type f | wc -l  # 24
find output -maxdepth 1 -type d                  # 只应有 preview
find output -type f ! -name "*.png" ! -name "*.jpg"   # 应为空
find output -type d \( -iname "*backup*" -o -iname "*备份*" \)  # 应为空
```

**交付目录旁不要留 `_backup` / `备份` 副本目录**，修改直接在正式版本上做。

## 增量迭代（用户给新反馈时）

不要一上来重出 24 张。按这个顺序收敛：

1. 把主观反馈拆成可验证维度（例：「太大」→ 顶部装饰带占比；「单调」→ 量化色箱数）。
2. 改 CSV / 模板 / 后期链中**真正对应的那一层**。
3. 出 2–3 张样张，白底目视确认方向。
4. 方向对了再全量重出；方向错了只改样张。
5. 重标定判据，新增护栏把改进固化（例：加「色彩丰富度」下界防再变单色）。
6. 更新 `PROMPT_VERSION`、白黑名单、`references/iteration-log.md`。

## v7 · 真实图像低重复边带

先读 `references/low-repetition.md`。这条路线不重写旧 24 款 CSV，也不把扩展模块伪装成 `build_frames.py` 的兼容替换。

1. 为每款记录图像来源、作者／机构、原图页与授权核对状态；用户参考图单独标明，不猜测角色形象。
2. 人物、食物、实物等主体款使用 `photo_ring_low_repetition.py` 的 `graphic_ring()` + `preserve_subject()`：只装裱一个主图窗口，横竖图分别适配边带，其他边用材质、细线和不同职能的小饰件平衡。
3. 非主体风景款至多 3 个不同景别的局部；连续全景是同一画面环绕，不再叠加重复卡片。
4. 主体款在 SVG 层补两个不同主题小饰件，避免低重复误做成低信息量；中央开窗不添加人物。
5. 北疆原稿只选顶部徽章、底部浮雕、左侧冰晶或右侧金属之一作为主饰件，原始图片另存备份并做 SHA-256 比对。
6. 逐款保存构图统计，并执行 `check_square_ring.py`。相似款报警时，先并排查看，再调整真实配色或构图，禁止放宽差异阈值。

最小几何验收：

```bash
python scripts/check_square_ring.py /path/to/100/PNGs --count 100
python scripts/check_square_ring.py /path/to/beijiang/PNGs --count 24 --window-mode connected
```

扩展模块依赖调用方提供主题字段、真实图像路径、完整方形 mask 和主题小饰件。交付时同时提供来源表；来源可访问不等于取得公开传播或商用授权。
