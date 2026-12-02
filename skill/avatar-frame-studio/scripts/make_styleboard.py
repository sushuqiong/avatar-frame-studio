# -*- coding: utf-8 -*-
"""P1 参考处理：从 4 张游戏头像框 4x4 合集截图中裁出单框、去掉深蓝 UI 底，
以「散落错落 + 大留白」方式拼成风格板（刻意不用规整网格，避免模型复刻 4x4 合集）。
输出：_tmp/ref_crops/*.png、_tmp/styleboard.png。全部落在工作区临时目录，不进交付目录。
"""
import sys
import random
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).parent))
from config import REF_IMAGES, REF_CROPS, STYLEBOARD, TEST

REF_CROPS.mkdir(parents=True, exist_ok=True)
TEST.mkdir(parents=True, exist_ok=True)
rng = random.Random(20261201)


def strip_blue_ui(img):
    """把深蓝灰渐变 UI 底 #253856~#395980 置白，并做 1px 膨胀清除残留描边。"""
    arr = np.array(img.convert("RGB")).astype(np.int16)
    r, g, b = arr[..., 0], arr[..., 1], arr[..., 2]
    blue_ui = ((b - r) > 25) & (r < 90) & (b < 170)
    arr[blue_ui] = 255
    mask = Image.fromarray((blue_ui.astype(np.uint8)) * 255, mode="L")
    mask = mask.filter(ImageFilter.MaxFilter(3))  # 膨胀 1px
    expanded = np.array(mask) > 0
    arr[expanded] = 255
    return Image.fromarray(arr.astype(np.uint8), mode="RGB")


def nonwhite_ratio(im):
    a = np.array(im.convert("RGB"))
    return float(np.mean(np.any(a < 240, axis=2)))


def tight_crop(crop):
    """按非白像素 bbox 紧裁，让单框填满贴片；若 bbox 比例失衡（带入相邻格竖牌/横幅）
    则以中心为准裁成正方，去掉边缘碎片。"""
    a = np.array(crop.convert("RGB"))
    ys, xs = np.where(np.any(a < 240, axis=2))
    if len(xs) == 0:
        return crop
    x0, x1, y0, y1 = int(xs.min()), int(xs.max()), int(ys.min()), int(ys.max())
    w, h = x1 - x0 + 1, y1 - y0 + 1
    ratio = max(w, h) / max(1, min(w, h))
    side = min(w, h) if ratio > 1.22 else max(w, h)   # 失衡时按短边裁掉碎片
    cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
    half = side // 2 + int(side * 0.07)
    box = (max(0, cx - half), max(0, cy - half),
           min(crop.width, cx + half), min(crop.height, cy + half))
    return crop.crop(box)


def collect_crops():
    """4 张图各按 4x4 均匀切格，去底后按装饰占比筛选，每图取 2 个，共 8 个。"""
    per_image = []
    for idx, p in enumerate(REF_IMAGES):
        img = strip_blue_ui(Image.open(p))
        W, H = img.size
        cw, ch = W / 4.0, H / 4.0
        cand = []
        for row in range(4):
            for col in range(4):
                box = (int(col * cw), int(row * ch), int((col + 1) * cw), int((row + 1) * ch))
                crop = img.crop(box)
                ratio = nonwhite_ratio(crop)
                if 0.12 <= ratio <= 0.58:   # 排除空格/无框占位与过满格
                    cand.append((ratio, row, col, crop))
        cand.sort(key=lambda t: -t[0])
        # 取占比最高与第三高，保证同一张图里也有繁简差异
        picks = [cand[0]] + ([cand[2]] if len(cand) > 2 else [cand[-1]])
        for k, (ratio, row, col, crop) in enumerate(picks):
            tight = tight_crop(crop)
            out = REF_CROPS / f"ref{idx + 1}_r{row + 1}c{col + 1}_{ratio:.2f}.png"
            tight.save(out)
            per_image.append(tight)
            print(f"  裁片 {out.name}  非白占比 {ratio:.3f}  紧裁后 {tight.size}")
    return per_image


def make_tile(crop, size):
    """单框裁片 → 去白底透明 → 轻微旋转 → 居中贴入透明方形贴片。"""
    im = crop.convert("RGBA")
    a = np.array(im)
    white = np.all(a[..., :3] > 242, axis=2)
    a[..., 3][white] = 0
    im = Image.fromarray(a, mode="RGBA")
    # 显式等比放大（thumbnail 只缩不放，原裁片仅约 100px）
    target = size - 18
    scale = target / max(im.width, im.height)
    im = im.resize((max(1, round(im.width * scale)), max(1, round(im.height * scale))),
                   Image.Resampling.LANCZOS)
    im = im.filter(ImageFilter.UnsharpMask(radius=1.0, percent=80, threshold=3))
    im = im.rotate(rng.uniform(-7, 7), resample=Image.Resampling.BICUBIC, expand=True)
    im.thumbnail((size, size), Image.Resampling.LANCZOS)
    tile = Image.new("RGBA", (size, size), (255, 255, 255, 0))
    tile.alpha_composite(im, ((size - im.width) // 2, (size - im.height) // 2))
    return tile


def overlaps(a, b):
    return not (a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1])


def build_board(crops):
    """1800x1800 纯白画布，8 个单框散落错落排布，框间白底间距 >= 80px，带极浅冷白圆衬底。"""
    S = 1800
    PAD = 80
    MARGIN = 48
    board = Image.new("RGB", (S, S), (255, 255, 255))
    draw = ImageDraw.Draw(board)
    placed = []
    for i, crop in enumerate(crops):
        size = rng.randint(260, 330)
        tile = make_tile(crop, size)
        ok = False
        for _ in range(2000):
            x = rng.randint(MARGIN, S - size - MARGIN)
            y = rng.randint(MARGIN, S - size - MARGIN)
            rect = (x - PAD, y - PAD, x + size + PAD, y + size + PAD)
            if rect[0] < 0 or rect[1] < 0 or rect[2] > S or rect[3] > S:
                continue
            if any(overlaps(rect, p) for p in placed):
                continue
            cx, cy = x + size // 2, y + size // 2
            rad = int(size * 0.54)
            draw.ellipse((cx - rad, cy - rad, cx + rad, cy + rad), fill=(244, 249, 255))
            board.paste(tile, (x, y), tile)
            placed.append(rect)
            ok = True
            break
        if not ok:  # 极端情况下缩小后强制放置
            size = 230
            tile = make_tile(crop, size)
            x = MARGIN + (i % 3) * 570
            y = MARGIN + (i // 3) * 570
            board.paste(tile, (x, y), tile)
        print(f"  贴片 {i + 1}/8  size={size}  pos=({x},{y})  placed={ok}")
    # 统一缩到 1024 并输出 JPEG：规避 ImageGen 输入图 5MB 上限（内部会重新编码）
    board = board.resize((1024, 1024), Image.Resampling.LANCZOS)
    board.save(STYLEBOARD, "JPEG", quality=88, optimize=True)
    return board


if __name__ == "__main__":
    print("== 裁切参考单框 ==")
    crops = collect_crops()
    print(f"共取得 {len(crops)} 个单框裁片")
    print("== 拼风格板（散落错落、大留白、非网格） ==")
    build_board(crops)
    print(f"风格板已保存：{STYLEBOARD}  size={Image.open(STYLEBOARD).size}")
