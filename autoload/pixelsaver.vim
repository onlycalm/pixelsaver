" pixelsaver 的 Vimscript 薄桥。
"
" 职责只有四件事：
"   1. 空闲检测（CursorHold + 轮询）；
"   2. 打开/关闭动画 tab 并保存、恢复用户选项；
"   3. 把 Python 计算出的 RLE 区间写成 text property；
"   4. 用 popup filter 吞掉任意输入并结束屏保。
"
" 动画、画布、调色板与渲染数据都在 python/pixelsaver/ 中实现。

let s:python_dir = expand('<sfile>:p:h:h') . '/python'

let s:state = 'off'          " off / armed / running / stopping
let s:auto = 0               " 是否允许自动触发
let s:inited = 0
let s:py_ok = -1
let s:idle_at = []
let s:poll_timer = -1
let s:frame_timer = -1
let s:tab = -1
let s:win = -1
let s:buf = -1
let s:popup = -1
let s:trap_timer = -1
let s:width = 0
let s:height = 0            " 窗口可绘制行数（prop_rows）
let s:screen_lines = 0      " 屏幕总行数（含 raw 补画的命令行行）
let s:raw_mode = 0          " 是否用 echoraw 补画最后一行
let s:saved = {}
let s:created_hl = {}        " prop_type -> highlight group
let s:active_types = {}      " 上一帧使用过的 prop_type
let s:stopping = 0
let s:error = ''
let s:external = 0
let s:ext_job = v:null
let s:ext_tab = -1
let s:ext_buf = -1
let s:ext_saved = {}

highlight default PixelsaverBg
      \ ctermfg=232 ctermbg=232 guifg=#0b0d14 guibg=#0b0d14

" ======================================================================
" 初始化与能力检测
" ======================================================================
function! s:load_python() abort
  if s:py_ok >= 0
    return s:py_ok
  endif
  let s:py_ok = 0
  if !has('python3')
    return 0
  endif
  try
    execute 'py3 import sys; sys.path.insert(0, '
          \ . string(s:python_dir) . ')'
    py3 import pixelsaver
    let s:py_ok = 1
  catch
    let s:py_ok = 0
  endtry
  return s:py_ok
endfunction

function! pixelsaver#available() abort
  return has('popupwin') && has('textprop') && has('timers')
        \ && &encoding ==# 'utf-8' && s:load_python()
endfunction

" ======================================================================
" 外部动画（asciiquarium 等）
" ======================================================================
function! s:python_exe() abort
  if s:py_ok > 0
    try
      return py3eval('sys.executable')
    catch
    endtry
  endif
  return exepath('python3')
endfunction

function! s:external_defs() abort
  return type(g:pixelsaver_external_animations) == v:t_dict
        \ ? g:pixelsaver_external_animations : {}
endfunction

function! s:external_command(name) abort
  if !has_key(s:external_defs(), a:name)
    return []
  endif
  let l:def = s:external_defs()[a:name]
  if type(l:def) == v:t_string
    return [l:def]
  elseif type(l:def) == v:t_list
    return copy(l:def)
  endif
  return []
endfunction

function! s:external_available(name) abort
  if !has('job') || !has('terminal')
    return 0
  endif
  let l:cmd = s:external_command(a:name)
  if empty(l:cmd) || !executable(l:cmd[0])
    return 0
  endif
  let l:exe = s:python_exe()
  if empty(l:exe) || !executable(l:exe)
    return 0
  endif
  return filereadable(s:python_dir . '/pixelsaver/pty_runner.py')
endfunction

function! s:external_names() abort
  return filter(sort(keys(s:external_defs())),
        \ 's:external_available(v:val)')
endfunction

function! s:pick_session() abort
  " 自动触发只从配置列表中选择（可混合内置与外部动画）；
  " g:pixelsaver_auto_animations 非空时覆盖 g:pixelsaver_animations。
  let l:available = s:animation_names() + s:external_names()
  let l:configured = !empty(g:pixelsaver_auto_animations)
        \ ? g:pixelsaver_auto_animations : g:pixelsaver_animations
  if empty(l:configured)
    let l:candidates = l:available
  else
    let l:candidates = filter(copy(l:configured),
          \ 'index(l:available, v:val) >= 0')
  endif
  if empty(l:candidates)
    return ''
  endif
  return l:candidates[rand() % len(l:candidates)]
