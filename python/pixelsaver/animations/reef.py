"""珊瑚礁：彩色像素（半块字符）水下场景。

深青色水体、彩色鱼群、珊瑚、水草、石头、气泡和从水面斜射下来的
光束。整个场景由代码绘制，没有图片。
"""

import math

from ..sprites import make_sprite

NAME = "reef"
LABEL = "珊瑚礁（彩色像素）"

BG = 0
WATER0, WATER1, WATER2, WATER3 = 1, 2, 3, 4
CAUSTIC = 5
SAND, SAND_DK = 6, 7
ROCK, ROCK_HI = 8, 9
CORAL_O, CORAL_L = 10, 11
CORAL_P = 12
CORAL_R = 13
PLANT, PLANT_HI, PLANT_DK = 14, 15, 16
FISH_O, FISH_O2 = 17, 18
FISH_B, FISH_B2 = 19, 20
FISH_Y = 21
FISH_DK = 23
EYE = 24
BUBBLE = 25
POT, POT_HI = 27, 28
RAY = 29
SAND2 = 30

PALETTE = [
    (232, "06141c"),  # 0 背景
    (233, "0a2028"),  # 1 WATER0
    (236, "0e3038"),  # 2 WATER1
    (30, "12444e"),   # 3 WATER2
    (37, "1a5a60"),   # 4 WATER3
    (79, "4ab0a0"),   # 5 CAUSTIC
    (180, "c8a060"),  # 6 SAND
    (137, "8a6a3a"),  # 7 SAND_DK
    (240, "4a4a58"),  # 8 ROCK
    (245, "7a7a8a"),  # 9 ROCK_HI
    (208, "ff8a3a"),  # 10 CORAL_O
    (214, "ffc070"),  # 11 CORAL_L
    (205, "e05a9a"),  # 12 CORAL_P
    (160, "c83a3a"),  # 13 CORAL_R
    (28, "2a8a4a"),   # 14 PLANT
    (34, "5ad06a"),   # 15 PLANT_HI
    (22, "1a5a3a"),   # 16 PLANT_DK
    (208, "ff7a1a"),  # 17 FISH_O
    (214, "ffb040"),  # 18 FISH_O2
    (33, "2a8aff"),   # 19 FISH_B
    (45, "70c8ff"),   # 20 FISH_B2
    (226, "ffe040"),  # 21 FISH_Y
    (255, "f0f0f0"),  # 22 FISH_W
    (234, "202038"),  # 23 FISH_DK
    (231, "ffffff"),  # 24 EYE
    (159, "a0e8ff"),  # 25 BUBBLE
    (180, "e0b090"),  # 26 SHELL
    (130, "b06030"),  # 27 POT
    (172, "e09040"),  # 28 POT_HI
    (30, "2a7a7a"),   # 29 RAY
    (222, "e8c880"),  # 30 SAND2
    (169, "d05a9a"),  # 31 FISH_P
]

_FISH_ORANGE = make_sprite([
    "................",
    "........##......",
    ".......####.....",
    ".##...oooo##....",
    "####.ooooooo#O..",
    "#############>e",
    "####.ooooooo#O..",
    ".##...oooo##....",
    ".......####.....",
    "........##......",
], {"#": FISH_O, "o": FISH_O2, "O": EYE, ">": FISH_DK, "e": FISH_DK})

_FISH_BLUE = make_sprite([
    "................",
    "........##......",
    ".......####.....",
    ".##...oooo##....",
    "####.ooooooo#O..",
    "#############>e",
    "####.ooooooo#O..",
    ".##...oooo##....",
    ".......####.....",
    "........##......",
], {"#": FISH_B, "o": FISH_B2, "O": EYE, ">": FISH_DK, "e": FISH_DK})

_FISH_YELLOW = make_sprite([
    "........##..",
    "......####..",
    ".#..oooo##O.",
    "###.ooooooo>",
    ".#..oooo##O.",
    "......####..",
    "........##..",
], {"#": FISH_Y, "o": FISH_O2, "O": EYE, ">": FISH_DK, "e": FISH_DK})

_SMALL_FISH = make_sprite([
    "..###..",
    "##oooOE",
    "..###..",
], {"#": FISH_Y, "o": FISH_O2, "O": EYE, "E": FISH_DK})

_CRAB_FRAMES = [
    make_sprite([
        ".#.........#.",
        "###.......###",
        ".ooooooooooo.",
        "#oOoooooOooo#",
        ".#ooooooooo#.",
        "..#.#.#.#.#..",
    ], {"#": CORAL_R, "o": FISH_O, "O": EYE}),
    make_sprite([
        ".#.........#.",
        "###.......###",
        ".ooooooooooo.",
        "#oOoooooOooo#",
        ".#ooooooooo#.",
        ".#.#.#.#.#...",
    ], {"#": CORAL_R, "o": FISH_O, "O": EYE}),
]

