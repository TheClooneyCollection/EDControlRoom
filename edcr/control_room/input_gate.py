"""Input preflight on the node that owns the game and its keymap."""

from typing import Any

from edcr.binding_lookup import DEFAULT_MISSING_REASON, BindingLookup
from edcr.binding_names import get_binding_action_info

# Bump whenever the wording changes so existing operators see it again.
INPUT_WARNING_VERSION = 1
INPUT_WARNING_TEXT = (
    "The assisted haul loops break the Elite Dangerous Terms of Use. "
    "You still fly the jumps, but at each station the routine does the station work for you "
    "from one click: request docking, sell, buy, plot the next leg, undock and prime the FSD. "
    "Frontier counts more than one in-game action per button press as automation and does not permit it "
    "(https://forums.frontier.co.uk/threads/does-anyone-has-experience-using-tools-called-fleet-carrier-macros.604481/). "
    "Do not run them on an account you'd mind losing. No warranty, no assurance of account safety."
)

_MARKET = frozenset({"UI_Up", "UI_Down", "UI_Left", "UI_Right", "UI_Select", "UI_Back"})
_BOOST = frozenset({"UseBoostJuice"})
_ESCAPE = _BOOST | {"SetSpeed100"}
_DOCK = (
    _MARKET
    | _BOOST
    | {"FocusLeftPanel", "CycleNextPanel", "CyclePreviousPanel", "SetSpeedZero"}
)
_UNDOCK = frozenset({"UI_Back", "UI_Down", "UI_Up", "UI_Select", "HeadLookReset"})
_JUMP = frozenset({"DeployHardpointToggle", "HyperSuperCombination", "SetSpeedZero"})
_DEST = frozenset({"GalaxyMapOpen", "CamZoomIn", "UI_Up", "UI_Select", "UI_Right"})
_TRANSIT = _DOCK | _UNDOCK | _ESCAPE | _JUMP | _DEST | {"Supercruise"}

ROUTINE_ACTIONS = {
    "dock": _DOCK,
    "undock": _UNDOCK,
    "boost": _BOOST,
    "escape": _ESCAPE,
    "buy": _MARKET,
    "sell": _MARKET,
    "jump": _JUMP,
    "dest": _DEST,
    "travel": _TRANSIT,
    "mission_route": _TRANSIT,
    "spansh_route": _TRANSIT,
    "haul": _TRANSIT | _MARKET,
    "multi_leg_haul": _TRANSIT | _MARKET,
}


def input_warning(ack_version: int = 0) -> dict[str, Any]:
    return {
        "version": INPUT_WARNING_VERSION,
        "text": INPUT_WARNING_TEXT,
        "acked": ack_version == INPUT_WARNING_VERSION,
    }


class InputGateError(Exception):
    def __init__(self, code: str, message: str, **details: object):
        super().__init__(message)
        self.payload = {"code": code, "message": message, **details}


class InputAckRequired(InputGateError):
    def __init__(self):
        super().__init__(
            "input_ack_required",
            "Acknowledge the current account risk warning before sending game input.",
            warning={"version": INPUT_WARNING_VERSION, "text": INPUT_WARNING_TEXT},
        )


class BindingsMissing(InputGateError):
    def __init__(self, routine: str, missing: list[dict[str, str]]):
        super().__init__(
            "bindings_missing",
            f"Missing keyboard bindings for {routine}.",
            routine=routine,
            missing=missing,
            docs="docs/user/bindings-setup.md",
        )


def check_input(routine: str, ack_version: int, lookup: BindingLookup | None) -> None:
    if ack_version != INPUT_WARNING_VERSION:
        raise InputAckRequired()
    missing = []
    for action in sorted(ROUTINE_ACTIONS[routine]):
        if lookup is None:
            reason = "No bindings file loaded"
        else:
            result = lookup.resolve(action)
            if result.status == "ok" and result.binding is not None:
                continue
            reason = result.reason or DEFAULT_MISSING_REASON
        missing.append(
            {
                "action": action,
                "label": get_binding_action_info(action).label,
                "reason": reason,
            }
        )
    if missing:
        raise BindingsMissing(routine, missing)