endfunction

function! s:start_session() abort
  let l:choice = s:pick_session()
  if empty(l:choice)
    return
  endif
  if has_key(s:external_defs(), l:choice)
    call s:start_external(l:choice)
  elseif !empty(g:pixelsaver_auto_animations)
    " 强制列表：精确播放选中的内置动画。
    call s:start(l:choice)
  else
    " 候选列表：交给 Python 在内置子集内随机选择并按 cycle_ms 轮换。
    call s:start('')
  endif
endfunction

function! pixelsaver#init() abort
  if s:inited
    return
  endif
  let s:inited = 1
  let s:idle_at = reltime()
  let s:auto = g:pixelsaver_enable && pixelsaver#available()
  let s:state = s:auto ? 'armed' : 'off'
  if s:auto
    let s:poll_timer = timer_start(
          \ 1000, function('s:poll'), {'repeat': -1})
  endif
  augroup pixelsaver_lifecycle
    autocmd!
    autocmd CursorHold,CursorHoldI * call s:touch_idle()
    autocmd FocusGained * call s:touch_idle()
    autocmd VimResized * call pixelsaver#_on_resize()
    autocmd ColorScheme * call pixelsaver#_on_colorscheme()
  augroup END
endfunction

function! s:touch_idle() abort
  if s:state ==# 'running' || s:state ==# 'stopping'
    return
  endif
  let s:idle_at = reltime()
endfunction

" ======================================================================
" 空闲检测
" ======================================================================
function! s:poll(timer) abort
  if s:state !=# 'armed' || !g:pixelsaver_enable
    return
  endif
  if &updatetime <= 0
    return
  endif
  let l:elapsed = reltimefloat(reltime(s:idle_at)) * 1000.0
  " CursorHold 在最后一次输入 updatetime 毫秒后才触发，补上这个偏差。
  if l:elapsed + &updatetime < g:pixelsaver_idle_ms
    return
  endif
  if !s:can_start()
    return
  endif
  call s:start_session()
endfunction

function! s:can_start() abort
  if s:state !=# 'armed'
    return 0
  endif
  if mode(1) !=# 'n'
    return 0
  endif
  if getcmdwintype() !=# '' || pumvisible() || reg_recording() !=# ''
    return 0
  endif
  if &buftype ==# 'terminal'
    return 0
  endif
  if &columns < 40 || &lines < 10
    return 0
  endif
  return 1
endfunction

" ======================================================================
" 动画名与命令
" ======================================================================
function! s:animation_names() abort
  if !s:py_ok
    return []
  endif
  try
    return py3eval('pixelsaver.animations_list()')
  catch
    return []
  endtry
endfunction

function! pixelsaver#preview(name) abort
  if !pixelsaver#available()
    echo 'pixelsaver: 缺少 python3/textprop/popupwin/timers'
          \ . ' 或非 UTF-8 环境，请运行 :PixelsaverDoctor'
    return
  endif
  if s:external
    echo 'pixelsaver: 外部动画运行中，请先按任意键退出，再预览其他动画'
    return
  endif
  let l:name = a:name
  if empty(l:name)
    if s:state ==# 'running' || s:state ==# 'stopping'
      call s:do_stop()
    endif
    call s:start_session()
    return
  endif
  let l:is_external = has_key(s:external_defs(), l:name)
  if !l:is_external && index(s:animation_names(), l:name) < 0
    echo 'pixelsaver: 未知动画 ' . l:name
    return
  endif
  if l:is_external && !s:external_available(l:name)
    echo 'pixelsaver: 外部动画 ' . l:name
          \ . ' 不可用，请检查命令是否在 PATH 中；详见 :help pixelsaver-asciiquarium'
    return
  endif
  if s:state ==# 'running' || s:state ==# 'stopping'
    call s:do_stop()
  endif
  if l:is_external
    call s:start_external(l:name)
  else
    " 空名字交给 Python 从 g:pixelsaver_animations 中随机选择并轮换；
    " 指定名字时固定在指定动画。
    call s:start(l:name)
  endif
endfunction

