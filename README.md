# WinLux

Python-based Linux terminal emulator. It simulates commands in its own virtual filesystem and does not execute host shell commands.

## Install and run

### Linux / macOS

```bash
git clone https://github.com/k3razz/WinLux.git
cd WinLux
chmod +x run
./run
```

Or launch directly with `python3 main.py`.

### Windows PowerShell

Install Python 3.10+ first, then run:

```powershell
git clone https://github.com/k3razz/WinLux.git
Set-Location WinLux
py main.py
```

If the Python launcher is unavailable, use `python main.py`.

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

`help`, `update`, `changelog VERSION` (`chl`, `cl`), `cl list`, `ver` (`version`), `api`, `api -save`, `addon`, `prefetch`, `pwd`, `ls`, `cd PATH`, `mkdir`, `touch`, `cat`, `edit`, `cp`, `mv`, `rm`, `tree`, `find`, `gh get USER/REPO`, `py init`, `run FILE.py`, `sudo run FILE.py`, `rename-user NAME`, `prefetch`, `prefetch -set ascii NAME`, `prefetch -list ascii`, `clear`, `clr`, `net`, `curl`, `wget`, `stat`, `du`, `df`, `sort`, `uniq`, `rev`, `nl`, `tac`, `basename`, `dirname`, `seq`, `id`, `groups`, `which`, `type`, `true`, `false`, `rs`, `restart`, `reload`, `exit`.

### Editing files

Use `edit FILE` to open the full-screen nano-style editor. Type normally and move the cursor with the arrow keys.

- `Ctrl+O` — save the current file.
- `Ctrl+X` — exit; if there are unsaved changes, choose **Y** to save or **N** to discard.
- `Ctrl+G` — show the keyboard help.
- `Enter` — start a new line.
- `Backspace` / `Delete` — delete text.
- `Ctrl+K` — cut the current line; `Ctrl+U` — insert the cut line.
- `Home` / `End`, `Page Up` / `Page Down` — navigate the text.

Example: `edit notes.txt`. Files are edited inside WinLux's virtual filesystem.

### Terminal clipboard (Windows)

At the command prompt, `Ctrl+C` copies the current command line to the system clipboard without closing WinLux. `Ctrl+V` pastes clipboard text at the cursor. Arrow keys, Home, End, Backspace and Delete are supported while entering a command.


## Terminal display

- `clear` and `clr` clear the screen and terminal scrollback instead of pushing old output down.
- Network requests, downloads, repository cloning, updates, and AI API requests show an animated Braille-dot spinner while waiting.

## Restarting WinLux

Use `rs`, `restart`, or `reload` to close the current terminal session and start WinLux again in the same process. Persistent settings and virtual filesystem data are kept.

## Version updates

Run `update` to compare the installed version with `version.txt` on the GitHub `main` branch. If the remote version is newer, WinLux downloads and installs the repository files while preserving the local `.env` directory and its user data. Restart WinLux after the update.

Use `update -auto 1h` to enable automatic update checks and installation every hour while WinLux is running. Supported intervals use `s`, `m`, `h`, or `d` (for example, `30m`, `1h`, `12h`, `1d`); the minimum is one minute. The setting is saved between launches. Use `update -auto off` to disable it. Auto-installed files take effect after restarting WinLux.

## Prefetch ASCII themes

- `prefetch` displays the system information with the current ASCII logo.
- `prefetch -set ascii NAME` selects and saves a logo. Run `prefetch -set ascii` to choose interactively.
- `prefetch -list ascii` prints every available logo and its name.
- Available names: `standart`, `tmplr`, `shadow`, `calvin`, `classy`, `future`, `terrace`.


## Алиасы команд

Алиасы сохраняются между запусками WinLux в `.env/aliases.json`.

```sh
alias add edit ed
alias add "cd git/karpathy/" "git/krp"
alias list
alias remove ed
```

Если команда содержит аргументы, пробелы или специальные символы, заключайте всю команду в кавычки. После создания алиас можно запускать как обычную команду; аргументы после имени алиаса добавляются в конец исходной команды.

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


## HTTP requests

WinLux can make HTTP requests using Python's standard library:

```text
net status https://example.com
net GET https://example.com\nnet GET https://example.com --raw
net POST https://example.com/api "hello"
curl https://example.com
curl -I https://example.com
wget https://example.com/file.zip
```

- `net status URL` sends a HEAD request and displays the HTTP status and response headers.
- `net GET URL` displays text/JSON responses; HTML, CSS and JavaScript bodies are hidden by default. Add `--raw` to show the full response.
- `net POST URL BODY` sends the supplied text as the request body.
- `curl URL` is a shortcut for GET; `curl -I URL` checks headers/status.
- `wget URL [FILE]` saves a download into the virtual filesystem (10 MiB limit).
- Only `http://` and `https://` URLs are accepted. Requests time out after 15 seconds; response output is limited to 1 MiB.
- HTTP requests access the real network from the computer running WinLux. Do not send passwords, tokens, or private data to untrusted URLs.

## AI API requests

Run `api` to send a chat request interactively. Save a reusable profile with `api -save URL KEY MODEL -name`; WinLux then asks for a profile name. Send a prompt through that profile with `api -PROFILE_NAME YOUR PROMPT`, for example `api -groq Привет!`. Profiles are stored locally in `.env/api_profiles.json`.

The request uses the standard chat-completions JSON format and a Bearer API key. The key and prompt are not saved in WinLux settings or command history. Keep API keys private and use HTTPS with trusted providers. This command is for OpenAI-compatible chat-completions APIs; providers with a different API format need a separate implementation.

Example Groq values:
- URL: \`https://api.groq.com/openai/v1\`
- Model: use a model ID currently available in your Groq account.

## Additional Linux-style commands

Implemented virtual commands include `clr` (same as `clear`), `stat`, `du`, `df`, `basename`, `dirname`, `sort`, `uniq`, `rev`, `nl`, `tac`, `seq`, `id`, `groups`, `which`, `type`, `true`, and `false`. These operate on WinLux's virtual filesystem or simulated user/system data; they are not full replacements for every Linux utility.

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


## Changelog

Use `changelog VERSION`, `chl VERSION`, or `cl VERSION` to display release notes for a version, for example `cl 0.2.6`. Entries are stored in `CHANGELOG.md`.


## Version information

Run `ver` or `version` to show the selected ASCII logo, WinLux OS version, kernel version, and update date. Run `cl list` to list versions with changelog entries.
