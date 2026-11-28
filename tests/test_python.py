"""像素屏保的纯 Python 测试（不依赖 Vim、pytest 或三方库）。"""

import pathlib
import random
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

from pixelsaver import animations  # noqa: E402
from pixelsaver.canvas import Canvas  # noqa: E402
from pixelsaver.engine import Engine  # noqa: E402
from pixelsaver.renderer import frame_to_runs, raw_rows_ansi  # noqa: E402
from pixelsaver.sprites import make_sprite  # noqa: E402


class TestCanvas(unittest.TestCase):
    """画布基础行为。"""

    def setUp(self):
        self.canvas = Canvas(5, 4, [(0, "000000"), (1, "ff0000"),
                                    (2, "00ff00")])

    def test_plot_and_clip(self):
        self.canvas.plot(1, 1, 1)
        self.canvas.plot(-1, 0, 2)
        self.canvas.plot(99, 99, 2)
        self.assertEqual(self.canvas.get(1, 1), 1)
        self.assertEqual(self.canvas.get(0, 0), 0)

    def test_invalid_color_falls_back_to_background(self):
        self.canvas.plot(0, 0, 99)
        self.assertEqual(self.canvas.get(0, 0), 0)

    def test_line_and_sprite(self):
        self.canvas.line(0, 0, 4, 0, 1)
        self.assertEqual(self.canvas.get(2, 0), 1)
        spr = make_sprite(["##", "#."], {"#": 2})
        self.canvas.sprite(spr, 1, 2)
        self.assertEqual(self.canvas.get(1, 2), 2)
        self.assertEqual(self.canvas.get(2, 2), 2)
        self.assertEqual(self.canvas.get(3, 3), 0)

    def test_sprite_flip_and_transparent(self):
        spr = make_sprite(["#."], {"#": 1})
        self.canvas.sprite(spr, 1, 1, flip=True)
        self.assertEqual(self.canvas.get(2, 1), 1)
        self.assertEqual(self.canvas.get(1, 1), 0)


class TestRenderer(unittest.TestCase):
    """RLE 与半块字符的字节换算。"""

    def _canvas(self, width=4, height=2):
        return Canvas(width, height, [(0, "000000"), (1, "ff0000"),
                                      (2, "00ff00")])

    def test_background_is_skipped(self):
        self.assertEqual(frame_to_runs(self._canvas()), [])

    def test_runs_are_three_bytes_per_cell(self):
        canvas = self._canvas()
        canvas.plot(0, 0, 1)
        canvas.plot(1, 0, 1)
        canvas.plot(0, 1, 1)
        canvas.plot(2, 0, 2)
        self.assertEqual(
            frame_to_runs(canvas),
            [(1, 1, 3, 1, 1), (1, 4, 3, 1, 0), (1, 7, 3, 2, 0)],
        )

    def test_full_row_run_length(self):
        canvas = Canvas(4, 2, [(0, "000000"), (1, "ff0000")])
        canvas.fill_rect(0, 0, 4, 2, 1)
        self.assertEqual(frame_to_runs(canvas), [(1, 1, 12, 1, 1)])

    def test_odd_height_drops_last_row(self):
        canvas = Canvas(2, 3, [(0, "000000"), (1, "ff0000")])
        canvas.plot(0, 2, 1)
        self.assertEqual(frame_to_runs(canvas), [])

    def test_max_rows_limits_prop_rows(self):
        canvas = Canvas(4, 4, [(0, "000000"), (1, "ff0000")])
        canvas.fill_rect(0, 0, 4, 4, 1)
        runs = frame_to_runs(canvas, 1)
        self.assertEqual(len(runs), 1)
        self.assertEqual(runs[0][0], 1)

    def test_raw_rows_ansi(self):
        canvas = Canvas(4, 4, [(232, "000000"), (255, "ffffff")])
        canvas.fill_rect(0, 0, 4, 2, 1)
        canvas.fill_rect(0, 2, 4, 2, 1)
        raw = raw_rows_ansi(canvas, 1, canvas.palette)
        self.assertIn("\x1b[2;1H", raw)
        self.assertNotIn("\x1b[1;1H", raw)
        self.assertIn("▀", raw)
        self.assertIn("\x1b[?25l", raw)
        self.assertIn("38;5;255", raw)
        self.assertEqual(raw_rows_ansi(canvas, 2, canvas.palette), "")


class FakeBridge:
    """模拟 Vim 桥，记录渲染调用。"""

    def __init__(self):
        self.palette = None
        self.bases = []
        self.resets = 0
        self.calls = 0
        self.runs = []
        self.raw = ""
        self.aborts = []

    def set_base(self, cterm, hex_color):
        self.bases.append((cterm, hex_color))

    def set_palette(self, palette):
        self.palette = list(palette)

    def reset_palette(self):
        self.resets += 1

    def render(self, runs, raw=""):
        self.calls += 1
        self.runs = runs
        self.raw = raw

    def abort(self, message):
        self.aborts.append(message)


