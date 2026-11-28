"""把逻辑像素画布转换为 Vim text property 的 RLE 区间。

每个屏幕单元格显示半块字符 '▀'(U+2580)：上像素用前景色，下像素用
背景色。'▀' 在 UTF-8 下占 3 字节，prop_add() 的 col/length 以字节计，
所以这里统一换算成字节偏移。

Vim 无法把 cmdheight 设为 0 时，最底部一行属于命令行区域；引擎用
raw_rows_ansi() 生成 ANSI 序列，由 Vimscript 通过 echoraw() 补画。
"""


def frame_to_runs(canvas, max_rows=None):
    """返回 [(行号, 字节列, 字节长度, 上像素, 下像素)]。

    背景色（上下像素都为 0）整段跳过，稀疏动画几乎不产生属性。
    max_rows 用于限制生成多少屏幕行（窗口比整个屏幕矮时）。
    """
    width = canvas.width
    screen_rows = canvas.height // 2
    if max_rows is None:
        limit = screen_rows
    else:
        limit = max(0, min(screen_rows, int(max_rows)))
    pixels = canvas.pixels
    runs = []
    if width <= 0 or limit <= 0:
        return runs
    for row in range(limit):
        top_base = row * 2 * width
        bottom_base = top_base + width
        x = 0
        while x < width:
            top = pixels[top_base + x]
            bottom = pixels[bottom_base + x]
            if top == 0 and bottom == 0:
                x += 1
                continue
            start = x
            x += 1
            while x < width:
                if (pixels[top_base + x] != top or
                        pixels[bottom_base + x] != bottom):
                    break
                x += 1
            runs.append((row + 1, start * 3 + 1,
                         (x - start) * 3, top, bottom))
    return runs


def raw_rows_ansi(canvas, start_row, palette):
    """把 start_row 及之后的屏幕行转成 256 色 ANSI 序列。"""
    width = canvas.width
    screen_rows = canvas.height // 2
    start = max(0, min(screen_rows, int(start_row)))
    if width <= 0 or start >= screen_rows:
        return ""
    pixels = canvas.pixels
    out = []
    for row in range(start, screen_rows):
        top_base = row * 2 * width
        bottom_base = top_base + width
        out.append("\x1b[{};1H".format(row + 1))
        last = None
        for x in range(width):
            top = pixels[top_base + x]
            bottom = pixels[bottom_base + x]
            if last != (top, bottom):
                fg = int(palette[top][0])
                bg = int(palette[bottom][0])
                out.append("\x1b[38;5;{}m\x1b[48;5;{}m".format(fg, bg))
                last = (top, bottom)
            out.append("▀")
        out.append("\x1b[0m")
    out.append("\x1b[?25l")
    return "".join(out)
