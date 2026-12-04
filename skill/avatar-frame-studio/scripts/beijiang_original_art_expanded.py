# -*- coding: utf-8 -*-
"""北疆同窗 enlargement：原稿坐标重映射 + 原稿同色底，无外加摄影背景。"""
from pathlib import Path
import argparse
import hashlib
import json
import shutil
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage
from build_beijiang_square import palette, gradient_base
from generate_frames_v3 import empty_preview, font

ROOT = Path(__file__).resolve().parent
SRC = ROOT / '北疆纪念头像框_reference'
N = 2048


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def original_hole(original):
    alpha = np.array(original.getchannel('A'))
    labels, _ = ndimage.label(alpha < 128)
    label = int(labels[N // 2, N // 2])
    if not label:
        raise RuntimeError('原稿中央不是透明开窗')
    hole = labels == label
    ys, xs = np.where(hole)
    return hole, [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())]


def expanded_artwork(original, hole, box):
    """拉开原框两侧及上下框距离，不是删除装饰或贴入新框。"""
    left, top, right, bottom = box
    cy = (top + bottom) / 2
    shift_y = 42.0
    y_ratio = 1.075
    x_ratio = 1.225
    # 逆映射：徽章区保持原比例，窗沿以下平滑拓宽；下部框体同步下移。
    yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
    w = np.clip((yy - (top - shift_y - 65)) / 150, 0, 1)
    w = w * w * (3 - 2 * w)
    source_x = 1024 + (xx - 1024) / (1 + (x_ratio - 1) * w)
    source_y = yy + shift_y
    inside = (source_y > top) & (source_y < bottom)
    source_y = np.where(source_y <= top, source_y,
             np.where(inside, top + (source_y - top) / y_ratio,
                      bottom + (source_y - bottom - (y_ratio - 1) * (bottom - top))))
    warped = original.transform((N, N), Image.Transform.AFFINE,
        (1, 0, 0, 0, 1, 0), resample=Image.Resampling.BICUBIC)
    # transform只接受仿射，使用numpy双线性采样实现平滑的非线性逆映射。
    arr = np.asarray(original)
    x0 = np.clip(np.floor(source_x).astype(np.int32), 0, N - 1)
    y0 = np.clip(np.floor(source_y).astype(np.int32), 0, N - 1)
    x1, y1 = np.minimum(x0 + 1, N - 1), np.minimum(y0 + 1, N - 1)
    fx, fy = (source_x - x0)[..., None], (source_y - y0)[..., None]
    out = (arr[y0, x0] * (1 - fx) * (1 - fy) + arr[y0, x1] * fx * (1 - fy) +
           arr[y1, x0] * (1 - fx) * fy + arr[y1, x1] * fx * fy)
    out = np.clip(out, 0, 255).astype(np.uint8)
    out[source_x < 0] = 0
    out[source_x >= N] = 0
    out[source_y < 0] = 0
    out[source_y >= N] = 0
    art = Image.fromarray(out, 'RGBA')
    # 用同一逆坐标映射得到真实的新开窗，保持原稿曲线与肩部。
    h = hole.astype(np.float32)
    h00, h01 = h[y0, x0], h[y0, x1]
    h10, h11 = h[y1, x0], h[y1, x1]
    nh = h00 * (1 - fx[..., 0]) * (1 - fy[..., 0]) + h01 * fx[..., 0] * (1 - fy[..., 0]) + h10 * (1 - fx[..., 0]) * fy[..., 0] + h11 * fx[..., 0] * fy[..., 0]
    new_hole = nh > .5
    ys, xs = np.where(new_hole)
    return art, new_hole, [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())]