function! pixelsaver#stop() abort
  if s:state ==# 'running' || s:state ==# 'stopping'
    call s:do_stop()
  endif
endfunction

function! pixelsaver#list() abort
  if !pixelsaver#available()
    echo 'pixelsaver: 不可用，请运行 :PixelsaverDoctor'
    return
  endif
  for l:line in py3eval('pixelsaver.animations_info()')
    echo l:line
  endfor
  for l:name in sort(keys(s:external_defs()))
    let l:cmd = s:external_command(l:name)
    let l:state = s:external_available(l:name) ? '可用' : '不可用'
    echo printf('  %s (外部动画，%s) - %s',
          \ l:name, l:state, join(l:cmd))
  endfor
endfunction

function! pixelsaver#complete_animations(lead, line, pos) abort
  let l:names = []
  if has('python3')
    try
      call s:load_python()
      let l:names = s:animation_names()
    catch
      let l:names = []
    endtry
  endif
  let l:names += sort(keys(s:external_defs()))
  return filter(l:names, 'stridx(v:val, a:lead) == 0')
endfunction

function! pixelsaver#doctor() abort
  echomsg 'pixelsaver 诊断'
  echomsg '  Vim: ' . v:version
  echomsg '  encoding: ' . &encoding
  echomsg '  +python3: ' . has('python3')
  echomsg '  +popupwin: ' . has('popupwin')
  echomsg '  +textprop: ' . has('textprop')
  echomsg '  +timers: ' . has('timers')
  echomsg '  t_Co: ' . &t_Co
  echomsg '  echoraw: ' . exists('*echoraw')
  echomsg '  updatetime: ' . &updatetime
  echomsg '  idle_ms: ' . g:pixelsaver_idle_ms
  echomsg '  available: ' . pixelsaver#available()
  if s:py_ok > 0
    echomsg '  animations: ' . join(s:animation_names(), ', ')
  endif
  echomsg '  python exe: ' . s:python_exe()
  echomsg '  pty_runner: '
        \ . filereadable(s:python_dir . '/pixelsaver/pty_runner.py')
  for l:name in sort(keys(s:external_defs()))
    echomsg printf('  external %s: available=%d cmd=%s',
          \ l:name, s:external_available(l:name),
          \ join(s:external_command(l:name)))
  endfor
  if has_key(s:external_defs(), 'asciiquarium')
        \ && !s:external_available('asciiquarium')
    echomsg '  提示: pip install --user asciiquarium 后可启用 asciiquarium'
  endif
endfunction

" ======================================================================
" 外部动画：全屏 terminal 运行命令，任意键退出
" ======================================================================
function! s:start_external(name) abort
  if s:state ==# 'running'
    return
  endif
  if !s:external_available(a:name)
    echo 'pixelsaver: 外部动画 ' . a:name
          \ . ' 不可用，请检查命令/PATH，:PixelsaverDoctor 查看'
    return
  endif
  let s:ext_saved = {
        \ 'showtabline': &showtabline,
        \ 'laststatus': &laststatus,
        \ 'cmdheight': &cmdheight,
        \ }
  let s:external = 1
  let s:ext_job = v:null
  let s:ext_tab = -1
  let s:ext_buf = -1
  try
    silent! set showtabline=0
    silent! set laststatus=0
    silent! set cmdheight=0
    if &cmdheight != 0
      silent! set cmdheight=1
    endif
    " 禁用自动命令：否则 startify 等插件会在新 tab 里抢走当前 buffer。
    noautocmd tabnew
    let s:ext_tab = tabpagenr()
    let l:cmd = [s:python_exe(),
          \ s:python_dir . '/pixelsaver/pty_runner.py', '--']
          \ + s:external_command(a:name)
    let s:state = 'running'
    noautocmd let s:ext_buf = term_start(l:cmd, {
          \ 'curwin': 1,
          \ 'term_name': 'pixelsaver-' . a:name,
          \ 'term_finish': 'open',
          \ 'exit_cb': function('s:external_exit'),
          \ 'env': {'TERM': 'xterm-256color',
          \         'COLORTERM': 'truecolor'},
          \ })
    if s:ext_buf <= 0
      throw 'pixelsaver: term_start 失败'
    endif
    let s:ext_job = term_getjob(s:ext_buf)
    if s:ext_job is v:null
      throw 'pixelsaver: 外部动画 job 启动失败'
    endif
    setlocal nonumber norelativenumber nolist nowrap signcolumn=no
    let s:idle_at = reltime()
    call timer_start(20, function('s:enter_terminal'))
  catch
    let l:msg = v:exception . ' @ ' . v:throwpoint
    call s:teardown_external(1)
    echohl WarningMsg
    echomsg 'pixelsaver: ' . l:msg
    echohl None
  endtry
