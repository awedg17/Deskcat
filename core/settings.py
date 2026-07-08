import json
import os
from pathlib import Path
from core.constants import CONFIG_DIR_NAME, CONFIG_FILE_NAME, DEFAULT_SCALE, DEFAULT_OPACITY


class Settings:
    """User settings for DeskCat."""

    def __init__(self):
        self.scale: float = DEFAULT_SCALE
        self.opacity: float = DEFAULT_OPACITY
        self.pos_x: int = 100
        self.pos_y: int = 100
        self.startup: bool = False

    @staticmethod
    def load() -> "Settings":
        """Load settings from config file."""
        settings = Settings()
        config_path = Settings._get_config_path()

        if config_path.exists():
            try:
                with open(config_path, "r") as f:
                    data = json.load(f)
                    settings.scale = float(data.get("scale", DEFAULT_SCALE))
                    settings.opacity = float(data.get("opacity", DEFAULT_OPACITY))
                    settings.pos_x = int(data.get("pos_x", 100))
                    settings.pos_y = int(data.get("pos_y", 100))
                    settings.startup = bool(data.get("startup", False))
            except Exception:
                pass

        return settings

    def save(self) -> None:
        """Save settings to config file."""
        config_path = Settings._get_config_path()
        config_path.parent.mkdir(parents=True, exist_ok=True)

        data = {
            "scale": self.scale,
            "opacity": self.opacity,
            "pos_x": self.pos_x,
            "pos_y": self.pos_y,
            "startup": self.startup,
        }

        try:
            with open(config_path, "w") as f:
                json.dump(data, f, indent=2)
        except Exception:
            pass

    @staticmethod
    def _get_config_path() -> Path:
        """Get config file path."""
        if os.name == "nt":
            config_dir = Path.home() / "AppData" / "Local" / CONFIG_DIR_NAME
        else:
            config_dir = Path.home() / f".config" / CONFIG_DIR_NAME

        return config_dir / CONFIG_FILE_NAME
