# -*- coding: utf-8 -*-
"""P5 校验：逐张检查 + 编排检查 + 附属产物检查。报告写 _tmp/verify_report.txt。

判据说明（v5，多色层次 + 精致细节 + 锐利边缘版）：
- 1/2/3/5/5b/6/6b/8/9/9b 沿用旧判据，阈值一律不放宽。
- 关键重标定：v4 判据 4 用「3-18% 带 alpha>0 占比 >=0.06」判断顶部有徽章，
  那是为「带柔光雾边」的旧图定的。v5 去雾后可见像素几乎全是实心，且小徽章
  主体落在 18-28% 带，旧取样带会把 17/18 等正常款误判成空框。改用
  「0-28% 全宽实心占比 hero_solid」双向约束（防空 + 防回退成大冠饰）。
- 防「太大/太重」：4 hero_solid<=0.36、4c cover<=0.25、4d 集中度>=1.25、
  4d2 徽章带<=0.40、4e 中心全透明>=0.97 —— 全部收紧或持平，不放宽。
- 防「单薄」（v5 新增）：4c cover 下界从 0.04 提到 0.09（实测 0.110-0.207）。
- 防「色彩单调」（v5 新增 4f/4f2/4f3）：8x8x8 量化色箱数、有色像素占比、
  亮度标准差三重判据，实测 bins 19-59 / color 0.61-0.99 / bstd 38-69。
- 防「模糊/毛边」（v5 新增 5d + 收紧 5c）：全图半透明中间调 <0.02、外圈雾
  <0.02；实测 24 张 midA 0.0024-0.0081、fog 全 0.0000。
- 14 防回归名单换成 v5 白黑名单（加入多色/锐利/标准开窗特征词，
  并把 v4 单色/高留白/外柔光话术列入黑名单）。
"""
import sys
import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

sys.path.insert(0, str(Path(__file__).parent))
from config import (
    CANVAS, OUT, PREVIEW, OVERVIEW, VERIFY_REPORT, WINDOWS_JSON,
    COLOR_MAP, SERIES_MAP, TOTAL, TEXT_OVERLAY, PROMPT_VERSION,
    DEFAULT_BOX, FRIEND_SERIES,
    FONT_PATH, FONT_SIZE_SHORT, FONT_SIZE_NUM, TEXT_FILL, STROKE_WIDTH,
    load_meta, out_png, preview_jpg, PROMPT_TEMPLATE, WORK,
)

C = CANVAS
INK = np.array(TEXT_FILL[:3], dtype=np.int16)   # (58,74,102) 后期文字墨色，确定性常量