endfunction

function! s:enter_terminal(timer) abort
  if s:state !=# 'running' || !s:external
    return
  endif
  let l:mode = mode(1)
  if l:mode ==# 'n' || l:mode ==# 'nt'
    " 切换外部动画后 Vim 可能留在 Normal/Terminal-Normal 模式；
    " 进入 Terminal-Job，按键才会交给包装器。
    silent! call feedkeys('i', 't')
  endif
endfunction

function! s:external_exit(job, status) abort
  " 旧 job 的退出回调可能在新动画启动后才到达，必须核对是同一个进程。
  if !s:external || s:ext_job is v:null
    return
  endif
  try
    let l:current_pid = job_info(s:ext_job).process
    let l:exited_pid = job_info(a:job).process
  catch
    return
  endtry
  if l:current_pid != l:exited_pid
    return
  endif
  let s:ext_job = v:null
  call s:teardown_external(0)
endfunction

function! s:teardown_external(kill) abort
  if !s:external
    return
  endif
  let s:external = 0
  let s:state = 'stopping'
  if a:kill && s:ext_job isnot v:null
    silent! call job_stop(s:ext_job, 'term')
  endif
  let s:ext_job = v:null
  if s:ext_tab > 0 && tabpagenr('$') > 1
    " terminal buffer 带有 modified 标记，普通 tabclose 会被 E37 阻止。
    silent! execute 'tabclose! ' . s:ext_tab
  endif
  let s:ext_tab = -1
  let s:ext_buf = -1
  if !empty(s:ext_saved)
    if has_key(s:ext_saved, 'cmdheight')
          \ && s:ext_saved.cmdheight != &cmdheight
      silent! let &cmdheight = s:ext_saved.cmdheight
    endif
    if has_key(s:ext_saved, 'laststatus')
      silent! let &laststatus = s:ext_saved.laststatus
    endif
    if has_key(s:ext_saved, 'showtabline')
      silent! let &showtabline = s:ext_saved.showtabline
    endif
    let s:ext_saved = {}
  endif
  let s:state = s:auto ? 'armed' : 'off'
  let s:idle_at = reltime()
  let s:stopping = 0
  redraw!
endfunction

