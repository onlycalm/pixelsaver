"""生成内置动画的 README 效果图（开发辅助，需要 Pillow）。

外部动画截图需在真实 Vim 中运行后手动截取。
用法：python3 tests/render_screenshots.py
"""

import pathlib
import random
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

from pixelsaver import animations  # noqa: E402
from pixelsaver.canvas import Canvas  # noqa: E402

WIDTH = 240
HEIGHT = 96
SCALE = 3
FRAMES = {"reef": 91, "fire": 60}
MARGIN = 18
TITLE_H = 30
FONT_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"


def hex_rgb(text):
    """把 RRGGBB 转成 RGB 元组。"""
    return tuple(int(text[i:i + 2], 16) for i in (0, 2, 4))


def render_block(module, stop_tick):
    """渲染像素动画为放大后的 PNG 图像。"""
    rng = random.Random(9)
    anim = module.Animation(WIDTH, HEIGHT, rng)
    canvas = Canvas(WIDTH, HEIGHT, module.PALETTE)
    for tick in range(stop_tick + 1):
        canvas.clear(0)
        anim.render(canvas, tick, tick / 15.0)
    image = Image.new("RGB", (WIDTH, HEIGHT))
    pixels = image.load()
    palette = [hex_rgb(item[1]) for item in module.PALETTE]
    for y in range(HEIGHT):
        for x in range(WIDTH):
            pixels[x, y] = palette[canvas.get(x, y)]
    return image.resize((WIDTH * SCALE, HEIGHT * SCALE), Image.NEAREST)


def decorate(image, label):
    """加一圈深色边距和标题，便于在 README 中展示。"""
    width = image.width + MARGIN * 2
    height = image.height + MARGIN * 2 + TITLE_H
    out = Image.new("RGB", (width, height), hex_rgb("0b0d14"))
    out.paste(image, (MARGIN, MARGIN + TITLE_H))
    draw = ImageDraw.Draw(out)
    try:
        font = ImageFont.truetype(FONT_PATH, 15)
    except OSError:
        font = ImageFont.load_default()
    draw.text((MARGIN, MARGIN + 1), label, font=font, fill=hex_rgb("8a93a6"))
    draw.rectangle(
        [MARGIN - 1, MARGIN + TITLE_H - 1,
         MARGIN + image.width, MARGIN + image.height + TITLE_H],
        outline=hex_rgb("1e2434"))
    return out


def main():
    """生成全部内置动画的效果图。"""
    for name, stop_tick in FRAMES.items():
        module = animations.load(name)
        image = decorate(render_block(module, stop_tick), name)
        out = ROOT / "screenshots" / (name + ".png")
        image.save(out, optimize=True)
        print("wrote", out)


if __name__ == "__main__":
    main()
