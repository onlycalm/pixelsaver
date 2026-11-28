" Vim headless 集成测试：启动、渲染、停止与状态恢复。
" 运行方式见 tests/run_tests.sh。

let s:failed = 0
let s:msgs = []

function! s:check(cond, what) abort
  if a:cond
    call add(s:msgs, 'ok   ' . a:what)
  else
    call add(s:msgs, 'FAIL ' . a:what)
    let s:failed = 1
  endif
endfunction

function! s:prop_count() abort
  let l:total = 0
  let l:height = winheight(0)
  for l:lnum in range(1, l:height)
    let l:total += len(prop_list(l:lnum))
  endfor
  return l:total
endfunction

try
  call s:check(pixelsaver#available(), 'plugin available')
  let s:before_tabs = tabpagenr('$')
  let s:before_cmdheight = &cmdheight
  let s:before_laststatus = &laststatus
  let s:before_showtabline = &showtabline

  PixelsaverPreview reef
  call s:check(pixelsaver#_test_state() ==# 'running',
        \ 'state is running')
  call s:check(tabpagenr('$') == s:before_tabs + 1,
        \ 'animation tab opened')
  let s:buf = pixelsaver#_test_bufnr()
  call s:check(s:buf > 0 && bufloaded(s:buf),
        \ 'animation buffer exists')
  for s:i in range(5)
    call pixelsaver#_test_tick()
  endfor
  call s:check(s:prop_count() > 0, 'reef rendered properties')

  PixelsaverPreview fire
  call s:check(pixelsaver#_test_state() ==# 'running',
        \ 'fire started')
  for s:i in range(4)
    call pixelsaver#_test_tick()
  endfor
  call s:check(s:prop_count() > 0, 'fire rendered properties')
  call s:check(tabpagenr('$') == s:before_tabs + 1,
        \ 'preview switch does not leak tabs')

  let g:pixelsaver_animations = ['reef']
  PixelsaverPreview
  call s:check(pixelsaver#_test_state() ==# 'running',
        \ 'preview without name starts')
  for s:i in range(4)
    call pixelsaver#_test_tick()
  endfor
  call s:check(s:prop_count() > 0,
        \ 'preview without name rendered')

  let s:last_buf = pixelsaver#_test_bufnr()
  PixelsaverStop
  call s:check(pixelsaver#_test_state() ==# 'armed',
        \ 'state armed after stop')
  call s:check(tabpagenr('$') == s:before_tabs, 'animation tab closed')
  call s:check(&cmdheight == s:before_cmdheight,
        \ 'cmdheight restored')
  call s:check(&laststatus == s:before_laststatus,
        \ 'laststatus restored')
  call s:check(&showtabline == s:before_showtabline,
        \ 'showtabline restored')
  call s:check(!bufexists(s:last_buf), 'scratch buffer wiped')
  call s:check(empty(popup_list()), 'input trap popup closed')

  " 回归测试：startify 等插件会在 BufWinEnter 时切到自己的 buffer，
  " 不能让它抢走动画画布。
  let g:ps_hijack_buf = bufadd('pixelsaver-hijack')
  call bufload(g:ps_hijack_buf)
  call setbufvar(g:ps_hijack_buf, '&buftype', 'nofile')
  call setbufvar(g:ps_hijack_buf, '&modifiable', 0)
  augroup pixelsaver_test_hijack
    autocmd!
    autocmd BufWinEnter * noautocmd execute 'buffer ' . g:ps_hijack_buf
  augroup END
  PixelsaverPreview fire
  call s:check(pixelsaver#_test_state() ==# 'running',
        \ 'hijack test: state running')
  let s:hijack_canvas = pixelsaver#_test_bufnr()
  call s:check(getbufvar(s:hijack_canvas, '&modifiable') == 1,
        \ 'hijack test: canvas is writable')
  call s:check(strlen(getbufline(s:hijack_canvas, 1)[0]) > 0,
        \ 'hijack test: canvas was filled')
  for s:i in range(3)
    call pixelsaver#_test_tick()
  endfor
  call s:check(pixelsaver#_test_state() ==# 'running',
        \ 'hijack test: still running after ticks')
  PixelsaverStop
  augroup pixelsaver_test_hijack
    autocmd!
  augroup END
  silent! execute 'bwipeout! ' . g:ps_hijack_buf

  " 回归测试：CursorHold / 鼠标移动等伪事件不能唤醒屏保。
  PixelsaverPreview reef
  call s:check(pixelsaver#_filter(0, "\<CursorHold>") == 1,
        \ 'CursorHold does not wake')
  call s:check(pixelsaver#_filter(0, "\<MouseMove>") == 1,
        \ 'MouseMove does not wake')
  call s:check(pixelsaver#_test_state() ==# 'running',
        \ 'still running after pseudo events')
  call s:check(pixelsaver#_filter(0, 'x') == 1,
        \ 'real key is consumed')
  PixelsaverStop

  " 指定自动触发动画。
  let g:pixelsaver_auto_animations = ['fire']
  PixelsaverPreview
  call s:check(pixelsaver#_test_state() ==# 'running',
        \ 'auto animation starts')
  call s:check(pixelsaver#_test_animation() ==# 'fire',
        \ 'auto animation selects fire')
  PixelsaverStop
  let g:pixelsaver_auto_animations = []

  " 候选列表必须被严格遵守，不能加入未列出的外部动画。
  let g:pixelsaver_external_animations = {'fake': ['true']}
  let g:pixelsaver_animations = ['fire']
  let s:picked = {}
  for s:i in range(20)
    let s:picked[pixelsaver#_test_pick_session()] = 1
  endfor
  call s:check(keys(s:picked) == ['fire'],
        \ 'candidate list excludes unlisted external')
  PixelsaverPreview
  call s:check(pixelsaver#_test_animation() ==# 'fire',
        \ 'candidate list starts fire')
  PixelsaverStop
  let g:pixelsaver_external_animations = {}
  let g:pixelsaver_animations = ['reef', 'fire']
catch
  call add(s:msgs, 'EXC ' . v:exception . ' @ ' . v:throwpoint)
  let s:failed = 1
endtry

call writefile(s:msgs, expand('<sfile>:p:h') . '/out.txt')
call writefile([s:failed ? 'FAILED' : 'PASSED'],
      \ expand('<sfile>:p:h') . '/result.txt')
if s:failed
  cquit 1
endif
qa!