def render_one(p, index):
    original = Image.open(p).convert('RGBA')
    assert original.size == (N, N)
    colors = palette(original, index)
    hole, old_box = original_hole(original)
    art, new_hole, new_box = expanded_artwork(original, hole, old_box)
    base = gradient_base(colors, index)
    # 只有原稿同色系低频金属／颜料渐变，不含任何外部照片。
    base = base.filter(ImageFilter.GaussianBlur(3))
    base_arr = np.array(base)
    art_arr = np.array(art)
    art_arr[:, :, 3] = np.where(new_hole, 0, art_arr[:, :, 3])
    canvas = Image.alpha_composite(base, Image.fromarray(art_arr, 'RGBA'))
    # 沿新内轮廓补细金属倒角，保留完整原稿而不是贴片。
    edge = np.asarray(new_hole, dtype=np.uint8)
    outline = (ndimage.maximum_filter(edge, size=9) - ndimage.minimum_filter(edge, size=9)) > 0
    rim = Image.new('RGBA', (N, N), (0, 0, 0, 0))
    rim_arr = np.array(rim)
    rim_arr[outline, :3] = np.array(colors[3], dtype=np.uint8)
    rim_arr[outline, 3] = 155
    canvas = Image.alpha_composite(canvas, Image.fromarray(rim_arr, 'RGBA'))
    finish = Image.new('RGBA', (N, N), (0, 0, 0, 0))
    dr = ImageDraw.Draw(finish)
    dr.rectangle((56, 56, 1991, 1991), outline=colors[0] + (210,), width=7)
    dr.rectangle((66, 66, 1981, 1981), outline=colors[3] + (145,), width=2)
    canvas = Image.alpha_composite(canvas, finish)
    alpha = np.full((N, N), 255, dtype=np.uint8)
    alpha[:56] = alpha[-56:] = 0
    alpha[:, :56] = alpha[:, -56:] = 0
    alpha[new_hole] = 0
    canvas.putalpha(Image.fromarray(alpha, 'L'))
    stats = {
        'original_main_element': '完整原稿框体平滑扩展（非裁片拼贴）',
        'original_main_count': 1, 'original_accent_count': 0, 'original_crop_fragments': 0,
        'external_photo_background_count': 0, 'photo_layout': 'original_palette_metal',
        'original_inner_window': old_box, 'expanded_inner_window': new_box,
        'inner_window': new_box, 'inner_window_logical': [round(v / 2, 1) for v in new_box],
        'original_window_area': int(hole.sum()), 'expanded_window_area': int(new_hole.sum()),
        'window_area_gain': round(float(new_hole.sum() / hole.sum() - 1), 4),
        'visible_text': False, 'detail_regions': 0,
    }
    return canvas, stats


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default='北疆纪念头像框_v10')
    ap.add_argument('--ids', nargs='*')
    args = ap.parse_args()
    out = ROOT / args.out
    for sub in ('PNG透明底', '叠戴预览', '原版参考/原始PNG', '原版参考/原始预览'):
        (out / sub).mkdir(parents=True, exist_ok=True)
    paths = sorted(SRC.glob('*.png'))
    assert len(paths) == 24
    selected = [(i, p) for i, p in enumerate(paths) if not args.ids or f'{i+1:02d}' in args.ids]
    manifest, hashes = [], {}
    cell, gap, label_h = 300, 24, 52
    cols = min(6, len(selected)); rows = (len(selected) + cols - 1) // cols
    board = Image.new('RGB', (gap + cols * (cell + gap), gap + rows * (cell + label_h + gap)), (240, 238, 244))
    draw = ImageDraw.Draw(board)
    for k, (i, p) in enumerate(selected):
        im, stats = render_one(p, i)
        im.save(out / 'PNG透明底' / p.name, optimize=True)
        preview = Image.alpha_composite(empty_preview(640), im.resize((640, 640), Image.Resampling.LANCZOS)).convert('RGB')
        preview.save(out / '叠戴预览' / f'{p.stem}_预览.jpg', quality=95, subsampling=0)
        x = gap + (k % cols) * (cell + gap); y = gap + (k // cols) * (cell + label_h + gap)
        board.paste(preview.resize((cell, cell), Image.Resampling.LANCZOS), (x, y))
        draw.text((x, y + cell + 7), p.stem, font=font(18), fill=(45, 39, 56))
        original_copy = out / '原版参考/原始PNG' / p.name
        shutil.copy2(p, original_copy)
        hashes[p.name] = {'source_sha256': digest(p), 'copy_sha256': digest(original_copy), 'unchanged': digest(p) == digest(original_copy)}
        old_preview = SRC / 'preview' / f'{p.stem}_预览.jpg'
        if old_preview.exists(): shutil.copy2(old_preview, out / '原版参考/原始预览' / old_preview.name)
        manifest.append({'id': f'{i+1:02d}', 'name': p.stem.split('_', 1)[1],
                         'png': 'PNG透明底/' + p.name, 'shape': 'square', 'size': [2048, 2048],
                         'design_version': 'v10-original-art-expanded-window', **stats})
        print(p.stem, stats['expanded_inner_window'], f"+{stats['window_area_gain']*100:.1f}%", flush=True)
    board.save(out / ('00_总览_24款.jpg' if not args.ids else '00_试点联系表.jpg'), quality=95, subsampling=0)
    if not args.ids:
        if (SRC / '00_总览_24款.jpg').exists(): shutil.copy2(SRC / '00_总览_24款.jpg', out / '原版参考/00_原版总览_24款.jpg')
        (out / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
        (out / '原版参考/original_hashes.json').write_text(json.dumps(hashes, ensure_ascii=False, indent=2), encoding='utf-8')
        (out / '使用说明.txt').write_text('''北疆纪念头像框 · 原稿同色大窗版
================================
- 24款均为2048×2048完整方形RGBA，四边连续，中央透明。
- 不再加入任何外部摄影背景；底衬从各款原稿取色，保持同一金属／颜料色系。
- 完整保留原稿框体、徽章、冰晶与浮雕，通过连续坐标映射扩大中间透明区。
- 不是裁碎原稿后重新拼贴，也不是用底色遮住原图；原稿曲线与肩部保留。
- 原始PNG、预览和逐张SHA-256完整保留在“原版参考”，不覆盖用户原稿。
- 成品画面内不添加编号、参数、主题名称或其他工程文字。
''', encoding='utf-8')
    print('北疆原稿同色大窗版完成：', out)


if __name__ == '__main__':
    main()
