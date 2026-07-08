import json
import os
from pathlib import Path

from core.constants import CONFIG_DIR_NAME


class TodoStorage:
    FILE_NAME = "todo.json"

    @staticmethod
    def _get_path() -> Path:
        if os.name == "nt":
            folder = Path.home() / "AppData" / "Local" / CONFIG_DIR_NAME
        else:
            folder = Path.home() / ".config" / CONFIG_DIR_NAME

        folder.mkdir(parents=True, exist_ok=True)
        return folder / TodoStorage.FILE_NAME

    @staticmethod
    def load() -> list:
        path = TodoStorage._get_path()

        if not path.exists():
            return []

        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return []

    @staticmethod
    def save(tasks: list):
        path = TodoStorage._get_path()

        with open(path, "w", encoding="utf-8") as f:
            json.dump(tasks, f, indent=4, ensure_ascii=False)

    @staticmethod
    def add(title: str, date: str):
        tasks = TodoStorage.load()

        tasks.append({
            "title": title.strip(),
            "date": date,
            "done": False
        })

        TodoStorage.save(tasks)

    @staticmethod
    def delete(index: int):
        tasks = TodoStorage.load()

        if 0 <= index < len(tasks):
            tasks.pop(index)

        TodoStorage.save(tasks)

    @staticmethod
    def update(index: int, task: dict):
        tasks = TodoStorage.load()

        if 0 <= index < len(tasks):
            tasks[index] = task

        TodoStorage.save(tasks)

    @staticmethod
    def clear_finished():
        tasks = TodoStorage.load()

        tasks = [t for t in tasks if not t.get("done", False)]

        TodoStorage.save(tasks)