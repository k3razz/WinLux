# WinLux

**WinLux** is a small Python-based Linux terminal emulator. It simulates a
terminal and selected Linux-style commands; it is not a virtual machine and
does not run a real Linux kernel.

## Current version

**0.1.0 — initial prototype**

## Features

| Command | Description |
|---|---|
| `help` | Show available commands |
| `prefetch` | Show the WinLux ASCII logo and system information |
| `pwd` | Show the current virtual directory |
| `ls` | List virtual directories |
| `cd PATH` | Change the virtual directory |
| `clear` | Clear the terminal |
| `exit` | Exit WinLux |

## Run

Python 3.10 or newer is recommended. No third-party packages are required.

```bash
python main.py
```

## Example

```text
WinLux Linux 0.1.0
Type 'help' to get started.

user@winlux:~$ prefetch

       .--.
      |o_o |
      |:_/ |       WINLUX
     //   \\       Linux Terminal Emulator
    (|     | )
   /'\\_   _/`\\
   \\___)=(___/

OS:              WinLux Linux 0.1.0
Host OS:         Windows 10
Hostname:        DESKTOP
Architecture:    AMD64
Python:          3.x
CPU threads:     ...
Terminal user:   user
Virtual folder:  /home/user
Local folder:    <folder containing main.py>
```

The host OS, hostname, architecture, Python version, CPU thread count, and
project folder are informational values collected by Python. They do not give
terminal commands access to the host filesystem.

## Isolation

WinLux does not invoke CMD, PowerShell, Bash, or another shell. It does not
use `os.system` or `subprocess`. Unknown commands are rejected instead of
being passed to Windows.

The virtual directory tree is currently stored in memory and resets when
WinLux exits. `cd` and `ls` only work with this virtual tree. The displayed
local folder is informational; it is not the emulator's virtual filesystem.

## Project layout

```text
WinLux/
├── main.py
├── README.md
└── .gitignore
```

## Planned

- Virtual files: `mkdir`, `touch`, `cat`, `rm`
- Virtual users and root mode
- Simulated Linux permissions
- Simulated package manager
- Simulated processes and system utilities
- Persistent virtual filesystem

## License

MIT. See [LICENSE](LICENSE).
