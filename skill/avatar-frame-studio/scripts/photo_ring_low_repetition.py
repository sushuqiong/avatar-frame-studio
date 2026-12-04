# -*- coding: utf-8 -*-
"""低重复摄影边带：每款最多一张完整主体图，其余仅为少量异景别局部。

完整方形四边连续，中央留空由上层 SVG mask 完成。完整主体卡按原图比例
贴边装裱，不把横图硬塞进竖槽，也不重复同一张人物/商品截图。
"""
from pathlib import Path
import json
import math
import random
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parent
S = 2048
BANDS = {'top': (56, 56, 1992, 308), 'right': (1800, 308, 1992, 1752),
         'bottom': (56, 1752, 1992, 1992), 'left': (56, 308, 248, 1752)}


def rgb(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))


def font(n, bold=False):
    for p in ('C:/Windows/Fonts/msyhbd.ttc' if bold else 'C:/Windows/Fonts/msyh.ttc', 'C:/Windows/Fonts/arial.ttf'):
        if Path(p).exists():
            return ImageFont.truetype(p, n)
    return ImageFont.load_default()


def crop(im, size, center=(.5, .5)):
    return ImageOps.fit(im, tuple(map(int, size)), Image.Resampling.LANCZOS, centering=center)


def grade(im, amount=1):
    return ImageEnhance.Color(ImageEnhance.Contrast(im).enhance(1.04 + amount * .055)).enhance(.94 + amount * .18)


def palette(d):
    return map(rgb, d['colors'])


def base(d, soft=None):
    a, b, accent, dark, light = palette(d)
    im = Image.new('RGB', (S, S), dark)
    # 轻微材质渐变只是承托，不冒充主题图片。
    ov = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    dr = ImageDraw.Draw(ov)
    for k in range(16):
        col = a if k % 3 else b
        dr.line((56, 60 + k * 15, 1992, 60 + k * 15), fill=col + (9 + k,), width=5)
    im = Image.alpha_composite(im.convert('RGBA'), ov).convert('RGB')
    if soft:
        im = Image.blend(im, soft, .28)
    return im


def strip(canvas, im, box, center=(.5, .5), outline=None):
    x0, y0, x1, y1 = map(int, box)
    canvas.paste(crop(im, (x1-x0, y1-y0), center), (x0, y0))
    if outline:
        ImageDraw.Draw(canvas).rectangle((x0, y0, x1-1, y1-1), outline=outline, width=3)


def label(canvas, text, xy, d, size=28, vertical=False, accent=False):
    a, b, ac, dark, light = palette(d)
    dr = ImageDraw.Draw(canvas)
    if vertical:
        layer = Image.new('RGBA', (max(440, len(text)*size+50), size+24), (0, 0, 0, 0))
        ImageDraw.Draw(layer).text((5, 1), text, font=font(size, True), fill=ac if accent else light)
        layer = layer.rotate(90, expand=True)
        canvas.paste(layer, xy, layer)
    else:
        dr.text(xy, text, font=font(size, True), fill=ac if accent else light,
                stroke_width=1, stroke_fill=dark)


def focus_points(im, seed):
    rng = random.Random(seed)
    # 不重复同一个取景框：横向和纵向焦点均分离。
    return [(.18+rng.random()*.13, .22+rng.random()*.17),
            (.66+rng.random()*.18, .26+rng.random()*.18),
            (.34+rng.random()*.18, .62+rng.random()*.19),
            (.73+rng.random()*.14, .67+rng.random()*.15)]


def needs_full_subject(d):
    if d.get('_beijiang'):
        return False
    if d['category'] in ('甜品与食物', '萌宠与表情', '珠宝与幻想', '动漫与游戏'):
        return True
    return d['id'] in {'005', '006', '009', '022', '023', '024', '025', '027', '028', '030', '051', '052', '053', '054', '056', '057', '058', '062', '064', '066', '070', '071', '072', '073', '074', '075', '076', '078', '082', '083', '084', '085', '086', '087', '088', '089'}


