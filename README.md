# DeskCat

A pixel-art desktop companion cat that reacts to your activity.

## Setup

```bash
pip install -r requirements.txt
python main.py
```

## Architecture

**Input → Behavior → Cat State → Renderer → Window**

- **Input System** — Listens for keyboard, mouse, scroll events via pynput
- **Behaviors** — Update cat state based on elapsed time and input
- **Cat State** — Central data store for all cat properties
- **Renderer** — Passive drawing system that reads state and renders
- **Window** — Qt frameless window, always-on-top, draggable

## Project Structure

```
.
├── core/
│   ├── cat.py          # Cat state machine
│   ├── constants.py    # Configuration and thresholds
│   ├── layout.py       # Sprite positioning
│   ├── settings.py     # User settings/persistence
│   ├── sprite_loader.py # Sprite caching
│   └── types.py        # Data structures
│
├── behavior/
│   ├── base.py         # Behavior interface
│   ├── blink.py        # Eye blinking
│   ├── cursor_follow.py # Eyes follow cursor
│   ├── heat.py         # Typing heat management
│   ├── petting.py      # Petting reactions
│   ├── particles.py    # Particle lifecycle
│   ├── scroll.py       # Scroll body stretch
│   ├── sleep.py        # Idle/sleep tracking
│   └── typing.py       # Typing animation
│
├── input_system/
│   └── input_thread.py # Keyboard/mouse listener thread
│
├── render/
│   └── window.py       # Qt window and renderer
│
├── assets/sprites/     # Cat sprite parts (PNG)
├── main.py            # Entry point
└── requirements.txt   # Dependencies
```

## Key Improvements (Hybrid Rebuild)

1. **FPS Fixed** — Now runs at 30 FPS (was 20)
2. **Cleaner Event Flow** — Input → State → Behaviors → Renderer with explicit ordering
3. **Refactored Behaviors** — Simplified, no conflicts
4. **Fixed Incomplete Features** — CursorFollowBehavior and PettingBehavior now have real implementations
5. **Better Separation** — Renderer is now truly passive

## Running

```bash
python main.py
```

The cat will appear in the top-right corner of your screen. It's draggable and will:
- Blink periodically (idle)
- React to typing with bouncing animation and heat accumulation
- Stretch when you scroll
- React to petting (hover over it)
- Sleep after 1 minute of inactivity
- Wake from deep sleep after 5 minutes

## Next Steps

1. Implement cursor eye-tracking (renderer-side)
2. Test all behaviors
3. Add Settings UI
4. Package as standalone .exe (PyInstaller)
