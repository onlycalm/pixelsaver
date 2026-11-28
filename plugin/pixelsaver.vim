" pixelsaver - Vim 像素屏保
" 作者: calm
" 仓库: https://github.com/onlycalm/pixelsaver
" 许可证: MIT
"
" 这个文件只负责配置默认值、注册命令和启动薄桥；动画渲染全部在
" python/pixelsaver/ 下实现。

if exists('g:loaded_pixelsaver')
  finish
endif
let g:loaded_pixelsaver = 1

let s:save_cpo = &cpo
set cpo&vim

let g:pixelsaver_enable = get(g:, 'pixelsaver_enable', 1)
let g:pixelsaver_idle_ms = get(g:, 'pixelsaver_idle_ms', 5 * 60 * 1000)
let g:pixelsaver_fps = get(g:, 'pixelsaver_fps', 15)
let g:pixelsaver_animations = get(g:, 'pixelsaver_animations',
      \ ['reef', 'fire'])
if type(g:pixelsaver_animations) == v:t_string
  let g:pixelsaver_animations = [g:pixelsaver_animations]
endif
let g:pixelsaver_external_animations = get(
      \ g:, 'pixelsaver_external_animations',
      \ {
      \   'asciiquarium': ['asciiquarium'],
      \   'cbonsai': ['cbonsai', '-S'],
      \   'staticfx': ['staticfx', 'play', '--auto', '20',
      \                '--no-save', '--256'],
      \ })
let g:pixelsaver_cycle_ms = get(g:, 'pixelsaver_cycle_ms', 45000)
let g:pixelsaver_auto_animations = get(g:, 'pixelsaver_auto_animations', [])
if type(g:pixelsaver_auto_animations) == v:t_string
  let g:pixelsaver_auto_animations = [g:pixelsaver_auto_animations]
endif

command! -nargs=? -complete=customlist,pixelsaver#complete_animations
      \ PixelsaverPreview call pixelsaver#preview(<q-args>)
command! PixelsaverStop call pixelsaver#stop()
command! PixelsaverList call pixelsaver#list()
command! PixelsaverDoctor call pixelsaver#doctor()

augroup pixelsaver_global
  autocmd!
  autocmd VimLeavePre * call pixelsaver#cleanup()
augroup END

call pixelsaver#init()

let &cpo = s:save_cpo
unlet s:save_cpo
