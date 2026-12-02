"""
EDControlRoom Control Room

Thin launcher for the control-room Textual app.

Usage:
    uv run python3 control_room.py
"""

from edcr.control_room.app import (
    _ALL_ROUTINE_ACTIONS as _ALL_ROUTINE_ACTIONS,
)
from edcr.control_room.app import (
    _DEFAULT_COMMAND_PLACEHOLDER as _DEFAULT_COMMAND_PLACEHOLDER,
)
from edcr.control_room.app import (
    ControlRoomApp as ControlRoomApp,
)
from edcr.control_room.app import (
    _build_log_text as _build_log_text,
)
from edcr.control_room.app import (
    _cargo_summary_lines as _cargo_summary_lines,
)
from edcr.control_room.app import (
    _fmt_cr as _fmt_cr,
)
from edcr.control_room.app import (
    _fmt_duration as _fmt_duration,
)
from edcr.control_room.app import (
    _fuel_bar as _fuel_bar,
)
from edcr.control_room.app import (
    _hhmmss as _hhmmss,
)
from edcr.control_room.app import (
    _is_recent as _is_recent,
)
from edcr.control_room.app import (
    _loc as _loc,
)
from edcr.control_room.app import (
    _read_cargo_inventory as _read_cargo_inventory,
)
from edcr.control_room.app import (
    main,
)

if __name__ == "__main__":
    main()
