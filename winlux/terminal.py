"""Command interpreter for the WinLux virtual terminal."""

import base64
import io
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from contextlib import contextmanager, redirect_stdout
from datetime import datetime
from fnmatch import fnmatchcase
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen
import zipfile
from pathlib import Path, PurePosixPath

from .config import (
    CPU, DISTRO, GPU, HOSTNAME, KERNEL, PACKAGES, RAM_TOTAL_MIB,
    RAM_USED_MIB, RESOLUTION, SHELL, THEME, UPDATE_DATE, USERNAME, VERSION,
)
from .virtual_fs import VirtualFileSystem

RESET = "\033[0m"
CYAN = "\033[1;36m"
GREEN = "\033[1;32m"
RED = "\033[1;31m"
YELLOW = "\033[1;33m"
BLUE = "\033[1;34m"
MAGENTA = "\033[1;35m"
WHITE = "\033[1;37m"

LOGO_ART = """                     ▄▄▄▀▀▀█
                      █   █ 
  ▀▄▄▄  █▄▀   ▄▄▄▀    █ ░ █ 
 ██▓██  █▓██  ██▓██   █░▒░█ 
█▓▒▓     ▓▒▓█   ▓▒▓█  █▒▓▒█ 
█▒░▒▓   ▓▒░▒█  ▓▒░▒█  █▓█▓░ 
█░ ░▓   ▓░ ░█  ▓░ ░█  █ ░ ▒ 
 █ ░▒▄ ▄▒░ ██▄▄▒░ █   █░▒░▓ 
  ▀▄▄▄▄▄▄▄▀ ▀▄▄▄▄▀    █▀▀▀  
                     ▀▀     """
LOGO = [CYAN + line + RESET for line in LOGO_ART.splitlines()]

ASCII_ARTS = {"standart": LOGO_ART, "tmplr": "┓ ┏┓\n┃┃┃┃\n┗┻┛┗┛", "shadow": "██╗    ██╗██╗\n██║    ██║██║\n██║ █╗ ██║██║\n██║███╗██║██║\n╚███╔███╔╝███████╗\n ╚══╝╚══╝ ╚══════╝", "calvin": "╦ ╦╦\n║║║║\n╚╩╝╩═╝", "classy": "  ▄▄▄             ▄▄▄\n █▀██  ██  ██▀▀  ▀██▀\n   ██  ██  ██     ██\n   ██  ██  ██     ██\n   ██▄ ██▄ ██     ██\n   ▀████▀███▀    ████████", "future": "╻ ╻╻\n┃╻┃┃\n┗┻┛┗━╸", "terrace": "░██       ░██ ░██\n░██       ░██ ░██\n░██  ░██  ░██ ░██\n░██ ░████ ░██ ░██\n░██░██ ░██░██ ░██\n░████   ░████ ░██\n░███     ░███ ░██████████"}
ASCII_NAMES = tuple(ASCII_ARTS)

HOME = "/home/user"
ANSI = re.compile(r"\033\[[0-9;]*[A-Za-z]")
TOKEN = re.compile(r"""\s*(?:(>>|>)|((?:"[^"]*"|'[^']*'|[^\s>"'])+))""")

HELP_PAGES = [
    ("Система и навигация", [
        ("help [N|КОМАНДА]", "страница справки или описание команды"),
        ("man КОМАНДА", "описание команды"),
        ("prefetch [ -set ascii | -list ascii ]", "настройка ASCII-логотипа и информация о системе"),
        ("addon -list all|installed", "список доступных и установленных аддонов"),
        ("addon install|toggle|remove NAME", "установить, включить/выключить или удалить аддон"),
        ("addon set NAME -list|SETTING VALUE", "просмотр и изменение настроек аддона"),
        ("alias add КОМАНДА АЛИАС", "создать постоянный алиас"),
        ("alias list", "показать алиасы"),
        ("alias remove АЛИАС", "удалить алиас"),
        ("gh get USER/REPO", "скачать репозиторий GitHub в /usr/git"),
        ("apt [КОМАНДА] [ПАКЕТ...]", "интерфейс пакетного менеджера (пока пакеты недоступны)"),
        ("update [-auto 1h|off]", "проверка и установка обновлений вручную или по интервалу"),
        ("changelog ВЕРСИЯ | cl list", "показать изменения или список версий"),
        ("ver, version", "информация о версии WinLux"),
        ("api", "запрос к API; api -save URL KEY MODEL -name сохраняет профиль"),
        ("api -ИМЯ ЗАПРОС", "запрос через сохранённый API-профиль"),
        ("py init [ПУТЬ]", "указать путь к Python на компьютере"),
        ("run ФАЙЛ.py [АРГУМЕНТЫ]", "запустить Python из /usr"),
        ("sudo run ФАЙЛ.py [АРГУМЕНТЫ]", "запустить Python из /sys"),
        ("rename-user ИМЯ", "переименовать пользователя"),
        ("whoami", "имя пользователя"),
        ("hostname", "имя компьютера"),
        ("uname [-a]", "информация о ядре"),
        ("date", "дата и время"),
        ("uptime", "время работы сессии"),
        ("free", "память (виртуальная)"),
        ("history", "история команд"),
        ("pwd", "текущая папка"),
        ("cd [ПУТЬ]", "перейти в папку (~, .., -)"),
        ("ls [-a] [-l] [ПУТЬ]", "список файлов"),
        ("tree [ПУТЬ]", "дерево папок"),
        ("clear, clr", "очистить экран"),
        ("net GET URL [BODY]", "HTTP GET-запрос и просмотр ответа сайта"),
        ("net POST URL BODY", "HTTP POST-запрос"),
        ("net status URL", "проверить HTTP-статус сайта"),
        ("curl [-I] URL", "HTTP-запрос (упрощённый curl)"),
        ("wget URL [ФАЙЛ]", "скачать файл в виртуальную файловую систему"),
        ("stat PATH", "информация о файле или папке"),
        ("du [PATH]", "размер папки или файла"),
        ("df", "сводка виртуальной файловой системы"),
        ("sort|uniq|rev|nl|tac FILE", "обработка строк файла"),
        ("basename|dirname PATH", "имя файла или родительская папка"),
        ("seq [START] END", "вывести последовательность чисел"),
        ("id|groups|which|type", "информация о пользователе и командах"),
        ("rs, restart, reload", "перезапустить WinLux"),
        ("q, quit, exit", "выйти из WinLux"),
    ]),
    ("Файлы и текст", [
        ("mkdir [-p] ПАПКА...", "создать папку"),
        ("rmdir ПАПКА...", "удалить пустую папку"),
        ("touch ФАЙЛ...", "создать файл или обновить время"),
        ("cat ФАЙЛ...", "показать содержимое"),
        ("edit ФАЙЛ", "полноэкранный редактор в стиле nano"),
        ("head [-n N] ФАЙЛ", "первые строки"),
        ("tail [-n N] ФАЙЛ", "последние строки"),
        ("wc ФАЙЛ...", "строки, слова, байты"),
        ("grep [-i] ТЕКСТ ФАЙЛ...", "поиск строки в файлах"),
        ("find [ПУТЬ] [-name МАСКА]", "поиск файлов"),
        ("echo ТЕКСТ", "вывести текст"),
        ("cp [-r] ОТКУДА КУДА", "копировать"),
        ("mv ОТКУДА КУДА", "переместить или переименовать"),
        ("rm [-r] [-f] ПУТЬ...", "удалить"),
        ("КОМАНДА > ФАЙЛ", "записать вывод в файл"),
        ("КОМАНДА >> ФАЙЛ", "дописать вывод в файл"),
    ]),
]


def tokenize(line: str) -> list[tuple[str, bool]]:
    """Split a line into (word, is_redirect) pairs, honouring quotes."""
    tokens, position = [], 0
    line = line.rstrip()
    while position < len(line):
        match = TOKEN.match(line, position)
        if not match:
            raise ValueError("незакрытая кавычка")
        operator, word = match.groups()
        if operator:
            tokens.append((operator, True))
        else:
            word = re.sub(r""""([^"]*)"|'([^']*)'""", lambda m: m[1] if m[1] is not None else m[2], word)
            tokens.append((word, False))
        position = match.end()
    return tokens


