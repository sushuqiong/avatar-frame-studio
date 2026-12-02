# -*- coding: utf-8 -*-
"""P3 后期精修：24 张 AI 原图 -> 2048x2048 RGBA 透明头像框 PNG。

要点：
1) background=transparent 实测未生效，原图是白底 / 灰白棋盘格 RGB；用
   「色度 + 暗度 + 背景色距」三重判据净化，棋盘格暗格带淡粉/淡蓝色调也能清掉。
2) 平台右下角白色水印「AI生成 / WORKBUDDY」在纯背景区，按中性色清掉。
3) v4 关键改动：应验收反馈「太大 / 不需每款人物 / 形象不像可爱女生 / 雷同」，
   框体回到精致细巧——顶部只留一枚 12-15% 高的小徽章，头像开窗统一用
   config.DEFAULT_BOX（居中偏下 0.20-0.80 / 0.28-0.85）。细边框下逐张 BFS
   检测会把框外白底与开窗连成一片而误判，故 v4 直接用统一 box，既稳也不会
   切掉顶部小徽章与框顶线；find_window_box 保留作历史备用。
4) 外柔光基于「装饰自身 alpha」生成，只在新开窗区内清零，不再按固定中心方形清零。
5) v2 起画面与总览无任何文字/编号，文字层已禁用（config.TEXT_OVERLAY=False）；
   AI 侧亦禁止生成任何文字。
6) v5 清晰度修复（针对「模糊/不精致/效果奇怪」）：
   - 不再叠加 glow_layer 的高斯外柔光，改用干净硬边 + 细描边；
   - RGB 与 alpha 分离放大，UnsharpMask 只作用于 RGB，避免锐化 alpha
     在边缘产生亮暗振铃毛边；
   - 新增 clean_edges()：去孤立半透明噪点（磨砂颗粒）+ 中性区 alpha
     smoothstep 硬化，把糊边推向 0/255，彩色装饰 alpha 完全不动；
   - 外圈 12% 带内的低饱和半透明雾一律清零。
"""
import sys
import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

sys.path.insert(0, str(Path(__file__).parent))
from config import (
    CANVAS, SS, INNER_RADIUS_RATIO, OUTER_RADIUS_RATIO, INNER_RATIO,
    STROKE_W, GLOW_RADIUS, GLOW_ALPHA, GLOW_COLOR,
    FONT_PATH, FONT_SIZE_SHORT, FONT_SIZE_NUM, TEXT_FILL,
    STROKE_WIDTH, STROKE_FILL, TEXT_GLOW_RADIUS, TEXT_GLOW_COLOR, UNSHARP,
    TEXT_OVERLAY, COLOR_MAP, RAW, OUT, WINDOWS_JSON, DEFAULT_BOX,
    load_meta, out_png,
)

C = CANVAS
S_WIN = 256          # 开窗检测的降采样边长


def find_window_box(src):
    """逐张检测 AI 原图里模型自己画的中央近白「头像开窗」，返回 2048 坐标 box。

    v4 开窗居中且更大；用 256 降采样 BFS 找包含中央的近白连通块，多种子取最大块；
    若检测失败或形状不合理，回退到统一居中矩形 DEFAULT_BOX。
    """
    small = np.array(src.convert("RGB").resize(
        (S_WIN, S_WIN), Image.Resampling.LANCZOS)).astype(np.int16)
    bright = small.mean(2)
    sat = small.max(2) - small.min(2)
    white = (bright > 224) & (sat < 30)

    seen = np.zeros((S_WIN, S_WIN), bool)
    best = None
    for sy in range(int(S_WIN * 0.16), int(S_WIN * 0.84), 6):
        sx = S_WIN // 2
        if not white[sy, sx] or seen[sy, sx]:
            continue
        stack = [(sy, sx)]
        seen[sy, sx] = True
        pts = []
        while stack:
            y, x = stack.pop()
            pts.append((y, x))
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                ny, nx = y + dy, x + dx
                if 0 <= ny < S_WIN and 0 <= nx < S_WIN and white[ny, nx] and not seen[ny, nx]:
                    seen[ny, nx] = True
                    stack.append((ny, nx))
        if best is None or len(pts) > len(best):
            best = pts

    if best is None or len(best) < S_WIN * S_WIN * 0.05:
        return DEFAULT_BOX
    ys = [p[0] for p in best]
    xs = [p[1] for p in best]
    box = (int(min(xs) / S_WIN * C), int(min(ys) / S_WIN * C),
           int(max(xs) / S_WIN * C), int(max(ys) / S_WIN * C))
    bw = (box[2] - box[0]) / C
    bh = (box[3] - box[1]) / C
    top = box[1] / C
    if not (0.52 <= bw <= 0.76 and 0.52 <= bh <= 0.76 and 0.10 <= top <= 0.34):
        return DEFAULT_BOX
    return box


