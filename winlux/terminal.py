"""Command interpreter for the WinLux virtual terminal."""

import os
import platform
import socket
from pathlib import Path

from .config import DISTRO, HOSTNAME, USERNAME, VERSION
from .virtual_fs import VirtualFileSystem

LOGO = r"""
       .--.
      |o_o |
      |:_/ |       WINLUX
     //   \\\\       Linux Terminal Emulator
    (|     | )
   /'\\_   _/`\\
   \\___)=(___/
"""


class VirtualTerminal:
    def __init__(self, project_dir: Path) -> None:
        self.username = USERNAME
        self.hostname = HOSTNAME
        self.cwd = "/home/user"
        self.fs = VirtualFileSystem(project_dir / ".env")
        self.running = True
        self.project_dir = project_dir

    def prompt(self) -> str:
        shown = "~" if self.cwd == "/home/user" else self.cwd
        if self.cwd.startswith("/home/user/"):
            shown = "~" + self.cwd[len("/home/user"):]
        return f"{self.username}@{self.hostname}:{shown}$ "

    def help(self) -> None:
        print(f"""WinLux {VERSION} — available commands
  help       Show this help message
  prefetch   Show the logo and system information
  pwd        Print the virtual directory
  ls         List files and directories
  cd PATH    Change virtual directory
  clear      Clear the terminal
  exit       Close WinLux

Commands operate only inside the .env virtual filesystem.
""")

    def prefetch(self) -> None:
        print(LOGO)
        print(f"OS:              {DISTRO} {VERSION}")
        print(f"Host OS:         {platform.system()} {platform.release()}")
        print(f"Hostname:        {socket.gethostname()}")
        print(f"Architecture:    {platform.machine() or 'Unknown'}")
        print(f"Python:          {platform.python_version()}")
        print(f"CPU threads:     {os.cpu_count() or 'Unknown'}")
        print(f"Terminal user:   {self.username}")
        print(f"Virtual folder:  {self.cwd}")
        print(f"Environment:     {self.project_dir / '.env'}")

    def execute(self, line: str) -> None:
        args = line.strip().split()
        if not args:
            return
        command, *params = args
        try:
            if command == "help":
                self.help()
            elif command == "prefetch":
                self.prefetch()
            elif command == "pwd":
                print(self.cwd)
            elif command == "ls":
                entries = self.fs.list_dir(params[0] if params else self.cwd)
                print("  ".join(entries) if entries else "(empty)")
            elif command == "cd":
                target_arg = params[0] if params else "/home/user"
                target = self.fs.resolve(target_arg, self.cwd)
                if target.is_dir():
                    self.cwd = self.fs.virtual_path(target)
                else:
                    print(f"cd: no such virtual directory: {target_arg}")
            elif command == "clear":
                print("\033[2J\033[H", end="")
            elif command == "exit":
                self.running = False
            else:
                print(f"{command}: command not found (host commands are disabled)")
        except (OSError, ValueError) as error:
            print(f"{command}: {error}")

    def run(self) -> None:
        print(f"{DISTRO} {VERSION}")
        print("Type 'help' to get started.\n")
        while self.running:
            try:
                self.execute(input(self.prompt()))
            except (EOFError, KeyboardInterrupt):
                print()
                break
        print("WinLux session closed.")
