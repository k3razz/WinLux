"""WinLux application entry point."""

from pathlib import Path

from .terminal import VirtualTerminal


def main() -> None:
    project_dir = Path(__file__).resolve().parent.parent
    VirtualTerminal(project_dir).run()


if __name__ == "__main__":
    main()