_CORAL_ORANGE = make_sprite([
    "..#.......#...",
    ".###.....###..",
    "..##.....##...",
    "...##...##....",
    "....##.##.....",
    ".....###......",
    "..##.###.##...",
    ".###..###.###.",
    "..##...##.##..",
    "..##...##.....",
], {"#": CORAL_O, "o": CORAL_L})

_CORAL_PINK = make_sprite([
    "...#......#...",
    "..###....###..",
    "...##...##....",
    "....##.##.....",
    ".....###......",
    "..##.###.##...",
    ".###..###.###.",
    "..##...##.##..",
    "..##...##.....",
    "..##...##.....",
], {"#": CORAL_P, "o": CORAL_L})

_ROCK = make_sprite([
    "...oooo.....",
    "..o####o....",
    ".########...",
    "##########..",
    "###########.",
    "###########.",
], {"#": ROCK, "o": ROCK_HI})

_POT = make_sprite([
    "..####..",
    ".######.",
    "##oooo##",
    "#oooooo#",
    "#oooooo#",
    ".##..##.",
    "..####..",
], {"#": POT, "o": POT_HI})


class Animation:
    """彩色珊瑚礁场景。"""

    def __init__(self, width, height, rng):
        self.width = width
        self.height = height
        self.rng = rng
        self.last_t = 0.0
        self.sand_y = max(6, height - max(6, height // 7))
        self.fish = [
            self._make_fish(_FISH_ORANGE, 0.18, 5.0, 9.0),
            self._make_fish(_FISH_BLUE, 0.55, 4.0, 8.0),
            self._make_fish(_FISH_YELLOW, 0.72, 7.0, 12.0),
        ]
        self.school = {
            "x": rng.uniform(0, width),
            "y": int(height * 0.42),
            "dir": rng.choice((-1, 1)),
            "speed": rng.uniform(8.0, 13.0),
            "phase": rng.random() * 6.283,
        }
        self.crab = {
            "x": width * 0.55,
            "dir": 1,
            "speed": 4.0,
            "phase": rng.random() * 6.283,
        }
        self.corals = [
            (0.10, _CORAL_ORANGE),
            (0.36, _CORAL_PINK),
            (0.72, _CORAL_ORANGE),
        ]
        self.rocks = [(0.24, _ROCK), (0.88, _ROCK)]
        self.pot = (0.58, _POT)
        self.plants = [
            (0.03, 14, rng.random() * 6.283),
            (0.16, 20, rng.random() * 6.283),
            (0.47, 16, rng.random() * 6.283),
            (0.64, 22, rng.random() * 6.283),
            (0.83, 18, rng.random() * 6.283),
            (0.95, 14, rng.random() * 6.283),
        ]
        self.bubbles = []
        for _ in range(max(16, width // 4)):
            self.bubbles.append([
                rng.uniform(0, width),
                rng.uniform(0, self.sand_y),
                rng.uniform(4.0, 12.0),
                rng.random() * 6.283,
                rng.choice((1, 1, 2)),
            ])
        self.motes = [
            (rng.uniform(0, width), rng.uniform(0, self.sand_y),
             rng.random() * 6.283)
            for _ in range(max(12, width // 3))
        ]

    def _make_fish(self, sprite, y_frac, speed_lo, speed_hi):
        base_y = int(self.height * y_frac)
        base_y = max(2, min(self.sand_y - sprite["h"] - 2, base_y))
        return {
            "sprite": sprite,
            "x": self.rng.uniform(0, self.width),
            "base_y": base_y,
            "y": base_y,
            "amp": 3.0,
            "vy": self.rng.uniform(-1.0, 1.0),
            "dir": self.rng.choice((-1, 1)),
            "speed": self.rng.uniform(speed_lo, speed_hi),
            "turn_at": self.rng.uniform(1.5, 5.0),
            "phase": self.rng.random() * 6.283,
        }

    # ------------------------------------------------------------------
    # 图层
    # ------------------------------------------------------------------
    def _draw_water(self, c, t):
        bands = (WATER3, WATER2, WATER1, WATER0)
        for y in range(0, self.sand_y):
            frac = y / float(max(1, self.sand_y - 1))
            color = bands[min(3, int(frac * 4))]
            c.hline(0, y, self.width, color)
        for index in range(3):
            x0 = int(self.width * (0.18 + index * 0.28))
            for y in range(0, self.sand_y):
                x = x0 + int(y * 0.35 +
                             math.sin(t * 0.4 + index * 2) * 4)
                if (x + y * 2 + index) % 9 == 0:
                    c.plot(x, y, CAUSTIC if y % 3 else RAY)
        for mote in self.motes:
            y = int(mote[1] + math.sin(t * 0.4 + mote[2]) * 3)
            c.plot(int(mote[0]), y, CAUSTIC)

    def _draw_bed(self, c, t):
        for y in range(self.sand_y, self.height):
            c.hline(0, y, self.width, SAND)
        for y in range(self.sand_y, self.height):
            for x in range(0, self.width, 5):
                if (x + y * 3) % 11 < 2:
                    c.plot(x, y, SAND_DK)
                elif (x + y) % 17 == 0:
                    c.plot(x, y, SAND2)
        for fx, sprite in self.rocks:
            c.sprite(sprite, int(self.width * fx),
                     self.sand_y - sprite["h"] + 1)
        for fx, sprite in self.corals:
            c.sprite(sprite, int(self.width * fx),
                     self.sand_y - sprite["h"] + 1)
        c.sprite(self.pot[1], int(self.width * self.pot[0]),
                 self.sand_y - self.pot[1]["h"] + 1)
        for fx, height, phase in self.plants:
            base = int(self.width * fx)
            for level in range(height):
                sway = int(round(
                    math.sin(t * 1.2 + phase + level * 0.25) * 2))
                color = PLANT_HI if level % 5 == 0 else PLANT
                c.plot(base + sway, self.sand_y - 1 - level, color)
                if level % 4 == 0:
                    c.plot(base + sway + 1, self.sand_y - 1 - level,
                           PLANT_HI)

    def _draw_fish(self, c, t, dt):
        for item in self.fish:
            sprite = item["sprite"]
            floor = max(2, item["base_y"] - item["amp"])
            ceiling = min(self.sand_y - sprite["h"] - 2,
                          item["base_y"] + item["amp"])
            if ceiling < floor:
                ceiling = floor
            item["x"] += item["dir"] * item["speed"] * dt
            item["y"] += item["vy"] * dt
            if item["y"] < floor:
                item["y"] = floor
                item["vy"] = abs(item["vy"])
            elif item["y"] > ceiling:
                item["y"] = ceiling
                item["vy"] = -abs(item["vy"])
            if t >= item["turn_at"]:
                item["vy"] = self.rng.uniform(-1.5, 1.5)
                item["turn_at"] = t + self.rng.uniform(2.0, 6.0)
            if item["x"] < -sprite["w"] - 3:
                item["x"] = self.width + 3
                item["dir"] = -1
            elif item["x"] > self.width + 3:
                item["x"] = -sprite["w"] - 3
                item["dir"] = 1
            c.sprite(sprite, int(item["x"]), int(item["y"]),
                     flip=item["dir"] < 0)
        school = self.school
        school["x"] += school["dir"] * school["speed"] * dt
        if school["dir"] > 0 and school["x"] > self.width + 40:
            school["x"] = -40
        elif school["dir"] < 0 and school["x"] < -40:
            school["x"] = self.width + 40
        for index in range(4):
            x = school["x"] - index * 9 * school["dir"]
            y = school["y"] + math.sin(
                t * 2.0 + index * 0.9 + school["phase"]) * 2
            c.sprite(_SMALL_FISH, int(x), int(y),
                     flip=school["dir"] < 0)

    def _draw_crab(self, c, t, dt):
        crab = self.crab
        crab["x"] += crab["dir"] * crab["speed"] * dt
        if crab["x"] < 2:
            crab["x"] = 2
            crab["dir"] = 1
        elif crab["x"] > self.width - _CRAB_FRAMES[0]["w"] - 2:
            crab["x"] = self.width - _CRAB_FRAMES[0]["w"] - 2
            crab["dir"] = -1
        frame = _CRAB_FRAMES[int(t * 3 + crab["phase"]) % 2]
        c.sprite(frame, int(crab["x"]),
                 self.sand_y - frame["h"] + 1,
                 flip=crab["dir"] < 0)

    def _draw_bubbles(self, c, t, dt):
        for bubble in self.bubbles:
            bubble[1] -= bubble[2] * dt
            bubble[0] += math.sin(t * 1.4 + bubble[3]) * 2 * dt
            if bubble[1] < 1:
                bubble[0] = self.rng.uniform(0, self.width)
                bubble[1] = self.sand_y
            x = int(bubble[0])
            y = int(bubble[1])
            size = bubble[4]
            c.plot(x, y, BUBBLE)
            if size > 1:
                c.plot(x + 1, y, BUBBLE)
                c.plot(x, y - 1, BUBBLE)

    # ------------------------------------------------------------------
    # 主入口
    # ------------------------------------------------------------------
    def render(self, canvas, tick, t):
        dt = t - self.last_t
        if dt < 0.0:
            dt = 0.0
        elif dt > 0.25:
            dt = 0.25
        self.last_t = t
        self._draw_water(canvas, t)
        self._draw_bed(canvas, t)
        self._draw_fish(canvas, t, dt)
        self._draw_crab(canvas, t, dt)
        self._draw_bubbles(canvas, t, dt)
