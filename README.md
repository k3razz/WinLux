# WinLux

**WinLux** is a Python-based Linux terminal emulator. It simulates a terminal; it is not a virtual machine and never executes host shell commands.

## Run

Python 3.10+; no third-party packages required.

```bash
python main.py
```

Or run the package directly:

```bash
python -m winlux.app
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
├── main.py                 # Compatibility launcher
├── winlux/
│   ├── __init__.py
│   ├── app.py              # Application entry point
│   ├── config.py           # Version and terminal settings
│   ├── terminal.py         # Command interpreter and prompt
│   └── virtual_fs.py       # Virtual filesystem access
└── .env/                   # Created automatically on first launch
    └── root/               # Virtual Linux root directory
        ├── home/user/
        ├── bin/
        ├── etc/
        ├── tmp/
        └── usr/
```

`.env/` is runtime data and is intentionally excluded from Git. WinLux creates it automatically. Virtual files are stored there, not in the real Windows folders represented by virtual paths. The virtual filesystem persists between launches.

## Isolation

WinLux does not invoke CMD, PowerShell, Bash, `os.system`, or `subprocess`. Unknown commands are rejected. Virtual paths are resolved under `.env/root`; path traversal outside that directory is blocked.

## License

MIT. See [LICENSE](LICENSE).
