# -*- coding: utf-8 -*-
"""共享常量、元数据读取与提示词组装。所有脚本从此文件取配置，保证 24 款规格一致。

v2：画面与总览不再叠加任何中文短句/编号（TEXT_OVERLAY=False）；极简款取消，
    色系改为冰雪蓝白/暖金奶油/柔粉温馨 8/8/8。
v3：主题主视觉放大成占上部 1/3 的 TOP-CROWN 大构图，弱化金属卷草；
    后期改为逐张自适应开窗，避免切掉顶部冠饰里的人物剪影。
v4：应验收反馈「太大 / 不需每款都有人物 / 人物形象不像可爱女生 / 雷同」——
    框体回到精致细巧、人物只在 19-24、可爱剪影无五官、24 款各自独立。
v5（当前）：应验收反馈「色彩太单调 / 内容偏单薄 / 有些效果模糊不精致」——
    1) 配色从「单色平涂」改为「主色 + 2~3 个协调点缀色 + 明暗/高光层次」，
       COLOR_MAP 与模板不再禁止混色，但仍要求一个明确主色调、不许杂乱彩虹；
    2) 内容在「不放大轮廓」前提下增加细节密度：多层细描边、细带内精致微纹、
       四角小角饰、徽章内 2-3 个呼应小元素、内侧高光与珠光点；
       顶部仍是 12-15% 小徽章、居中 62-66% 大开窗，绝不回到 v3 的大冠饰；
    3) 清晰度：硬性要求 crisp vector-clean 边缘、开窗必须是标准圆角方形
       （禁波浪/云朵/拱形下凹），禁噪点/磨砂/柔光晕/发光扩散/毛边；
       后期去掉 glow 外柔光，放大前做去噪 + alpha 硬化，放大后适度锐化。
"""
from pathlib import Path
import csv
import os

PROMPT_VERSION = "v5"

# ---------- 路径 ----------
# 可复现：默认把「本 Skill 包根目录」当工作区，临时/输出目录都在其下。
# 也可用环境变量 FRAME_WORK_DIR / FRAME_OUT_DIR 覆盖，无需改任何代码。
WORK = Path(os.environ.get("FRAME_WORK_DIR",
                           Path(__file__).resolve().parent.parent)).resolve()
SCRIPTS = WORK / "scripts"
TMP = WORK / "_tmp"
RAW = TMP / "raw"
TEST = TMP / "test"
REF_CROPS = TMP / "ref_crops"
STYLEBOARD = TMP / "styleboard.jpg"
AVATAR_PLACEHOLDER = TMP / "avatar_placeholder.png"
VERIFY_REPORT = TMP / "verify_report.txt"
WINDOWS_JSON = TMP / "windows.json"     # 逐张自适应头像开窗坐标
PROMPT_TEMPLATE = SCRIPTS / "prompt_template.txt"
META_CSV = SCRIPTS / "frames_meta.csv"

OUT = Path(os.environ.get("FRAME_OUT_DIR", WORK / "output")).resolve()
PREVIEW = OUT / "preview"
OVERVIEW = OUT / "00_总览_24款.jpg"

# 中文粗体字体：仅用于旧文字层的几何模板（TEXT_OVERLAY=False 时不渲染文字）。
# Windows 默认路径；其它系统用 FRAME_FONT 指向任意 TTF/TTC。
FONT_PATH = os.environ.get("FRAME_FONT", "C:/Windows/Fonts/msyhbd.ttc")

# 可选的原始风格参考图（例如 4 张头像框图鉴截图）。
# 仅在需要重新生成 256px 风格参考图时由 make_styleboard.py 使用；
# 直接复用 assets/ref_single_256.jpg 时完全可忽略。
REF_IMAGES = [
    Path(p) for p in os.environ.get("FRAME_REF_IMAGES", "").split(os.pathsep) if p
]

# ---------- 几何常量 ----------
CANVAS = 2048
SS = 4                       # 超采样倍数 -> 8192 L mask
INNER_RATIO = 0.64           # v4 起：居中大开窗，边长约占 64%（精致细巧、上半部不重）
INNER_RADIUS_RATIO = 0.18    # 内圆角半径 / 镂空边长
OUTER_RADIUS_RATIO = 0.02
STROKE_W = 3
GLOW_RADIUS = 18             # v5 起后期不再叠加外柔光，仅保留常量供历史函数
GLOW_ALPHA = 0
GLOW_COLOR = (220, 238, 255)
UNSHARP = (1.0, 120, 2)      # v5：放大去噪后用更细半径 / 更强锐化，边缘更利落

# v4 起统一固定开窗（居中偏下）。模型稳定把框顶线画在 y≈0.28，
# 上边界必须 >=0.28 才不会切掉顶部小徽章与框顶线；左右 0.20-0.80 给细带留位。
# v5 保持完全不变：这是「上半部不放大」的硬约束。
DEFAULT_BOX = (int(CANVAS * 0.20), int(CANVAS * 0.28),
               int(CANVAS * 0.80), int(CANVAS * 0.85))