def quiet_band(canvas, side, d, variant=0):
    """用与图像不同的金属、织物或色彩边带平衡构图，四边不留断口。"""
    a, b, accent, dark, light = palette(d)
    x0, y0, x1, y1 = BANDS[side]
    dr = ImageDraw.Draw(canvas)
    dr.rectangle((x0, y0, x1, y1), fill=tuple(min(255, int(c*.73+18)) for c in dark))
    if side in ('top', 'bottom'):
        yy = y0 + 20 + (variant * 37) % max(30, y1-y0-45)
        dr.line((x0+38, yy, x1-38, yy), fill=a, width=4)
        dr.line((x0+165, yy+12, x1-210, yy+12), fill=light, width=2)
        for k in range(3):
            xx = x0 + 95 + ((k*337+variant*191) % (x1-x0-190))
            dr.ellipse((xx, yy+34, xx+5, yy+39), fill=accent)
    else:
        xx = x0 + 24 + (variant*29) % max(30, x1-x0-48)
        dr.line((xx, y0+38, xx, y1-38), fill=a, width=4)
        dr.line((xx+13, y0+160, xx+13, y1-130), fill=light, width=2)
        for k in range(4):
            yy = y0 + 96 + ((k*271+variant*109) % (y1-y0-192))
            dr.rectangle((xx+28, yy, xx+34, yy+12), fill=accent)


def pano(canvas, im, d, rng):
    if needs_full_subject(d):
        quiet_band(canvas, 'top', d, 1)
        strip(canvas, im, BANDS['bottom'], (.52, .72))
        quiet_band(canvas, 'left', d, 2)
        quiet_band(canvas, 'right', d, 3)
    else:
        p = crop(im, (S, S), (.22+(int(d['id'])%5)*.13, .31+(int(d['id'])%3)*.16))
        canvas.paste(p, (0, 0))
        a, b, ac, dark, light = palette(d)
        # 每条边只出现一次，属于同一场景的连续环绕，不是截图卡片。
        ImageDraw.Draw(canvas).line((66, 294, 1980, 294), fill=light, width=2)


def four_cuts(canvas, im, d, rng):
    pts = focus_points(im, d['seed'])
    rotate = int(d['id']) % 4
    sides = ['top', 'right', 'bottom', 'left']
    for k in range(4):
        side = sides[(k+rotate)%4]
        if k < 2:
            strip(canvas, im, BANDS[side], pts[(k+int(d['id']))%4])
        else:
            quiet_band(canvas, side, d, k+int(d['id']))
    label(canvas, d['id']+' / '+d['name'], (97, 1820), d, 30)


def film(canvas, im, d, rng):
    a, b, ac, dark, light = palette(d)
    pts = focus_points(im, d['seed'])
    # 两枚局部 + 一条宽银幕细节；其余边只用胶片齿孔与铭文。
    for j, (x0, x1) in enumerate(((74, 945), (965, 1974))):
        strip(canvas, im, (x0, 76, x1, 290), pts[j], light)
    strip(canvas, im, (65, 1830, 1982, 1975), pts[2])
    quiet_band(canvas, 'left', d, int(d['id']))
    quiet_band(canvas, 'right', d, int(d['id'])+2)
    dr = ImageDraw.Draw(canvas)
    for j in range(15):
        x = 89+j*132
        dr.rounded_rectangle((x, 59, x+34, 67), 2, fill=light)
    label(canvas, 'FRAME '+d['id'], (83, 1775), d, 23)


def editorial(canvas, im, d, rng):
    pts = focus_points(im, d['seed'])
    side = 'left' if int(d['id']) % 2 else 'right'
    other = 'right' if side == 'left' else 'left'
    strip(canvas, im, BANDS['top'], pts[0])
    strip(canvas, im, BANDS[side], pts[1])
    quiet_band(canvas, other, d, int(d['id']))
    quiet_band(canvas, 'bottom', d, int(d['id'])+2)
    label(canvas, d['name'], (102, 1800), d, 48)
    label(canvas, 'ONE STORY / '+d['id'], (107, 1872), d, 22, accent=True)


def photo_card(im, size, center=(.5, .5), paper=True):
    w, h = size
    pad = 8 if paper else 0
    card = Image.new('RGBA', (w+pad*2, h+pad*2), (0, 0, 0, 0))
    dr = ImageDraw.Draw(card)
    if paper:
        dr.rounded_rectangle((0, 0, card.width-1, card.height-1), radius=7,
                             fill=(247, 244, 239, 255), outline=(255, 255, 255, 255), width=2)
    card.paste(crop(im, (w, h), center), (pad, pad))
    if paper:
        dr.rectangle((pad, pad, pad+w-1, pad+h-1), outline=(38, 31, 44, 70), width=1)
    return card


