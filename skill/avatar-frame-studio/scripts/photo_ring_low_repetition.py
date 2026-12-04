# -*- coding: utf-8 -*-
"""净版融合边框：单张图像连续成景，无可见编号、铭牌或白底照片卡。"""
from pathlib import Path
import json
import math
import random
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageOps

ROOT = Path(__file__).resolve().parent
S = 2048
BANDS = {
    'top': (56, 56, 1992, 308),
    'right': (1800, 308, 1992, 1752),
    'bottom': (56, 1752, 1992, 1992),
    'left': (56, 308, 248, 1752),
}


def rgb(value):
    value = value.lstrip('#')
    return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4))


def palette(d):
    return tuple(rgb(c) for c in d['colors'])


def crop(im, size, center=(.5, .5)):
    return ImageOps.fit(im, tuple(map(int, size)), Image.Resampling.LANCZOS, centering=center)


def grade(im, amount=1):
    im = ImageEnhance.Contrast(im).enhance(1.035 + amount * .045)
    return ImageEnhance.Color(im).enhance(.98 + amount * .13)


def needs_full_subject(d):
    if d.get('_beijiang'):
        return False
    if d['category'] in ('甜品与食物', '萌宠与表情', '珠宝与幻想', '动漫与游戏'):
        return True
    return d['id'] in {
        '005', '006', '009', '022', '023', '024', '025', '027', '028', '030',
        '051', '052', '053', '054', '056', '057', '058', '062', '064', '066',
        '070', '071', '072', '073', '074', '075', '076', '078', '082', '083',
        '084', '085', '086', '087', '088', '089'
    }


def tint_layer(size, color, alpha):
    return Image.new('RGBA', size, tuple(color) + (int(alpha),))


def gradient_wash(canvas, color_a, color_b, horizontal=False, opacity=.24):
    ramp = Image.linear_gradient('L')
    if horizontal:
        ramp = ramp.rotate(90)
    ramp = ramp.resize(canvas.size, Image.Resampling.BICUBIC)
    colors = ImageOps.colorize(ramp, black=tuple(color_a), white=tuple(color_b)).convert('RGBA')
    colors.putalpha(ramp.point(lambda p: int(255 * opacity)))
    return Image.alpha_composite(canvas.convert('RGBA'), colors).convert('RGB')


def soft_vignette(canvas, dark, strength=.22):
    ramp = Image.radial_gradient('L').resize(canvas.size, Image.Resampling.BICUBIC)
    layer = Image.new('RGBA', canvas.size, tuple(dark) + (0,))
    layer.putalpha(ramp.point(lambda p: int(p * strength)))
    return Image.alpha_composite(canvas.convert('RGBA'), layer).convert('RGB')


def star(draw, x, y, r, color):
    pts = [(x, y-r), (x+r*.24, y-r*.24), (x+r, y), (x+r*.24, y+r*.24),
           (x, y+r), (x-r*.24, y+r*.24), (x-r, y), (x-r*.24, y-r*.24)]
    draw.polygon(pts, fill=tuple(color))