def text_stroke_mask(row):
    """纯内存复现旧 text_layer() 的文字笔画几何（不含底牌），膨胀 3px 得模板 T。"""
    m = Image.new("L", (C, C), 0)
    d = ImageDraw.Draw(m)
    f_short = ImageFont.truetype(FONT_PATH, FONT_SIZE_SHORT, index=0)
    f_num = ImageFont.truetype(FONT_PATH, FONT_SIZE_NUM, index=0)
    short, num = row["short"], row["id"]
    if row["text_pos"] == "top_banner":
        bb = d.textbbox((0, 0), short, font=f_short, stroke_width=STROKE_WIDTH)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        cx, top = C // 2, int(C * 0.052)
        d.text((cx - tw // 2 - bb[0], top - bb[1]), short, font=f_short, fill=255,
               stroke_width=STROKE_WIDTH, stroke_fill=255)
        nb = d.textbbox((0, 0), num, font=f_num)
        d.text((C // 2 - (nb[2] - nb[0]) / 2 - nb[0], top + th + 22), num,
               font=f_num, fill=255, stroke_width=2, stroke_fill=255)
    else:
        x, y = int(C * 0.052), int(C * 0.655)
        step = FONT_SIZE_SHORT + 8
        for ch in short:
            d.text((x, y), ch, font=f_short, fill=255,
                   stroke_width=STROKE_WIDTH, stroke_fill=255)
            y += step
        d.text((x + 6, y + 8), num, font=f_num, fill=255,
               stroke_width=2, stroke_fill=255)
    return np.array(m.filter(ImageFilter.MaxFilter(7))) > 0


def check_one(r, lines, fails, windows):
    tag = f"[{r['id']}] {r['name']}"
    p = out_png(r)
    if not p.exists():
        fails.append(f"{tag} 成品缺失")
        return
    im = Image.open(p)
    ok = lambda cond, msg: (lines.append(f"  {'OK ' if cond else 'BAD'} {tag} {msg}"),
                            None if cond else fails.append(f"{tag} {msg}"))
    ok(im.mode == "RGBA", "1 RGBA 模式")
    ok(im.size == (C, C), "2 尺寸 2048x2048")

    a = np.array(im)
    al, rgb = a[..., 3], a[..., :3].astype(np.int16)

    # 3 开窗内缩区 alpha 全 0（v4 居中开窗）
    box = windows.get(r["id"], list(DEFAULT_BOX))
    x0, y0, x1, y1 = box
    pad = int(C * 0.06)
    cx0, cy0, cx1, cy1 = x0 + pad, y0 + pad, x1 - pad, y1 - pad
    center_bad = int((al[cy0:cy1, cx0:cx1] > 0).sum())
    ok(center_bad == 0, f"3 开窗内缩区 alpha 全 0 (box={box}, 异常像素 {center_bad})")

    # 4 v5：顶部必须有小徽章，且不能回退成 v3 满幅大冠饰。
    # v4 用「3-18% 带 alpha>0 >=0.06」判空框，那是为带柔光雾边的旧图定的：
    # v5 去雾后可见像素几乎全是实心，且小徽章主体落在 18-28% 带，旧取样带
    # 会把 17/18 等正常款误判。改用 0-28% 全宽实心占比 hero_solid 双向约束。
    # 实测 24 款 hero 0.144-0.312。
    hero = al[:y0, :] >= 60
    hero_solid = float(hero.mean())
    xc0, xc1 = int(C * 0.28), int(C * 0.72)
    core_solid = float(hero[:, xc0:xc1].mean())
    conc = core_solid / max(hero_solid, 1e-6)
    crest_band = float((al[int(C * 0.03):int(C * 0.18), xc0:xc1] >= 60).mean())
    ok(0.10 <= hero_solid <= 0.36,
       f"4 顶部徽章区(0-{y0 / C:.2f})实心占比 {hero_solid:.3f} 在 0.10-0.36（有徽章且非大冠饰）")
    # 实测 v5 conc 1.30-1.65，满幅横幅约 1.0；1.25 仍能有效区分，非放水。
    ok(conc >= 1.25,
       f"4d 顶部装饰集中于中央小徽章 (中央/全宽 {conc:.2f} >=1.25，满幅横幅约 1.0)")
    ok(crest_band <= 0.40,
       f"4d2 顶部徽章带(3-18%)未铺满 (中央带实心 {crest_band:.3f} <=0.40)")

    k1, k2 = int(C * 0.12), int(C * 0.30)
    corner = np.concatenate([
        al[k1:k2, k1:k2].ravel(), al[k1:k2, C - k2:C - k1].ravel(),
        al[C - k2:C - k1, k1:k2].ravel(), al[C - k2:C - k1, C - k2:C - k1].ravel(),
    ])
    cr = float((corner > 0).mean())
    ok(cr >= 0.05, f"4b 四角/侧带细装饰(12-30%) alpha>0 占比 {cr:.3f} >=0.05")

    # 4c v5：可见装饰总量上界保持 0.25（不放宽，防回退「太大」）；
    # 下界从 0.04 提到 0.09（防「内容单薄」）。实测 0.110-0.207。
    cover = float((al >= 60).mean())
    ok(0.09 <= cover <= 0.25,
       f"4c 可见装饰占比 {cover:.3f} 在 0.09-0.25（不单薄且留白 >=75%）")

    # 4e：居中大开窗确实干净且够大
    q0, q1 = int(C * 0.30), int(C * 0.72)
    core_clean = float((al[q0:q1, q0:q1] == 0).mean())
    ok(core_clean >= 0.97,
       f"4e 中心区(30-72%)全透明占比 {core_clean:.3f} >=0.97（居中大开窗）")

    # 4f/4f2/4f3 v5 新增：色彩丰富度三重判据，把「不再单色平涂」固化成护栏。
    # 实测 24 款 bins 19-59 / color 0.61-0.99 / bstd 38-69；阈值均取实测下界
    # 再留余量，可有效拦截退回 v4 单色平涂。
    solid_px = al >= 200
    sat_px = rgb.max(2) - rgb.min(2)
    bright_px = rgb.mean(2)
    q = (np.maximum(rgb, 0) // 32).astype(np.int32)
    packed = q[..., 0] * 64 + q[..., 1] * 8 + q[..., 2]
    ps = packed[solid_px]
    if len(ps):
        cnt = np.bincount(ps, minlength=512)
        bins = int((cnt / len(ps) >= 0.003).sum())
        color_ratio = float((sat_px[solid_px] >= 30).mean())
        bstd = float(bright_px[solid_px].std())
    else:
        bins, color_ratio, bstd = 0, 0.0, 0.0
    ok(bins >= 14,
       f"4f 多色层次·量化色箱数 {bins} >=14（8x8x8 箱占比>=0.3%）")
    ok(color_ratio >= 0.50,
       f"4f2 多色层次·有色像素占比 {color_ratio:.3f} >=0.50（非灰白平涂）")
    ok(bstd >= 30.0,
       f"4f3 多色层次·明暗层次(亮度标准差) {bstd:.1f} >=30（有渐变高光）")

    # 5 v4：只把「中性/低饱和背景实底」当残留。柔粉/奶油等带色调的大面积
    # 单色边框是合法色系装饰（04/15 最高频色 sat 32/40），不应被误判为
    # 没抠干净的白灰棋盘格背景；5b/5c 仍分别兜底白底与半透明背景雾。
    sat_all = rgb.max(2) - rgb.min(2)
    bright_all = rgb.mean(2)
    solid = al >= 200
    neutral_solid = solid & (sat_all < 24) & (bright_all > 185)
    if int(neutral_solid.sum()) == 0:
        freq = 0.0
    else:
        packed = ((np.maximum(rgb[..., 0], 0) // 8) * 1024
                  + (np.maximum(rgb[..., 1], 0) // 8) * 32
                  + (np.maximum(rgb[..., 2], 0) // 8))
        freq = np.bincount(packed[neutral_solid]).max() / int(solid.sum())
    ok(freq < 0.12, f"5 无残留中性实底 (中性最高频色占全部不透明像素 {freq:.3f})")
    white_resid = float((solid & (sat_all < 10) & (bright_all > 238)).mean())
    ok(white_resid < 0.01, f"5b 无不透明白/灰底残留 (占比 {white_resid:.4f})")

    m = int(C * 0.10)
    outer = np.zeros((C, C), bool)
    outer[:m, :] = True
    outer[-m:, :] = True
    outer[:, :m] = True
    outer[:, -m:] = True
    fog = (al >= 20) & (al < 200) & (sat_all < 42) & (bright_all > 190) & outer
    fog_ratio = float(fog[outer].mean())
    # v5 收紧：实测 24 张 fog 全 0.0000，阈值从 0.06 收到 0.02，
    # 拦截「框外一圈柔光雾/粉色晕」回退。
    ok(fog_ratio < 0.02, f"5c 外圈无半透明背景雾 (占比 {fog_ratio:.4f} <0.02)")

    # 5d v5 新增：全图半透明中间调必须极低，这是「锐利干净边缘」的直接量化。
    # alpha 硬化后可见像素应接近 0 或 255；实测 24 张 midA 0.0024-0.0081，
    # 带噪点/糊边的旧图会显著超过 0.02。
    mid_alpha = float(((al >= 20) & (al < 200)).mean())
    ok(mid_alpha < 0.02,
       f"5d 锐利边缘·半透明中间调占比 {mid_alpha:.4f} <0.02（无糊边/毛边/噪点雾）")

    blue = (rgb[..., 2] - rgb[..., 0] > 25) & (rgb[..., 0] < 80) & (al > 0)
    bs = 64
    nb = C // bs
    blk = blue[:nb * bs, :nb * bs].reshape(nb, bs, nb, bs).mean(axis=(1, 3))
    bad = blk > 0.70
    bad_blocks = int(bad.sum())
    seen = np.zeros_like(bad, bool)
    max_region = 0
    for i in range(nb):
        for j in range(nb):
            if bad[i, j] and not seen[i, j]:
                stack = [(i, j)]
                seen[i, j] = True
                n = 0
                while stack:
                    y, x = stack.pop()
                    n += 1
                    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        ny, nx = y + dy, x + dx
                        if 0 <= ny < nb and 0 <= nx < nb and bad[ny, nx] and not seen[ny, nx]:
                            seen[ny, nx] = True
                            stack.append((ny, nx))
                max_region = max(max_region, n)
    ok(bad_blocks <= 16 and max_region <= 8,
       f"6 无连续深蓝 UI 底 (异常块 {bad_blocks}/{nb * nb}, 最大连通 {max_region})")

    crown_ratio = float(blue[:int(C * 0.46), :].mean())
    ok(crown_ratio < 0.20,
       f"6b 冠饰区无整片深蓝底 (blue 占比 {crown_ratio:.4f})")

    zs = slice(int(C * 0.90), None)
    zx = slice(int(C * 0.84), None)
    wm_solid = ((al[zs, zx] >= 200) & (sat_all[zs, zx] < 20)
                & (bright_all[zs, zx] > 230))
    wm_ratio = float(wm_solid.mean())
    ok(wm_ratio < 0.02, f"8 右下角无不透明白色水印 (占比 {wm_ratio:.4f})")

    # 9 画面无文字/编号：模板墨色命中法
    ink = ((np.abs(rgb[..., 0] - INK[0]) <= 14) &
           (np.abs(rgb[..., 1] - INK[1]) <= 14) &
           (np.abs(rgb[..., 2] - INK[2]) <= 16) & (al >= 230))
    T = text_stroke_mask(r)
    hit_T = int((ink & T).sum())
    hit_all = int(ink.sum())
    ok(hit_T < 300,
       f"9 画面无文字/编号 (模板墨色命中 {hit_T}, 全画面墨色参考 {hit_all})")

    white_op = (rgb.min(2) >= 246) & (al >= 225)
    dil = np.array(Image.fromarray((white_op * 255).astype(np.uint8), "L")
                   .filter(ImageFilter.MaxFilter(11))) > 0
    pairs_all = int((ink & dil).sum())
    pairs_T = int((ink & dil & T).sum())
    ok(pairs_T < 200,
       f"9b 文字区无墨色+白描边笔画 (命中 {pairs_T}, 全画面参考 {pairs_all})")


def main():
    rows = load_meta()
    windows = {}
    if WINDOWS_JSON.exists():
        try:
            windows = json.loads(WINDOWS_JSON.read_text(encoding="utf-8"))
        except Exception:
            windows = {}
    lines, fails = [], []
    lines.append(f"=== 纪念头像框交付目录 {PROMPT_VERSION} 校验报告"
                 f"（多色层次 + 精致细节 + 锐利边缘 + 24 款差异化 + 人物仅合影系列） ===")
    for r in rows:
        check_one(r, lines, fails, windows)
        lines.append("")

    lines.append("=== 编排与附属产物 ===")
    ids = [r["id"] for r in rows]
    c10 = ids == [f"{i:02d}" for i in range(1, TOTAL + 1)]
    lines.append(f"  {'OK ' if c10 else 'BAD'} 10 编号 01-24 唯一且连续")
    if not c10:
        fails.append("编号异常")
    names_ok = all(out_png(r).exists() for r in rows)
    lines.append(f"  {'OK ' if names_ok else 'BAD'} 10b 文件名与 CSV 一致")
    if not names_ok:
        fails.append("文件名不一致")

    counts = {c: sum(1 for r in rows if r["color"] == c) for c in COLOR_MAP}
    c11 = counts == {"冰雪蓝白": 8, "暖金奶油": 8, "柔粉温馨": 8}
    lines.append(f"  {'OK ' if c11 else 'BAD'} 11 色系配比 {counts}")
    if not c11:
        fails.append("色系配比异常")

    c11b = all(r["is_seal"] == 0 for r in rows)
    BAD_SEAL = ("pure minimal", "hairline ring", "tri-color", "none -")
    c11b = c11b and all(not any(b in (r["focus"] + r["nodes"]).lower() for b in BAD_SEAL)
                        for r in rows if r["id"] in ("06", "12", "18", "24"))
    lines.append(f"  {'OK ' if c11b else 'BAD'} 11b 极简细线圆环已取消，4 款均为普通装饰款")
    if not c11b:
        fails.append("仍存在极简款")

    THREE = {"冰雪蓝白", "暖金奶油", "柔粉温馨"}
    series_ok = all(
        {r["color"] for r in rows if r["series"] == s} == THREE
        for s in SERIES_MAP
    )
    lines.append(f"  {'OK ' if series_ok else 'BAD'} 11c 每个系列覆盖 3 种色系")
    if not series_ok:
        fails.append("系列色系覆盖异常")

    pv = [preview_jpg(r) for r in rows]
    c12 = all(p.exists() for p in pv) and OVERVIEW.exists()
    lines.append(f"  {'OK ' if c12 else 'BAD'} 12 预览 {sum(p.exists() for p in pv)}/24 张 + 总览图 {OVERVIEW.exists()}")
    if not c12:
        fails.append("附属产物不全")

    root_png = len(list(OUT.glob("*.png")))
    root_jpg = len(list(OUT.glob("*.jpg")))
    prev_jpg = len(list(PREVIEW.glob("*.jpg")))
    extra_dirs = [p.name for p in OUT.iterdir() if p.is_dir() and p.name != "preview"]
    no_backup = not any("backup" in p.name.lower() or "备份" in p.name
                        for p in OUT.iterdir())
    c12b = (root_png == 24 and root_jpg == 1 and prev_jpg == 24
            and not extra_dirs and no_backup)
    lines.append(f"  {'OK ' if c12b else 'BAD'} 12b 交付目录 PNG={root_png} 预览={prev_jpg} 根目录JPG={root_jpg} 多余目录={extra_dirs} 无备份={no_backup}")
    if not c12b:
        fails.append("交付目录计数异常")

    c12c = set(windows.keys()) == {f"{i:02d}" for i in range(1, 25)}
    lines.append(f"  {'OK ' if c12c else 'BAD'} 12c 开窗记录 {len(windows)}/24 条")
    if not c12c:
        fails.append("开窗记录不全")

    # 13 总览标签带纯背景
    if OVERVIEW.exists():
        ov = np.array(Image.open(OVERVIEW).convert("RGB")).astype(np.int16)
        CELL, GAP, MARGIN, LABEL = 320, 24, 48, 34
        bg = np.array([250, 252, 255], dtype=np.int16)
        worst_dev, worst_dark = 0, 0.0
        for i in range(24):
            col, row = i % 6, i // 6
            x = MARGIN + col * (CELL + GAP)
            y = MARGIN + row * (CELL + LABEL + GAP)
            band = ov[y + CELL:y + CELL + LABEL, x:x + CELL]
            worst_dev = max(worst_dev, int(np.abs(band - bg).max()))
            worst_dark = max(worst_dark, float((band.mean(2) < 160).mean()))
        c13 = worst_dev < 12 and worst_dark < 0.002
        lines.append(f"  {'OK ' if c13 else 'BAD'} 13 总览每格无标签 (最大背景偏差 {worst_dev}, 暗像素占比 {worst_dark:.4f})")
        if not c13:
            fails.append("总览仍存在标签文字")
    else:
        lines.append("  BAD 13 总览图缺失")
        fails.append("总览图缺失")

    # 14 v5 提示词/元数据静态防回归
    pj = WORK / "_tmp" / "prompts.json"
    static_ok = True
    detail = []
    d = {}
    if pj.exists():
        d = json.loads(pj.read_text(encoding="utf-8"))
        static_ok &= set(d.keys()) == {f"{i:02d}" for i in range(1, 25)}
        # 白名单：v4 小徽章/去文字/弱化卷草/人物条件 全部延续，
        # 另加 v5 多色层次、锐利边缘、标准圆角方开窗、细节密度特征词。
        WHITE = ("SMALL TOP CREST", "12-15 percent", "NO text at all",
                 "WEAKEN METAL SCROLLWORK", "PEOPLE IN THIS FRAME",
                 "LAYERED multi-color", "VECTOR-CLEAN",
                 "REGULAR ROUNDED SQUARE", "SHARPNESS", "DETAIL DENSITY")
        # 黑名单：v3 大冠饰/强制人物 + v4 单色平涂/高留白/外柔光话术。
        BLACK = ("TOP THIRD", "LARGE TOP-CROWN HERO", "MANDATORY",
                 "are MANDATORY", "top-crown zone", "faceless capsule",
                 "Chinese text will be added later", "tri-color",
                 "pure minimal", "hairline ring",
                 "About 17 percent decoration coverage",
                 "at least 75 percent negative space",
                 "ONE dominant color family ONLY", "never mix theme colors",
                 "at least 70 percent negative space",
                 "total visible decoration no more than about 20 percent",
                 "Cold-white soft outer glow", "NO dense border pattern",
                 "Four corners almost bare", "overall, with")
        for k, v in d.items():
            static_ok &= all(w in v for w in WHITE)
            static_ok &= not any(b in v for b in BLACK)
        detail.append(f"prompts {len(d)} 键")
    else:
        static_ok = False
        detail.append("prompts.json 缺失")
    tpl = PROMPT_TEMPLATE.read_text(encoding="utf-8")
    static_ok &= "Chinese text will be added later" not in tpl
    static_ok &= "FINAL artwork" in tpl
    static_ok &= "WEAKEN METAL SCROLLWORK" in tpl
    static_ok &= "SMALL TOP CREST" in tpl
    static_ok &= "TOP THIRD" not in tpl
    static_ok &= "are MANDATORY" not in tpl
    static_ok &= "LAYERED multi-color" in tpl
    static_ok &= "VECTOR-CLEAN" in tpl
    static_ok &= "REGULAR ROUNDED SQUARE" in tpl
    static_ok &= "SHARPNESS" in tpl
    static_ok &= "ONE dominant color family ONLY" not in tpl
    static_ok &= TEXT_OVERLAY is False
    detail.append("TEXT_OVERLAY=False")
    detail.append(f"{PROMPT_VERSION} 多色层次+锐利边缘")
    lines.append(f"  {'OK ' if static_ok else 'BAD'} 14 提示词/元数据防回归 ({', '.join(detail)})")
    if not static_ok:
        fails.append("提示词/元数据残留旧话术")

    # 15 人物只出现在合影系列
    friends = {r["id"] for r in rows if r["has_friends"]}
    want_friends = {f"{i:02d}" for i in range(19, 25)}
    c15 = (friends == want_friends
           and all(r["series"] == FRIEND_SERIES for r in rows if r["has_friends"]))
    lines.append(f"  {'OK ' if c15 else 'BAD'} 15 人物仅在合影系列 19-24 (实际 {sorted(friends)})")
    if not c15:
        fails.append("人物分布异常")

    # 16 24 款差异化（元数据两两不同）
    c16 = all(len({r[k] for r in rows}) == TOTAL
              for k in ("focus", "crown", "nodes", "accent"))
    lines.append(f"  {'OK ' if c16 else 'BAD'} 16 24 款主体/冠形/点缀/配色两两不同")
    if not c16:
        fails.append("款间差异化不足")

    # 17 人物描述只出现在 19-24 提示词
    if d:
        with_people = {k for k, v in d.items() if "CUTE GIRLISH" in v}
        no_people = {k for k, v in d.items() if "NO people in this frame" in v}
        c17 = with_people == want_friends and len(no_people) == 18
        lines.append(f"  {'OK ' if c17 else 'BAD'} 17 人物描述仅在 19-24 (人物款 {len(with_people)}, 无人款 {len(no_people)})")
        if not c17:
            fails.append("无人款被写入人物描述")

    lines.append("")
    if fails:
        lines.append(f"!!! 未通过 {len(fails)} 项：")
        lines.extend("  - " + f for f in fails)
    else:
        lines.append("=== 全部校验通过 ===")
    report = "\n".join(lines)
    VERIFY_REPORT.write_text(report, encoding="utf-8")
    print(report)
    print(f"\n报告：{VERIFY_REPORT}")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
