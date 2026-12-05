# pixelsaver

[![License](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Vim](https://img.shields.io/badge/Vim-8.2%2B-019733.svg)](https://www.vim.org/)

[English](README.md) | **简体中文**

> 一个跑在 Vim 里的像素屏保：空闲时用彩色像素动画铺满整个编辑器。

作者：[calm](https://github.com/onlycalm) ·
仓库：[onlycalm/pixelsaver](https://github.com/onlycalm/pixelsaver)

## 效果

| 珊瑚礁 `reef` | 火焰 `fire` |
| --- | --- |
| ![reef](screenshots/reef.png) | ![fire](screenshots/fire.png) |

## 特性

- **两个内置动画**：彩色像素珊瑚礁 `reef` 与 Doom Fire `fire`，
  全部由代码绘制，不依赖图片素材
- **逐像素渲染**：用 `▀` 半块字符配合 text property，一个终端字符显示
  上下两个像素；80×24 的终端就是 160×48 的像素画面
- **真·全屏**：独立 tab 打开画布，并用 `echoraw()` 补画命令行区域，
  终端下不留底部空白
- **任意键唤醒**：1×1 隐形 popup 捕获输入并吞掉，不会误触原缓冲区
- **会话无损**：退出时恢复原来的 buffer、光标、分栏和临时改过的选项
- **可接外部动画**：支持把 asciiquarium、cbonsai、staticfx 等终端动画
  放进全屏 `:terminal` 播放（可选，不打包）
- **零运行时依赖**：内置动画只使用 Python 标准库，只要求 Vim 带
  `+python3`

## 环境要求

- Vim 8.2+，需编译 `+python3`、`+popupwin`、`+textprop`、`+timers`
  （发行版的 `vim-nox` / `vim-gtk3` / Homebrew `vim` 通常满足；
  `vim-tiny` 不满足）
- Vim 内嵌的 Python 3.8+（不是系统里另装的 Python）
- UTF-8 环境；终端字体需能显示 `▀` (U+2580)
- 外部动画还需要 `+terminal`、`+job` 以及被接入的外部程序
- 已在 Linux 终端与 GVim 上测试；Windows 与 Neovim 未支持

缺少 `+python3` 时插件会安静地自我禁用，不影响正常编辑。可用
`:PixelsaverDoctor` 检查当前环境。

## 安装

[vim-plug](https://github.com/junegunn/vim-plug)：

```vim
Plug 'onlycalm/pixelsaver'
```

dein.vim 或 Vim 原生 package 方式同样适用，无需编译或额外依赖。

## 使用

装好后无需配置：空闲 5 分钟后自动进入屏保，按任意键或点击鼠标返回。

| 命令 | 说明 |
| --- | --- |
| `:PixelsaverPreview [name]` | 立即预览；不带参数时随机选择 |
| `:PixelsaverStop` | 结束屏保 |
| `:PixelsaverList` | 列出所有可用动画 |
| `:PixelsaverDoctor` | 打印环境诊断 |

`:PixelsaverPreview` 支持动画名补全，例如 `:PixelsaverPreview reef`。

## 配置

下面是一份参考配置：空闲 5 分钟后自动触发，候选动画包含全部内置
像素动画 `reef`、`fire`，以及三个外部动画 `asciiquarium`、`cbonsai`、
`staticfx`。

```vim
" 开启自动触发；设为 0 则只能手动预览
let g:pixelsaver_enable = 1
" 空闲 5 分钟后进入屏保
let g:pixelsaver_idle_ms = 5 * 60 * 1000
" 帧率
let g:pixelsaver_fps = 15
" 自动触发时的候选动画（内置像素动画 + 外部动画）
let g:pixelsaver_animations = ['reef', 'fire', 'asciiquarium', 'cbonsai', 'staticfx']
" 屏保内动画轮换间隔，0 表示不轮换
let g:pixelsaver_cycle_ms = 45000
" 强制自动触发只使用这些动画（可混合内置与外部）；为空时使用候选列表
let g:pixelsaver_auto_animations = []
" 外部动画：名字 -> 命令参数列表；未安装的程序会自动跳过
let g:pixelsaver_external_animations = {
      \ 'asciiquarium': ['asciiquarium'],
      \ 'cbonsai': ['cbonsai', '-S'],
      \ 'staticfx': ['staticfx', 'play', '--auto', '20',
      \              '--no-save', '--256'],
      \ }
```

关闭自动触发、只保留手动预览：

```vim
let g:pixelsaver_enable = 0
```

自动触发时只从 `g:pixelsaver_animations` 中选择（内置和外部动画都可，
未安装的外部动画会自动跳过），内置动画按 `g:pixelsaver_cycle_ms` 轮换；
设置 `g:pixelsaver_auto_animations` 后则只从该列表中选取。
`:PixelsaverPreview <name>` 指定动画时固定播放该动画。

## 外部动画

除了内置动画，也可以把外部终端动画接入 Vim 的全屏 `:terminal`。默认
注册三个常用程序，未安装的会自动跳过：

```vim
let g:pixelsaver_external_animations = {
      \ 'asciiquarium': ['asciiquarium'],
      \ 'cbonsai': ['cbonsai', '-S'],
      \ 'staticfx': ['staticfx', 'play', '--auto', '20',
      \              '--no-save', '--256'],
      \ }
```

外部动画只有写入 `g:pixelsaver_animations` 才会参与自动触发，上面的
参考配置已经列出全部三个；只手动预览不受影响。

| asciiquarium | cbonsai | staticfx |
| --- | --- | --- |
| ![asciiquarium](screenshots/asciiquarium.png) | ![cbonsai](screenshots/cbonsai.png) | ![staticfx](screenshots/staticfx.png) |

*以上为外部动画在 Vim 中实际运行的效果；staticfx 使用 binary_rain
效果与 toxic 主题（矩阵数字雨）。*

安装方式以各自项目为准：

- [asciiquarium](https://pypi.org/project/asciiquarium/)：
  `python3 -m pip install --user asciiquarium`
- [cbonsai](https://gitlab.com/jallbrit/cbonsai)：克隆仓库后 `make install`
- [staticfx](https://pypi.org/project/staticfx/)：
  `python3 -m pip install --user staticfx`

StaticFX 首次运行会显示欢迎页，先在终端执行一次 `staticfx play`
并按任意键跳过，之后才能在 Vim 里直接播放。

安装后可用 `:PixelsaverPreview asciiquarium` 预览。外部动画按任意键
退出；它们按各自的许可证分发，本项目只负责启动和退出。

只想让自动触发播放 asciiquarium：

```vim
let g:pixelsaver_auto_animations = ['asciiquarium']
```

禁用全部外部动画：

```vim
let g:pixelsaver_external_animations = {}
```

## 新增内置动画

在 `python/pixelsaver/animations/` 下新建模块即可，无需注册：

```python
# python/pixelsaver/animations/myanim.py
NAME = "myanim"
LABEL = "我的动画"
PALETTE = [(232, "0c0f1a"), (255, "e8f0ff")]  # 索引 0 为背景

class Animation:
    def __init__(self, width, height, rng):
        pass

    def render(self, canvas, tick, t):
        canvas.plot(10, 10, 1)
```

- `tick` 是帧号，`t` 是模拟时间（秒）
- 引擎每帧会清空画布，动画需要完整绘制自己负责的内容
- 画布提供 `plot / get / line / hline / vline / rect / fill_rect / sprite`
- 调色板元素为 `(cterm256, RRGGBB)`；索引 0 是背景色，不生成属性
- 测试会自动扫描所有动画做冒烟检查

## 工作原理

```
CursorHold + 1s 轮询             空闲检测（Vimscript）
        │
        ▼
tabnew + scratch buffer          全屏画布
        │
        ▼
canvas → RLE → prop_add + redraw  Python 计算，Vim 写 text property
        │
        ▼
popup filter                     任意键/点击，吞掉并恢复会话
```

- **空闲检测**：`CursorHold` 每次空闲只触发一次，插件轮询比较时长，
  不改用户的 `updatetime`
- **像素渲染**：每个单元格显示 `▀`，前景色是上像素、背景色是下像素；
  背景格整段跳过，稀疏动画几乎不产生属性
- **大屏优化**：`fire` 每帧只更新火焰顶部附近的行，并用
  `prop_add_list()` 批量写入同色区间，避免大窗口下逐像素和逐属性调用
  的开销
- **首帧预热**：`fire` 启动时先预热火焰，第一帧就是完整火堆，不会从
  最后一行逐行向上生长
- **外部动画**：全屏 terminal 运行外部程序，`pty_runner.py` 转发输出，
  任意键退出后关闭 tab

## 开发与测试

```sh
make test          # Python 单测 + Vim headless 集成测试
make demo          # 打开演示用 Vim，执行 :PixelsaverPreview reef
make screenshots   # 重新生成内置动画效果图（需要 Pillow）
```

集成测试覆盖插件可用性、启动/停止、reef/fire 渲染、tab 与选项恢复、
输入陷阱关闭。CI 在 Ubuntu + vim-nox 上运行 `make test`。

## 致谢

- [itchyny/screensaver.vim](https://github.com/itchyny/screensaver.vim)
  验证了 Vim 屏保的基本形态
- [asciiquarium](https://github.com/cognitivegears/asciiquarium_redux)
  作为外部动画的接入示例

## License

本项目以 [MIT](LICENSE) 发布，Copyright © 2026 calm。
外部动画是单独安装的第三方程序，按其自身许可证分发，不包含在本仓库中。
