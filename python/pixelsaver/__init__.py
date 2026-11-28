"""pixelsaver：Vim 像素屏保的 Python 入口。

Vimscript 薄桥在打开全屏 tab、创建 text property 画布之后调用
start()/tick()/finish()；动画、画布与渲染数据全部在这里实现。
"""

_ENGINE = None


def _config_int(name, default):
    """从 Vim 全局变量读取整数配置。"""
    import vim

    try:
        return int(vim.eval("get(g:, '{}', {})".format(name, default)))
    except (TypeError, ValueError):
        return default


def start(name, width, lines, prop_rows):
    """启动当前动画；已存在引擎时先释放。

    lines 为终端/界面总行数，prop_rows 为窗口可绘制行数；两者之差
    由 raw ANSI 补画（终端命令行区域）。
    """
    global _ENGINE
    import vim

    from .engine import Engine
    from .vimbridge import VimBridge

    finish()
    fps = _config_int("pixelsaver_fps", 15)
    cycle_ms = _config_int("pixelsaver_cycle_ms", 45000)
    cycle = (cycle_ms / 1000.0) if cycle_ms > 0 else None
    try:
        configured = vim.eval("get(g:, 'pixelsaver_animations', [])")
        if isinstance(configured, str):
            configured = [configured]
        candidates = [str(item) for item in configured]
    except Exception:  # noqa: BLE001 - 配置异常时退回全部动画
        candidates = []
    engine = Engine(VimBridge(), int(width), int(lines),
                    prop_rows=int(prop_rows),
                    fps=fps, cycle_seconds=cycle,
                    animation_names=candidates)
    engine.start(name or "")
    _ENGINE = engine
    return 1


def tick():
    """推进一帧。"""
    if _ENGINE is not None:
        _ENGINE.tick()
    return 1


def finish():
    """结束当前动画。"""
    global _ENGINE
    if _ENGINE is not None:
        _ENGINE.finish()
        _ENGINE = None
    return 1


def resize(width, lines, prop_rows):
    """窗口尺寸变化。"""
    if _ENGINE is not None:
        _ENGINE.resize(int(width), int(lines), int(prop_rows))
    return 1


def invalidate_colors():
    """ColorScheme 变化后丢弃 pair 缓存。"""
    if _ENGINE is not None:
        _ENGINE.bridge.reset_palette()
    return 1


def rebase():
    """ColorScheme 变化后重设背景高亮。"""
    if _ENGINE is not None:
        _ENGINE.bridge.set_base(*_ENGINE.canvas.palette[0])
    return 1


def animations_list():
    """返回所有动画名，供 Vim 补全使用。"""
    from . import animations

    return animations.names()


def animations_info():
    """返回 "name - label" 列表，供 :PixelsaverList 使用。"""
    from . import animations

    lines = []
    for name, module in sorted(animations.load_all().items()):
        label = getattr(module, "LABEL", name)
        lines.append("{} - {}".format(name, label))
    return lines


def current_animation():
    """返回当前内置动画名；外部动画或未运行时返回空字符串。"""
    return _ENGINE.name if _ENGINE is not None else ""
