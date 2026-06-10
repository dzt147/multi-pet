"""Multi-Pet: 自研桌面像素宠物程序

A desktop pixel pet application inspired by CodeX-Pet.
Supports multiple independent pet instances, keyboard/mouse interaction,
auto AI behavior, and custom sprite assets.

Usage:
    python main.py              # Start normally
    python main.py --no-auto    # Disable auto AI behavior
"""

import sys
import os

# Ensure src is importable
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.app import App


def main():
    app = App()
    sys.exit(app.run())


if __name__ == "__main__":
    main()