def build_ring_mask(box):
    """4x 超采样「外圆角方 - 自适应开窗圆角方」抗锯齿环带遮罩。"""
    S = C * SS
    m = Image.new("L", (S, S), 0)
    d = ImageDraw.Draw(m)
    d.rounded_rectangle((0, 0, S - 1, S - 1),
                        radius=int(S * OUTER_RADIUS_RATIO), fill=255)
    b = tuple(int(v * SS) for v in box)
    d.rounded_rectangle(b, radius=int((b[2] - b[0]) * INNER_RADIUS_RATIO), fill=0)
    m = m.filter(ImageFilter.GaussianBlur(radius=1.2 * SS))
    return m.resize((C, C), Image.Resampling.LANCZOS)


def find_raw(row):
    """每张原图落在独立目录 raw/pNN/，取该目录最新的一张。"""
    d = RAW / f"p{row['id']}"
    fs = [p for p in d.iterdir()
          if p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp")]
    if not fs:
        raise FileNotFoundError(f"缺少原图：{d}")
    return max(fs, key=lambda p: p.stat().st_mtime)


def soft_alpha(src):
    """按「色度 + 暗度 + 背景色距」抠底。"""
    arr = np.array(src.convert("RGBA")).copy()
    rgb = arr[..., :3].astype(np.float32)
    h, w, _ = rgb.shape
    sat = rgb.max(2) - rgb.min(2)
    bright = rgb.mean(2)

    chroma = np.clip((sat - 5.0) / 18.0, 0.0, 1.0)
    dark = np.clip((210.0 - bright) / 70.0, 0.0, 1.0)
    a = np.maximum(chroma, dark * 0.95)

    k = int(min(h, w) * 0.10)
    corner = np.concatenate([
        rgb[:k, :k].reshape(-1, 3), rgb[:k, -k:].reshape(-1, 3),
        rgb[-k:, :k].reshape(-1, 3), rgb[-k:, -k:].reshape(-1, 3),
    ]).astype(np.int32)
    q = (corner // 8) * 8
    packed = q[:, 0] * 65536 + q[:, 1] * 256 + q[:, 2]
    vals, cnts = np.unique(packed, return_counts=True)
    order = np.argsort(cnts)[::-1]
    cum = np.cumsum(cnts[order]) / len(packed)
    n = min(max(int(np.searchsorted(cum, 0.90)) + 1, 2), 8)
    top = vals[order[:n]]
    dist = np.full((h, w), 999.0, dtype=np.float32)
    tmp = np.empty((h, w), dtype=np.float32)
    tmp2 = np.empty((h, w), dtype=np.float32)
    for v in top:
        c = np.array([(int(v) >> 16) & 255, (int(v) >> 8) & 255, int(v) & 255],
                     dtype=np.float32)
        np.subtract(rgb[..., 0], c[0], out=tmp); np.abs(tmp, out=tmp)
        np.subtract(rgb[..., 1], c[1], out=tmp2); np.abs(tmp2, out=tmp2)
        np.maximum(tmp, tmp2, out=tmp)
        np.subtract(rgb[..., 2], c[2], out=tmp2); np.abs(tmp2, out=tmp2)
        np.maximum(tmp, tmp2, out=tmp)
        np.minimum(dist, tmp, out=dist)
    # v4：装饰是浅冰蓝/奶油金/柔粉的精致细线条，与棋盘格灰背景距离可能只有
    # 30-40；旧阈值 dist<42 & sat<42 会把它们整片误清。收紧为「只在真正接近
    # 中性背景色时清除」，保住带色调的浅色装饰。
    bglike = (dist < 26) & (sat < 22)
    a = np.where(bglike, a * 0.01, a)
    a = np.where((bright > 240) & (sat < 10), a * 0.04, a)

    y0, x0 = int(h * 0.90), int(w * 0.84)
    wm = sat[y0:, x0:] < 14
    a[y0:, x0:] = np.where(wm, a[y0:, x0:] * 0.04, a[y0:, x0:])

    arr[..., 3] = np.minimum((a * 255).astype(np.uint8), arr[..., 3])
    arr[..., :3] = rgb.astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


def apply_mask(layer, mask):
    layer.putalpha(ImageChops.multiply(layer.getchannel("A"), mask))
    return layer


def clean_edges(frame):
    """v5：去孤立半透明噪点 + 中性区 alpha 硬化，消除磨砂颗粒与糊边。

    AI 原图常带磨砂噪点质感和一圈外扩柔光雾，soft_alpha 会把它们变成
    大量低 alpha 的半透明像素，放大后就是「模糊、毛糙、不精致」。
    - 孤立噪点：某像素 alpha>0 但其 3x3 邻域均值很低 -> 清零；
    - 中性区（sat<48，即背景/雾/灰白边）alpha 做 smoothstep 硬化，
      把中间调推向 0 或 255，边缘变得利落；
    - 彩色装饰（sat>=48）alpha 完全不动，保住浅冰蓝/奶油金/柔粉细节。
    """
    arr = np.array(frame).copy()
    al = arr[..., 3].astype(np.float32)
    rgb = arr[..., :3].astype(np.int16)
    sat = rgb.max(2) - rgb.min(2)
    neutral = sat < 48

    # 3x3 盒式均值（BoxBlur radius=1 近似）
    local = np.array(Image.fromarray(al.astype(np.uint8), "L")
                     .filter(ImageFilter.BoxBlur(1))).astype(np.float32)
    isolated = neutral & (al > 0) & (local < 26)
    al[isolated] = 0.0

    # smoothstep 硬化：t=(a-40)/(215-40)，输出 s=t^2(3-2t)*255
    t = np.clip((al - 40.0) / 175.0, 0.0, 1.0)
    s = t * t * (3.0 - 2.0 * t) * 255.0
    al = np.where(neutral, s, al)
    arr[..., 3] = np.clip(al, 0, 255).astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


def glow_layer(frame, box):
    """基于装饰自身 alpha 的冷白外柔光；只在自适应开窗区内清零。"""
    a = np.array(frame.getchannel("A").filter(
        ImageFilter.GaussianBlur(GLOW_RADIUS))).copy()
    x0, y0, x1, y1 = box
    pad = int(C * 0.02)
    a[max(0, y0 + pad):min(C, y1 - pad), max(0, x0 + pad):min(C, x1 - pad)] = 0
    a = Image.fromarray(a, "L").point(lambda v: int(v * GLOW_ALPHA / 255))
    g = Image.new("RGBA", (C, C), GLOW_COLOR + (0,))
    g.putalpha(a)
    return g


def stroke_layer(row, mask, box):
    """紧贴自适应开窗边界的 1-3px 银白/香槟金细描边。"""
    layer = Image.new("RGBA", (C, C), (0, 0, 0, 0))
    ImageDraw.Draw(layer).rounded_rectangle(
        box, radius=int((box[2] - box[0]) * INNER_RADIUS_RATIO),
        outline=COLOR_MAP[row["color"]]["stroke"], width=STROKE_W)
    return apply_mask(layer, mask)


def text_layer(row):
    """旧文字层（v2 起不参与渲染，仅保留供 verify.py 复现几何做防回归）。"""
    layer = Image.new("RGBA", (C, C), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    f_short = ImageFont.truetype(FONT_PATH, FONT_SIZE_SHORT, index=0)
    f_num = ImageFont.truetype(FONT_PATH, FONT_SIZE_NUM, index=0)
    short, num = row["short"], row["id"]
    seal = COLOR_MAP[row["color"]]["seal"]

    if row["text_pos"] == "top_banner":
        bb = d.textbbox((0, 0), short, font=f_short, stroke_width=STROKE_WIDTH)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        cx, top = C // 2, int(C * 0.052)
        pad = 22
        d.rounded_rectangle((cx - tw // 2 - pad, top - 8,
                             cx + tw // 2 + pad, top + th + 10),
                            radius=(th + 18) // 2,
                            fill=(255, 255, 255, 76), outline=seal, width=2)
        d.text((cx - tw // 2 - bb[0], top - bb[1]), short,
               font=f_short, fill=TEXT_FILL,
               stroke_width=STROKE_WIDTH, stroke_fill=STROKE_FILL)
        nb = d.textbbox((0, 0), num, font=f_num)
        d.text((C // 2 - (nb[2] - nb[0]) / 2 - nb[0], top + th + 22), num,
               font=f_num, fill=TEXT_FILL, stroke_width=2, stroke_fill=STROKE_FILL)
    else:
        x = int(C * 0.052)
        y = int(C * 0.655)
        step = FONT_SIZE_SHORT + 8
        y_start = y
        y_end = y + step * len(short)
        d.rounded_rectangle((x - 16, y_start - 16,
                             x + FONT_SIZE_SHORT + 16, y_end + 62),
                            radius=20, fill=(255, 255, 255, 66),
                            outline=seal, width=2)
        for ch in short:
            d.text((x, y), ch, font=f_short, fill=TEXT_FILL,
                   stroke_width=STROKE_WIDTH, stroke_fill=STROKE_FILL)
            y += step
        d.text((x + 6, y_end + 8), num, font=f_num, fill=TEXT_FILL,
               stroke_width=2, stroke_fill=STROKE_FILL)
    return layer


def text_glow(layer):
    a = layer.getchannel("A").filter(ImageFilter.GaussianBlur(TEXT_GLOW_RADIUS))
    a = a.point(lambda v: int(v * 0.35))
    g = Image.new("RGBA", (C, C), TEXT_GLOW_COLOR + (0,))
    g.putalpha(a)
    return g


def build_one(row, boxes):
    raw = Image.open(find_raw(row)).convert("RGB")
    # v4 固定开窗：细边框下 BFS 常把框外白底与开窗连成一片而误判，
    # 且模型稳定把框顶线画在 y≈0.28；直接用统一 box 最稳，也不会切掉顶部小徽章。
    box = DEFAULT_BOX
    boxes[row["id"]] = list(box)
    mask = build_ring_mask(box)

    # 抠底在原始分辨率（1024）完成再放大到 2048：峰值内存降为 1/4。
    # v5：RGB 与 alpha 分离放大，只锐化 RGB —— 对 alpha 做 UnsharpMask 会在
    # 边缘产生亮暗振铃毛边，这正是「模糊、不精致」的后期来源之一。
    alpha_layer = soft_alpha(raw)
    if alpha_layer.size != (C, C):
        rgb_big = alpha_layer.convert("RGB").resize(
            (C, C), Image.Resampling.LANCZOS)
        rgb_big = rgb_big.filter(ImageFilter.UnsharpMask(*UNSHARP))
        a_big = alpha_layer.getchannel("A").resize(
            (C, C), Image.Resampling.LANCZOS)
        alpha_layer = rgb_big.convert("RGBA")
        alpha_layer.putalpha(a_big)

    frame = apply_mask(alpha_layer, mask)
    frame = clean_edges(frame)

    # 清除 AI 原图自带的低 alpha 暖色喷溅雾边（实体装饰不受影响）
    fa = np.array(frame)
    fal, frgb = fa[..., 3], fa[..., :3].astype(np.int16)
    fsat = frgb.max(2) - frgb.min(2)
    fbr = frgb.mean(2)
    fal[(fal > 0) & (fal < 48) & (fbr > 180) & (fsat < 75)] = 0

    # v5：外圈 12% 带内的低饱和半透明雾一律清零（AI 常画一圈外扩柔光雾）
    ring = np.zeros((C, C), bool)
    m = int(C * 0.12)
    ring[:m, :] = ring[-m:, :] = True
    ring[:, :m] = ring[:, -m:] = True
    out_mist = ring & (fal > 0) & (fal < 205) & (fsat < 55) & (fbr > 168)
    fal[out_mist] = 0
    frame = Image.fromarray(fa, "RGBA")

    # v5：不再叠加 glow_layer 的高斯外柔光，改用干净硬边 + 细描边，
    # 解决「框外一圈模糊光晕/粉色雾边」。
    canvas = frame
    canvas = Image.alpha_composite(canvas, stroke_layer(row, mask, box))

    if TEXT_OVERLAY:                       # v2 起恒为 False
        tl = text_layer(row)
        tg = apply_mask(text_glow(tl), mask)
        tl = apply_mask(tl, mask)
        canvas = Image.alpha_composite(canvas, tg)
        canvas = Image.alpha_composite(canvas, tl)

    assert canvas.mode == "RGBA" and canvas.size == (C, C)
    canvas.save(out_png(row), "PNG", optimize=True)
    return canvas, box


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = load_meta()
    boxes = {}
    if WINDOWS_JSON.exists():
        try:
            boxes = json.loads(WINDOWS_JSON.read_text(encoding="utf-8"))
        except Exception:
            boxes = {}
    print(f"v5 固定居中开窗 + 干净硬边：开窗统一 {DEFAULT_BOX}，无外柔光 / 去噪点 / alpha 硬化")
    only = sys.argv[1:] if len(sys.argv) > 1 else None
    done = 0
    for r in rows:
        if only and r["id"] not in only:
            continue
        try:
            _, box = build_one(r, boxes)
            done += 1
            print(f"  [{r['id']}] {r['name']}  开窗 {box}  ->  {out_png(r).name}")
        except FileNotFoundError as e:
            print(f"  [{r['id']}] 跳过（无原图）：{e}")
    WINDOWS_JSON.write_text(json.dumps(boxes, ensure_ascii=False, indent=2),
                            encoding="utf-8")
    print(f"完成 {done} 张；开窗记录 {len(boxes)} 条 -> {WINDOWS_JSON.name}")


if __name__ == "__main__":
    main()