# ---------- 文字层开关（v2 起永久关闭，画面与总览零文字） ----------
# 保留字体/文字常量仅为「防回归校验」复现旧文字层几何用，不参与任何渲染。
TEXT_OVERLAY = False
FONT_SIZE_SHORT = 76
FONT_SIZE_NUM = 44
TEXT_FILL = (58, 74, 102, 255)
STROKE_WIDTH = 5
STROKE_FILL = (255, 255, 255, 240)
TEXT_GLOW_RADIUS = 10
TEXT_GLOW_COLOR = (255, 252, 240)

# ---------- 色系映射（3 个主色系，配比 8/8/8；v5 每系含多色层次） ----------
COLOR_MAP = {
    "冰雪蓝白": {
        "color_en": "a LAYERED icy palette: glacier blue and frost white as the clear dominant base, PLUS warm champagne-gold hairline accents, a touch of soft mint-green and pale blush-pink in the tiny details, deeper slate-teal in the shading, and crisp pearl-white highlights (a harmonious multi-color palette, NOT a single flat color)",
        "texture": "polished game-icon enamel with crisp smooth flat fills; TWO or THREE concentric hairline outlines; a fine engraved micro-pattern of tiny repeating ice crystals inside the slim band; delicate hairline corner flourishes; a thin inner bevel highlight and a few tiny gem-like glints; all linework razor-sharp and hairline-fine, never thick, never heavy",
        "glow": "a few tiny CRISP specular glints and a clean inner bevel highlight ONLY; absolutely NO soft halo, NO diffuse bloom, NO airbrushed glow, NO glowing fog",
        "stroke": (238, 244, 255, 255),
        "seal": (150, 196, 234, 255),
    },
    "暖金奶油": {
        "color_en": "a LAYERED warm palette: champagne gold and butter ivory as the clear dominant base, PLUS copper-amber shading, a touch of rose-coral and soft sage-green in the tiny details, deep chestnut in the shadows, and crisp cream highlights (a harmonious multi-color palette, NOT a single flat color)",
        "texture": "polished game-icon enamel with crisp smooth flat fills; TWO or THREE concentric hairline outlines; a fine engraved micro-pattern of tiny repeating sun-ray dots inside the slim band; delicate hairline corner flourishes; a thin inner bevel highlight and a few tiny gem-like glints; all linework razor-sharp and hairline-fine, never thick, never heavy",
        "glow": "a few tiny CRISP specular glints and a clean inner bevel highlight ONLY; absolutely NO soft halo, NO diffuse bloom, NO airbrushed glow, NO glowing fog",
        "stroke": (240, 222, 180, 255),
        "seal": (214, 176, 112, 255),
    },
    "柔粉温馨": {
        "color_en": "a LAYERED blush palette: rose milk and warm cream as the clear dominant base, PLUS dusty-rose shading, a touch of apricot-gold and icy lilac in the tiny details, soft berry in the shadows, and crisp pearl highlights (a harmonious multi-color palette, NOT a single flat color)",
        "texture": "polished game-icon enamel with crisp smooth flat fills; TWO or THREE concentric hairline outlines; a fine engraved micro-pattern of tiny repeating petal dots inside the slim band; delicate hairline corner flourishes; a thin inner bevel highlight and a few tiny gem-like glints; all linework razor-sharp and hairline-fine, never thick, never heavy",
        "glow": "a few tiny CRISP specular glints and a clean inner bevel highlight ONLY; absolutely NO soft halo, NO diffuse bloom, NO airbrushed glow, NO glowing fog",
        "stroke": (255, 240, 246, 255),
        "seal": (226, 158, 176, 255),
    },
}

# ---------- 系列描述（v4 起：小徽章式主题，19-24 才是结伴合影） ----------
FRIEND_SERIES = "结伴合影"
SERIES_MAP = {
    "晨岭初晓": "Dawn-on-snow-ridge theme: quiet snow peaks, first light and small mountain emblems as a delicate top crest, NO people in this series",
    "暖食小聚": "Warm shared-table theme: a small lidded pot, a grain bowl, a warm drink and small skewers as still-life emblems, NO people in this series",
    "雪趣小物": "Snowfield play theme: snowflakes, a small snowman, skis, footprints and wind as small object emblems, NO people in this series",
    "结伴合影": "Companion portrait theme: a small group of cute girlish silhouettes together in varied scenic settings such as a calm lake, a soft aurora, an evening breeze, a warm window, a bright dawn and a guiding star",
}

TOTAL = 24


