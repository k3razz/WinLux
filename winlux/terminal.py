"""Command interpreter for the WinLux virtual terminal."""

import time
from pathlib import Path

from .config import (
    CPU, DISTRO, GPU, HOSTNAME, KERNEL, PACKAGES, RAM_TOTAL_MIB,
    RAM_USED_MIB, RESOLUTION, SHELL, THEME, USERNAME, VERSION,
)
from .virtual_fs import VirtualFileSystem

RESET = "\\033[0m"
CYAN = "\\033[1;36m"
GREEN = "\\033[1;32m"
RED = "\\033[1;31m"
YELLOW = "\\033[1;33m"
BLUE = "\\033[1;34m"
MAGENTA = "\\033[1;35m"
WHITE = "\\033[1;37m"

LOGO = [
    "             " + CYAN + ".-========-." + RESET,
    "           " + CYAN + " .'  .----.  '." + RESET,
    "          " + CYAN + "/   .' " + BLUE + "____" + CYAN + " '.   \\" + RESET,
    "         " + CYAN + "|   /  " + BLUE + "/ __ \\" + CYAN + "  \\   |" + RESET,
    "         " + CYAN + "|  |  " + BLUE + "| |  | |" + CYAN + "  |  |" + RESET,
    "         " + CYAN + "|  |  " + BLUE + "| |__| |" + CYAN + "  |  |" + RESET,
    "         " + CYAN + "|   \\  " + BLUE + "\\____/" + CYAN + "  /   |" + RESET,
    "          " + CYAN + "\\   '------'   /" + RESET,
    "           " + CYAN + "'.          .'" + RESET,
    "             " + CYAN + "'-======-'" + RESET,
    "",
    "              " + WHITE + "W I N L U X" + RESET,
]


class VirtualTerminal:
    def __init__(self, project_dir: Path) -> None:
        self.username = USERNAME
        self.hostname = HOSTNAME
        self.cwd = "/home/user"
        self.fs = VirtualFileSystem(project_dir / ".env")
        self.running = True
        self.project_dir = project_dir
        self.started_at = time.monotonic()

    def prompt(self) -> str:
        shown = "~" if self.cwd == "/home/user" else self.cwd
        if self.cwd.startswith("/home/user/"):
            shown = "~" + self.cwd[len("/home/user"):]
        return f"{GREEN}{self.username}@{self.hostname}{RESET}:{BLUE}{shown}{RESET}$ "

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
        elapsed = int(time.monotonic() - self.started_at)
        hours, remainder = divmod(elapsed, 3600)
        minutes, seconds = divmod(remainder, 60)
        uptime = f"{hours}h {minutes}m {seconds}s"

        info = [
            f"{RED}{self.username}@{self.hostname}{RESET}",
            f"{RED}OS:{RESET}          {DISTRO} {VERSION}",
            f"{RED}Kernel:{RESET}      {KERNEL}",
            f"{RED}Uptime:{RESET}      {uptime}",
            f"{RED}Packages:{RESET}    {PACKAGES} (virtual)",
            f"{RED}Shell:{RESET}       {SHELL}",
            f"{RED}Resolution:{RESET}  {RESOLUTION} (virtual)",
            f"{RED}DE:{RESET}          WinLux Desktop",
            f"{RED}WM:{RESET}          WinLux WM",
            f"{RED}Theme:{RESET}       {THEME}",
            f"{RED}CPU:{RESET}         {CPU}",
            f"{RED}GPU:{RESET}         {GPU}",
            f"{RED}RAM:{RESET}         {RAM_USED_MIB}MiB / {RAM_TOTAL_MIB}MiB (virtual)",
        ]

        print()
        for index in range(max(len(LOGO), len(info))):
            left = LOGO[index] if index < len(LOGO) else ""
            right = info[index] if index < len(info) else ""
            print(f"{left:<48} {right}")
        print()

    def execute(self, line: str) -> None:
        args = line.strip().split()
        if not args:
            return
        command, *params = args
        try:
            if command == "help": self.help()
            elif command == "prefetch": self.prefetch()
            elif command == "pwd": print(self.cwd)
            elif command == "ls":
                entries = self.fs.list_dir(params[0] if params else self.cwd)
                print("  ".join(entries) if entries else "(empty)")
            elif command == "cd":
                target_arg = params[0] if params else "/home/user"
                target = self.fs.resolve(target_arg, self.cwd)
                if target.is_dir(): self.cwd = self.fs.virtual_path(target)
                else: print(f"cd: no such virtual directory: {target_arg}")
            elif command == "clear": print("\\033[2J\\033[H", end="")
            elif command == "exit": self.running = False
            else: print(f"{command}: command not found (host commands are disabled)")
        except (OSError, ValueError) as error:
            print(f"{command}: {error}")

    def run(self) -> None:
        print(f"{DISTRO} {VERSION}")
        print("Type 'help' to get started.\\n")
        while self.running:
            try: self.execute(input(self.prompt()))
            except (EOFError, KeyboardInterrupt):
                print()
                break
        print("WinLux session closed.")
