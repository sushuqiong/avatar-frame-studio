# -*- coding: utf-8 -*-
"""P4 预览与总览：渐变雪山剪影占位头像 -> 24 张叠戴 JPG + 1 张 6x4 总览拼图。"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).parent))
from config import (
    CANVAS, AVATAR_PLACEHOLDER, OUT, PREVIEW, OVERVIEW,
    load_meta, out_png, preview_jpg,
)

C = CANVAS


def make_placeholder():
    """冰雪蓝 -> 暖奶油竖向渐变 + 远山/云杉剪影 + 淡柔粉霞光。不用真人、不用网络图。"""
    top = np.array([220, 235, 255], dtype=np.float32)
    bot = np.array([255, 243, 224], dtype=np.float32)
    t = np.linspace(0, 1, C, dtype=np.float32)[:, None, None]
    arr = (top[None, None, :] * (1 - t) + bot[None, None, :] * t)
    arr = np.repeat(arr, C, axis=1)
    # 淡柔粉霞光带
    y0, y1 = int(C * 0.32), int(C * 0.56)
    band = np.linspace(0, 1, y1 - y0, dtype=np.float32)[:, None, None]
    glow = np.array([255, 214, 224], dtype=np.float32)
    arr[y0:y1] = arr[y0:y1] * (1 - 0.20 * band) + glow[None, None, :] * (0.20 * band)
    im = Image.fromarray(arr.clip(0, 255).astype(np.uint8), "RGB")
    d = ImageDraw.Draw(im, "RGBA")

    # 远山剪影（低饱和蓝灰）
    d.polygon([
        (0, int(C * 0.74)), (int(C * 0.10), int(C * 0.56)), (int(C * 0.20), int(C * 0.70)),
        (int(C * 0.36), int(C * 0.47)), (int(C * 0.50), int(C * 0.66)),
        (int(C * 0.66), int(C * 0.50)), (int(C * 0.80), int(C * 0.68)),
        (C, int(C * 0.57)), (C, C), (0, C),
    ], fill=(146, 176, 206, 150))
    # 雪顶高光
    d.polygon([
        (int(C * 0.31), int(C * 0.545)), (int(C * 0.36), int(C * 0.47)),
        (int(C * 0.41), int(C * 0.545)), (int(C * 0.385), int(C * 0.52)),
        (int(C * 0.36), int(C * 0.55)), (int(C * 0.335), int(C * 0.52)),
    ], fill=(250, 253, 255, 210))
    # 云杉剪影
    def spruce(cx, base, hgt, wid):
        for i in range(3):
            y = base - int(hgt * (0.55 + 0.22 * i))
            w = int(wid * (1 - 0.22 * i))
            d.polygon([(cx, y - int(hgt * 0.42)), (cx - w, y), (cx + w, y)],
                      fill=(78, 120, 108, 170))
        d.rectangle((cx - 5, base - 12, cx + 5, base + 20), fill=(96, 122, 108, 170))
    for cx, base, hgt, wid in [
        (int(C * 0.13), int(C * 0.80), 210, 52), (int(C * 0.19), int(C * 0.83), 160, 40),
        (int(C * 0.79), int(C * 0.81), 200, 50), (int(C * 0.86), int(C * 0.84), 150, 38),
        (int(C * 0.47), int(C * 0.86), 130, 32),
    ]:
        spruce(cx, base, hgt, wid)
    im.save(AVATAR_PLACEHOLDER)
    return im


def make_previews(rows, avatar):
    PREVIEW.mkdir(parents=True, exist_ok=True)
    for r in rows:
        frame = Image.open(out_png(r)).convert("RGBA")
        comp = Image.alpha_composite(avatar.convert("RGBA"), frame).convert("RGB")
        comp = comp.resize((1024, 1024), Image.Resampling.LANCZOS)
        comp.save(preview_jpg(r), "JPEG", quality=92, subsampling=0)
        print(f"  预览 {preview_jpg(r).name}")


def make_overview(rows, avatar):
    # v2：每格下方不再叠加「编号 名称」标签，LABEL 保留为纯间隙；
    # 6×4 布局与总览尺寸零变化。款式靠固定顺序与磁盘文件名辨认。
    CELL, GAP, MARGIN, LABEL = 320, 24, 48, 34
    cols, rows_n = 6, 4
    W = cols * CELL + (cols + 1) * GAP + 2 * MARGIN - GAP
    H = rows_n * (CELL + LABEL) + (rows_n + 1) * GAP + 2 * MARGIN - GAP
    board = Image.new("RGB", (W, H), (250, 252, 255))
    av_small = avatar.resize((CELL, CELL), Image.Resampling.LANCZOS).convert("RGBA")

    for i, r in enumerate(rows):
        col, row = i % cols, i // cols
        x = MARGIN + col * (CELL + GAP)
        y = MARGIN + row * (CELL + LABEL + GAP)
        cell = Image.alpha_composite(
            av_small.copy(),
            Image.open(out_png(r)).convert("RGBA").resize(
                (CELL, CELL), Image.Resampling.LANCZOS),
        ).convert("RGB")
        board.paste(cell, (x, y))
    board.save(OVERVIEW, "JPEG", quality=94, subsampling=0)
    print(f"  总览 {OVERVIEW.name}  {board.size}")


def main():
    rows = load_meta()
    only = sys.argv[1:] if len(sys.argv) > 1 else None
    if only:
        rows = [r for r in rows if r["id"] in only]
    avatar = make_placeholder()
    print(f"占位头像已生成：{avatar.size}")
    make_previews(rows, avatar)
    if not only:
        make_overview(load_meta(), avatar)
    print("完成")


if __name__ == "__main__":
    main()
