#!/usr/bin/env python3
"""Keep zones.json, and the bots/ folder skeleton built from it, in step with
both games.

The authoritative zone list is the live patch file list: every zone ships as
one wad under ``Data/GameData`` whose name is the zone path with ``-`` in place
of ``/`` (``WizardCity-WC_Hub.wad`` is the zone ``WizardCity/WC_Hub``). Feed
this script the output of

    wizpatch search 'Data/GameData/*.wad'
    wizpatch search --game pirate101 --platform steam 'Data/GameData/*.wad'

(https://github.com/Deimos-Wizard101/wizpatch) and it reconciles two things:

    zones.json             the zone whitelist registry.py validates @zone against
    bots/<zone>/.gitkeep   one folder per zone, so every zone is browsable

``Data/GameData`` also holds wads that are not zones, and nothing in a filename
distinguishes them, so each game config carries the lists that decide. A wad is
a zone when its first segment is in ``worlds``, unless:

* its last segment is in ``non_zone_leaf_segments`` — ``WizardCity-WorldData.wad``
  is a world's shared art, not a place;
* its first segment is in ``world_aliases`` — Classic mode re-skins zones that
  already exist (``ClassicMode-WC_Hub`` is the same room as
  ``WizardCity/WC_Hub``, and players in both see each other), so it gets no
  folder of its own and bots for it belong in the zone it aliases. The zone it
  maps onto has to exist, or the wad is treated as unrecognised;
* the wad itself is in ``non_zone_wads``.

Anything left over is unrecognised and fails the run — that is how a newly
released world gets noticed instead of silently missing for months.

Reconciliation is additive. Zones that drop out of the file list, and folders
with no zone, are reported but never deleted: KingsIsle reshuffles wads between
revisions, a leftover empty folder costs nothing, and deleting one could take
bots with it.

Usage:
    python scripts/zones.py sync --file-list wads.txt --pirate-file-list pirate.txt
    python scripts/zones.py sync --file-list wads.txt --pirate-file-list pirate.txt --check  # report only
    python scripts/zones.py folders                            # from zones.json alone
    python scripts/zones.py folders --check
"""

from __future__ import annotations

import argparse
import json
import sys
import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
BOTS_DIR = REPO_ROOT / "bots"
ZONES_FILE = REPO_ROOT / "zones.json"
CONFIG_FILE = REPO_ROOT / "zones.config.json"
PIRATE_CONFIG = REPO_ROOT / "pirate101.zones.config.json"
KEEP_FILE = ".gitkeep"
# Reserved namespace for world-agnostic bots; keeps a folder but is not a zone.
GENERAL_WORLD = "General"

# `wizpatch search` prints one "<size>  <SrcFileName>" row per match, wrapped in
# a few header lines and a trailing total.
SEARCH_ROW_RE = re.compile(r"^\s*\d+\s\s+(\S.*?)\s*$")


def load_json(path: Path):
    if not path.exists():
        raise SystemExit(f"missing {path.name}")
    # utf-8-sig tolerates a stray BOM if the file was edited on Windows.
    return json.loads(path.read_text(encoding="utf-8-sig"))


def zone_from_src(src: str) -> tuple[str, str] | None:
    """(wad name, zone path) for a GameData wad entry, else None.

    Entries may carry a platform prefix (``Windows/Data/GameData/...``), so the
    parent directory is matched rather than the whole path.
    """
    parts = src.replace("\\", "/").split("/")
    if len(parts) < 2 or parts[-2].lower() != "gamedata":
        return None
    wad = parts[-1]
    if not wad.lower().endswith(".wad"):
        return None
    name = wad[: -len(".wad")]
    if not name:
        return None
    return wad, "/".join(name.split("-"))


def parse_file_list(text: str, config_file: Path = CONFIG_FILE) -> tuple[list[str], list[str]]:
    """Split `wizpatch search` output into (zone paths, unrecognised wads).

    Both are deduplicated: the file list carries the same wad once per platform.
    """
    config = load_json(config_file)
    worlds = set(config["worlds"])
    aliases = config["world_aliases"]
    asset_leaves = set(config["non_zone_leaf_segments"])
    ignored = set(config["non_zone_wads"])

    zones: set[str] = set()
    unrecognised: set[str] = set()
    aliased: list[tuple[str, str]] = []  # (wad, zone it should alias onto)
    for line in text.splitlines():
        m = SEARCH_ROW_RE.match(line)
        if not m:
            continue
        found = zone_from_src(m.group(1))
        if found is None:
            continue
        wad, zone = found
        head, _, tail = zone.partition("/")
        if wad in ignored or zone.rsplit("/", 1)[-1] in asset_leaves:
            continue
        if head in aliases:
            aliased.append((wad, f"{aliases[head]}/{tail}" if tail else aliases[head]))
        elif head in worlds:
            zones.add(zone)
        else:
            unrecognised.add(wad)

    # An alias only earns its silence by pointing at a zone that exists.
    unrecognised.update(wad for wad, target in aliased if target not in zones)

    if not zones:
        raise SystemExit(
            f"{config_file.name} matched no zone wads in the file list — is this the output of "
            "`wizpatch search 'Data/GameData/*.wad'`?"
        )
    return sorted(zones), sorted(unrecognised)


