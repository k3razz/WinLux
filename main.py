#!/usr/bin/env python3
"""WinLux: a tiny isolated Linux-terminal simulator."""

from __future__ import annotations

import os
import platform
import socket
import sys
from pathlib import Path


VERSION = "0.1.0"
DISTRO = "WinLux Linux"
LOGO = r"""
       .--.
      |o_o |
      |:_/ |       WINLUX
     //   \\       Linux Terminal Emulator
    (|     | )
   /'\\_   _/`\\
   \\___)=(___/
"""


class VirtualTerminal:
    """A deliberately small command interpreter with no host-shell access."""

    def __init__(self) -> None:
        self.username = "user"
        self.hostname = "winlux"
        self.virtual_cwd = "/home/user"
        self.virtual_directories = {
            "/", "/home", "/home/user", "/bin", "/etc", "/tmp", "/usr"
        }
        self.running = True
        self.project_dir = Path(__file__).resolve().parent

    def prompt(self) -> str:
        home = "/home/user"
        if self.virtual_cwd == home:
            shown = "~"
        elif self.virtual_cwd.startswith(home + "/"):
            shown = "~" + self.virtual_cwd[len(home):]
        else:
            shown = self.virtual_cwd
        return f"{self.username}@{self.hostname}:{shown}$ "

    def help(self) -> None:
        print(f"""WinLux {VERSION} — available commands

  help       Show this help message
  prefetch   Show the WinLux logo and system information
  pwd        Print the current virtual directory
  ls         List the current virtual directory
  cd PATH    Change the virtual directory
  clear      Clear the terminal
  exit       Close WinLux

Only commands listed here are interpreted. Host shell commands are not run.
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
        print(f"Virtual folder:  {self.virtual_cwd}")
        print(f"Local folder:    {self.project_dir}")

    @staticmethod
    def normalize(path: str, cwd: str) -> str:
        if not path:
            return cwd
        if path.startswith("/"):
            parts: list[str] = []
            raw_parts = path.split("/")
        else:
            parts = [p for p in cwd.split("/") if p]
            raw_parts = path.split("/")

        for part in raw_parts:
            if part in ("", "."):
                continue
            if part == "..":
                if parts:
                    parts.pop()
            else:
                parts.append(part)
        return "/" + "/".join(parts)

    def execute(self, line: str) -> None:
        # Deliberately no shell=True, subprocess, os.system, or command fallback.
        args = line.strip().split()
        if not args:
            return

        command, *params = args
        if command == "help":
            self.help()
        elif command == "prefetch":
            self.prefetch()
        elif command == "pwd":
            print(self.virtual_cwd)
        elif command == "ls":
            if self.virtual_cwd not in self.virtual_directories:
                print("ls: virtual directory does not exist")
                return
            prefix = self.virtual_cwd.rstrip("/") + "/"
            children = set()
            for directory in self.virtual_directories:
                if directory.startswith(prefix):
                    rest = directory[len(prefix):]
                    if rest and "/" not in rest:
                        children.add(rest + "/")
            print("  ".join(sorted(children)) if children else "(empty)")
        elif command == "cd":
            target_arg = params[0] if params else "/home/user"
            target = self.normalize(target_arg, self.virtual_cwd)
            if target in self.virtual_directories:
                self.virtual_cwd = target
            else:
                print(f"cd: no such virtual directory: {target_arg}")
        elif command == "clear":
            print("\033[2J\033[H", end="")
        elif command == "exit":
            self.running = False
        else:
            print(f"{command}: command not found (WinLux does not run host commands)")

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


if __name__ == "__main__":
    VirtualTerminal().run()
