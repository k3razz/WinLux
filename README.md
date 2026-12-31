# WinLux

**WinLux** is a Python-based Linux terminal emulator. It simulates a terminal; it is not a virtual machine and never executes host shell commands.

## Run on Linux / macOS

```bash
./winlux
```

The `winlux` launcher is stored with executable permissions in Git. If permissions were not preserved after downloading the files as an archive, run `chmod +x winlux` once.

You can also start it with Python:

```bash
python3 main.py
```

## Commands

| Command | Description |
|---|---|
| `help` | Show available commands |
| `prefetch` | Show logo and system information |
| `pwd` | Show the current virtual directory |
| `ls` | List virtual files and directories |
| `cd PATH` | Change virtual directory |
| `clear` | Clear the terminal |
| `exit` | Exit WinLux |

## Project structure

```text
WinLux/
├── winlux                 # Executable launcher: ./winlux
├── main.py                # Python launcher
├── winlux_core/
│   ├── __init__.py
│   ├── app.py             # Application entry point
│   ├── config.py          # Version and terminal settings
│   ├── terminal.py        # Command interpreter and prompt
│   └── virtual_fs.py      # Virtual filesystem
└── .env/                  # Created automatically on first launch
    └── root/              # Virtual Linux root directory
```

`.env/` is runtime data and is intentionally excluded from Git. WinLux creates it automatically. Virtual files are stored there, and the virtual filesystem persists between launches.

## Isolation

WinLux does not invoke CMD, PowerShell, Bash, `os.system`, or `subprocess`. Unknown commands are rejected. Virtual paths are resolved under `.env/root`; path traversal outside that directory is blocked.

## Requirements

Python 3.10 or newer. No third-party packages required.

## License

MIT. See [LICENSE](LICENSE).