def scene_finish(canvas, d):
    """只添加光线、材质和少量图形，不写任何文字。"""
    a, b, ac, dark, light = palette(d)
    idx = int(d['id'])
    layout = d['photo_layout']
    rng = random.Random(d['seed'] + 9187)
    canvas = canvas.convert('RGBA')
    line = Image.new('RGBA', canvas.size, (0, 0, 0, 0))
    dr = ImageDraw.Draw(line)

    if layout == 'pano':
        dr.arc((72, 72, 1976, 1976), 198, 326, fill=light + (185,), width=4)
        dr.arc((72, 72, 1976, 1976), 18, 128, fill=ac + (150,), width=3)
        star(dr, 165 + idx % 5 * 173, 111, 13, light)
    elif layout == 'four_cuts':
        dr.rectangle((56, 56, 1992, 308), outline=light + (120,), width=3)
        dr.line((90, 1810, 760, 1810), fill=ac + (210,), width=8)
        dr.line((1760, 410, 1760, 940), fill=light + (160,), width=4)
    elif layout == 'film':
        for j in range(9):
            x = 126 + j * 207
            dr.rounded_rectangle((x, 73, x + 76, 82), 4, fill=light + (155,))
        dr.line((92, 1908, 1928, 1908), fill=ac + (145,), width=3)
    elif layout == 'editorial':
        dr.line((96, 260, 1050, 260), fill=light + (190,), width=5)
        dr.line((1890, 390, 1890, 1310), fill=ac + (185,), width=6)
        star(dr, 1888, 1450, 17, light)
    elif layout == 'polaroid':
        for j in range(5):
            x = 118 + j * 353
            dr.line((x, 105 + (j % 2) * 22, x + 142, 105 + (j % 2) * 22), fill=dark + (85,), width=3)
        dr.arc((84, 84, 1964, 1964), 112, 205, fill=light + (140,), width=4)
    elif layout == 'neon':
        glow = Image.new('RGBA', canvas.size, (0, 0, 0, 0))
        gd = ImageDraw.Draw(glow)
        gd.line((74, 82, 1930, 82), fill=b + (220,), width=15)
        gd.line((82, 1934, 1938, 1934), fill=ac + (210,), width=13)
        gd.line((86, 110, 86, 1670), fill=a + (190,), width=10)
        blur = glow.filter(ImageFilter.GaussianBlur(18))
        canvas = Image.alpha_composite(canvas, blur)
        canvas = Image.alpha_composite(canvas, glow)
        for j in range(3):
            y = 480 + j * 330
            dr.line((1840, y, 1950, y - 85), fill=light + (170,), width=4)
    elif layout == 'gallery':
        dr.rectangle((79, 79, 1969, 1969), outline=light + (115,), width=3)
        dr.line((98, 285, 750, 285), fill=ac + (170,), width=5)
        dr.ellipse((1790, 1470, 1810, 1490), fill=light + (190,))
    elif layout == 'collage':
        dr.polygon([(56, 56), (720, 56), (530, 308), (56, 308)], fill=dark + (48,))
        dr.polygon([(1390, 1752), (1992, 1600), (1992, 1992), (1240, 1992)], fill=ac + (44,))
        dr.line((95, 1880, 800, 1880), fill=light + (170,), width=4)
    elif layout == 'macro':
        x = 180 + idx % 6 * 280
        dr.ellipse((x - 13, 93, x + 13, 119), outline=light + (200,), width=3)
        dr.line((95, 1794, 1930, 1794), fill=ac + (135,), width=4)
    elif layout == 'diptych':
        split = 680 + idx % 4 * 230
        dr.line((split, 70, split - 85, 290), fill=light + (165,), width=5)
        dr.line((1885, 390, 1885, 1520), fill=ac + (145,), width=4)
        star(dr, 240 + idx % 4 * 390, 1870, 12, light)
    elif layout == 'diagonal':
        for off, col, alpha in ((0, ac, 155), (24, light, 105), (47, b, 110)):
            dr.line((92 + off, 105, 420 + off, 72), fill=col + (alpha,), width=5)
        dr.line((1430, 1920, 1930, 1835), fill=light + (145,), width=5)
    elif layout == 'material':
        dr.rounded_rectangle((73, 73, 1975, 292), 22, outline=light + (125,), width=4)
        dr.rounded_rectangle((76, 360, 231, 1600), 20, outline=ac + (115,), width=3)
        for _ in range(3):
            x = rng.choice((120, 1900)) + rng.randint(-18, 18)
            y = rng.randint(420, 1540)
            star(dr, x, y, rng.randint(7, 13), light)

    canvas = Image.alpha_composite(canvas, line)
    return canvas.convert('RGB')


