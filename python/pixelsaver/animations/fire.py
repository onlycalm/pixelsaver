"""Doom Fire，带随机火星和少量烟雾。

经典的火苗传播算法：底行随机注入热量，每一行从下方行取热量并随机
衰减，向上扩散。在火苗之上再叠加两类粒子：

- 火星：从火堆里随机崩出，带重力、拖尾和亮度衰减；
- 烟雾：少量深灰色雾团，缓慢上浮、左右漂移并逐渐变暗。
"""

import math

NAME = "fire"
LABEL = "火焰"

# 32 级火焰渐变；cterm 为 xterm-256 近似，hex 为 GUI 真彩近似。
_FIRE_HEX = [
    "000000", "0a0503", "1a0a04", "2a0e04",
    "3a1004", "4a1204", "5a1404", "6a1604",
    "7a1804", "8a1a04", "9a1c04", "aa1e04",
    "ba2004", "ca2204", "da2404", "ea2604",
    "fa2804", "ff3300", "ff4400", "ff5500",
    "ff6600", "ff7700", "ff8800", "ff9900",
    "ffaa00", "ffbb00", "ffcc00", "ffdd00",
    "ffee00", "ffff00", "ffff80", "ffffff",
]
_FIRE_CTERM = [
    232, 232, 233, 52, 52, 88, 88, 124,
    124, 160, 160, 160, 196, 196, 196, 202,
    202, 208, 208, 214, 214, 220, 220, 226,
    226, 226, 227, 227, 228, 229, 230, 231,
]

FIRE_LEVELS = len(_FIRE_HEX)

# 32-35：烟雾灰阶，只用于粒子，不参与热量计算。
_SMOKE = [
    (237, "3a3a3a"),
    (239, "4e4e4e"),
    (241, "626262"),
    (243, "767676"),
]
PALETTE = list(zip(_FIRE_CTERM, _FIRE_HEX)) + _SMOKE
SMOKE_DARK, SMOKE_MID, SMOKE_LIGHT, SMOKE_HI = 32, 33, 34, 35


