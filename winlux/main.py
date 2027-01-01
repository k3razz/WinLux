"""WinLux application entry point."""

from pathlib import Path
from .terminal import VirtualTerminal


def main() -> None:
    project_dir = Path(__file__).resolve().parent.parent
    while True:
        terminal = VirtualTerminal(project_dir)
        terminal.run()
        if not terminal.restart_requested:
            break


if __name__ == "__main__":
    main()
