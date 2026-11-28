"""动画自动发现。

每个动画模块导出一个 NAME（唯一名）、LABEL（展示名）、PALETTE
（(cterm256, hex) 列表）以及 Animation 类：

    class Animation:
        def __init__(self, width, height, rng): ...
        def render(self, canvas, tick, t): ...

t 为模拟时间（秒），tick 为帧号。引擎在每帧前会清空画布，动画需要
完整绘制自己负责的内容。
"""

import importlib
import pkgutil


def _iter_modules():
    """遍历本包内的动画模块。"""
    for info in pkgutil.iter_modules(__path__):
        if info.name.startswith("_"):
            continue
        yield importlib.import_module("{}.{}".format(__name__, info.name))


def load_all():
    """返回 {NAME: module}。"""
    found = {}
    for module in _iter_modules():
        name = getattr(module, "NAME", None)
        if name and hasattr(module, "Animation"):
            found[name] = module
    return found


def names():
    """返回排序后的动画名列表。"""
    return sorted(load_all())


def load(name):
    """按名加载动画模块；不存在时抛 KeyError。"""
    modules = load_all()
    if name not in modules:
        raise KeyError(name)
    return modules[name]
