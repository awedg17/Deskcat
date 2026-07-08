from pathlib import Path


APP_NAME = "DeskCat"


def get_app_dir() -> Path:
    """
    Returns the DeskCat application data directory.

    Windows:
        C:/Users/<user>/AppData/Roaming/DeskCat
    """

    appdata = Path.home() / "AppData" / "Roaming"
    app_dir = appdata / APP_NAME

    app_dir.mkdir(parents=True, exist_ok=True)

    return app_dir


def get_config_path() -> Path:
    """config.json"""
    return get_app_dir() / "config.json"


def get_todo_path() -> Path:
    """todo.json"""
    return get_app_dir() / "todo.json"