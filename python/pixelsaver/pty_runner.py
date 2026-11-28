#!/usr/bin/env python3
"""在 PTY 中运行外部屏保程序，并在任意键按下时退出。

Vim 的全屏 :terminal 会运行本脚本；脚本再为外部程序（如 asciiquarium）
分配一个 PTY，把输出转发给 Vim，同时监听自己的 stdin。收到任意字节
后向子进程发送 SIGTERM 并退出，Vim 的 exit_cb 会关闭动画 tab 并恢复
会话。

这个脚本只负责进程/终端转发，不包含任何 GPL 动画代码。
"""

import fcntl
import os
import pty
import select
import signal
import struct
import sys
import termios
import time
import tty


def _window_size():
    """读取当前终端大小，失败时回退到 80x24。"""
    try:
        packed = fcntl.ioctl(0, termios.TIOCGWINSZ, b"\0" * 8)
        rows, cols = struct.unpack("HHHH", packed)[:2]
        if rows and cols:
            return rows, cols
    except OSError:
        pass
    return 24, 80


def _set_window_size(fd, rows, cols):
    """设置 PTY 窗口大小。"""
    try:
        fcntl.ioctl(fd, termios.TIOCSWINSZ,
                    struct.pack("HHHH", rows, cols, 0, 0))
    except OSError:
        pass


def _terminate(pid):
    """先 SIGTERM，超时后 SIGKILL，保证外部动画不会卡住 Vim。"""
    try:
        os.killpg(pid, signal.SIGTERM)
    except OSError:
        pass
    for _ in range(25):
        try:
            done, _status = os.waitpid(pid, os.WNOHANG)
        except OSError:
            return
        if done:
            return
        time.sleep(0.02)
    try:
        os.killpg(pid, signal.SIGKILL)
    except OSError:
        pass
    try:
        os.waitpid(pid, 0)
    except OSError:
        pass


def main():
    """入口：参数格式为 `-- command [args...]`。"""
    if len(sys.argv) < 3 or sys.argv[1] != "--":
        sys.stderr.write("usage: pty_runner.py -- command [args...]\n")
        return 2
    command = sys.argv[2:]
    rows, cols = _window_size()

    pid, master = pty.fork()
    if pid == 0:
        # 子进程：直接执行外部动画。
        _set_window_size(0, rows, cols)
        os.environ["TERM"] = "xterm-256color"
        os.environ.setdefault("COLORTERM", "truecolor")
        try:
            os.execvp(command[0], command)
        except OSError as exc:
            sys.stderr.write(
                "pixelsaver: cannot run {}: {}\n".format(command[0], exc))
            os._exit(127)

    _set_window_size(master, rows, cols)

    def on_resize(_signum, _frame):
        new_rows, new_cols = _window_size()
        _set_window_size(master, new_rows, new_cols)

    def on_signal(_signum, _frame):
        raise KeyboardInterrupt

    signal.signal(signal.SIGWINCH, on_resize)
    signal.signal(signal.SIGTERM, on_signal)
    signal.signal(signal.SIGHUP, on_signal)

    try:
        # Vim 的 terminal-job 模式本身是 raw 的；这里再保证一次，
        # 这样任意单键都能立刻到达本脚本。
        if os.isatty(0):
            try:
                tty.setraw(0)
            except termios.error:
                pass
        stdin = sys.stdin.buffer
        stdout = sys.stdout.buffer
        while True:
            readable, _, _ = select.select([0, master], [], [])
            if master in readable:
                try:
                    data = os.read(master, 4096)
                except OSError:
                    data = b""
                if not data:
                    break
                stdout.write(data)
                stdout.flush()
            if 0 in readable:
                # 任意键：吞掉输入并结束外部动画。
                try:
                    os.read(0, 1024)
                except OSError:
                    pass
                break
    except KeyboardInterrupt:
        pass
    finally:
        _terminate(pid)
        sys.stdout.buffer.write(b"\x1b[0m\x1b[?25h")
        sys.stdout.buffer.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main())