class TestAnimations(unittest.TestCase):
    """内置动画的冒烟测试。"""

    def test_registry(self):
        self.assertEqual(animations.names(), ["fire", "reef"])

    def test_animations_run_and_stay_in_palette(self):
        for name in animations.names():
            with self.subTest(animation=name):
                module = animations.load(name)
                for width, height in ((40, 24), (80, 48), (160, 96)):
                    anim = module.Animation(
                        width, height, random.Random(11))
                    canvas = Canvas(width, height, module.PALETTE)
                    seen_content = False
                    for tick in range(45):
                        canvas.clear(0)
                        anim.render(canvas, tick, tick / 15.0)
                        if max(canvas.pixels) > 0:
                            seen_content = True
                        self.assertLess(max(canvas.pixels),
                                        len(module.PALETTE))
                    self.assertTrue(seen_content)

    def test_fire_is_preheated(self):
        """首帧应已是完整火焰，而不是只有底部一行。"""
        module = animations.load("fire")
        anim = module.Animation(80, 48, random.Random(7))
        self.assertLess(anim.top, anim.height - 1)

    def test_fire_has_sparks_and_smoke(self):
        module = animations.load("fire")
        anim = module.Animation(80, 48, random.Random(4))
        canvas = Canvas(80, 48, module.PALETTE)
        seen_sparks = False
        seen_smoke = False
        for tick in range(60):
            canvas.clear(0)
            anim.render(canvas, tick, tick / 15.0)
            if anim.sparks:
                seen_sparks = True
            if anim.smoke:
                seen_smoke = True
        self.assertTrue(seen_sparks)
        self.assertTrue(seen_smoke)


class TestEngine(unittest.TestCase):
    """引擎与桥的协作、轮换和错误隔离。"""

    def test_ticks_call_bridge(self):
        bridge = FakeBridge()
        engine = Engine(bridge, 40, 12, fps=15, seed=1)
        engine.start("reef")
        for _ in range(3):
            engine.tick()
        self.assertEqual(engine.name, "reef")
        self.assertEqual(bridge.calls, 3)
        self.assertTrue(bridge.bases)
        self.assertTrue(bridge.runs)
        self.assertEqual(bridge.raw, "")

    def test_raw_rows_for_command_line(self):
        bridge = FakeBridge()
        engine = Engine(bridge, 40, 12, prop_rows=11, seed=1)
        engine.start("fire")
        engine.tick()
        self.assertTrue(bridge.raw)
        self.assertIn("\x1b[12;1H", bridge.raw)
        self.assertTrue(all(run[0] <= 11 for run in bridge.runs))

    def test_random_animation_selection(self):
        engine = Engine(FakeBridge(), 40, 12, seed=2)
        engine.start("")
        self.assertIn(engine.name, animations.names())

    def test_unknown_animation_raises(self):
        engine = Engine(FakeBridge(), 40, 12, seed=2)
        with self.assertRaises(KeyError):
            engine.start("missing")

    def test_cycle_within_configured_list(self):
        engine = Engine(FakeBridge(), 40, 12, fps=10,
                        cycle_seconds=0.1, seed=3,
                        animation_names=["fire", "reef"])
        engine.start("")
        seen = set()
        for _ in range(6):
            engine.tick()
            seen.add(engine.name)
        self.assertEqual(seen, {"fire", "reef"})

    def test_explicit_name_does_not_cycle(self):
        engine = Engine(FakeBridge(), 40, 12, fps=10,
                        cycle_seconds=0.1, seed=3,
                        animation_names=["fire", "reef"])
        engine.start("reef")
        for _ in range(6):
            engine.tick()
        self.assertEqual(engine.name, "reef")

    def test_random_start_uses_configured_list(self):
        engine = Engine(FakeBridge(), 40, 12, seed=8,
                        animation_names=["reef", "fire"])
        engine.start("")
        self.assertIn(engine.name, ("reef", "fire"))

    def test_error_isolation(self):
        class BadBridge(FakeBridge):
            def render(self, runs, raw=""):
                raise RuntimeError("boom")

        engine = Engine(BadBridge(), 40, 12, seed=4)
        engine.start("reef")
        engine.tick()
        engine.tick()
        self.assertTrue(engine.failed)
        self.assertEqual(len(engine.bridge.aborts), 1)
        self.assertIn("boom", engine.last_error)

    def test_resize_rebuilds_canvas(self):
        bridge = FakeBridge()
        engine = Engine(bridge, 40, 12, fps=15, seed=6)
        engine.start("reef")
        engine.tick()
        engine.resize(80, 20)
        engine.tick()
        self.assertEqual(engine.canvas.width, 80)
        self.assertEqual(engine.canvas.height, 40)
        engine.start("fire")
        engine.resize(60, 10)
        self.assertEqual(engine.canvas.width, 60)
        self.assertEqual(engine.canvas.height, 20)
        self.assertFalse(engine.failed)


if __name__ == "__main__":
    unittest.main()
