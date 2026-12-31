"""Persistent virtual filesystem stored inside the project's .env folder."""

from pathlib import Path


class VirtualFileSystem:
    def __init__(self, storage_dir: Path) -> None:
        self.root = storage_dir.resolve() / "root"
        self.root.mkdir(parents=True, exist_ok=True)
        for directory in ("home/user", "bin", "etc", "tmp", "usr", "sys"):
            (self.root / directory).mkdir(parents=True, exist_ok=True)

    def resolve(self, virtual_path: str, cwd: str) -> Path:
        relative = virtual_path.lstrip("/") if virtual_path.startswith("/") else str(Path(cwd.lstrip("/")) / virtual_path)
        target = (self.root / relative).resolve()
        if target != self.root and self.root not in target.parents:
            raise ValueError("path is outside the virtual filesystem")
        return target

    def virtual_path(self, host_path: Path) -> str:
        relative = host_path.relative_to(self.root).as_posix()
        return "/" if relative == "." else "/" + relative

    def list_dir(self, cwd: str) -> list[str]:
        target = self.resolve(cwd, "/")
        if not target.is_dir():
            raise NotADirectoryError(cwd)
        return sorted(p.name + ("/" if p.is_dir() else "") for p in target.iterdir())
