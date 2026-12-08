# -*- coding: utf-8 -*-
"""生成 Open Graph 分享图：python tools/make_og.py"""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "img" / "og.png"

W, H = 1200, 630
BG = (7, 11, 20)
FG = (232, 241, 255)
MUTED = (139, 160, 191)
CYAN = (63, 224, 255)
VIOLET = (168, 107, 255)

FONT_BOLD = "C:/Windows/Fonts/msyhbd.ttc"
FONT_REG = "C:/Windows/Fonts/msyh.ttc"
FONT_MONO = "C:/Windows/Fonts/consola.ttf"
FONT_MONO_B = "C:/Windows/Fonts/consolab.ttf"


def font(path, size):
    return ImageFont.truetype(path, size)


def main():
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img, "RGBA")

    # 网格
    for x in range(0, W, 60):
        draw.line([(x, 0), (x, H)], fill=(90, 180, 255, 12), width=1)
    for y in range(0, H, 60):
        draw.line([(0, y), (W, y)], fill=(90, 180, 255, 12), width=1)

    # 光晕
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse([700, -260, 1360, 420], fill=(63, 224, 255, 30))
    gd.ellipse([-220, 300, 520, 900], fill=(168, 107, 255, 26))
    glow = glow.filter(ImageFilter.GaussianBlur(100))
    img = Image.alpha_composite(img.convert("RGBA"), glow).convert("RGB")
    draw = ImageDraw.Draw(img, "RGBA")

    # 大字符（半透明水印）
    glyph_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd2 = ImageDraw.Draw(glyph_layer)
    glyph = font("C:/Windows/Fonts/msyh.ttc", 430)
    gd2.text((812, 96), "文", font=glyph, fill=(63, 224, 255, 14),
             stroke_width=2, stroke_fill=(63, 224, 255, 110))
    img = Image.alpha_composite(img.convert("RGBA"), glyph_layer).convert("RGB")
    draw = ImageDraw.Draw(img, "RGBA")

    # 顶部标识
    draw.rectangle([80, 84, 90, 94], fill=CYAN)
    draw.text((106, 76), "MOJIAN  /  PERSONAL BLOG", font=font(FONT_MONO, 18), fill=MUTED)
    draw.text((1040, 76), "EST. 2026", font=font(FONT_MONO, 18), fill=(91, 111, 142))

    # 站名
    name_font = font(FONT_BOLD, 168)
    draw.text((72, 160), "墨", font=name_font, fill=FG)
    draw.text((246, 160), "间", font=name_font, fill=CYAN)

    # 副标题
    draw.text((82, 386), "在代码与文字之间", font=font(FONT_REG, 42), fill=(199, 216, 239))
    draw.text((82, 442), "留一处空白。", font=font(FONT_REG, 24), fill=MUTED)

    # 分隔线
    draw.line([(82, 500), (620, 500)], fill=(120, 180, 255, 60), width=1)
    draw.text((82, 518), "前端工程师 · 写作者 / 杭州", font=font(FONT_REG, 19), fill=MUTED)

    # 右下角
    draw.text((900, 548), "HTML · CSS · JS", font=font(FONT_MONO_B, 15), fill=(91, 111, 142))
    draw.rectangle([80, 80, W - 80, H - 80], outline=(120, 180, 255, 40), width=1)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    img.save(OUT, "PNG", optimize=True)
    print(f"wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