def paste_rotated(canvas, card, center, angle):
    rot = card.rotate(angle, Image.Resampling.BICUBIC, expand=True)
    canvas.paste(rot, (int(center[0]-rot.width/2), int(center[1]-rot.height/2)), rot)


def polaroid(canvas, im, d, rng):
    pts = focus_points(im, d['seed'])
    for side in BANDS:
        quiet_band(canvas, side, d, int(d['id'])+len(side))
    # 两张不同景别局部，绝不复制整张截图。
    horizontal = int(d['id']) % 2 == 0
    boxes = [((470, 173), (510, 177), -4), ((145, 1030) if horizontal else (1878, 1060),
             (128, 440), 5)]
    for k, (center, size, angle) in enumerate(boxes):
        card = photo_card(im, size, pts[k], True)
        paste_rotated(canvas, card, center, angle)
    label(canvas, d['name'], (1030, 1820), d, 37)


def neon(canvas, im, d, rng):
    a, b, ac, dark, light = palette(d)
    pts = focus_points(im, d['seed'])
    if needs_full_subject(d):
        strip(canvas, im, BANDS['bottom'], pts[2])
        for side in ('top', 'left', 'right'):
            quiet_band(canvas, side, d, len(side))
    else:
        canvas.paste(crop(ImageEnhance.Color(im).enhance(.8), (S, S), pts[1]), (0, 0))
        veil = Image.new('RGBA', (S, S), dark+(95,))
        canvas.paste(veil, (0, 0), veil)
    dr = ImageDraw.Draw(canvas)
    dr.line((67, 70, 1940, 70), fill=b, width=7)
    dr.line((66, 1980, 1980, 1980), fill=a, width=4)
    dr.line((68, 82, 68, 1730), fill=ac, width=4)
    if int(d['id']) % 2:
        label(canvas, d['name'], (112, 86), d, 37, accent=True)


def gallery(canvas, im, d, rng):
    pts = focus_points(im, d['seed'])
    # 两条连续照片边与两条展签边形成非对称画廊。
    first, second = ('top', 'left') if int(d['id']) % 2 else ('bottom', 'right')
    strip(canvas, im, BANDS[first], pts[0])
    strip(canvas, im, BANDS[second], pts[2])
    for k, side in enumerate(BANDS):
        if side not in (first, second):
            quiet_band(canvas, side, d, k)
    label(canvas, 'COLLECTION / '+d['id'], (105, 1820 if first == 'top' else 92), d, 25)


def collage(canvas, im, d, rng):
    # 最多三个不同局部，取代八格重复拼贴。
    pts = focus_points(im, d['seed'])
    split = 820+(int(d['id'])%4)*185
    strip(canvas, im, (56, 56, split, 308), pts[0])
    # 左段为照片，右段留给一块简洁的主题铭牌。
    strip(canvas, im, BANDS['left'], pts[1])
    strip(canvas, im, (1080, 1752, 1992, 1992), pts[2])
    quiet_band(canvas, 'right', d, int(d['id']))
    a, b, ac, dark, light = palette(d)
    dr = ImageDraw.Draw(canvas)
    dr.rectangle((split+10, 57, 1990, 306), fill=dark)
    dr.line((split+50, 110, 1900, 110), fill=ac, width=5)
    label(canvas, d['name'], (split+52, 149), d, 33)


def macro(canvas, im, d, rng):
    if needs_full_subject(d):
        strip(canvas, im, BANDS['left'], (.35, .48))
        for side in ('top', 'right', 'bottom'):
            quiet_band(canvas, side, d, len(side))
    else:
        canvas.paste(crop(im, (S, S), (.47, .52)), (0, 0))
    a, b, ac, dark, light = palette(d)
    dr = ImageDraw.Draw(canvas)
    x = 118+(int(d['id'])%6)*271
    dr.line((x-14, 90, x+14, 90), fill=light, width=2)
    dr.line((x, 76, x, 104), fill=light, width=2)


def diptych(canvas, im, d, rng):
    pts = focus_points(im, d['seed'])
    split = 710+(int(d['id'])%4)*230
    strip(canvas, im, (56, 56, split, 308), pts[0])
    strip(canvas, im, (split+10, 56, 1992, 308), pts[1])
    strip(canvas, im, BANDS['left'], pts[2])
    for side in ('right', 'bottom'):
        quiet_band(canvas, side, d, int(d['id'])+len(side))
    label(canvas, d['id']+' / '+d['name'], (99, 1820), d, 33)