" ======================================================================
" 启动与停止
" ======================================================================
function! s:start(name) abort
  if s:state ==# 'running'
    return
  endif
  let s:error = ''
  let s:stopping = 0
  let s:active_types = {}
  let s:created_hl = {}
  let s:saved = {
        \ 'showtabline': &showtabline,
        \ 'laststatus': &laststatus,
        \ 'cmdheight': &cmdheight,
        \ }
  let s:tab = -1
  let s:win = -1
  let s:buf = -1
  let s:popup = -1
  let s:width = 0
  let s:height = 0
  let s:screen_lines = 0
  let s:raw_mode = 0
  try
    silent! set showtabline=0
    silent! set laststatus=0
    silent! set cmdheight=0
    if &cmdheight != 0
      silent! set cmdheight=1
    endif
    " 禁用自动命令：否则 startify 等插件会在新 tab 里抢走当前 buffer，
    " 导致画布写入失败并在渲染时报 E964。
    noautocmd tabnew
    let s:tab = tabpagenr()
    let s:win = win_getid()
    let s:buf = bufnr('%')
    setlocal buftype=nofile bufhidden=wipe noswapfile nobuflisted
    setlocal modifiable noreadonly
    setlocal nonumber norelativenumber nolist nowrap nospell
    setlocal nocursorline nocursorcolumn colorcolumn=
    setlocal signcolumn=no foldcolumn=0
    setlocal scrolloff=0 sidescrolloff=0
    setlocal wincolor=PixelsaverBg
    nnoremap <buffer> <silent> <LeftMouse>
          \ :<C-U>call pixelsaver#stop()<CR>
    nnoremap <buffer> <silent> <RightMouse>
          \ :<C-U>call pixelsaver#stop()<CR>
    let s:width = winwidth(0)
    let s:height = winheight(0)
    if s:width < 2 || s:height < 2
      throw 'pixelsaver: 可视区域过小'
    endif
    let s:screen_lines = s:height
    " cmdheight 无法为 0 时，最后一行属于命令行区域；终端下用
    " echoraw 直接把它补画成动画，做到真正铺满屏幕。
    if !has('gui_running') && exists('*echoraw')
          \ && &t_Co >= 256 && &lines > s:height
      let s:screen_lines = &lines
      let s:raw_mode = 1
    endif
    if !s:fill_buffer()
      throw 'pixelsaver: 无法写入动画缓冲区（可能被其他插件占用）'
    endif
    call py3eval('pixelsaver.start(' . string(a:name) . ', '
          \ . s:width . ', ' . s:screen_lines . ', ' . s:height . ')')
    let s:state = 'running'
    " 延迟安装输入陷阱：避免把启动预览时按下的 <CR> 当成唤醒键。
    let s:trap_timer = timer_start(100, function('s:create_trap'))
    if s:raw_mode
      silent! call echoraw("\e[?25l")
    endif
    let l:fps = max([1, min([60, g:pixelsaver_fps])])
    let l:interval = max([16, float2nr(1000.0 / l:fps)])
    let s:frame_timer = timer_start(
          \ l:interval, function('s:tick'), {'repeat': -1})
    call timer_start(0, function('s:tick'))
  catch
    let l:msg = v:exception . ' @ ' . v:throwpoint
    let s:error = l:msg
    call s:teardown()
    let s:state = s:auto ? 'armed' : 'off'
    echohl WarningMsg
    echomsg 'pixelsaver: ' . l:msg
    echohl None
  endtry
endfunction

function! s:create_trap(timer) abort
  let s:trap_timer = -1
  if s:state !=# 'running' || s:popup != -1
    return
  endif
  let s:popup = popup_create(' ', {
        \ 'line': 1,
        \ 'col': 1,
        \ 'fixed': 1,
        \ 'zindex': 320,
        \ 'mapping': 0,
        \ 'filter': 'pixelsaver#_filter',
        \ 'callback': 'pixelsaver#_popup_closed',
        \ 'highlight': 'PixelsaverBg',
        \ })
endfunction

" 既会被 :PixelsaverStop 直接调用，也会被 timer 调用（timer 会传入
" 定时器 ID），因此用可变参数接收。
function! s:do_stop(...) abort
  if s:external
    call s:teardown_external(1)
    return
  endif
  if s:state !=# 'running' && s:state !=# 'stopping'
    return
  endif
  let s:state = 'stopping'
  let l:error = s:error
  let s:error = ''
  if s:frame_timer != -1
    call timer_stop(s:frame_timer)
    let s:frame_timer = -1
  endif
  if s:trap_timer != -1
    call timer_stop(s:trap_timer)
    let s:trap_timer = -1
  endif
  if s:popup != -1
    let l:popup = s:popup
    let s:popup = -1
    silent! call popup_close(l:popup)
  endif
  call s:teardown()
  let s:state = s:auto ? 'armed' : 'off'
  let s:stopping = 0
  let s:idle_at = reltime()
  if !empty(l:error)
    echohl WarningMsg
    echomsg 'pixelsaver: ' . l:error
    echohl None
  endif
endfunction

function! s:stop_soon() abort
  if s:stopping || s:state !=# 'running'
    return
  endif
  let s:stopping = 1
  call timer_start(0, function('s:do_stop'))
endfunction

