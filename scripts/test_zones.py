"""Run with python -m unittest discover -s scripts."""

import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

import zones


class ZoneSyncTests(unittest.TestCase):
    def test_game_specific_rules(self):
        rows = """Revision: V_test
        100  Steam/Data/GameData/SkullIsland-Interiors-Tavern.wad
        100  Data/GameData/SkullIsland-Interiors-Tavern.wad
        100  Data/GameData/SkullIsland-WorldData.wad
         13  Data/GameData/SkullIsland-SI_SkullIsland_Intro_Cinematic.wad
        100  Data/GameData/Root.wad
        100  Data/GameData/WizardCity-WC_Hub.wad
        """
        self.assertEqual(
            zones.parse_file_list(rows, zones.PIRATE_CONFIG),
            (["SkullIsland/Interiors/Tavern"], ["WizardCity-WC_Hub.wad"]),
        )

    def test_combined_sync(self):
        with tempfile.TemporaryDirectory() as tmp, redirect_stdout(io.StringIO()) as log:
            root = Path(tmp)
            wizard = root / "wizard.txt"
            pirate = root / "pirate.txt"
            registry = root / "zones.json"
            registry.write_text('["Old/Zone"]')
            shared = "10  Data/GameData/Polaris-PL_Z01_Harbor.wad\n"
            wizard.write_text(shared + "10  Data/GameData/WizardCity-WC_Hub.wad\n")
            pirate.write_text(shared + "10  Data/GameData/SkullIsland-Dock.wad\n")
            with patch.multiple(zones, BOTS_DIR=root / "bots", ZONES_FILE=registry):
                self.assertEqual(zones.cmd_sync(wizard, True, pirate), 1)
                self.assertFalse((root / "bots").exists())
                self.assertEqual(zones.cmd_sync(wizard, False, pirate), 0)
                self.assertEqual(zones.cmd_sync(wizard, True, pirate), 0)
                expected = ["Old/Zone", "Polaris/PL_Z01_Harbor", "SkullIsland/Dock",
                            "WizardCity/WC_Hub"]
                self.assertEqual(json.loads(registry.read_text()), expected)
                self.assertEqual(zones.zone_folders(), set(expected) | {"General"})

                pirate.write_text(shared + "10  Data/GameData/NewWorld-Dock.wad\n")
                self.assertEqual(zones.cmd_sync(wizard, True, pirate), 1)
                self.assertIn("Pirate101 unrecognised wads", log.getvalue())
                pirate.write_text("")
                with self.assertRaises(SystemExit):
                    zones.cmd_sync(wizard, False, pirate)