def diagonal(canvas, im, d, rng):
    pts = focus_points(im, d['seed'])
    for side in BANDS:
        quiet_band(canvas, side, d, int(d['id'])+len(side))
    for k, (center, angle, size) in enumerate([((485, 177), -5, (650, 178)),
                                               ((1880, 970), 91, (560, 138)),
                                               ((1200, 1872), 3, (680, 170))]):
        card = photo_card(im, size, pts[k], False)
        paste_rotated(canvas, card, center, angle)
    a, b, ac, dark, light = palette(d)
    ImageDraw.Draw(canvas).line((80, 85, 300, 85), fill=ac, width=5)


def material(canvas, im, d, rng):
    pts = focus_points(im, d['seed'])
    canvas.paste(crop(im, (S, S), pts[2]), (0, 0))
    # 单层透明材质，不再悬浮重复多个卡片。
    a, b, ac, dark, light = palette(d)
    ov = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    dr = ImageDraw.Draw(ov)
    x = 70 if int(d['id'])%2 else 1760
    dr.rounded_rectangle((x, 360, x+205, 1540), 10, fill=dark+(90,), outline=light+(190,), width=2)
    canvas.paste(ov, (0, 0), ov)
    label(canvas, d['name'], (111, 1820), d, 45)


def graphic_ring(canvas, im, d):
    """人物/实物只保留一次完整图像，其他边做有主题的编辑装饰。

    不再从同一张人物图裁出第二张脸，也不把白底商品图拉成四边背景。
    十二种边带仍采用不同的线条、色块、材质和铭文组织。
    """
    a, b, ac, dark, light = palette(d)
    avg = im.resize((1, 1), Image.Resampling.BOX).getpixel((0, 0))
    layout = d['photo_layout']
    # 照片平均色只作少量调和，不能把所有主题压成相同的灰褐色。
    chroma_map = {'four_cuts': b, 'film': ac, 'gallery': ac,
                  'diptych': ac, 'diagonal': ac, 'material': a}
    if layout == 'polaroid':
        # 萌宠、甜品和自然保留柔润主色；城市、节庆与珠宝使用强调色。
        chroma = a if d['category'] in ('萌宠与表情', '甜品与食物', '自然与远方') else ac
    else:
        # 微距使用高饱和强调色；接近白色的强调色则退回主色。
        chroma = (ac if max(ac)-min(ac)>45 else a) if layout == 'macro' else chroma_map.get(layout, a)
    tint = tuple(int(dark[k]*.12 + avg[k]*.06 + chroma[k]*.82) for k in range(3))
    pale = tuple(min(250, int(light[k]*.34 + chroma[k]*.60 + avg[k]*.06)) for k in range(3))
    dr = ImageDraw.Draw(canvas)
    idx = int(d['id'])
    ramp = Image.linear_gradient('L').resize((S, S), Image.Resampling.BICUBIC)
    if (idx + len(layout)) % 2:
        ramp = ramp.rotate(90)
    # 拍立得采用有主题色的明亮相纸；画廊按原图明度选择纸张或深色展墙。
    if layout == 'polaroid' or (layout == 'gallery' and sum(avg) > 440):
        material_bg = ImageOps.colorize(ramp, black=pale, white=light, mid=tuple(min(255,c+20) for c in chroma))
        canvas.paste(Image.blend(material_bg, Image.new('RGB',(S,S),pale), .50), (0, 0))
        ink = dark
    else:
        material_bg = ImageOps.colorize(ramp, black=dark, white=tuple(min(255,c+45) for c in tint), mid=tint)
        canvas.paste(material_bg, (0, 0))
        ink = light
    if layout == 'pano':
        dr.rectangle((56, 56, 1992, 308), fill=tuple(min(255, c+18) for c in tint))
        dr.line((70, 292, 1975, 292), fill=ac, width=4)
        dr.line((70, 1770, 1975, 1770), fill=light, width=2)
        for x in (85, 1955):
            dr.line((x, 340, x, 1710), fill=b, width=3)
    elif layout == 'four_cuts':
        dr.rectangle(BANDS['top'], fill=dark)
        dr.rectangle(BANDS['left'], fill=tuple(min(255, c+22) for c in tint))
        dr.line((70, 1968, 1970, 1968), fill=ac, width=7)
        dr.line((1970, 330, 1970, 1710), fill=light, width=3)
    elif layout == 'film':
        for j in range(15):
            x = 85+j*132
            dr.rounded_rectangle((x, 66, x+40, 78), 3, fill=light)
            dr.rounded_rectangle((x, 1970, x+40, 1982), 3, fill=light)
        dr.line((75, 291, 1975, 291), fill=a, width=3)
        label(canvas, 'FRAME / '+d['id'], (100, 1790), d, 25)
    elif layout == 'editorial':
        dr.rectangle(BANDS['top'], fill=dark)
        dr.line((95, 271, 1110, 271), fill=ac, width=7)
        label(canvas, d['name'], (105, 1800), d, 48)
        label(canvas, 'THE PORTRAIT EDIT / '+d['id'], (110, 1875), d, 20)
        dr.line((1900, 380, 1900, 1630), fill=a, width=4)
    elif layout == 'polaroid':
        for k in range(8):
            x = 90+k*247
            dr.line((x, 78+(k%2)*17, x+132, 78+(k%2)*17), fill=ink, width=2)
        dr.line((80, 1840, 1970, 1840), fill=ac, width=3)
        label(canvas, 'A LITTLE FAVOURITE', (112, 1890), d, 24)
    elif layout == 'neon':
        # 霓虹不是统一灰色边：上下边使用相反的高饱和光区。
        top_glow=tuple(int(dark[k]*.45+b[k]*.55) for k in range(3))
        bottom_glow=tuple(int(dark[k]*.43+a[k]*.57) for k in range(3))
        dr.rectangle(BANDS['top'],fill=top_glow)
        dr.rectangle(BANDS['bottom'],fill=bottom_glow)
        dr.line((68, 70, 1975, 70), fill=light, width=5)
        dr.line((68, 292, 1975, 292), fill=b, width=8)
        dr.line((70, 1974, 1974, 1974), fill=a, width=8)
        dr.line((72, 86, 72, 1720), fill=ac, width=7)
        for j in range(4):
            y = 420+j*310
            dr.line((1810, y, 1970, y-75), fill=b if j%2 else a, width=5)
            dr.line((1840, y+24, 1960, y-24), fill=ac, width=2)
        label(canvas, d['name'], (110, 112), d, 40, accent=True)
    elif layout == 'gallery':
        dr.rectangle((72, 72, 1975, 1975), outline=ink, width=3)
        dr.line((95, 285, 760, 285), fill=ac, width=5)
        dr.line((1790, 340, 1790, 1700), fill=a, width=3)
        label(canvas, 'COLLECTION / '+d['id'], (107, 1810), d, 26)
    elif layout == 'collage':
        dr.rectangle((56, 56, 740, 308), fill=dark)
        dr.rectangle((750, 56, 1992, 308), fill=tuple(min(255, c+22) for c in tint))
        dr.rectangle((56, 1752, 1270, 1992), fill=tuple(min(255, c+16) for c in tint))
        dr.line((1288, 1810, 1940, 1810), fill=ac, width=5)
        label(canvas, d['name'], (805, 108), d, 32)
    elif layout == 'macro':
        dr.line((76, 86, 1970, 86), fill=light, width=2)
        dr.line((76, 1774, 1970, 1774), fill=ac, width=4)
        x = 150+(idx%6)*267
        dr.line((x-14, 126, x+14, 126), fill=light, width=2)
        dr.line((x, 112, x, 140), fill=light, width=2)
        label(canvas, d['id']+' · OBJECT STUDY', (102, 1880), d, 23)
    elif layout == 'diptych':
        split = 710+(idx%4)*230
        dr.rectangle((56, 56, split, 308), fill=dark)
        dr.line((split+35, 90, split+35, 275), fill=ac, width=6)
        dr.line((1935, 350, 1935, 1690), fill=a, width=3)
        label(canvas, d['id']+' / '+d['name'], (103, 1820), d, 33)
    elif layout == 'diagonal':
        for x, y, dx, dy, col in ((95, 95, 330, 85, ac), (1815, 490, 105, 330, b),
                                   (1120, 1870, 550, -75, light)):
            dr.line((x, y, x+dx, y+dy), fill=col, width=4)
            dr.line((x, y+14, x+dx, y+dy+14), fill=a, width=2)
        label(canvas, d['name'], (112, 1810), d, 34)
    elif layout == 'material':
        ov = Image.new('RGBA', (S, S), (0, 0, 0, 0))
        od = ImageDraw.Draw(ov)
        od.rounded_rectangle((72, 72, 1974, 292), 12, fill=light+(25,), outline=light+(175,), width=2)
        od.rounded_rectangle((76, 360, 231, 1640), 10, fill=a+(28,), outline=ac+(170,), width=2)
        canvas.paste(ov, (0, 0), ov)
        label(canvas, d['name'], (115, 1820), d, 43)