function! s:teardown() abort
  let l:was_raw = s:raw_mode
  let s:raw_mode = 0
  if s:trap_timer != -1
    call timer_stop(s:trap_timer)
    let s:trap_timer = -1
  endif
  if s:py_ok > 0
    silent! call py3eval('pixelsaver.finish()')
  endif
  call s:remove_props()
  if s:tab > 0 && tabpagenr('$') > 1
    silent! execute 'tabclose ' . s:tab
  endif
  let s:tab = -1
  let s:win = -1
  let s:buf = -1
  if !empty(s:saved)
    if has_key(s:saved, 'cmdheight') && s:saved.cmdheight != &cmdheight
      silent! let &cmdheight = s:saved.cmdheight
    endif
    if has_key(s:saved, 'laststatus')
      silent! let &laststatus = s:saved.laststatus
    endif
    if has_key(s:saved, 'showtabline')
      silent! let &showtabline = s:saved.showtabline
    endif
    let s:saved = {}
  endif
  call s:clear_colors()
  let s:screen_lines = 0
  if l:was_raw
    silent! call echoraw("\e[?25h")
    redraw!
  endif
endfunction

function! s:fill_buffer() abort
  if s:buf <= 0 || s:width <= 0 || s:height <= 0
    return 0
  endif
  call s:remove_props()
  let l:line = repeat('▀', s:width)
  let l:lines = repeat([l:line], s:height)
  try
    call deletebufline(s:buf, 1, '$')
    call setbufline(s:buf, 1, l:lines)
    let l:written = getbufline(s:buf, 1, '$')
  catch
    return 0
  endtry
  return len(l:written) == s:height
        \ && strlen(l:written[0]) == strlen(l:line)
endfunction

" ======================================================================
" 帧循环与输入捕获
" ======================================================================
function! s:tick(timer) abort
  if s:state !=# 'running'
    return
  endif
  try
    call py3eval('pixelsaver.tick()')
  catch
    let s:error = v:exception
    call s:stop_soon()
  endtry
endfunction

function! pixelsaver#_filter(winid, key) abort
  " CursorHold 等伪事件不是用户输入；鼠标移动也不应唤醒屏保。
  let l:key = keytrans(a:key)
  if l:key ==# '<CursorHold>' || l:key ==# '<CursorMoved>'
        \ || l:key ==# '<MouseMove>'
        \ || l:key ==# '<FocusGained>' || l:key ==# '<FocusLost>'
    return 1
  endif
  call s:stop_soon()
  return 1
endfunction

function! pixelsaver#_popup_closed(winid, result) abort
  let s:popup = -1
  if s:state ==# 'running'
    call s:stop_soon()
  endif
endfunction

function! pixelsaver#_abort(msg) abort
  let s:error = a:msg
  call s:stop_soon()
endfunction

" ======================================================================
" 渲染：Python 计算 RLE，这里写 text property
" ======================================================================
function! pixelsaver#ensure_pair(fg_cterm, bg_cterm, fg_hex, bg_hex) abort
  let l:type = 'pixelsaver_' . a:fg_cterm . '_' . a:bg_cterm
        \ . '_' . a:fg_hex . '_' . a:bg_hex
  if !has_key(s:created_hl, l:type)
    let l:hl = 'Pixelsaver_' . a:fg_cterm . '_' . a:bg_cterm
          \ . '_' . a:fg_hex . '_' . a:bg_hex
    execute 'hi ' . l:hl
          \ . ' ctermfg=' . a:fg_cterm . ' ctermbg=' . a:bg_cterm
          \ . ' guifg=#' . a:fg_hex . ' guibg=#' . a:bg_hex
    call prop_type_add(l:type, {'highlight': l:hl})
    let s:created_hl[l:type] = l:hl
  endif
  return l:type
endfunction

function! pixelsaver#set_base(cterm, hex) abort
  execute 'hi PixelsaverBg ctermfg=' . a:cterm . ' ctermbg=' . a:cterm
        \ . ' guifg=#' . a:hex . ' guibg=#' . a:hex
  if s:win > 0
    silent! call win_execute(s:win,
          \ 'setlocal wincolor=PixelsaverBg')
  endif
  if s:popup != -1
    silent! call popup_setoptions(s:popup,
          \ {'highlight': 'PixelsaverBg'})
  endif
endfunction

function! s:remove_props() abort
  if s:buf <= 0 || empty(s:active_types)
    return
  endif
  silent! call prop_remove({'types': keys(s:active_types), 'all': 1,
        \ 'bufnr': s:buf})
  let s:active_types = {}
endfunction

