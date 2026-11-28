"""逻辑像素画布。

动画只面对逻辑坐标 (x, y) 与调色板索引，不关心半块字符、颜色空间
和终端差异；这些细节由 renderer 与 Vim 桥负责。

坐标原点在左上角，x 向右，y 向下。palette 索引 0 约定为背景色。
"""


class Canvas:
    """固定尺寸的调色板索引画布。"""

    def __init__(self, width, height, palette):
        """创建画布；palette 为 (cterm256, hex) 列表。"""
        width = int(width)
        height = int(height)
        if width <= 0 or height <= 0:
            raise ValueError("canvas size must be positive")
        self.width = width
        self.height = height
        self.palette = list(palette)
        self.pixels = bytearray(width * height)

    @property
    def ncolors(self):
        """调色板颜色数。"""
        return len(self.palette)

    def clear(self, color=0):
        """整屏填充为指定颜色索引。"""
        self.pixels[:] = bytes([color & 0xFF]) * len(self.pixels)

    def plot(self, x, y, color):
        """画一个像素；越界或颜色非法时静默忽略/回落背景。"""
        x = int(x)
        y = int(y)
        if x < 0 or y < 0 or x >= self.width or y >= self.height:
            return
        color = int(color)
        if color < 0 or color >= self.ncolors:
            color = 0
        self.pixels[y * self.width + x] = color

    def get(self, x, y):
        """读取像素颜色索引；越界返回 0。"""
        x = int(x)
        y = int(y)
        if x < 0 or y < 0 or x >= self.width or y >= self.height:
            return 0
        return self.pixels[y * self.width + x]

    def hline(self, x, y, length, color):
        """从 (x, y) 向右画 length 个像素。"""
        for offset in range(int(length)):
            self.plot(x + offset, y, color)

    def vline(self, x, y, length, color):
        """从 (x, y) 向下画 length 个像素。"""
        for offset in range(int(length)):
            self.plot(x, y + offset, color)

    def fill_rect(self, x, y, width, height, color):
        """填充矩形。"""
        for yy in range(int(height)):
            self.hline(x, y + yy, width, color)

    def rect(self, x, y, width, height, color):
        """画矩形边框。"""
        if width <= 0 or height <= 0:
            return
        self.hline(x, y, width, color)
        self.hline(x, y + height - 1, width, color)
        self.vline(x, y, height, color)
        self.vline(x + width - 1, y, height, color)

    def line(self, x0, y0, x1, y1, color):
        """Bresenham 直线。"""
        x0 = int(x0)
        y0 = int(y0)
        x1 = int(x1)
        y1 = int(y1)
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self.plot(x0, y0, color)
            if x0 == x1 and y0 == y1:
                break
            twice = 2 * err
            if twice >= dy:
                err += dy
                x0 += sx
            if twice <= dx:
                err += dx
                y0 += sy

    def sprite(self, spr, x, y, flip=False):
        """绘制字符串解析出的 sprite；None 表示透明。"""
        data = spr["data"]
        width = spr["w"]
        height = spr["h"]
        for sy in range(height):
            row = data[sy]
            for sx in range(width):
                color = row[width - 1 - sx] if flip else row[sx]
                if color is None:
                    continue
                self.plot(x + sx, y + sy, color)