def zone_folders() -> set[str]:
    """Declared zone folders: every bots/ directory holding a .gitkeep.

    Intermediate directories on a zone's path carry no .gitkeep, so they are
    never mistaken for zones of their own.
    """
    return {
        p.parent.relative_to(BOTS_DIR).as_posix() for p in BOTS_DIR.rglob(KEEP_FILE)
    }


def report(title: str, items: list[str], limit: int = 50) -> None:
    if not items:
        return
    print(f"\n{title} ({len(items)}):")
    for item in items[:limit]:
        print(f"  {item}")
    if len(items) > limit:
        print(f"  ... and {len(items) - limit} more")


def sync_folders(zones: list[str], check: bool) -> list[str]:
    """Give every zone a .gitkeep folder. Returns the folders that were missing."""
    expected = set(zones) | {GENERAL_WORLD}
    declared = zone_folders()
    missing = sorted(expected - declared)
    report("Zones with no folder", missing)
    report("Folders with no zone (left in place)", sorted(declared - expected))
    if not check:
        for zone in missing:
            keep = BOTS_DIR / zone / KEEP_FILE
            keep.parent.mkdir(parents=True, exist_ok=True)
            keep.touch()
    return missing


def cmd_sync(file_list: Path, check: bool, pirate_file_list: Path | None = None) -> int:
    # Classify separately so a world in one game cannot hide a new world in
    # the other. Deimos looks up the raw zone path, even for shared paths.
    sources = [("Wizard101", file_list, CONFIG_FILE)]
    if pirate_file_list is not None:
        sources.append(("Pirate101", pirate_file_list, PIRATE_CONFIG))

    game_zones: set[str] = set()
    has_unknown = False
    for game, path, config in sources:
        zones, unknown = parse_file_list(path.read_text(encoding="utf-8"), config)
        print(f"{game}: {len(zones)} zones.")
        report(f"{game} unrecognised wads ({config.name})", unknown)
        has_unknown |= bool(unknown)
        game_zones.update(zones)

    known = load_json(ZONES_FILE)
    new_zones = sorted(game_zones - set(known))
    all_zones = sorted(set(known) | game_zones)

    print(f"Found {len(game_zones)} distinct zones; zones.json has {len(known)}.")
    report("New zones", new_zones)
    # A Wizard-only sync cannot identify stale entries in the combined list.
    if pirate_file_list is not None:
        report(
            "In zones.json but absent from both lists (left in place)",
            sorted(set(known) - game_zones),
        )

    if check:
        missing = sync_folders(all_zones, check=True)
        if new_zones or missing:
            print(
                "\nzones.json / folders are out of date; run: "
                "python scripts/zones.py sync --file-list <wizard> --pirate-file-list <pirate>"
            )
    else:
        if new_zones:
            ZONES_FILE.write_text(
                json.dumps(all_zones, indent=2) + "\n", encoding="utf-8"
            )
        missing = sync_folders(all_zones, check=False)
        print(f"\nAdded {len(new_zones)} zone(s) and {len(missing)} folder(s).")

    if has_unknown:
        print("Update worlds or non_zone_wads in the game config named above.")
        return 1
    if check and (new_zones or missing):
        return 1
    print("\nEvery game zone has an entry and a folder.")
    return 0


def cmd_folders(check: bool) -> int:
    missing = sync_folders(load_json(ZONES_FILE), check)
    if check and missing:
        print("\nrun: python scripts/zones.py folders")
        return 1
    print(f"\n{'Missing' if check else 'Created'} {len(missing)} folder(s).")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("sync", help="reconcile zones.json and folders with a file list")
    s.add_argument(
        "--file-list",
        required=True,
        type=Path,
        metavar="PATH",
        help="output of: wizpatch search 'Data/GameData/*.wad'",
    )
    s.add_argument(
        "--pirate-file-list",
        type=Path,
        metavar="PATH",
        help="output of: wizpatch search --game pirate101 --platform steam 'Data/GameData/*.wad'",
    )
    s.add_argument("--check", action="store_true", help="report drift without writing")
    f = sub.add_parser("folders", help="reconcile folders with zones.json")
    f.add_argument("--check", action="store_true", help="report drift without writing")
    args = ap.parse_args()

    if args.cmd == "sync":
        return cmd_sync(args.file_list, args.check, args.pirate_file_list)
    return cmd_folders(args.check)


if __name__ == "__main__":
    sys.exit(main())
