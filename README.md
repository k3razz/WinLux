# WinLux

Python-based Linux terminal emulator. It simulates commands in its own virtual filesystem and does not execute host shell commands.

## Run

Linux/macOS:

```bash
./run
```

If executable permissions were lost, run `chmod +x run` once. You can also use `python3 main.py`.

## Structure

```text
WinLux/
├── run                 # executable launcher
├── main.py             # root launcher
├── winlux/
│   ├── __init__.py
│   ├── main.py         # application entry point
│   ├── config.py       # settings and version
│   ├── terminal.py     # command interpreter
│   └── virtual_fs.py   # virtual filesystem
└── .env/               # created automatically at runtime
    └── root/           # simulated Linux filesystem
```

The `.env/` directory is generated automatically and excluded from Git. Virtual data persists between launches.

## Commands

`help`, `prefetch`, `pwd`, `ls`, `cd PATH`, `mkdir`, `touch`, `cat`, `cp`, `mv`, `rm`, `tree`, `find`, `gh get USER/REPO`, `clear`, `exit`.

## Requirements

Python 3.10+. No third-party packages.

## Isolation

WinLux does not invoke CMD, PowerShell, Bash, `os.system`, or `subprocess`. Virtual paths are restricted to `.env/root`.

## License

MIT. See [LICENSE](LICENSE).