RENDERERS = {'pano': pano, 'four_cuts': four_cuts, 'film': film, 'editorial': editorial,
             'polaroid': polaroid, 'neon': neon, 'gallery': gallery, 'collage': collage,
             'macro': macro, 'diptych': diptych, 'diagonal': diagonal, 'material': material}


def contain_card(im, side, d, angle=0):
    """只装裱一个主图窗口；横图突出主体，竖图给人物一个清晰近景。"""
    ratio = im.width/im.height
    if side in ('top', 'bottom'):
        if ratio > 1.28:
            p = crop(im, (620, 202), (.50, .53))
        else:
            p = ImageOps.contain(im, (300, 202), Image.Resampling.LANCZOS)
    elif d['category'] == '动漫与游戏':
        # 角色参考图保留完整比例，不能把竖图裁成只剩半张脸的窄条。
        p = ImageOps.contain(im, (168, 580), Image.Resampling.LANCZOS)
    elif d['category'] in ('萌宠与表情', '甜品与食物'):
        p = crop(im, (168, 440), (.50, .46))
    else:
        p = ImageOps.contain(im, (168, 580), Image.Resampling.LANCZOS)
    pad = 8
    a, b, ac, dark, light = palette(d)
    card = Image.new('RGBA', (p.width+pad*2, p.height+pad*2), (0, 0, 0, 0))
    dr = ImageDraw.Draw(card)
    dr.rounded_rectangle((0, 0, card.width-1, card.height-1), 7,
                         fill=(247, 244, 238, 255), outline=light+(255,), width=2)
    card.paste(p, (pad, pad))
    dr.rectangle((pad, pad, pad+p.width-1, pad+p.height-1), outline=dark+(135,), width=2)
    return card.rotate(angle, Image.Resampling.BICUBIC, expand=True)