def continuous_scene(im, d):
    idx = int(d['id'])
    layout = d['photo_layout']
    centers = [(.42, .40), (.60, .46), (.48, .62), (.68, .34), (.34, .55)]
    center = centers[(idx * 3 + idx // 10) % len(centers)]
    source = im
    if d['id'] == '008':
        # 原图黑洞位于画面中心；放大明亮吸积环，让中央透明窗外也有完整光弧。
        w, h = im.size
        source = im.crop((int(w*.319), int(h*.288), int(w*.681), int(h*.650)))
    elif layout == 'macro':
        w, h = im.size
        source = im.crop((int(w*.10), int(h*.08), int(w*.90), int(h*.92)))
    canvas = crop(source, (S, S), center)
    canvas = grade(canvas, 1.15)
    a, b, ac, dark, light = palette(d)

    if layout in ('pano', 'macro', 'material'):
        canvas = soft_vignette(canvas, dark, .18)
    elif layout == 'four_cuts':
        canvas = gradient_wash(canvas, dark, a, horizontal=True, opacity=.24)
    elif layout == 'film':
        canvas = ImageEnhance.Contrast(canvas).enhance(1.09)
        canvas = gradient_wash(canvas, dark, b, opacity=.14)
    elif layout == 'editorial':
        canvas = gradient_wash(canvas, a, light, horizontal=True, opacity=.18)
    elif layout == 'polaroid':
        canvas = Image.blend(canvas, Image.new('RGB', canvas.size, light), .13)
        canvas = ImageEnhance.Color(canvas).enhance(.88)
    elif layout == 'neon':
        canvas = Image.blend(canvas, Image.new('RGB', canvas.size, dark), .32)
        canvas = ImageEnhance.Color(canvas).enhance(1.28)
    elif layout == 'gallery':
        canvas = soft_vignette(canvas, dark, .30)
    elif layout == 'collage':
        canvas = gradient_wash(canvas, a, ac, horizontal=True, opacity=.24)
    elif layout == 'diptych':
        canvas = gradient_wash(canvas, dark, b, horizontal=False, opacity=.22)
    elif layout == 'diagonal':
        canvas = gradient_wash(canvas, a, dark, horizontal=True, opacity=.18)
    return scene_finish(canvas, d)


def soft_mask(size, radius=28, feather=12):
    mask = Image.new('L', size, 0)
    dr = ImageDraw.Draw(mask)
    dr.rounded_rectangle((2, 2, size[0]-3, size[1]-3), radius=radius, fill=255)
    return mask.filter(ImageFilter.GaussianBlur(feather)) if feather else mask


def integrated_subject(canvas, im, d):
    """一个清晰主景融在一条边上；无旋转、无白卡、无重复局部。"""
    idx = int(d['id'])
    a, b, ac, dark, light = palette(d)
    ratio = im.width / im.height
    side = 'top' if d['id'] == '091' else ('top', 'bottom')[(idx + idx // 10) % 2]
    canvas = canvas.convert('RGBA')

    if .84 <= ratio <= 1.20:
        # 方形商品或玩偶保留完整主体，用柔边而不是白底相纸装裱。
        piece = ImageOps.contain(im, (252, 252), Image.Resampling.LANCZOS)
        width, height = piece.size
        center = (.50, .50)
    elif ratio > 1.20:
        width = 700 + idx % 3 * 90
        height = 240
        piece = crop(im, (width, height), (.50, .50 if side == 'top' else .58))
        center = (.50, .50)
    else:
        # 竖图保留方形脸部／主体近景，既不拉成长条，也不只剩眼睛。
        width = height = 252
        center = (.45, .30) if d['id'] == '091' else (.50, .38)
        piece = crop(im, (width, height), center)
    piece = grade(piece, 1.2).convert('RGBA')
    if .84 <= ratio <= 1.20:
        mask = Image.new('L', piece.size, 0)
        ImageDraw.Draw(mask).ellipse((3, 3, piece.width-4, piece.height-4), fill=255)
        mask = mask.filter(ImageFilter.GaussianBlur(22))
    else:
        mask = soft_mask(piece.size, radius=72, feather=18)
    x_choices = [150, 735, 1992 - piece.width - 150]
    x0 = x_choices[idx % 3]
    y0 = 56 if side == 'top' else 1992 - piece.height
    canvas.paste(piece, (int(x0), int(y0)), mask)

    # 窄光带与柔边主景重叠，视觉上属于同一框体，而非悬浮贴片。
    glow = Image.new('RGBA', canvas.size, (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    line_y = 296 if side == 'top' else 1764
    gd.line((max(95, x0-30), line_y, min(1940, x0+piece.width+30), line_y), fill=ac + (165,), width=4)
    canvas = Image.alpha_composite(canvas, glow.filter(ImageFilter.GaussianBlur(7)))
    canvas = Image.alpha_composite(canvas, glow)
    return canvas.convert('RGB'), {
        'full_subject_cards': 1,
        'full_subject_side': side,
        'source_aspect': round(ratio, 4),
        'detail_regions': 0,
        'continuous_scene': True,
        'visible_text': False,
        'integration': 'single_soft_edge_scene',
    }


def subject_backdrop(im, d):
    a, b, ac, dark, light = palette(d)
    base = crop(im, (S, S), (.50, .46)).filter(ImageFilter.GaussianBlur(30))
    base = ImageEnhance.Color(base).enhance(1.04)
    # 银白耳饰使用深色丝绒氛围，不再与暖色动物主景共享浅棕底。
    velvet = d['id'] == '086'
    base = Image.blend(base, Image.new('RGB', base.size, dark), .66 if velvet else .12)
    base = gradient_wash(base, a, b, horizontal=int(d['id']) % 2 == 0, opacity=.40 if velvet else .27)
    return scene_finish(base, d)


def build_band(d, path, out, stats_path=None):
    im = ImageOps.exif_transpose(Image.open(path)).convert('RGB')
    if d.get('_beijiang'):
        canvas = continuous_scene(im, d)
        canvas = Image.blend(canvas, canvas.filter(ImageFilter.GaussianBlur(2)), .32)
        stats = {
            'full_subject_cards': 0, 'detail_regions': 0, 'continuous_scene': True,
            'visible_text': False, 'integration': 'single_continuous_scene',
        }
    elif needs_full_subject(d):
        canvas = subject_backdrop(im, d)
        canvas, stats = integrated_subject(canvas, im, d)
    else:
        canvas = continuous_scene(im, d)
        stats = {
            'full_subject_cards': 0, 'detail_regions': 0, 'continuous_scene': True,
            'visible_text': False, 'integration': 'single_continuous_scene',
        }

    a, b, ac, dark, light = palette(d)
    finish = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    dr = ImageDraw.Draw(finish)
    dr.rectangle((56, 56, 1991, 1991), outline=dark + (220,), width=9)
    dr.rectangle((65, 65, 1982, 1982), outline=light + (145,), width=2)
    canvas = Image.alpha_composite(canvas.convert('RGBA'), finish).convert('RGB')
    canvas.save(out, quality=95, subsampling=0)
    if stats_path:
        Path(stats_path).write_text(json.dumps(stats, ensure_ascii=False, indent=2), encoding='utf-8')
    return out


# -*- coding: utf-8 -*-
"""清晰影像版：连续实景与边带主图分层，主图不被矢量装饰遮挡。"""
from pathlib import Path
import json
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageOps


ROOT = Path(__file__).resolve().parent


def subject_backdrop(im, d):
    """低对比近景底带保留真实纹理，主图另行无损嵌入。"""
    a, b, ac, dark, light = palette(d)
    base = crop(im, (S, S), (.50, .46)).filter(ImageFilter.GaussianBlur(7))
    base = ImageEnhance.Color(base).enhance(1.06)
    base = ImageEnhance.Contrast(base).enhance(.90)
    base = Image.blend(base, Image.new('RGB', base.size, dark), .46 if d['id'] == '086' else .16)
    base = gradient_wash(base, a, b, horizontal=int(d['id']) % 2 == 0, opacity=.20)
    return scene_finish(base, d)


def integrated_subject(im, d):
    """居中主图；横向场景舒展，人物保留脸、发型与肩部。"""
    idx = int(d['id'])
    ratio = im.width / im.height
    side = 'top' if d['id'] == '091' else ('top', 'bottom')[(idx + idx // 10) % 2]
    if d['id'] == '091':
        # 原参考图完整保留，以同图环境延展横带，不重复、不变脸、不裁眼睛。
        width, height = 700, 244
        backdrop = crop(im, (width, height), (.50, .29)).filter(ImageFilter.GaussianBlur(18))
        backdrop = ImageEnhance.Brightness(backdrop).enhance(.65)
        clear = crop(im, (286, 244), (.50, .37))
        x = (width - clear.width) // 2
        # 清晰区四周渐变融入环境，消除矩形截图的竖直拼缝，面部保持清楚。
        clear_mask = Image.new('L', clear.size, 0)
        ImageDraw.Draw(clear_mask).rounded_rectangle((0, 0, clear.width-1, clear.height-1), radius=24, fill=255)
        clear_mask = clear_mask.filter(ImageFilter.GaussianBlur(9))
        backdrop.paste(clear, (x, 0), clear_mask)
        piece = backdrop
        center_x = width / 2
    elif ratio > 1.30:
        width, height = 700, 244
        piece = crop(im, (width, height), (.50, .50 if side == 'top' else .57))
        center_x = width / 2
    elif .88 <= ratio <= 1.30:
        width = height = 244
        piece = crop(im, (width, height), (.50, .47))
        center_x = width / 2
    else:
        width, height = 350, 244
        piece = crop(im, (width, height), (.50, .36))
        center_x = width / 2
    piece = grade(piece, 1.3).convert('RGBA')
    # 只软化画面边缘，不模糊主景本身。
    mask = soft_mask(piece.size, radius=68, feather=8)
    if d['id'] == '091' or ratio <= 1.30:
        oval = Image.new('L', piece.size, 0)
        ImageDraw.Draw(oval).ellipse((2, 2, piece.width - 3, piece.height - 3), fill=255)
        mask = oval.filter(ImageFilter.GaussianBlur(5))
    x0, y0 = (S - piece.width) // 2, (56 if side == 'top' else 1992 - piece.height)
    stats = {
        'full_subject_cards': 1, 'full_subject_side': side,
        'hero_box': [x0, y0, x0 + piece.width, y0 + piece.height],
        'hero_center_x': x0 + center_x, 'hero_clear_size': list(piece.size),
        'hero_is_topmost': True, 'hero_feather_only': True,
        'source_aspect': round(ratio, 4), 'detail_regions': 0,
        'continuous_scene': True, 'visible_text': False,
        'integration': 'centered_clear_hero',
    }
    return piece, mask, (x0, y0), stats


def build_band(d, path, out, stats_path=None):
    """此处只生成底带；清晰主图由SVG最后合成，避免再被装饰覆盖。"""
    im = ImageOps.exif_transpose(Image.open(path)).convert('RGB')
    if needs_full_subject(d) and not d.get('_beijiang'):
        canvas = subject_backdrop(im, d)
        piece, mask, pos, stats = integrated_subject(im, d)
        hero = Image.new('RGBA', (S, S), (0, 0, 0, 0))
        hero.paste(piece, pos, mask)
        hero_path = Path(out).parent.parent / 'heroes' / (d['id'] + '.png')
        hero_path.parent.mkdir(parents=True, exist_ok=True)
        hero.save(hero_path)
        stats['hero_asset'] = 'assets_v10/heroes/' + d['id'] + '.png'
    else:
        canvas = continuous_scene(im, d)
        stats = {
            'full_subject_cards': 0, 'detail_regions': 0, 'continuous_scene': True,
            'visible_text': False, 'integration': 'single_continuous_scene',
            'hero_is_topmost': False, 'hero_asset': '',
        }
    a, b, ac, dark, light = palette(d)
    finish = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    dr = ImageDraw.Draw(finish)
    dr.rectangle((56, 56, 1991, 1991), outline=dark + (220,), width=9)
    dr.rectangle((65, 65, 1982, 1982), outline=light + (145,), width=2)
    canvas = Image.alpha_composite(canvas.convert('RGBA'), finish).convert('RGB')
    canvas.save(out, quality=95, subsampling=0)
    if stats_path:
        Path(stats_path).write_text(json.dumps(stats, ensure_ascii=False, indent=2), encoding='utf-8')
    return out