def load_meta():
    """读取 frames_meta.csv，返回 24 行 dict 列表（唯一真值源）。

    short / text_pos / is_seal 仅为历史元数据，不参与任何画面渲染。
    """
    with open(META_CSV, "r", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == TOTAL, f"元数据应为 {TOTAL} 行，实际 {len(rows)}"
    ids = [r["id"] for r in rows]
    assert ids == [f"{i:02d}" for i in range(1, TOTAL + 1)], "编号必须为 01-24 且顺序连续"
    for r in rows:
        r["is_seal"] = int(r["is_seal"])
        r["has_friends"] = int(r["has_friends"])
        assert r["color"] in COLOR_MAP, f"未知色系 {r['color']}"
        assert r["series"] in SERIES_MAP, f"未知系列 {r['series']}"
        assert r["text_pos"] in ("top_banner", "bottom_left_seal")

    assert all(r["is_seal"] == 0 for r in rows), "极简纪念章款已取消"

    # v4 起差异化：24 款主体 / 顶部造型 / 点缀 / 配色细节 必须两两不同
    assert len({r["focus"] for r in rows}) == TOTAL, "24 款主体必须各不相同"
    assert len({r["crown"] for r in rows}) == TOTAL, "24 款顶部造型必须各不相同"
    assert len({r["nodes"] for r in rows}) == TOTAL, "24 款点缀必须各不相同"
    assert len({r["accent"] for r in rows}) == TOTAL, "24 款配色细节必须各不相同"

    # v4 起人物只在「结伴合影」系列
    for r in rows:
        want = 1 if r["series"] == FRIEND_SERIES else 0
        assert r["has_friends"] == want, \
            f"{r['id']} 人物标记错误：应为 {want}"
        if not r["has_friends"]:
            assert "NO people" in r["motif4"], f"{r['id']} 无人款必须声明 NO people"
        else:
            assert "CUTE GIRLISH" in r["motif4"], \
                f"{r['id']} 合影款必须描述可爱女生剪影"

    # 禁止回退到 v3 大冠饰 / 强制人物 / 抽象纹样话术
    BAD = ("TOP THIRD", "LARGE TOP-CROWN HERO", "MANDATORY", "top-crown zone",
           "faceless capsule", "capsule silhouette", "full-width",
           "pure minimal", "hairline ring", "tri-color", "v3 folk scroll",
           "v3 regional token", "v3 folk token", "v3 fixed headcount BIG")
    for r in rows:
        blob = r["focus"] + r["nodes"] + r["motif4"] + r["crown"]
        assert not any(b in blob for b in BAD), f"{r['id']} 残留 v3/旧话术"

    # v5：每款配色描述必须是「多色层次」，不能退回单色平涂话术
    for r in rows:
        assert "overall, with" not in r["accent"], \
            f"{r['id']} accent 仍是 v4 单色平涂话术"

    counts = {c: sum(1 for r in rows if r["color"] == c) for c in COLOR_MAP}
    assert counts == {"冰雪蓝白": 8, "暖金奶油": 8, "柔粉温馨": 8}, \
        f"色系配比应为 8/8/8，实际 {counts}"
    for s in SERIES_MAP:
        assert {r["color"] for r in rows if r["series"] == s} == set(COLOR_MAP), \
            f"系列 {s} 必须覆盖 3 种色系"
    return rows


def build_prompt(row, include_ref=True):
    """用 CSV 行 + 色系/系列查表组装完整英文提示词。"""
    tpl = PROMPT_TEMPLATE.read_text(encoding="utf-8")
    if not include_ref:
        tpl = tpl.split("[REFERENCE NOTE]")[0].rstrip()
    cm = COLOR_MAP[row["color"]]
    return tpl.format(
        SERIES=SERIES_MAP[row["series"]],
        COLOR=cm["color_en"],
        CROWN=row["crown"],
        ACCENT=row["accent"],
        FOCUS=row["focus"],
        NODES=row["nodes"],
        MOTIF4=row["motif4"],
        TEXTURE=cm["texture"],
        GLOW=cm["glow"],
    )


def out_png(row):
    return OUT / f"{row['id']}_{row['name']}.png"


def preview_jpg(row):
    return PREVIEW / f"{row['id']}_{row['name']}_预览.jpg"


if __name__ == "__main__":
    rows = load_meta()
    print(f"元数据 OK：{len(rows)} 行，提示词版本 {PROMPT_VERSION}")
    print("色系配比：", {c: sum(1 for r in rows if r["color"] == c) for c in COLOR_MAP})
    print("含人物款：", [r["id"] for r in rows if r["has_friends"]])
    print("TEXT_OVERLAY =", TEXT_OVERLAY)
    p = build_prompt(rows[0])
    print("提示词长度：", len(p), "字符；含 REFERENCE NOTE：", "[REFERENCE NOTE]" in p)
    print("含 v4/v5 小巧徽章：", "SMALL TOP CREST" in p)
    print("含 v5 多色层次：", "LAYERED" in p and "CRISP" in p)
    print("含 v3 话术 TOP THIRD：", "TOP THIRD" in p)
