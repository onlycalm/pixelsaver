"""与 Vim 交互的渲染桥。

只有这个模块会 import vim，因此引擎与动画可以在 unittest 下脱离 Vim
运行。每帧把 RLE 区间转换成 [(行, 字节列, 字节长度, prop 类型)] 交给
Vimscript 的 pixelsaver#render()。
"""


class VimBridge:
    """调用 Vimscript 渲染函数并缓存高亮/属性类型。"""

    def __init__(self):
        import vim

        self._ensure_pair = vim.Function("pixelsaver#ensure_pair")
        self._set_base = vim.Function("pixelsaver#set_base")
        self._render = vim.Function("pixelsaver#render")
        self._abort = vim.Function("pixelsaver#_abort")
        self._cache = {}
        self._palette = None

    def set_base(self, cterm, hex_color):
        """设置画布背景高亮（PixelsaverBg）。"""
        self._set_base(int(cterm), str(hex_color))

    def set_palette(self, palette):
        """绑定当前动画的调色板。"""
        self._palette = list(palette)

    def reset_palette(self):
        """清空 pair 缓存（切换动画或配色方案变化时调用）。"""
        self._cache = {}

    def _type_for(self, fg, bg):
        """取得 (fg, bg) 对应的 prop 类型，按需创建高亮组。"""
        key = (fg, bg)
        cached = self._cache.get(key)
        if cached is not None:
            return cached
        palette = self._palette
        fg_cterm, fg_hex = palette[fg]
        bg_cterm, bg_hex = palette[bg]
        type_name = self._ensure_pair(
            int(fg_cterm), int(bg_cterm), str(fg_hex), str(bg_hex))
        self._cache[key] = type_name
        return type_name

    def render(self, runs, raw=""):
        """把 RLE 区间和 raw 末行交给 Vim。"""
        if self._palette is None:
            return
        payload = []
        for lnum, col, length, fg, bg in runs:
            payload.append(
                [lnum, col, length, self._type_for(fg, bg)])
        self._render(payload, raw or "")

    def abort(self, message):
        """通知 Vim 停止屏保。"""
        try:
            self._abort(str(message))
        except Exception:  # noqa: BLE001 - 停止路径不能反向打断宿主
            pass
