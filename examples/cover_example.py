# -*- coding: utf-8 -*-
"""Pillow 程序化封面生成 —— 脱敏示例

演示原系统封面生成的设计结构：统一版式（品牌区/标题区/副标题区）、
字号阶梯、自动换行、生成后自检（对比度）。品牌名、配色、文案均为
虚构演示数据；原系统的品牌视觉规范与素材未包含。

运行：python cover_example.py  → 生成 cover_demo.png
依赖：pip install pillow（中文字体自动探测，找不到时回退默认字体）
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

# ---------- 版式参数（演示值） ----------
W, H = 1080, 540                      # 公众号封面常用 2.35:1 近似尺寸
BG = (18, 52, 48)                     # 深青底（演示配色）
ACCENT = (240, 140, 40)               # 点缀橙
INK = (245, 245, 240)                 # 主文字
SUB_INK = (190, 205, 198)             # 次文字
MARGIN = 72

FONT_CANDIDATES = [
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
    "/usr/share/fonts/truetype/noto/NotoSansCJK-Bold.ttc",
    "C:/Windows/Fonts/msyhbd.ttc",
]


def load_font(size: int) -> ImageFont.FreeTypeFont:
    for p in FONT_CANDIDATES:
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def wrap_text(draw: ImageDraw.ImageDraw, text: str,
              font: ImageFont.FreeTypeFont, max_w: int) -> list[str]:
    """按像素宽度逐字换行（中文无空格分词）。"""
    lines, cur = [], ""
    for ch in text:
        if draw.textlength(cur + ch, font=font) > max_w and cur:
            lines.append(cur)
            cur = ch
        else:
            cur += ch
    if cur:
        lines.append(cur)
    return lines


def rel_luminance(rgb: tuple[int, int, int]) -> float:
    def ch(c: float) -> float:
        c /= 255.0
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = rgb
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def contrast(fg: tuple[int, int, int], bg: tuple[int, int, int]) -> float:
    l1, l2 = rel_luminance(fg), rel_luminance(bg)
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


def make_cover(brand: str, title: str, subtitle: str, out: str) -> dict:
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)

    # 品牌区
    d.rectangle([MARGIN, 64, MARGIN + 10, 64 + 44], fill=ACCENT)
    d.text((MARGIN + 28, 66), brand, font=load_font(40), fill=INK)

    # 标题区（字号阶梯：按行数自动降档，保证不溢出）
    max_w = W - MARGIN * 2
    for size in (76, 64, 54):
        font = load_font(size)
        lines = wrap_text(d, title, font, max_w)
        if len(lines) <= 2:
            break
    y = 180
    for line in lines[:2]:
        d.text((MARGIN, y), line, font=font, fill=INK)
        y += int(size * 1.25)

    # 副标题区
    d.text((MARGIN, H - 110), subtitle, font=load_font(32), fill=SUB_INK)

    img.save(out)

    # 生成后自检：文字与底色对比度（与原系统视觉检查同思路）
    return {
        "file": out,
        "title_lines": len(lines),
        "contrast_title": round(contrast(INK, BG), 2),
        "contrast_ok": contrast(INK, BG) >= 4.5,
    }


if __name__ == "__main__":
    report = make_cover(
        brand="示例品牌",
        title="工业节能数据如何落到设备层",
        subtitle="AI 内容生产系统 · 演示封面",
        out="cover_demo.png",
    )
    print(report)