class VirtualTerminal:
    def __init__(self, project_dir: Path) -> None:
        self.username = USERNAME
        self.hostname = HOSTNAME
        self.cwd = "/home/user"
        self.fs = VirtualFileSystem(project_dir / ".env")
        self.settings_path = project_dir / ".env" / "settings.json"
        self.addons_dir = project_dir / "winlux" / "addons"
        self.addons_dir.mkdir(parents=True, exist_ok=True)
        self.addons_state_path = project_dir / ".env" / "addons.json"
        self.addons_state = self.load_addons_state()
        self.aliases_path = project_dir / ".env" / "aliases.json"
        self.aliases = self.load_aliases()
        self.python_executable: str | None = None
        self.load_settings()
        (self.fs.root / "usr").mkdir(parents=True, exist_ok=True)
        (self.fs.root / "sys").mkdir(parents=True, exist_ok=True)
        self.running = True
        self.restart_requested = False
        self.project_dir = project_dir
        self.started_at = time.monotonic()
        self.previous_cwd = HOME
        self.history: list[str] = []
        self.last_status = 0
        self.last_version_notice: str | None = None
        self.auto_update_seconds: int | None = None
        self.auto_update_stop = threading.Event()
        self.auto_update_thread: threading.Thread | None = None

    @contextmanager
    def loading(self, message: str):
        """Show a Braille spinner while a blocking operation is running."""
        if not getattr(sys.stdout, "isatty", lambda: False)():
            yield
            return

        frames = ("⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏")
        stop = threading.Event()

        def animate() -> None:
            index = 0
            while not stop.is_set():
                try:
                    sys.stdout.write(f"\r{CYAN}{frames[index % len(frames)]}{RESET} {message}")
                    sys.stdout.flush()
                except (OSError, UnicodeError):
                    return
                index += 1
                if stop.wait(0.09):
                    break

        worker = threading.Thread(target=animate, daemon=True)
        worker.start()
        try:
            yield
        finally:
            stop.set()
            worker.join()
            sys.stdout.write("\r\033[2K")
            sys.stdout.flush()

    @contextmanager
    def network_response(self, request: Request, timeout: int, message: str):
        """Keep the spinner visible until the response has been read."""
        with self.loading(message):
            try:
                response = urlopen(request, timeout=timeout)
            except HTTPError as error:
                response = error
            with response:
                yield response

    def clear_screen(self) -> None:
        """Clear the complete console screen buffer and reset the cursor."""
        if os.name == "nt":
            try:
                import ctypes
                from ctypes import wintypes

                class COORD(ctypes.Structure):
                    _fields_ = [("X", wintypes.SHORT), ("Y", wintypes.SHORT)]

                kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
                kernel32.GetStdHandle.argtypes = [wintypes.DWORD]
                kernel32.GetStdHandle.restype = wintypes.HANDLE
                handle = kernel32.GetStdHandle(wintypes.DWORD(-11 & 0xFFFFFFFF))
                if handle and handle != wintypes.HANDLE(-1).value:
                    info = ctypes.create_string_buffer(22)
                    kernel32.GetConsoleScreenBufferInfo.argtypes = [wintypes.HANDLE, ctypes.c_void_p]
                    kernel32.GetConsoleScreenBufferInfo.restype = wintypes.BOOL
                    if kernel32.GetConsoleScreenBufferInfo(handle, info):
                        # CONSOLE_SCREEN_BUFFER_INFO begins with the buffer width and height.
                        width = int.from_bytes(info.raw[0:2], "little")
                        height = int.from_bytes(info.raw[2:4], "little")
                        cells = width * height
                        written = wintypes.DWORD()
                        origin = COORD(0, 0)
                        kernel32.FillConsoleOutputCharacterW.argtypes = [
                            wintypes.HANDLE, wintypes.WCHAR, wintypes.DWORD,
                            COORD, ctypes.POINTER(wintypes.DWORD),
                        ]
                        kernel32.FillConsoleOutputAttribute.argtypes = [
                            wintypes.HANDLE, wintypes.WORD, wintypes.DWORD,
                            COORD, ctypes.POINTER(wintypes.DWORD),
                        ]
                        kernel32.SetConsoleCursorPosition.argtypes = [wintypes.HANDLE, COORD]
                        kernel32.FillConsoleOutputCharacterW(handle, " ", cells, origin, ctypes.byref(written))
                        kernel32.FillConsoleOutputAttribute(handle, 7, cells, origin, ctypes.byref(written))
                        kernel32.SetConsoleCursorPosition(handle, origin)
                        return
            except (AttributeError, OSError, ValueError):
                pass
        sys.stdout.write("\033[2J\033[3J\033[H")
        sys.stdout.flush()

    def prompt(self) -> str:
        shown = "~" if self.cwd == "/home/user" else self.cwd
        if self.cwd.startswith("/home/user/"):
            shown = "~" + self.cwd[len("/home/user"):]
        return f"{GREEN}{self.username}@{self.hostname}{RESET}:{BLUE}{shown}{RESET}$ "

    def help(self, params: list[str] = ()) -> None:
        topic = params[0] if params else "1"
        total = len(HELP_PAGES)
        if topic.isdigit():
            page = int(topic)
            if not 1 <= page <= total:
                raise ValueError(f"нет страницы {page}, есть 1-{total}")
            title, rows = HELP_PAGES[page - 1]
            print(f"{CYAN}WinLux {VERSION} - справка {page}/{total}: {title}{RESET}")
            for usage, text in rows:
                print(f"  {usage:<28} {text}")
            print(f"Другая страница: help {page % total + 1}")
            return
        for _, rows in HELP_PAGES:
            for usage, text in rows:
                if topic in usage.split()[0].rstrip(",") or usage.startswith(topic + " "):
                    print(f"{usage} - {text}")
                    return
        raise ValueError(f"нет справки по '{topic}'")

    def load_settings(self) -> None:
        """Load persistent user and Python settings from the WinLux data directory."""
        self.ascii_style = "standart"
        if not self.settings_path.exists():
            return
        try:
            settings = json.loads(self.settings_path.read_text(encoding="utf-8"))
            username = settings.get("username")
            python_executable = settings.get("python_executable")
            ascii_style = settings.get("ascii_style", "standart")
            auto_update_seconds = settings.get("auto_update_seconds")
            if isinstance(username, str) and re.fullmatch(r"[A-Za-z0-9_-]{1,32}", username):
                self.username = username
            if isinstance(python_executable, str) and python_executable:
                self.python_executable = python_executable
            self.ascii_style = ascii_style if ascii_style in ASCII_ARTS else "standart"
            if isinstance(auto_update_seconds, int) and 60 <= auto_update_seconds <= 31_536_000:
                self.auto_update_seconds = auto_update_seconds
        except (OSError, json.JSONDecodeError):
            print(f"{YELLOW}Предупреждение: настройки WinLux не удалось прочитать.{RESET}")

    def save_settings(self) -> None:
        settings = {"username": self.username, "python_executable": self.python_executable, "ascii_style": self.ascii_style,
                    "auto_update_seconds": self.auto_update_seconds}
        self.settings_path.parent.mkdir(parents=True, exist_ok=True)
        self.settings_path.write_text(json.dumps(settings, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    def load_addons_state(self) -> dict:
        if not self.addons_state_path.exists():
            return {}
        try:
            data = json.loads(self.addons_state_path.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {}
        except (OSError, json.JSONDecodeError):
            print(f"{YELLOW}Предупреждение: настройки аддонов не удалось прочитать.{RESET}")
            return {}

    def save_addons_state(self) -> None:
        self.addons_state_path.parent.mkdir(parents=True, exist_ok=True)
        self.addons_state_path.write_text(json.dumps(self.addons_state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    def load_aliases(self) -> dict[str, str]:
        if not self.aliases_path.exists():
            return {}
        try:
            data = json.loads(self.aliases_path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return {key: value for key, value in data.items()
                        if isinstance(key, str) and isinstance(value, str)}
        except (OSError, json.JSONDecodeError):
            print(f"{YELLOW}Предупреждение: алиасы не удалось прочитать.{RESET}")
        return {}

    def save_aliases(self) -> None:
        self.aliases_path.parent.mkdir(parents=True, exist_ok=True)
        self.aliases_path.write_text(json.dumps(self.aliases, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    def alias_command(self, params: list[str]) -> None:
        if not params or params == ["list"]:
            if not self.aliases:
                print("Алиасы не добавлены.")
                return
            for name, command in sorted(self.aliases.items()):
                print(f"alias {name}='{command}'")
            return
        if params[0] == "add":
            if len(params) != 3:
                raise ValueError('формат: alias add КОМАНДА АЛИАС (команду с аргументами указывайте в кавычках)')
            command, name = params[1], params[2]
            if not command.strip() or not name or any(ch.isspace() for ch in name):
                raise ValueError("команда и имя алиаса должны быть непустыми; имя алиаса — без пробелов")
            if name == "alias":
                raise ValueError("это имя зарезервировано")
            self.aliases[name] = command
            self.save_aliases()
            print(f"Алиас добавлен: {name} -> {command}")
            return
        if params[0] in ("remove", "del", "delete"):
            if len(params) != 2:
                raise ValueError("формат: alias remove АЛИАС")
            if self.aliases.pop(params[1], None) is None:
                raise ValueError(f"алиас '{params[1]}' не найден")
            self.save_aliases()
            print(f"Алиас удалён: {params[1]}")
            return
        raise ValueError("формат: alias add КОМАНДА АЛИАС | alias list | alias remove АЛИАС")

    def addon_module(self, name: str):
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,48}", name):
            raise ValueError("некорректное имя аддона")
        path = self.addons_dir / f"{name}.py"
        if not path.is_file():
            raise ValueError(f"аддон '{name}' не найден в winlux/addons/")
        spec = importlib.util.spec_from_file_location(f"winlux_addon_{name}", path)
        if spec is None or spec.loader is None:
            raise ValueError(f"не удалось загрузить аддон '{name}'")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    def addon_command(self, params: list[str]) -> None:
        if not params:
            raise ValueError("формат: addon -list all|installed")
        if params[0] == "-list":
            if len(params) != 2 or params[1] not in ("all", "installed"):
                raise ValueError("формат: addon -list all|installed")
            available = sorted(path.stem for path in self.addons_dir.glob("*.py") if path.is_file() and not path.name.startswith("_"))
            if params[1] == "all":
                for name in available:
                    state = self.addons_state.get(name, {})
                    status = "installed" if name in self.addons_state else "available"
                    print(f"{name} [{status}]")
            else:
                for name, state in sorted(self.addons_state.items()):
                    if isinstance(state, dict):
                        print(f"{name} [{'enabled' if state.get('enabled') else 'disabled'}]")
            return

        action = params[0]
        if action in ("install", "toggle", "remove"):
            if len(params) != 2:
                raise ValueError(f"формат: addon {action} NAME")
            name = params[1]
            self.addon_module(name)
            if action == "install":
                if name in self.addons_state:
                    raise ValueError(f"аддон '{name}' уже установлен")
                self.addons_state[name] = {"enabled": False, "settings": {}}
                self.save_addons_state()
                print(f"Аддон '{name}' установлен. Включите: addon toggle {name}")
            elif action == "toggle":
                if name not in self.addons_state:
                    raise ValueError(f"аддон '{name}' не установлен")
                self.addons_state[name]["enabled"] = not self.addons_state[name].get("enabled", False)
                self.save_addons_state()
                state = "включён" if self.addons_state[name]["enabled"] else "выключен"
                print(f"Аддон '{name}' {state}")
            else:
                if name not in self.addons_state:
                    raise ValueError(f"аддон '{name}' не установлен")
                del self.addons_state[name]
                self.save_addons_state()
                print(f"Аддон '{name}' удалён из WinLux")
            return

        if action == "set":
            if len(params) < 3:
                raise ValueError("формат: addon set NAME -list|SETTING VALUE")
            name = params[1]
            state = self.addons_state.get(name)
            if not isinstance(state, dict):
                raise ValueError(f"аддон '{name}' не установлен")
            module = self.addon_module(name)
            if params[2] == "-list":
                if len(params) != 3:
                    raise ValueError("формат: addon set NAME -list")
                for key, details in getattr(module, "SETTINGS", {}).items():
                    print(f"~ {key} - {details.get('description', '')}, example: {details.get('example', '')}")
                return
            if len(params) < 4:
                raise ValueError("укажите значение настройки")
            setter = getattr(module, "set_setting", None)
            if not callable(setter):
                raise ValueError(f"аддон '{name}' не поддерживает настройки")
            setter(state.setdefault("settings", {}), params[2], " ".join(params[3:]))
            self.save_addons_state()
            print(f"{name}: {params[2]} обновлено")

    def addon_overrides(self) -> dict:
        overrides = {}
        for name, state in self.addons_state.items():
            if not isinstance(state, dict) or not state.get("enabled"):
                continue
            module = self.addon_module(name)
            getter = getattr(module, "get_overrides", None)
            if callable(getter):
                result = getter(state.get("settings", {}))
                if isinstance(result, dict):
                    overrides.update(result)
        return overrides

    def py_init(self, path: str | None = None) -> None:
        """Configure the host Python executable used by the run command."""
        if path is None:
            path = input("Путь к python.exe: ").strip().strip('"')
        else:
            path = path.strip().strip('"')
        if not path:
            raise ValueError("путь к Python не указан")
        executable = Path(path).expanduser()
        if not executable.is_file():
            raise ValueError("файл Python не найден")
        try:
            result = subprocess.run([str(executable), "--version"], capture_output=True, text=True, timeout=10, check=False)
        except (OSError, subprocess.TimeoutExpired) as error:
            raise ValueError(f"не удалось проверить Python: {error}") from error
        if result.returncode != 0:
            raise ValueError("указанный файл не запустил Python")
        self.python_executable = str(executable.resolve())
        self.save_settings()
        print(f"Python настроен: {result.stdout.strip() or result.stderr.strip()}")

    def run_python(self, params: list[str], privileged: bool = False) -> None:
        """Run a script stored in the virtual filesystem, with a virtual cwd."""
        if not params:
            raise ValueError("формат: run ФАЙЛ.py [АРГУМЕНТЫ]")
        if not self.python_executable:
            raise ValueError("Python не настроен. Сначала выполните: py init")
        script = self.path(params[0])
        if not script.is_file():
            raise ValueError(f"{params[0]}: Python-файл не найден")
        root = self.fs.root.resolve()
        script = script.resolve()
        if script == root or root not in script.parents:
            raise ValueError("скрипт должен находиться внутри .env/root")
        workdir = root / ("sys" if privileged else "usr")
        workdir.mkdir(parents=True, exist_ok=True)
        try:
            subprocess.run([self.python_executable, str(script), *params[1:]], cwd=str(workdir), check=False)
        except OSError as error:
            raise ValueError(f"не удалось запустить Python: {error}") from error

    def uptime(self) -> str:
        elapsed = int(time.monotonic() - self.started_at)
        hours, remainder = divmod(elapsed, 3600)
        minutes, seconds = divmod(remainder, 60)
        return f"{hours}h {minutes}m {seconds}s"

    def prefetch(self, params: list[str] | None = None) -> None:
        params = params or []
        if params == ["-list", "ascii"]:
            for name, art in ASCII_ARTS.items():
                print(f"{CYAN}{name}{RESET}")
                print(art)
            return
        if params[:2] == ["-set", "ascii"]:
            if len(params) == 2:
                print("Доступные ASCII: " + ", ".join(ASCII_NAMES))
                selected = input("Название ASCII: ").strip().lower()
            elif len(params) == 3:
                selected = params[2].lower()
            else:
                raise ValueError("формат: prefetch -set ascii [НАЗВАНИЕ]")
            if selected == "standard":
                selected = "standart"
            if selected not in ASCII_ARTS:
                raise ValueError("неизвестный ASCII. Список: " + ", ".join(ASCII_NAMES))
            self.ascii_style = selected
            self.save_settings()
            print(f"ASCII установлен: {selected}")
            return
        if params:
            raise ValueError("формат: prefetch [-list ascii | -set ascii [НАЗВАНИЕ]]")
        overrides = self.addon_overrides()
        ram_total = overrides.get("ram_total_mib", RAM_TOTAL_MIB)
        gpu_model = overrides.get("gpu_model", GPU)
        gpu_vram = overrides.get("gpu_vram_mib")
        logo = [CYAN + line + RESET for line in ASCII_ARTS[self.ascii_style].splitlines()]
        info = [
            f"{RED}{self.username}@{self.hostname}{RESET}",
            "-" * len(f"{self.username}@{self.hostname}"),
            f"{RED}OS:{RESET}          {DISTRO} {VERSION}",
            f"{RED}Kernel:{RESET}      {KERNEL}",
            f"{RED}Uptime:{RESET}      {self.uptime()}",
            f"{RED}Packages:{RESET}    {PACKAGES} (virtual)",
            f"{RED}Shell:{RESET}       {SHELL}",
            f"{RED}Resolution:{RESET}  {RESOLUTION} (virtual)",
            f"{RED}DE:{RESET}          WinLux Desktop",
            f"{RED}WM:{RESET}          WinLux WM",
            f"{RED}Theme:{RESET}       {THEME}",
            f"{RED}CPU:{RESET}         {CPU}",
            f"{RED}GPU:{RESET}         {gpu_model}" + (f" ({gpu_vram / 1024:g}GiB VRAM)" if gpu_vram else ""),
            f"{RED}RAM:{RESET}         {min(RAM_USED_MIB, ram_total)}MiB / {ram_total}MiB (virtual)",
        ]
        palette = (RED, GREEN, YELLOW, BLUE, MAGENTA, CYAN, WHITE)
        info += ["", "".join(c.replace("[1;3", "[4") + "   " for c in palette) + RESET]
        width = max(len(ANSI.sub("", row)) for row in logo) + 3
        needed = width + max(len(ANSI.sub("", row)) for row in info)
        print()
        if shutil.get_terminal_size().columns < needed:
            print("\n".join(logo + [""] + info))
        else:
            for index in range(max(len(logo), len(info))):
                left = logo[index] if index < len(logo) else ""
                right = info[index] if index < len(info) else ""
                print(left + " " * (width - len(ANSI.sub("", left))) + right)
        print()
    def path(self, name: str) -> Path:
        if name == "~" or name.startswith("~/"):
            name = HOME + name[1:]
        return self.fs.resolve(name, self.cwd)

    def read(self, name: str) -> str:
        target = self.path(name)
        if target.is_dir():
            raise ValueError(f"{name}: это папка")
        if not target.exists():
            raise ValueError(f"{name}: нет такого файла")
        return target.read_text(encoding="utf-8", errors="replace")

    def edit_file(self, name: str) -> None:
        """Open a small nano-style full-screen editor for a virtual file."""
        target = self.path(name)
        if target.exists() and target.is_dir():
            raise ValueError(f"{name}: это папка")
        try:
            content = target.read_text(encoding="utf-8") if target.exists() else ""
        except UnicodeDecodeError as error:
            raise ValueError("файл не является UTF-8 текстом") from error

        lines = content.splitlines()
        if not lines:
            lines = [""]
        row = column = scroll = 0
        changed = False
        message = "Ctrl+O сохранить | Ctrl+X выход | Ctrl+G помощь"
        clipboard = ""

        def read_key() -> str:
            if os.name == "nt":
                import msvcrt
                key = msvcrt.getwch()
                if key in ("\x00", "\xe0"):
                    special = msvcrt.getwch()
                    return {
                        "H": "UP", "P": "DOWN", "K": "LEFT", "M": "RIGHT",
                        "G": "HOME", "O": "END", "I": "PGUP", "Q": "PGDN",
                        "S": "DELETE",
                    }.get(special, "")
                return key
            import termios
            import tty
            fd = sys.stdin.fileno()
            previous = termios.tcgetattr(fd)
            try:
                tty.setraw(fd)
                key = sys.stdin.read(1)
                if key == "\x1b":
                    following = sys.stdin.read(1)
                    if following == "[":
                        code = sys.stdin.read(1)
                        if code in ("1", "4", "5", "6"):
                            tail = sys.stdin.read(1)
                            code += tail
                        return {
                            "A": "UP", "B": "DOWN", "C": "RIGHT", "D": "LEFT",
                            "H": "HOME", "F": "END", "1~": "HOME", "4~": "END",
                            "5~": "PGUP", "6~": "PGDN", "3~": "DELETE",
                        }.get(code, "")
                    return ""
                return key
            finally:
                termios.tcsetattr(fd, termios.TCSADRAIN, previous)

        def save() -> None:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text("\n".join(lines) + "\n", encoding="utf-8")

        def draw() -> None:
            nonlocal scroll
            width, height = shutil.get_terminal_size((80, 24))
            # Reserve rows for the title, footer and status so drawing never scrolls the terminal.
            body_height = max(1, height - 3)
            if row < scroll:
                scroll = row
            elif row >= scroll + body_height:
                scroll = row - body_height + 1
            output = ["\033[H\033[2J"]
            title = f" WinLux nano — {self.fs.virtual_path(target)} "
            output.append("\033[7m" + title[:width].ljust(width) + "\033[0m\n")
            for index in range(scroll, scroll + body_height):
                if index < len(lines):
                    text_line = lines[index]
                    number = f"{index + 1:>4} "
                    available = max(0, width - len(number))
                    horizontal = max(0, column - max(0, available - 1)) if index == row else 0
                    visible = text_line[horizontal:horizontal + available]
                    output.append(number + visible.ljust(available))
                else:
                    output.append("~".ljust(width))
                output.append("\n")
            footer = "^G Help  ^O Write Out  ^X Exit"
            output.append("\033[7m" + footer[:width].ljust(width) + "\033[0m")
            status = message + ("  [Modified]" if changed else "")
            output.append("\n" + status[:width])
            # The line-number prefix is exactly five columns ("   1 ").
            # Keep the cursor aligned with the text viewport when horizontally scrolled.
            available = max(1, width - 5)
            horizontal = max(0, column - (available - 1))
            screen_row = min(height, max(2, row - scroll + 2))
            screen_col = min(width, max(6, 6 + column - horizontal))
            output.append(f"\033[{screen_row};{screen_col}H")
            sys.stdout.write("".join(output))
            sys.stdout.flush()

        def confirm_save() -> bool:
            nonlocal message
            save()
            message = f"Сохранено: {self.fs.virtual_path(target)}"
            return True

        # Use a visible blinking vertical-bar cursor in the editor.
        sys.stdout.write("\033[5 q\033[?25h")
        sys.stdout.flush()
        try:
            while True:
                draw()
                key = read_key()
                if key in ("\x18",):  # Ctrl+X
                    if changed:
                        message = "Сохранить изменения? Y — да, N — нет, любая другая клавиша — отмена выхода"
                        draw()
                        answer = read_key()
                        if answer in ("y", "Y"):
                            confirm_save()
                            changed = False
                        elif answer not in ("n", "N"):
                            continue
                    break
                if key == "\x0f":  # Ctrl+O
                    confirm_save()
                    changed = False
                elif key == "\x07":  # Ctrl+G
                    message = "Стрелки — движение | Enter — новая строка | Backspace/Delete — удалить | Ctrl+O — сохранить | Ctrl+X — выход"
                elif key == "\x0b":  # Ctrl+K
                    clipboard = lines.pop(row)
                    if not lines:
                        lines = [""]
                    row = min(row, len(lines) - 1)
                    column = min(column, len(lines[row]))
                    changed = True
                    message = "Строка вырезана (Ctrl+U — вставить)"
                elif key == "\x15":  # Ctrl+U
                    lines.insert(row, clipboard)
                    changed = True
                    message = "Строка вставлена"
                elif key == "UP":
                    row = max(0, row - 1)
                    column = min(column, len(lines[row]))
                elif key == "DOWN":
                    row = min(len(lines) - 1, row + 1)
                    column = min(column, len(lines[row]))
                elif key == "LEFT":
                    if column:
                        column -= 1
                    elif row:
                        row -= 1
                        column = len(lines[row])
                elif key == "RIGHT":
                    if column < len(lines[row]):
                        column += 1
                    elif row < len(lines) - 1:
                        row += 1
                        column = 0
                elif key == "HOME" or key == "\x01":
                    column = 0
                elif key == "END" or key == "\x05":
                    column = len(lines[row])
                elif key == "PGUP":
                    row = max(0, row - max(1, shutil.get_terminal_size((80, 24)).lines - 3))
                    column = min(column, len(lines[row]))
                elif key == "PGDN":
                    row = min(len(lines) - 1, row + max(1, shutil.get_terminal_size((80, 24)).lines - 3))
                    column = min(column, len(lines[row]))
                elif key in ("\r", "\n"):
                    remainder = lines[row][column:]
                    lines[row] = lines[row][:column]
                    lines.insert(row + 1, remainder)
                    row += 1
                    column = 0
                    changed = True
                elif key in ("\x08", "\x7f"):
                    if column:
                        lines[row] = lines[row][:column - 1] + lines[row][column:]
                        column -= 1
                        changed = True
                    elif row:
                        column = len(lines[row - 1])
                        lines[row - 1] += lines.pop(row)
                        row -= 1
                        changed = True
                elif key == "DELETE":
                    if column < len(lines[row]):
                        lines[row] = lines[row][:column] + lines[row][column + 1:]
                        changed = True
                    elif row < len(lines) - 1:
                        lines[row] += lines.pop(row + 1)
                        changed = True
                elif key == "\x04":  # Ctrl+D
                    if len(lines) > 1 or lines[0]:
                        lines.pop(row)
                        if not lines:
                            lines = [""]
                        row = min(row, len(lines) - 1)
                        column = min(column, len(lines[row]))
                        changed = True
                elif key.isprintable() and key not in ("\x1b",):
                    lines[row] = lines[row][:column] + key + lines[row][column:]
                    column += len(key)
                    changed = True
        finally:
            sys.stdout.write("\033[0 q\033[?25h")
            self.clear_screen()
            sys.stdout.flush()
        print(f"Файл сохранён: {self.fs.virtual_path(target)}" if not changed and target.exists() else "Редактор закрыт.")
    def protect(self, target: Path, name: str) -> None:
        """Refuse to remove or move the root, or the folder we are standing in."""
        current = self.path(self.cwd)
        if target in (self.fs.root, current) or target in current.parents:
            raise ValueError(f"{name}: нельзя удалить или переместить корень или текущую папку")

    def walk(self, folder: Path):
        for item in sorted(folder.iterdir()):
            yield item
            if item.is_dir() and not item.is_symlink():
                yield from self.walk(item)

    def execute(self, line: str) -> None:
        command = "winsh"
        try:
            tokens = tokenize(line)
            if not tokens:
                return
            self.history.append("api [данные скрыты]" if tokens[0][0] == "api" else line.strip())
            self.check_remote_version()
            redirect = None
            operators = [i for i, (_, is_op) in enumerate(tokens) if is_op]
            if operators:
                i = operators[0]
                if i == 0 or i != len(tokens) - 2 or tokens[-1][1]:
                    raise ValueError("формат: КОМАНДА > ФАЙЛ")
                redirect = (self.path(tokens[-1][0]), "a" if tokens[i][0] == ">>" else "w")
                tokens = tokens[:i]
            command, *params = [word for word, _ in tokens]
            for _ in range(10):
                if command not in self.aliases:
                    break
                expanded = tokenize(self.aliases[command])
                if not expanded or any(is_redirect for _, is_redirect in expanded):
                    raise ValueError(f"некорректная команда в алиасе '{command}'")
                command, *preset_params = [word for word, _ in expanded]
                params = preset_params + params
            else:
                raise ValueError("обнаружена циклическая цепочка алиасов")
            if not redirect:
                self.dispatch(command, params)
                return
            buffer = io.StringIO()
            with redirect_stdout(buffer):
                self.dispatch(command, params)
            with redirect[0].open(redirect[1], encoding="utf-8") as file:
                file.write(ANSI.sub("", buffer.getvalue()))
        except OSError as error:
            # error.strerror omits the real host path
            print(f"{command}: {error.strerror or error}")
        except ValueError as error:
            print(f"{command}: {error}")


    def check_remote_version(self) -> None:
        """Check GitHub for a newer version before dispatching each command."""
        owner, name = "k3razz", "WinLux"
        url = (
            f"https://raw.githubusercontent.com/{owner}/{name}/main/version.txt"
            f"?t={time.time_ns()}"
        )
        request = Request(url, headers={"User-Agent": "WinLux-version-check"})
        try:
            with urlopen(request, timeout=3) as response:
                remote = response.read(128).decode("utf-8").strip()
            if not re.fullmatch(r"\d+(?:\.\d+)*", remote):
                return

            def parts(value: str) -> tuple[int, ...]:
                return tuple(int(part) for part in value.split("."))

            current_parts, remote_parts = parts(VERSION), parts(remote)
            width = max(len(current_parts), len(remote_parts))
            if remote_parts + (0,) * (width - len(remote_parts)) <= current_parts + (0,) * (width - len(current_parts)):
                self.last_version_notice = None
                return
            if self.last_version_notice != remote:
                print(f"{YELLOW}Доступна новая версия WinLux: {VERSION} -> {remote}. Введите update для установки.{RESET}")
                self.last_version_notice = remote
        except (HTTPError, URLError, OSError, UnicodeError, ValueError):
            # Version checks must never prevent local commands from running.
            return

    def changelog(self, params: list[str]) -> None:
        """Display release notes for a requested version from CHANGELOG.md."""
        if params == ["list"]:
            path = self.project_dir / "CHANGELOG.md"
            if not path.is_file():
                print("CHANGELOG.md не найден.")
                return
            versions = re.findall(r"^##\s+v?([0-9]+(?:\.[0-9]+)*)", path.read_text(encoding="utf-8"), re.MULTILINE | re.IGNORECASE)
            if not versions:
                print("Список версий пуст.")
                return
            print("Доступные версии WinLux:")
            for version in versions:
                print(f"  {version}")
            return
        if len(params) != 1:
            raise ValueError("формат: changelog ВЕРСИЯ | changelog list")
        requested = params[0].removeprefix("v")
        if not re.fullmatch(r"\d+(?:\.\d+)*", requested):
            raise ValueError("укажите версию в формате 0.2.6")
        path = self.project_dir / "CHANGELOG.md"
        if not path.is_file():
            print("CHANGELOG.md не найден.")
            return
        content = path.read_text(encoding="utf-8")
        heading = re.compile(r"^##\s+v?" + re.escape(requested) + r"(?:\s|$)", re.IGNORECASE)
        lines = content.splitlines()
        start = next((i for i, line in enumerate(lines) if heading.match(line)), None)
        if start is None:
            print(f"Для версии {requested} changelog не найден.")
            return
        end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
        print("\n".join(lines[start:end]).strip())


    def version_info(self, params: list[str]) -> None:
        """Display the WinLux logo and build information."""
        if params:
            raise ValueError("формат: ver")
        logo = [CYAN + line + RESET for line in ASCII_ARTS[self.ascii_style].splitlines()]
        info = [
            f"{WHITE}WinLux{RESET}",
            f"{RED}OS version:{RESET}  {DISTRO} {VERSION}",
            f"{RED}Kernel:{RESET}      {KERNEL}",
            f"{RED}Update date:{RESET} {UPDATE_DATE}",
        ]
        width = max(len(ANSI.sub("", line)) for line in logo) + 3
        if shutil.get_terminal_size().columns < width + max(len(ANSI.sub("", line)) for line in info):
            print("\n".join(logo))
            for line in info:
                print(line)
            return
        for index in range(max(len(logo), len(info))):
            left = logo[index] if index < len(logo) else ""
            right = info[index] if index < len(info) else ""
            print(left + " " * (width - len(ANSI.sub("", left))) + right)

    def configure_auto_update(self, params: list[str]) -> None:
        """Enable or disable periodic update checks and automatic installation."""
        if params == ["-auto", "off"]:
            self.auto_update_seconds = None
            self.auto_update_stop.set()
            if self.auto_update_thread is not None:
                self.auto_update_thread.join(timeout=1)
            self.auto_update_thread = None
            self.save_settings()
            print("Автообновление выключено.")
            return
        if len(params) != 2 or params[0] != "-auto":
            raise ValueError("формат: update [-auto ЧИСЛОs|m|h|d|off]")
        match = re.fullmatch(r"([1-9][0-9]*)(s|m|h|d)", params[1].lower())
        if not match:
            raise ValueError("интервал укажите, например: 30m, 1h, 12h или 1d; выключить: update -auto off")
        amount, unit = int(match.group(1)), match.group(2)
        seconds = amount * {"s": 1, "m": 60, "h": 3600, "d": 86400}[unit]
        if seconds < 60 or seconds > 31_536_000:
            raise ValueError("интервал должен быть от 1 минуты до 365 дней")
        self.auto_update_seconds = seconds
        self.save_settings()
        self.start_auto_update()
        print(f"Автообновление включено: проверка и установка каждые {params[1]} (пока WinLux запущен).")

    def auto_update_loop(self) -> None:
        """Periodically check and install updates while the terminal is running."""
        while not self.auto_update_stop.wait(self.auto_update_seconds or 3600):
            try:
                print(f"\n{CYAN}Автообновление: проверка GitHub...{RESET}")
                self.update([])
            except (OSError, ValueError) as error:
                print(f"{YELLOW}Автообновление: {error}{RESET}")

    def start_auto_update(self) -> None:
        if self.auto_update_seconds is None or self.auto_update_thread is not None:
            return
        self.auto_update_stop.clear()
        self.auto_update_thread = threading.Thread(target=self.auto_update_loop, daemon=True)
        self.auto_update_thread.start()

    def update(self, params: list[str]) -> None:
        """Check version.txt and install a newer public GitHub version."""
        if params:
            raise ValueError("формат: update [-auto ИНТЕРВАЛ|off]")

        owner, name = "k3razz", "WinLux"
        try:
            version_request = Request(
                f"https://raw.githubusercontent.com/{owner}/{name}/main/version.txt?t={time.time_ns()}",
                headers={"User-Agent": "WinLux-updater", "Cache-Control": "no-cache"},
            )
            with self.loading("Проверка обновления"):
                with urlopen(version_request, timeout=20) as response:
                    remote_version = response.read(128).decode("utf-8").strip()

            def parse_version(value: str) -> tuple[int, ...]:
                if not re.fullmatch(r"\d+(?:\.\d+)*", value):
                    raise ValueError(f"некорректный формат версии: {value!r}")
                return tuple(int(part) for part in value.split("."))

            remote_parts = parse_version(remote_version)
            current_parts = parse_version(VERSION)
            width = max(len(remote_parts), len(current_parts))
            if remote_parts + (0,) * (width - len(remote_parts)) <= current_parts + (0,) * (width - len(current_parts)):
                print(f"WinLux {VERSION}: обновление не требуется (последняя версия {remote_version}).")
                return

            print(f"Доступно обновление: {VERSION} -> {remote_version}")
            archive_url = f"https://codeload.github.com/{owner}/{name}/zip/refs/heads/main"
            archive_request = Request(archive_url, headers={"User-Agent": "WinLux-updater"})
            with self.loading("Скачивание обновления"):
                with urlopen(archive_request, timeout=60) as response:
                    archive_data = response.read(100 * 1024 * 1024 + 1)
            if len(archive_data) > 100 * 1024 * 1024:
                raise ValueError("архив обновления больше 100 MiB")

            with tempfile.TemporaryDirectory(prefix="winlux-update-", dir=str(self.project_dir.parent)) as temp_name:
                staging = Path(temp_name)
                with zipfile.ZipFile(io.BytesIO(archive_data)) as archive:
                    entries = archive.infolist()
                    if len(entries) > 5000:
                        raise ValueError("в архиве больше 5000 элементов")
                    files = [item for item in entries if not item.is_dir()]
                    if sum(item.file_size for item in files) > 250 * 1024 * 1024:
                        raise ValueError("распакованный архив больше 250 MiB")

                    roots = {PurePosixPath(item.filename).parts[0] for item in entries if PurePosixPath(item.filename).parts}
                    if len(roots) != 1:
                        raise ValueError("неожиданная структура архива GitHub")
                    extracted = staging / "source"
                    extracted.mkdir()
                    for item in entries:
                        archive_path = PurePosixPath(item.filename)
                        if archive_path.is_absolute() or ".." in archive_path.parts or "\\" in item.filename or ":" in item.filename:
                            raise ValueError("архив содержит небезопасный путь")
                        if len(archive_path.parts) < 2:
                            continue
                        relative = Path(*archive_path.parts[1:])
                        if relative.parts[0] in {".env", ".git", "__pycache__"} or relative.suffix == ".pyc":
                            continue
                        mode = (item.external_attr >> 16) & 0o170000
                        if mode == 0o120000:
                            continue
                        target = extracted / relative
                        if item.is_dir():
                            target.mkdir(parents=True, exist_ok=True)
                            continue
                        target.parent.mkdir(parents=True, exist_ok=True)
                        with archive.open(item) as source, target.open("wb") as output:
                            shutil.copyfileobj(source, output)

                staged_version = extracted / "version.txt"
                if not staged_version.is_file() or staged_version.read_text(encoding="utf-8").strip() != remote_version:
                    raise ValueError("версия в архиве не совпадает с version.txt")

                for source in extracted.rglob("*"):
                    if source.is_dir():
                        continue
                    relative = source.relative_to(extracted)
                    destination = self.project_dir / relative
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(source, destination)

            print(f"Обновление до WinLux {remote_version} установлено.")
            print("Перезапустите WinLux, чтобы загрузить новую версию.")
        except HTTPError as error:
            if error.code == 404:
                raise ValueError("version.txt не найден или репозиторий недоступен") from error
            raise ValueError(f"GitHub вернул HTTP {error.code}") from error
        except URLError as error:
            raise ValueError(f"не удалось подключиться к GitHub: {error.reason}") from error
        except zipfile.BadZipFile as error:
            raise ValueError("GitHub вернул повреждённый ZIP-архив") from error
        except (OSError, UnicodeError) as error:
            raise ValueError(f"ошибка установки обновления: {error}") from error

    def gh_get(self, repository: str) -> None:
        """Download a public GitHub repository into the virtual filesystem."""
        parts = repository.split("/")
        if len(parts) != 2 or any(
            not part or part in (".", "..") or not re.fullmatch(r"[A-Za-z0-9_.-]+", part)
            for part in parts
        ):
            raise ValueError("формат: gh get USER/REPO")

        owner, name = parts
        request = Request(
            f"https://api.github.com/repos/{owner}/{name}",
            headers={"Accept": "application/vnd.github+json", "User-Agent": "WinLux-terminal"},
        )
        try:
            with self.loading("Загрузка GitHub"):
                with urlopen(request, timeout=20) as response:
                    metadata = json.loads(response.read().decode("utf-8"))
            branch = metadata.get("default_branch")
            if not branch:
                raise ValueError("у репозитория не найдена основная ветка")

            archive_url = (
                f"https://codeload.github.com/{owner}/{name}/zip/refs/heads/"
                f"{quote(branch, safe='')}"
            )
            archive_request = Request(archive_url, headers={"User-Agent": "WinLux-terminal"})
            with self.loading("Скачивание репозитория"):
                with urlopen(archive_request, timeout=60) as response:
                    archive_data = response.read(100 * 1024 * 1024 + 1)
            if len(archive_data) > 100 * 1024 * 1024:
                raise ValueError("архив больше допустимых 100 MiB")

            destination = self.path(f"/home/user/git/{owner}/{name}")
            if destination.exists():
                raise ValueError(f"/home/user/git/{owner}/{name}: папка уже существует")

            written = 0
            with zipfile.ZipFile(io.BytesIO(archive_data)) as archive:
                entries = archive.infolist()
                if len(entries) > 5000:
                    raise ValueError("в архиве больше 5000 элементов")
                files = [item for item in entries if not item.is_dir()]
                if sum(item.file_size for item in files) > 250 * 1024 * 1024:
                    raise ValueError("распакованный архив больше допустимых 250 MiB")

                destination.mkdir(parents=True, exist_ok=False)
                for item in entries:
                    archive_path = PurePosixPath(item.filename)
                    if archive_path.is_absolute() or ".." in archive_path.parts or "\\" in item.filename or ":" in item.filename:
                        raise ValueError("архив содержит небезопасный путь")
                    if len(archive_path.parts) < 2:
                        continue
                    relative = archive_path.parts[1:]
                    mode = (item.external_attr >> 16) & 0o170000
                    if mode == 0o120000:
                        continue
                    target = destination.joinpath(*relative).resolve()
                    if target != destination and destination not in target.parents:
                        raise ValueError("архив содержит путь за пределами репозитория")
                    if item.is_dir():
                        target.mkdir(parents=True, exist_ok=True)
                        continue
                    target.parent.mkdir(parents=True, exist_ok=True)
                    with archive.open(item) as source, target.open("wb") as output:
                        shutil.copyfileobj(source, output)
                    written += 1

            print(f"Клонирован {owner}/{name}")
            print(f"Файлов: {written}")
            print(f"Путь: /home/user/git/{owner}/{name}")
        except HTTPError as error:
            if error.code == 404:
                raise ValueError("репозиторий не найден или недоступен (нужен публичный)") from error
            raise ValueError(f"GitHub вернул HTTP {error.code}") from error
        except URLError as error:
            raise ValueError(f"не удалось подключиться к GitHub: {error.reason}") from error
        except zipfile.BadZipFile as error:
            raise ValueError("GitHub вернул повреждённый ZIP-архив") from error

    def api_request(self, params: list[str]) -> None:
        """Send a chat-completions request or use a saved API profile."""
        profiles_path = self.project_dir / ".env" / "api_profiles.json"

        def normalize_url(value: str) -> str:
            value = value.strip()
            if not re.match(r"^https?://", value, re.I):
                raise ValueError("нужна полная ссылка API с http:// или https://")
            if not value.lower().endswith("/chat/completions"):
                value = value.rstrip("/") + "/chat/completions"
            return value

        def load_profiles() -> dict:
            if not profiles_path.exists():
                return {}
            try:
                data = json.loads(profiles_path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as error:
                raise ValueError(f"не удалось прочитать API-профили: {error}") from error
            if not isinstance(data, dict):
                raise ValueError("файл API-профилей имеет неверный формат")
            return data

        if params and params[0] == "-save":
            if len(params) != 5 or params[4] != "-name":
                raise ValueError("формат: api -save URL KEY MODEL -name")
            url = normalize_url(params[1])
            api_key, model = params[2], params[3]
            if not api_key or not model:
                raise ValueError("API-ключ и модель не могут быть пустыми")
            name = input("Имя профиля: ").strip()
            if not re.fullmatch(r"[A-Za-z0-9_-]{1,32}", name):
                raise ValueError("имя профиля: 1-32 символа (A-Z, a-z, 0-9, _ и -)")
            profiles = load_profiles()
            profiles[name] = {"url": url, "key": api_key, "model": model}
            profiles_path.parent.mkdir(parents=True, exist_ok=True)
            profiles_path.write_text(json.dumps(profiles, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            print(f"API-профиль '{name}' сохранён.")
            return

        if params and params[0].startswith("-"):
            if len(params) < 2:
                raise ValueError("формат: api -ИМЯ ЗАПРОС")
            name = params[0][1:]
            if not re.fullmatch(r"[A-Za-z0-9_-]{1,32}", name):
                raise ValueError("некорректное имя API-профиля")
            profile = load_profiles().get(name)
            if not isinstance(profile, dict):
                raise ValueError(f"API-профиль '{name}' не найден")
            url = normalize_url(str(profile.get("url", "")))
            api_key = str(profile.get("key", ""))
            model = str(profile.get("model", ""))
            prompt = " ".join(params[1:]).strip()
            if not api_key or not model or not prompt:
                raise ValueError("в профиле отсутствуют данные или запрос пуст")
        else:
            if params:
                raise ValueError("формат: api | api -save URL KEY MODEL -name | api -ИМЯ ЗАПРОС")
            print("OpenAI-совместимый API (Groq, OpenAI и другие)")
            url = normalize_url(input("API URL: "))
            api_key = input("API key: ").strip()
            if not api_key:
                raise ValueError("API-ключ не может быть пустым")
            model = input("Модель: ").strip()
            if not model:
                raise ValueError("название модели не может быть пустым")
            prompt = input("Запрос: ").strip()
            if not prompt:
                raise ValueError("запрос не может быть пустым")

        payload = json.dumps({
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
        }, ensure_ascii=False).encode("utf-8")
        request = Request(
            url,
            data=payload,
            method="POST",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
                "Accept": "application/json",
                "User-Agent": f"WinLux/{VERSION}",
            },
        )
        try:
            with self.network_response(request, 60, "AI думает") as response:
                raw = response.read(1024 * 1024 + 1)
                if len(raw) > 1024 * 1024:
                    raise ValueError("ответ API превышает 1 MiB")
                charset = response.headers.get_content_charset() or "utf-8"
                body = raw.decode(charset, errors="replace")
                try:
                    result = json.loads(body)
                except json.JSONDecodeError:
                    raise ValueError(f"API вернул не JSON (HTTP {response.status}):\n{body[:2000]}")
                if response.status >= 400:
                    message = result.get("error", result) if isinstance(result, dict) else result
                    raise ValueError(f"API HTTP {response.status}: {json.dumps(message, ensure_ascii=False)[:2000]}")
                try:
                    answer = result["choices"][0]["message"]["content"]
                except (KeyError, IndexError, TypeError):
                    print("Ответ API:")
                    print(json.dumps(result, ensure_ascii=False, indent=2)[:8000])
                    return
                if isinstance(answer, str):
                    print("\n" + answer)
                elif isinstance(answer, list):
                    for part in answer:
                        if isinstance(part, dict) and isinstance(part.get("text"), str):
                            print(part["text"])
                        else:
                            print(json.dumps(part, ensure_ascii=False))
                else:
                    print(json.dumps(answer, ensure_ascii=False, indent=2))
        except (TimeoutError, OSError) as error:
            raise ValueError(f"не удалось выполнить запрос: {error}") from error
    def net_request(self, params: list[str]) -> None:
        if len(params) < 2:
            raise ValueError("формат: net GET|POST|status URL [BODY]")
        method = params[0].upper()
        raw_output = method == "GET" and "--raw" in params
        if raw_output:
            params = [item for item in params if item != "--raw"]
        url = params[1]
        if not re.match(r"^https?://", url, re.I):
            raise ValueError("нужна полная ссылка, начинающаяся с http:// или https://")
        if method not in ("GET", "POST", "STATUS", "HEAD"):
            raise ValueError("доступны методы GET, POST и status")
        data = None
        if method == "POST":
            if len(params) < 3:
                raise ValueError("формат: net POST URL BODY")
            data = " ".join(params[2:]).encode("utf-8")
        request_method = "HEAD" if method in ("STATUS", "HEAD") else method
        request = Request(
            url,
            data=data,
            method=request_method,
            headers={"User-Agent": "WinLux/0.2", "Accept": "*/*",
                     "Content-Type": "text/plain; charset=utf-8"},
        )
        try:
            with self.network_response(request, 15, "HTTP-запрос") as response:
                status = response.status
                print(f"HTTP {status} {getattr(response, 'reason', '')}")
                print(f"URL: {response.geturl()}")
                print(f"Content-Type: {response.headers.get('Content-Type', 'не указан')}")
                print(f"Content-Length: {response.headers.get('Content-Length', 'не указан')}")
                if request_method == "HEAD":
                    return
                raw = response.read(1024 * 1024 + 1)
                truncated = len(raw) > 1024 * 1024
                raw = raw[:1024 * 1024]
                content_type = response.headers.get("Content-Type", "").lower()
                if request_method == "GET" and not raw_output and any(
                    kind in content_type for kind in ("text/html", "text/css", "javascript")
                ):
                    print("Тело ответа скрыто: HTML/CSS/JavaScript.")
                    print("Для просмотра исходного ответа добавьте --raw.")
                    return
                charset = response.headers.get_content_charset() or "utf-8"
                body = raw.decode(charset, errors="replace")
                if body:
                    print("\n--- response body ---")
                    print(body)
                if truncated:
                    print("\n[ответ обрезан: показан первый 1 MiB]")
        except (TimeoutError, OSError) as error:
            raise ValueError(f"не удалось выполнить запрос: {error}") from error

    def wget_download(self, params: list[str]) -> None:
        if not 1 <= len(params) <= 2:
            raise ValueError("формат: wget URL [ФАЙЛ]")
        url = params[0]
        if not re.match(r"^https?://", url, re.I):
            raise ValueError("нужна ссылка http:// или https://")
        request = Request(url, headers={"User-Agent": "WinLux/0.2"})
        try:
            with self.network_response(request, 20, "Скачивание файла") as response:
                if response.status < 200 or response.status >= 300:
                    raise ValueError(f"сервер вернул HTTP {response.status}")
                data = response.read(10 * 1024 * 1024 + 1)
                if len(data) > 10 * 1024 * 1024:
                    raise ValueError("файл больше допустимых 10 MiB")
                filename = params[1] if len(params) == 2 else PurePosixPath(url.split("?", 1)[0].rstrip("/")).name
                if not filename:
                    filename = "download.bin"
                target = self.path(filename)
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
                print(f"Скачано {len(data)} байт: {self.fs.virtual_path(target)}")
        except URLError as error:
            raise ValueError(f"ошибка подключения: {error.reason}") from error

    def directory_size(self, target: Path) -> int:
        if target.is_file():
            return target.stat().st_size
        total = 0
        for item in self.walk(target):
            if item.is_file():
                try:
                    total += item.stat().st_size
                except OSError:
                    pass
        return total

    def apt_command(self, params: list[str]) -> None:
        """Handle apt syntax until a package repository is implemented."""
        if not params or params == ["--help"] or params == ["-h"]:
            print("Использование: apt update | install ПАКЕТ | remove ПАКЕТ | search ЗАПРОС | list")
            print("В WinLux пока нет доступных программ.")
            return
        print("В WinLux пока нет доступных программ.")

    def dispatch(self, command: str, params: list[str]) -> None:
        count = 10
        if command in ("head", "tail") and params[:1] == ["-n"]:
            if len(params) < 2 or not params[1].isdigit():
                raise ValueError("после -n нужно число")
            count, params = int(params[1]), params[2:]
        flags, args = set(), []
        if command in ("ls", "rm", "cp", "mkdir", "grep", "uname"):
            for p in params:
                if p.startswith("-") and len(p) > 1:
                    flags.update(p[1:])
                else:
                    args.append(p)
        else:
            args = params

        needs = {"mkdir": 1, "rmdir": 1, "touch": 1, "cat": 1, "head": 1, "tail": 1,
                 "wc": 1, "grep": 2, "cp": 2, "mv": 2, "man": 1, "stat": 1,
                 "basename": 1, "dirname": 1, "sort": 1, "uniq": 1, "rev": 1,
                 "nl": 1, "tac": 1}
        if len(args) < needs.get(command, 0) or (command == "rm" and not args and "f" not in flags):
            raise ValueError("не хватает аргументов (см. help " + command + ")")

        if command == "help": self.help(args)
        elif command == "man": self.help(args)
        elif command in ("prefetch", "neofetch"): self.prefetch(args)
        elif command == "pwd": print(self.cwd)
        elif command == "whoami": print(self.username)
        elif command == "hostname": print(self.hostname)
        elif command == "uname":
            print(f"{DISTRO} {self.hostname} {KERNEL} x86_64" if "a" in flags else DISTRO)
        elif command == "date": print(datetime.now().strftime("%d.%m.%Y %H:%M:%S"))
        elif command == "uptime": print(self.uptime())
        elif command == "free":
            ram_total = self.addon_overrides().get("ram_total_mib", RAM_TOTAL_MIB)
            ram_used = min(RAM_USED_MIB, ram_total)
            print(f"всего {ram_total}MiB, занято {ram_used}MiB, "
                  f"свободно {ram_total - ram_used}MiB (виртуально)")
        elif command == "history":
            for number, item in enumerate(self.history, 1):
                print(f"{number:>4}  {item}")
        elif command == "addon": self.addon_command(args)
        elif command == "alias": self.alias_command(args)
        elif command in ("changelog", "chl", "cl"): self.changelog(args)
        elif command in ("ver", "version"): self.version_info(args)
        elif command == "apt": self.apt_command(args)
        elif command == "api": self.api_request(args)
        elif command == "net": self.net_request(args)
        elif command == "curl":
            if args[:1] == ["-I"] and len(args) == 2:
                self.net_request(["status", args[1]])
            elif len(args) == 1:
                self.net_request(["GET", args[0]])
            else:
                raise ValueError("формат: curl [-I] URL")
        elif command == "wget": self.wget_download(args)
        elif command == "update":
            if args and args[0] == "-auto":
                self.configure_auto_update(args)
            else:
                self.update(args)
        elif command == "gh":
            if len(args) != 2 or args[0] != "get":
                raise ValueError("формат: gh get USER/REPO")
            self.gh_get(args[1])
        elif command == "py":
            if not args or args[0] != "init" or len(args) > 2:
                raise ValueError("формат: py init [ПУТЬ]")
            self.py_init(args[1] if len(args) == 2 else None)
        elif command == "run":
            self.run_python(args)
        elif command == "sudo":
            if len(args) >= 1 and args[0] == "apt":
                self.apt_command(args[1:])
            elif len(args) >= 2 and args[0] == "run":
                self.run_python(args[1:], privileged=True)
            else:
                raise ValueError("доступны команды: sudo apt [КОМАНДА], sudo run ФАЙЛ.py")
        elif command == "rename-user":
            if len(args) != 1 or not re.fullmatch(r"[A-Za-z0-9_-]{1,32}", args[0]):
                raise ValueError("формат: rename-user ИМЯ (1-32 символа: A-Z, a-z, 0-9, _ и -)")
            self.username = args[0]
            self.save_settings()
            print(f"Имя пользователя изменено на {self.username}")
        elif command == "id":
            print(f"uid=1000({self.username}) gid=1000({self.username}) groups=1000({self.username})")
        elif command == "groups":
            print(self.username)
        elif command == "df":
            used = self.directory_size(self.fs.root)
            print("Filesystem      Used (bytes)  Mounted on")
            print(f"winlux-root     {used:<13} / (virtual; no fixed capacity)")
        elif command == "du":
            target = self.path(args[0] if args else self.cwd)
            if not target.exists():
                raise ValueError("путь не найден")
            print(f"{self.directory_size(target)}\t{self.fs.virtual_path(target)}")
        elif command == "stat":
            target = self.path(args[0])
            if not target.exists():
                raise ValueError("путь не найден")
            info = target.stat()
            print(f"  File: {self.fs.virtual_path(target)}")
            print(f"  Size: {info.st_size}")
            print(f"  Type: {'directory' if target.is_dir() else 'regular file'}")
            print(f"Modify: {datetime.fromtimestamp(info.st_mtime).strftime('%Y-%m-%d %H:%M:%S')}")
        elif command == "basename":
            print(PurePosixPath(args[0]).name or "/")
        elif command == "dirname":
            print(str(PurePosixPath(args[0]).parent))
        elif command in ("sort", "uniq", "rev", "nl", "tac"):
            lines = self.read(args[0]).splitlines()
            if command == "sort":
                lines = sorted(lines)
            elif command == "uniq":
                lines = [line for index, line in enumerate(lines) if index == 0 or line != lines[index - 1]]
            elif command == "rev":
                lines = [line[::-1] for line in lines]
            elif command == "nl":
                lines = [f"{index:>6}  {line}" for index, line in enumerate(lines, 1)]
            else:
                lines.reverse()
            for line in lines:
                print(line)
        elif command == "seq":
            if len(args) not in (1, 2) or any(not re.fullmatch(r"-?\d+", item) for item in args):
                raise ValueError("формат: seq [НАЧАЛО] КОНЕЦ")
            start, end = (1, int(args[0])) if len(args) == 1 else (int(args[0]), int(args[1]))
            if abs(end - start) > 10000:
                raise ValueError("максимум 10000 чисел")
            step = 1 if end >= start else -1
            for number in range(start, end + step, step):
                print(number)
        elif command == "which":
            known = {"ls", "cd", "pwd", "cat", "echo", "mkdir", "touch", "rm", "cp", "mv",
                     "grep", "find", "head", "tail", "wc", "net", "addon", "apt", "edit", "prefetch", "clear"}
            for name in args:
                if name in known:
                    print(f"/bin/{name}")
                else:
                    print(f"{name} not found")
        elif command == "type":
            for name in args:
                print(f"{name} is a WinLux built-in command" if name in {
                    "ls", "cd", "pwd", "cat", "echo", "mkdir", "touch", "rm", "cp", "mv",
                    "grep", "find", "head", "tail", "wc", "net", "addon", "apt", "edit", "prefetch", "clear",
                    "clr", "stat", "du", "df", "seq", "sort", "uniq", "rev", "nl", "tac",
                } else f"{name}: not found")
        elif command == "true":
            self.last_status = 0
        elif command == "false":
            self.last_status = 1
        elif command == "echo": print(" ".join(args))
        elif command in ("clear", "clr"): self.clear_screen()
        elif command in ("rs", "restart", "reload"):
            if args:
                raise ValueError("формат: restart")
            self.restart_requested = True
            self.running = False
        elif command in ("q", "quit", "exit"): self.running = False
        elif command == "cd":
            name = args[0] if args else HOME
            if name == "-":
                name = self.previous_cwd
            target = self.path(name)
            if not target.is_dir():
                raise ValueError(f"нет такой папки: {name}")
            self.previous_cwd, self.cwd = self.cwd, self.fs.virtual_path(target)
        elif command == "ls":
            name = args[0] if args else self.cwd
            target = self.path(name)
            if not target.exists():
                raise ValueError(f"{name}: нет такого файла или папки")
            items = sorted(target.iterdir()) if target.is_dir() else [target]
            items = [p for p in items if "a" in flags or not p.name.startswith(".")]
            names = [p.name + ("/" if p.is_dir() else "") for p in items]
            if "l" in flags:
                for item, label in zip(items, names):
                    info = item.stat()
                    changed = datetime.fromtimestamp(info.st_mtime).strftime("%d.%m %H:%M")
                    print(f"{'d' if item.is_dir() else '-'} {info.st_size:>8} {changed} {label}")
            else:
                print("  ".join(names) if names else "(пусто)")
        elif command == "tree":
            top = self.path(args[0] if args else self.cwd)
            if not top.is_dir():
                raise ValueError("это не папка")
            print(self.fs.virtual_path(top))
            for item in self.walk(top):
                depth = len(item.relative_to(top).parts)
                print("    " * (depth - 1) + "|-- " + item.name + ("/" if item.is_dir() else ""))
        elif command == "find":
            pattern = "*"
            if "-name" in args:
                i = args.index("-name")
                if i + 1 >= len(args):
                    raise ValueError("после -name нужна маска")
                pattern = args[i + 1]
                args = args[:i] + args[i + 2:]
            top = self.path(args[0] if args else self.cwd)
            if not top.is_dir():
                raise ValueError("это не папка")
            for item in self.walk(top):
                if fnmatchcase(item.name, pattern):
                    print(self.fs.virtual_path(item))
        elif command == "mkdir":
            for name in args:
                self.path(name).mkdir(parents="p" in flags, exist_ok="p" in flags)
        elif command == "rmdir":
            for name in args:
                target = self.path(name)
                self.protect(target, name)
                target.rmdir()
        elif command == "touch":
            for name in args:
                self.path(name).touch()
        elif command == "rm":
            for name in args:
                target = self.path(name)
                self.protect(target, name)
                if not target.exists():
                    if "f" in flags:
                        continue
                    raise ValueError(f"{name}: нет такого файла")
                if not target.is_dir():
                    target.unlink()
                elif flags & {"r", "R"}:
                    shutil.rmtree(target)
                else:
                    raise ValueError(f"{name}: это папка, используйте rm -r")
        elif command in ("cp", "mv"):
            if len(args) != 2:
                raise ValueError("нужно ровно два пути")
            source, destination = self.path(args[0]), self.path(args[1])
            if not source.exists():
                raise ValueError(f"{args[0]}: нет такого файла")
            if destination.is_dir():
                destination = destination / source.name
            if destination == source or source in destination.parents:
                raise ValueError("нельзя копировать или перемещать в самого себя")
            if command == "mv":
                self.protect(source, args[0])
                if destination.is_dir() or (source.is_dir() and destination.exists()):
                    raise ValueError("место назначения уже существует")
                shutil.move(source, destination)
            elif not source.is_dir():
                shutil.copyfile(source, destination)
            elif flags & {"r", "R"}:
                if destination.exists():
                    raise ValueError("место назначения уже существует")
                shutil.copytree(source, destination)
            else:
                raise ValueError("для папки используйте cp -r")
        elif command == "edit":
            if len(args) != 1:
                raise ValueError("формат: edit ФАЙЛ")
            self.edit_file(args[0])
        elif command == "cat":
            for name in args:
                text = self.read(name)
                print(text, end="" if text.endswith("\n") or not text else "\n")
        elif command in ("head", "tail"):
            lines = self.read(args[0]).splitlines()
            chosen = lines[:count] if command == "head" else lines[max(len(lines) - count, 0):]
            for text in chosen:
                print(text)
        elif command == "wc":
            for name in args:
                text = self.read(name)
                print(f"{len(text.splitlines())} {len(text.split())} {self.path(name).stat().st_size} {name}")
        elif command == "grep":
            pattern, *names = args
            fold = str.lower if "i" in flags else str
            for name in names:
                for text in self.read(name).splitlines():
                    if fold(pattern) in fold(text):
                        print(f"{name}: {text}" if len(names) > 1 else text)
        else:
            print(f"{command}: команда не найдена (команды компьютера отключены)")

    def read_command_line(self) -> str:
        """Read a command with Windows clipboard shortcuts without treating Ctrl+C as SIGINT."""
        if os.name != "nt" or not sys.stdin.isatty():
            return input(self.prompt())

        import ctypes
        import msvcrt
        import tkinter as tk
        from ctypes import wintypes

        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        handle = kernel32.GetStdHandle(-10)
        mode = wintypes.DWORD()
        mode_saved = kernel32.GetConsoleMode(handle, ctypes.byref(mode))
        if mode_saved:
            # Disable the console's Ctrl+C signal so msvcrt can read it as a key.
            kernel32.SetConsoleMode(handle, mode.value & ~0x0001)

        buffer: list[str] = []
        cursor = 0
        prompt = self.prompt()
        sys.stdout.write(prompt)
        sys.stdout.flush()

        def clipboard(action: str, value: str = "") -> str:
            root = None
            try:
                root = tk.Tk()
                root.withdraw()
                if action == "get":
                    return root.clipboard_get()
                root.clipboard_clear()
                root.clipboard_append(value)
                root.update()
            except Exception:
                return ""
            finally:
                if root is not None:
                    root.destroy()
            return ""

        def redraw() -> None:
            text = "".join(buffer)
            sys.stdout.write("\\r\\033[2K" + prompt + text)
            if len(buffer) > cursor:
                sys.stdout.write(f"\\033[{len(buffer) - cursor}D")
            sys.stdout.flush()

        while True:
            key = msvcrt.getwch()
            if key in ("\\x00", "\\xe0"):
                special = msvcrt.getwch()
                if special == "K" and cursor > 0:
                    cursor -= 1
                elif special == "M" and cursor < len(buffer):
                    cursor += 1
                elif special == "G":
                    cursor = 0
                elif special == "O":
                    cursor = len(buffer)
                elif special == "S" and cursor < len(buffer):
                    del buffer[cursor]
                redraw()
                continue
            if key in ("\\r", "\\n"):
                sys.stdout.write("\\n")
                sys.stdout.flush()
                if mode_saved:
                    kernel32.SetConsoleMode(handle, mode.value)
                return "".join(buffer)
            if key == "\\x03":
                clipboard("set", "".join(buffer))
                continue
            if key == "\\x16":
                pasted = clipboard("get")
                if pasted:
                    pasted = pasted.replace("\\r", " ").replace("\\n", " ")
                    buffer[cursor:cursor] = list(pasted)
                    cursor += len(pasted)
                redraw()
                continue
            if key in ("\\b", "\\x7f"):
                if cursor > 0:
                    cursor -= 1
                    del buffer[cursor]
                redraw()
                continue
            if key == "\\x01":
                cursor = 0
                redraw()
                continue
            if key == "\\x05":
                cursor = len(buffer)
                redraw()
                continue
            if key == "\\x15":
                buffer.clear()
                cursor = 0
                redraw()
                continue
            if key.isprintable():
                buffer.insert(cursor, key)
                cursor += 1
                redraw()

    def run(self) -> None:
        if os.name == "nt":
            os.system("")  # включает ANSI-цвета в консоли Windows
        os.system("cls" if os.name == "nt" else "clear")
        print(f"{DISTRO} {VERSION}")
        print("Type 'help' to get started.\n")
        self.start_auto_update()
        while self.running:
            try: self.execute(self.read_command_line())
            except KeyboardInterrupt:
                print("^C")
            except EOFError:
                print()
                break
        self.auto_update_stop.set()
        if not self.restart_requested:
            print("WinLux session closed.")
