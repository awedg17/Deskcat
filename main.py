import sys
import os

from PySide6.QtWidgets import QApplication

from core.settings import Settings
from core.sprite_loader import SpriteLoader
from core.cat import Cat

from behavior.blink import BlinkBehavior
from behavior.cursor_follow import CursorFollowBehavior
from behavior.heat import HeatBehavior
from behavior.typing import TypingBehavior
from behavior.sleep import SleepBehavior
from behavior.petting import PettingBehavior
from behavior.scroll import ScrollBehavior
from behavior.particles import ParticleBehavior

from input_system.input_thread import InputThread
from render.window import CatWindow, PowerEventFilter


def resource_path(relative_path: str) -> str:
    base_path = getattr(sys, "_MEIPASS", os.path.abspath("."))
    return os.path.join(base_path, relative_path)

def main() -> None:
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(True)

    settings = Settings.load()

    sprite_dir = resource_path(os.path.join("assets", "processed"))
    loader = SpriteLoader(sprite_dir)

    cat = Cat(loader, settings.scale)

    sleep_behavior = SleepBehavior()
    cat.add_behavior(BlinkBehavior())
    cat.add_behavior(CursorFollowBehavior())
    cat.add_behavior(HeatBehavior())
    cat.add_behavior(TypingBehavior())
    cat.add_behavior(sleep_behavior)
    cat.add_behavior(PettingBehavior())
    cat.add_behavior(ScrollBehavior())
    cat.add_behavior(ParticleBehavior())

    input_thread = InputThread()
    input_thread.start()

    window = CatWindow(cat, input_thread, settings, sleep_behavior)

    power_filter = PowerEventFilter(
        on_suspend=lambda: sleep_behavior.force_sleep(cat),
        on_resume=lambda: sleep_behavior.force_wake(cat),
    )
    app.installNativeEventFilter(power_filter)

    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
