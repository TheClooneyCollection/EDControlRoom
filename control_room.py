"""Launch the Control Room web server (defaults to local).

Usage:
    uv run python3 control_room.py [local|lan|serve|hub|peer]
"""

from edcr.control_room.cli import main

if __name__ == "__main__":
    main()
