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
│   ├── virtual_fs.py   # virtual filesystem
│   └── addons/         # optional Python addons
│       └── spoofer.py  # WinLux-only hardware display overrides
└── .env/               # created automatically at runtime
    └── root/           # simulated Linux filesystem
```

The `.env/` directory is generated automatically and excluded from Git. Virtual data persists between launches.

## Commands

`help`, `addon`, `prefetch`, `pwd`, `ls`, `cd PATH`, `mkdir`, `touch`, `cat`, `cp`, `mv`, `rm`, `tree`, `find`, `gh get USER/REPO`, `py init`, `run FILE.py`, `sudo run FILE.py`, `rename-user NAME`, `prefetch`, `prefetch -set ascii NAME`, `prefetch -list ascii`, `clear`, `exit`.

## Prefetch ASCII themes

- `prefetch` displays the system information with the current ASCII logo.
- `prefetch -set ascii NAME` selects and saves a logo. Run `prefetch -set ascii` to choose interactively.
- `prefetch -list ascii` prints every available logo and its name.
- Available names: `standart`, `tmplr`, `shadow`, `calvin`, `classy`, `future`, `terrace`.


## Addons

Addons are Python modules stored in `winlux/addons/NAME.py`. Available commands:

- `addon -list all` — list every addon shipped in the addons folder.
- `addon -list installed` — list installed addons and their enabled state.
- `addon install NAME` — install an addon (disabled by default).
- `addon toggle NAME` — enable or disable an installed addon.
- `addon remove NAME` — remove it from the installed list; the source file remains in `winlux/addons/`.
- `addon set NAME -list` — show the addon's settings.
- `addon set NAME SETTING VALUE` — change a setting.

Installation state and settings are saved in `.env/addons.json`.

### Spoofer addon

`spoofer` changes only the virtual hardware labels and memory values displayed by WinLux. It does not alter Windows, physical hardware, drivers, or information reported to other applications.

```text
addon install spoofer
addon toggle spoofer
addon set spoofer -list
addon set spoofer RAM 16GB
addon set spoofer GPUmodel -nvidia -RTX 5090
addon set spoofer GPUvram 2GB
```

RAM and GPUvram accept B, KB, MB, GB, or TB units. The GPUmodel vendor flags include `-nvidia`, `-amd`, and `-intel`.

## Python execution

1. Configure the local Python interpreter with `py init` and enter its full path when prompted. You can also pass the path directly: `py init "E:\\Python\\python.exe"`.
2. Place Python scripts somewhere inside `.env/root/`.
3. Run `run script.py` to use `.env/root/usr/` as the working directory.
4. Run `sudo run script.py` to use `.env/root/sys/` as the working directory. This changes the working directory only; it does not grant Windows administrator privileges.
5. Rename the virtual terminal user with `rename-user NAME`. The name and Python path are saved in `.env/settings.json`.

Python scripts are launched with the configured interpreter and without a host shell. The script file must resolve inside `.env/root/`. **This is not an operating-system sandbox:** a Python script can still access host files and processes through Python APIs. The working directory only determines where relative paths start. Only run scripts you trust.

## Requirements

Python 3.10+. No third-party packages.

## Isolation

WinLux does not invoke CMD, PowerShell, or Bash. The `run` command uses `subprocess` only to start the configured Python interpreter; scripts must be stored inside `.env/root`, but Python itself is not sandboxed from the host operating system.

## License

MIT. See [LICENSE](LICENSE).
