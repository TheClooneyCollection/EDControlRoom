from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from edcr.bindings_inventory import _control_schemes_dirs


class BindingsInventoryTests(unittest.TestCase):
    def test_fake_drive_anchor_finds_steam_library_outside_program_files(self) -> None:
        with TemporaryDirectory() as tmp:
            drive = Path(tmp) / "C"
            bindings = (
                drive
                / "Users"
                / "Commander"
                / "AppData"
                / "Local"
                / "Frontier"
                / "Bindings"
                / "Custom.binds"
            )
            bindings.parent.mkdir(parents=True)
            bindings.write_text("<Root />", encoding="utf-8")
            presets = (
                drive
                / "SteamLibrary"
                / "steamapps"
                / "common"
                / "Elite Dangerous"
                / "Products"
                / "elite-dangerous-odyssey-64"
                / "ControlSchemes"
            )
            presets.mkdir(parents=True)

            self.assertEqual(
                _control_schemes_dirs(bindings, anchor_root=drive), [presets]
            )


if __name__ == "__main__":
    unittest.main()
