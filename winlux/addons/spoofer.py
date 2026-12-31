"""WinLux-only hardware information overrides.

These values affect WinLux display output only. They never modify Windows or
change what other applications report about the host computer.
"""

import re

ADDON_NAME = "spoofer"
DESCRIPTION = "Overrides virtual hardware details displayed by WinLux."

SETTINGS = {
    "RAM": {
        "description": "Spoofs the RAM total shown by WinLux.",
        "example": "16GB / 16384MB / 1TB",
    },
    "GPUmodel": {
        "description": "Changes the GPU model label shown by WinLux.",
        "example": "-nvidia -RTX 5090",
    },
    "GPUvram": {
        "description": "Changes the GPU memory amount shown by WinLux.",
        "example": "2GB / 2048MB / 1TB",
    },
}


def _to_mib(value: str) -> int:
    match = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*(B|KB|MB|GB|TB)?\s*", value, re.I)
    if not match:
        raise ValueError("укажите размер, например 16GB, 16384MB или 1TB")
    amount = float(match.group(1))
    unit = (match.group(2) or "MB").upper()
    multiplier = {"B": 1 / (1024 * 1024), "KB": 1 / 1024, "MB": 1, "GB": 1024, "TB": 1024 * 1024}[unit]
    result = int(amount * multiplier)
    if result < 1 or result > 1024 * 1024 * 1024:
        raise ValueError("размер должен быть больше 0 и не превышать 1PB")
    return result


def set_setting(settings: dict, key: str, value: str) -> None:
    if key not in SETTINGS:
        raise ValueError("неизвестная настройка. Используйте addon set spoofer -list")
    if key in ("RAM", "GPUvram"):
        settings[key] = _to_mib(value)
    else:
        parts = value.split()
        if parts and parts[0].lower() in ("-nvidia", "-amd", "-intel"):
            vendor = {"-nvidia": "NVIDIA", "-amd": "AMD", "-intel": "Intel"}[parts.pop(0).lower()]
            model = vendor + (" " + " ".join(part.lstrip("-") for part in parts) if parts else "")
        else:
            model = value.strip()
        if not model or len(model) > 80:
            raise ValueError("название GPU должно содержать от 1 до 80 символов")
        settings[key] = model


def get_overrides(settings: dict) -> dict:
    result = {}
    if isinstance(settings.get("RAM"), int):
        result["ram_total_mib"] = settings["RAM"]
    if isinstance(settings.get("GPUmodel"), str):
        result["gpu_model"] = settings["GPUmodel"]
    if isinstance(settings.get("GPUvram"), int):
        result["gpu_vram_mib"] = settings["GPUvram"]
    return result


def format_mib(value: int) -> str:
    if value >= 1024 * 1024:
        return f"{value / (1024 * 1024):g}TiB"
    if value >= 1024:
        return f"{value / 1024:g}GiB"
    return f"{value}MiB"
