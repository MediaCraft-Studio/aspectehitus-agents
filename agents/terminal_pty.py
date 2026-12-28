#!/usr/bin/env python3

import fcntl
import os
import pty
import select
import shlex
import signal
import struct
import sys
import termios

stopping = False


def handle_stop(signum, frame):
    global stopping
    stopping = True


def write_all(fd, data):
    view = memoryview(data)
    while view:
        count = os.write(fd, view)
        view = view[count:]


def main():
    global stopping

    root = os.path.abspath(sys.argv[1])
    pid, master = pty.fork()
    reaped = False

    if pid == 0:
        try:
            os.chdir(root)
            env = os.environ.copy()
            env["TERM"] = "dumb"

            os.execve(
                "/bin/bash",
                ["/bin/bash", "--noprofile", "--norc", "-i"],
                env,
            )
        except BaseException as error:
            os.write(2, (str(error) + "\n").encode())
            os._exit(127)

    signal.signal(signal.SIGTERM, handle_stop)

    try:
        fcntl.ioctl(
            master,
            termios.TIOCSWINSZ,
            struct.pack("HHHH", 30, 110, 0, 0),
        )

        activation = os.path.join(root, ".venv", "bin", "activate")

        startup = (
            "source " + shlex.quote(activation)
            + "; export PS1='(.venv) \\w % '; "
            + "export PS2=''; stty -echo; unset PROMPT_COMMAND; "
            + "echo '[Aspectehitus Bash Terminal ready]'\n"
        )

        write_all(master, startup.encode("utf-8"))
        stdin_open = True

        while not stopping:
            readers = [master]

            if stdin_open:
                readers.append(sys.stdin.fileno())

            ready, _, _ = select.select(readers, [], [], 0.2)

            if master in ready:
                try:
                    data = os.read(master, 65536)
                except OSError:
                    break

                if not data:
                    break

                write_all(sys.stdout.fileno(), data)

            if stdin_open and sys.stdin.fileno() in ready:
                data = os.read(sys.stdin.fileno(), 65536)

                if not data:
                    stdin_open = False
                    try:
                        write_all(master, b"\x04")
                    except OSError:
                        break
                else:
                    write_all(master, data)

            finished, _ = os.waitpid(pid, os.WNOHANG)

            if finished == pid:
                reaped = True
                break

    finally:
        if not reaped:
            try:
                os.killpg(pid, signal.SIGHUP)
            except (ProcessLookupError, PermissionError):
                pass

            try:
                os.waitpid(pid, 0)
            except ChildProcessError:
                pass

        try:
            os.close(master)
        except OSError:
            pass


if __name__ == "__main__":
    main()