class Animation:
    """自底向上燃烧的火堆，带火星与烟雾。"""

    def __init__(self, width, height, rng):
        self.width = width
        self.height = height
        self.rng = rng
        self.heat = bytearray(width * height)
        self.top = height - 1
        self.sparks = []
        self.smoke = []
        self.last_t = 0.0
        self._seed_bottom()
        # 预热火焰：首帧直接显示完整火堆，而不是从最后一行逐行向上生长。
        for _ in range(40):
            self._update()

    def _seed_bottom(self):
        """底行注入高温。"""
        base = (self.height - 1) * self.width
        for x in range(self.width):
            self.heat[base + x] = FIRE_LEVELS - 8 + self.rng.randrange(8)

    def _noise(self, count):
        """一次性生成随机字节，避免逐像素调用 randrange。"""
        try:
            return self.rng.randbytes(count)
        except AttributeError:  # Python < 3.9
            return self.rng.getrandbits(count * 8).to_bytes(count, "little")

    def _update(self):
        """热量向上传播并随机衰减。

        只更新火焰顶部附近的几行；屏幕上方全黑的行直接跳过。每帧的
        随机数一次性生成，避免每个像素调用两次 randrange。
        """
        width = self.width
        heat = self.heat
        start = max(0, self.top - 1)
        if start > self.height - 2:
            start = self.height - 2
        noise = self._noise((self.height - 1 - start) * width)
        index = 0
        for y in range(self.height - 2, start - 1, -1):
            base = y * width
            below = base + width
            for x in range(width):
                value = noise[index]
                index += 1
                src_x = x - (value % 3 - 1)
                if src_x < 0:
                    src_x = 0
                elif src_x >= width:
                    src_x = width - 1
                heat_value = heat[below + src_x] - ((value >> 2) & 3)
                heat[base + x] = heat_value if heat_value > 0 else 0
        if self.top > 0:
            row = (self.top - 1) * width
            if any(heat[row:row + width]):
                self.top -= 1
        while self.top < self.height - 1:
            row = self.top * width
            if any(heat[row:row + width]):
                break
            self.top += 1
        self._seed_bottom()

    def _emit(self):
        """随机生成火星和少量烟雾。"""
        rng = self.rng
        if len(self.sparks) < 24 and rng.random() < 0.6:
            for _ in range(1 + rng.randrange(3)):
                life = rng.uniform(0.45, 1.1)
                self.sparks.append({
                    "x": rng.uniform(0, self.width),
                    "y": self.height - 1 -
                         rng.uniform(0, self.height * 0.18),
                    "vx": rng.uniform(-24.0, 24.0),
                    "vy": rng.uniform(-55.0, -20.0),
                    "life": life,
                    "max": life,
                })
        if len(self.smoke) < 12 and rng.random() < 0.22:
            life = rng.uniform(1.8, 3.2)
            self.smoke.append({
                "x": rng.uniform(0, self.width),
                "y": self.height * rng.uniform(0.45, 0.85),
                "vx": rng.uniform(-7.0, 7.0),
                "vy": rng.uniform(-14.0, -5.0),
                "life": life,
                "max": life,
                "phase": rng.random() * 6.283,
            })

    def _draw_smoke(self, canvas, dt, t):
        """绘制稀疏、逐渐变暗的烟丝，而不是整块灰团。"""
        alive = []
        for p in self.smoke:
            p["x"] += p["vx"] * dt
            p["y"] += p["vy"] * dt
            p["x"] += math.sin(t * 1.3 + p["phase"]) * 3.0 * dt
            p["life"] -= dt
            if p["life"] <= 0:
                continue
            fraction = p["life"] / p["max"]
            if fraction > 0.7:
                color = SMOKE_HI
            elif fraction > 0.45:
                color = SMOKE_LIGHT
            elif fraction > 0.2:
                color = SMOKE_MID
            else:
                color = SMOKE_DARK
            x = int(p["x"])
            y = int(p["y"])
            # 用一簇错位像素表示烟丝，比单个点更明显，但仍是稀疏的。
            wisp = (
                (0, 0),
                (1, -1),
                (-1, 0),
                (2, -2),
                (0, -2),
                (-2, 0),
                (1, 1),
                (-1, -1),
                (2, -1),
                (-2, -1),
                (3, -2),
                (3, 0),
            )
            count = 6 + int((1.0 - fraction) * 6.0)
            for index in range(min(count, len(wisp))):
                dx, dy = wisp[index]
                if (x + y + dx * 3 + dy * 5 + int(t)) % 3 != 0:
                    canvas.plot(x + dx, y + dy, color)
            alive.append(p)
        self.smoke = alive

    def _draw_sparks(self, canvas, dt):
        """绘制带重力和拖尾的火星。"""
        alive = []
        for p in self.sparks:
            prev_x = p["x"]
            prev_y = p["y"]
            p["x"] += p["vx"] * dt
            p["y"] += p["vy"] * dt
            p["vy"] += 22.0 * dt
            p["life"] -= dt
            if p["life"] <= 0:
                continue
            fraction = p["life"] / p["max"]
            if fraction > 0.7:
                color = 31
            elif fraction > 0.5:
                color = 30
            elif fraction > 0.3:
                color = 26
            else:
                color = 20
            canvas.plot(int(prev_x), int(prev_y), color - 2)
            canvas.plot(int(p["x"]), int(p["y"]), color)
            alive.append(p)
        self.sparks = alive

    def render(self, canvas, tick, t):
        """更新热量与粒子并整屏输出。"""
        dt = t - self.last_t
        if dt < 0.0:
            dt = 0.0
        elif dt > 0.25:
            dt = 0.25
        self.last_t = t
        self._emit()
        self._update()
        if len(canvas.pixels) == len(self.heat):
            canvas.pixels[:] = self.heat
        self._draw_smoke(canvas, dt, t)
        self._draw_sparks(canvas, dt)