def preserve_subject(canvas, im, d):
    idx = int(d['id'])
    portrait = im.height > im.width*1.12
    if portrait:
        sides = ['left', 'right']
    else:
        sides = ['top', 'bottom']
    side = sides[(idx + idx//10) % 2]
    angle = [-3, 2, 0, -1, 3][idx%5]
    card = contain_card(im, side, d, angle)
    if side == 'top':
        xy = ([160, 650, 1220][idx%3], 66)
    elif side == 'bottom':
        xy = ([1190, 650, 155][idx%3], 1758)
    elif side == 'left':
        xy = (59, [340, 720, 1010][idx%3])
    else:
        xy = (1805, [1010, 650, 350][idx%3])
    canvas.paste(card, xy, card)
    return {'full_subject_cards': 1, 'full_subject_side': side,
            'source_aspect': round(im.width/im.height, 4), 'detail_regions': 0}


def detail_count(d):
    return {'pano': 1, 'four_cuts': 2, 'film': 3, 'editorial': 2, 'polaroid': 2,
            'neon': 1, 'gallery': 2, 'collage': 3, 'macro': 1, 'diptych': 3,
            'diagonal': 3, 'material': 1}[d['photo_layout']]


def build_band(d, path, out, stats_path=None):
    im = ImageOps.exif_transpose(Image.open(path)).convert('RGB')
    im = grade(im)
    canvas = base(d)
    rng = random.Random(d['seed']+7000)
    stats = {'full_subject_cards': 0, 'detail_regions': detail_count(d)}
    if needs_full_subject(d):
        graphic_ring(canvas, im, d)
        stats = preserve_subject(canvas, im, d)
    else:
        RENDERERS[d['photo_layout']](canvas, im, d, rng)
    a, b, ac, dark, light = palette(d)
    ov = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    dr = ImageDraw.Draw(ov)
    dr.rectangle((56, 56, 1991, 1991), outline=dark+(240,), width=13)
    dr.rectangle((65, 65, 1982, 1982), outline=light+(190,), width=3)
    canvas = Image.alpha_composite(canvas.convert('RGBA'), ov).convert('RGB')
    canvas.save(out, quality=94, subsampling=0)
    if stats_path:
        Path(stats_path).write_text(json.dumps(stats, ensure_ascii=False, indent=2), encoding='utf-8')
    return out
