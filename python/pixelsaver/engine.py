"""帧循环与动画生命周期。

Engine 不依赖 Vim：与宿主交互都通过 bridge 完成，因此可以在 pytest /
unittest 里使用假桥做无头测试。
"""

import random

from . import animations
from .canvas import Canvas
from .renderer import frame_to_runs, raw_rows_ansi


class Engine:
    """驱动一个像素动画的渲染循环。"""

    def __init__(self, bridge, width, lines, prop_rows=None, fps=15,
                 cycle_seconds=None, seed=None, animation_names=None):
        """初始化引擎。

        lines 是屏幕总行数；prop_rows 是窗口可绘制行数，差额由 raw ANSI
        补画（终端命令行区域）。
        """
        self.bridge = bridge
        self.width = max(1, int(width))
        self.screen_lines = max(1, int(lines))
        if prop_rows is None:
            prop_rows = self.screen_lines
        self.prop_rows = max(1, min(self.screen_lines, int(prop_rows)))
        self.fps = max(1, int(fps))
        self.cycle_seconds = cycle_seconds or None
        self.animation_names = list(animation_names or [])
        self.rng = random.Random(seed)
        self.canvas = Canvas(
            self.width, self.screen_lines * 2, [(0, "000000")])
        self.module = None
        self.anim = None
        self.name = ""
        self.loaded_t = 0.0
        self.tick_no = 0
        self.t = 0.0
        self.failed = False
        self.last_error = ""
        self._order = []
        self._order_pos = 0

    def start(self, name=None):
        """启动动画；name 为空时从候选列表中随机选择。"""
        available = animations.names()
        if not available:
            raise RuntimeError("no animations found")
        if name:
            if name not in available:
                raise KeyError(name)
            chosen = name
            self._order = [name]
        else:
            preferred = [item for item in self.animation_names
                         if item in available]
            if not preferred:
                preferred = list(available)
            self._order = preferred
            chosen = self.rng.choice(self._order)
        self._order_pos = self._order.index(chosen)
        self._load(chosen)

    def _load(self, name):
        """加载动画、调色板与画布。"""
        module = animations.load(name)
        palette = list(module.PALETTE)
        self.module = module
        self.name = name
        self.canvas.palette = palette
        self.canvas.clear(0)
        self.bridge.set_base(*palette[0])
        self.bridge.set_palette(palette)
        self.bridge.reset_palette()
        self.anim = module.Animation(
            self.canvas.width, self.canvas.height, self.rng)
        self.loaded_t = self.t

    def tick(self):
        """推进一帧；异常被隔离，不影响宿主会话。"""
        if self.failed:
            return
        try:
            self._tick()
        except Exception as exc:  # noqa: BLE001 - 保护宿主是刻意设计
            self.failed = True
            self.last_error = "{}: {}".format(type(exc).__name__, exc)
            try:
                self.bridge.abort(self.last_error)
            except Exception:  # noqa: BLE001
                pass

    def _tick(self):
        """轮换检查、绘制、渲染。"""
        if (self.cycle_seconds and self.module and len(self._order) > 1
                and self.t - self.loaded_t >= self.cycle_seconds):
            self._next()
        self.canvas.clear(0)
        self.anim.render(self.canvas, self.tick_no, self.t)
        runs = frame_to_runs(self.canvas, self.prop_rows)
        raw = ""
        if self.prop_rows < self.screen_lines:
            raw = raw_rows_ansi(
                self.canvas, self.prop_rows, self.canvas.palette)
        self.bridge.render(runs, raw)
        self.tick_no += 1
        self.t = self.tick_no / float(self.fps)

    def _next(self):
        """切换到下一个动画。"""
        self._order_pos = (self._order_pos + 1) % len(self._order)
        self._load(self._order[self._order_pos])

    def resize(self, width, lines, prop_rows=None):
        """窗口尺寸变化后重建画布与动画。"""
        width = max(1, int(width))
        lines = max(1, int(lines))
        if prop_rows is None:
            prop_rows = lines
        prop_rows = max(1, min(lines, int(prop_rows)))
        if (width, lines, prop_rows) == (
                self.width, self.screen_lines, self.prop_rows):
            return
        self.width = width
        self.screen_lines = lines
        self.prop_rows = prop_rows
        palette = list(self.canvas.palette)
        self.canvas = Canvas(width, lines * 2, palette)
        self.canvas.clear(0)
        if self.module is not None:
            self.anim = self.module.Animation(width, lines * 2, self.rng)
            if hasattr(self.anim, "last_t"):
                self.anim.last_t = self.t

    def finish(self):
        """释放动画状态。"""
        self.anim = None
        self.module = None
