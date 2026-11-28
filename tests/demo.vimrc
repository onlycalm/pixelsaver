" 手动演示用的 vimrc：
"   vim -Nu tests/demo.vimrc
" 然后执行 :PixelsaverPreview reef
set nocompatible
set encoding=utf-8
let s:root = expand('<sfile>:p:h:h')
execute 'set runtimepath^=' . fnameescape(s:root)
set mouse=a
set updatetime=100
set laststatus=2
set showtabline=1
set noswapfile
colorscheme desert
autocmd VimEnter * echo 'pixelsaver demo: :PixelsaverPreview reef | :PixelsaverPreview fire | :PixelsaverStop'