function! s:clear_colors() abort
  for [l:type, l:hl] in items(s:created_hl)
    silent! execute 'hi clear ' . l:hl
    silent! call prop_type_delete(l:type)
  endfor
  let s:created_hl = {}
  let s:active_types = {}
endfunction

function! pixelsaver#render(runs, raw) abort
  if s:state !=# 'running' || s:buf <= 0
    return
  endif
  call s:remove_props()
  " 按 prop 类型分组批量添加。fire 这类密集动画每帧有数千个区间，
  " prop_add_list 可以显著减少 Vimscript 函数调用次数。
  let l:groups = {}
  for l:run in a:runs
    let [l:lnum, l:col, l:length, l:type] = l:run
    let l:items = get(l:groups, l:type, [])
    if empty(l:items)
      let l:groups[l:type] = l:items
    endif
    call add(l:items, [l:lnum, l:col, l:lnum, l:col + l:length])
    let s:active_types[l:type] = 1
  endfor
  if exists('*prop_add_list')
    for [l:type, l:items] in items(l:groups)
      call prop_add_list({'type': l:type, 'bufnr': s:buf}, l:items)
    endfor
  else
    for l:run in a:runs
      let [l:lnum, l:col, l:length, l:type] = l:run
      call prop_add(l:lnum, l:col,
            \ {'type': l:type, 'length': l:length, 'bufnr': s:buf})
    endfor
  endif
  redraw
  if s:raw_mode && !empty(a:raw)
    silent! call echoraw(a:raw)
  endif
endfunction

" ======================================================================
" 尺寸与配色变化
" ======================================================================
function! pixelsaver#_on_resize() abort
  if s:state !=# 'running' || s:win <= 0
    return
  endif
  let l:w = winwidth(s:win)
  let l:h = winheight(s:win)
  if l:w < 2 || l:h < 2
    return
  endif
  let s:width = l:w
  let s:height = l:h
  let s:screen_lines = l:h
  let s:raw_mode = 0
  if !has('gui_running') && exists('*echoraw')
        \ && &t_Co >= 256 && &lines > l:h
    let s:screen_lines = &lines
    let s:raw_mode = 1
  endif
  if !s:fill_buffer()
    call s:stop_soon()
    return
  endif
  silent! call py3eval('pixelsaver.resize(' . l:w . ', '
        \ . s:screen_lines . ', ' . l:h . ')')
  if s:raw_mode
    silent! call echoraw("\e[?25l")
  endif
  redraw
endfunction

function! pixelsaver#_on_colorscheme() abort
  if s:state !=# 'running'
    return
  endif
  call s:clear_colors()
  silent! call py3eval('pixelsaver.invalidate_colors()')
  silent! call py3eval('pixelsaver.rebase()')
endfunction

" ======================================================================
" 退出清理与测试钩子
" ======================================================================
function! pixelsaver#cleanup() abort
  if s:external
    if s:ext_job isnot v:null
      silent! call job_stop(s:ext_job, 'term')
      let s:ext_job = v:null
    endif
    let s:external = 0
  endif
  if s:frame_timer != -1
    call timer_stop(s:frame_timer)
    let s:frame_timer = -1
  endif
  if s:trap_timer != -1
    call timer_stop(s:trap_timer)
    let s:trap_timer = -1
  endif
  if s:poll_timer != -1
    call timer_stop(s:poll_timer)
    let s:poll_timer = -1
  endif
  if s:state ==# 'running' && s:py_ok > 0
    silent! call py3eval('pixelsaver.finish()')
  endif
  if s:raw_mode
    silent! call echoraw("\e[?25h")
    let s:raw_mode = 0
  endif
  let s:state = 'off'
endfunction

function! pixelsaver#_test_tick() abort
  if s:state ==# 'running'
    call py3eval('pixelsaver.tick()')
  endif
endfunction

function! pixelsaver#_test_state() abort
  return s:state
endfunction

function! pixelsaver#_test_bufnr() abort
  return s:buf
endfunction

function! pixelsaver#_test_animation() abort
  return s:py_ok > 0 ? py3eval('pixelsaver.current_animation()') : ''
endfunction

function! pixelsaver#_test_pick_session() abort
  return s:pick_session()
endfunction

