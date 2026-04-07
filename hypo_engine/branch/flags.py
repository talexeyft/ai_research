from pathlib import Path

import yaml


class FeatureFlags:
    """
    Управление feature flags для параллельных гипотез в одном коде.

    Хранение: <project_dir>/flags.yaml
    Использование в коде:
        from hypo_engine.branch.flags import get_flags
        flags = get_flags("/path/to/project")
        if flags["hypothesis_v2"]:
            ...
    """

    def __init__(self, project_dir: Path):
        self.flags_file = project_dir / "flags.yaml"
        self._data: dict = self._load()

    def _load(self) -> dict:
        if self.flags_file.exists():
            with open(self.flags_file) as f:
                data = yaml.safe_load(f) or {}
                return data.get("flags", {})
        return {}

    def _save(self) -> None:
        self.flags_file.parent.mkdir(parents=True, exist_ok=True)
        with open(self.flags_file, "w") as f:
            yaml.dump({"flags": self._data}, f, allow_unicode=True, default_flow_style=False)

    def get(self, key: str, default=False):
        return self._data.get(key, default)

    def set(self, key: str, value) -> None:
        self._data[key] = value
        self._save()

    def toggle(self, key: str) -> bool:
        current = self._data.get(key, False)
        self._data[key] = not current
        self._save()
        return self._data[key]

    def delete(self, key: str) -> None:
        self._data.pop(key, None)
        self._save()

    def all(self) -> dict:
        return self._data.copy()

    def __getitem__(self, key: str):
        return self._data.get(key, False)


def get_flags(project_dir: str | Path = ".") -> FeatureFlags:
    """Удобная фабричная функция для использования в сгенерированном коде."""
    return FeatureFlags(Path(project_dir))
