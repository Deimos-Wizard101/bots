# bots
**The approved bot registry for [Deimos](https://github.com/Deimos-Wizard101/Deimos-Wizard101).**

## Structure
- All bots are located in [bots/](https://github.com/Deimos-Wizard101/bots/tree/main/bots).
- Subfolders are created to match the internal zone path of the zone the bot belongs to.

## Zone coverage
[zones.json](zones.json) lists the Wizard101 and Pirate101 paths accepted in `@zone` headers.
Each path has a matching folder under [bots/](bots/). Deimos looks up the internal path directly,
so a path used by both games, such as `Polaris/PL_Z01_Harbor`, shares one folder and bot registry.

[Sync zones](.github/workflows/zones.yml) polls both US patch servers daily at 07:17 UTC
and can also run manually. It reports both revisions and opens or updates a PR when zones or
folders are missing. Old entries stay in place. Each game has its own rules for classifying
`Data/GameData` WADs in [zones.config.json](zones.config.json) and
[pirate101.zones.config.json](pirate101.zones.config.json). An unknown WAD fails the run.
Add a newly released world to the corresponding `worlds` list or a confirmed asset to
`non_zone_wads`. Both games exclude shared `WorldData` archives. Pirate101 also excludes
the empty Skull Island intro cinematic.

`Housing` is a reserved umbrella meaning *any house*, which is what a gauntlet farmer wants: gauntlet sigils
can be placed in any house, and houses are spread across both `Housing/...` and 400-odd `Housing_<House>`
worlds, so no ordinary ancestor covers them.

Classic mode re-skins zones that already exist, so it has no folders of its own: a bot for
`ClassicMode-WC_Hub` belongs in `WizardCity/WC_Hub`. Players in both modes share the room and can see
each other.

To reconcile by hand, with [wizpatch](https://github.com/Deimos-Wizard101/wizpatch):

```sh
wizpatch search --platform windows 'Data/GameData/*.wad' > wizard.txt
wizpatch search --game pirate101 --platform steam 'Data/GameData/*.wad' > pirate.txt
python scripts/zones.py sync --file-list wizard.txt --pirate-file-list pirate.txt
```

Add `--check` for a read-only report. Omitting `--pirate-file-list` runs a Wizard101-only sync.

## Creating bots
`@zone` takes one zone or a comma-separated list. The first is the bot's home and decides which folder the
file lives in; the rest just make it show up in those zones too, without a second copy of the file. A zone can
also name an umbrella instead of one room — any ancestor path of a real zone works, so `WizardCity/WC_Streets`
covers a bot for the whole street and `Housing` one that runs in a house. Change the first zone and `build`
moves the file for you.

Bots are `.txt` files that follow two formats:
- [Bot Syntax](https://github.com/Deimos-Wizard101/Deimos-Wizard101/wiki/Bots)
- [Expertmode Bot Syntax](https://github.com/Deimos-Wizard101/Deimos-Wizard101/wiki/Expertmode)

# Licensing
- GNU GPL v3. Please see [LICENSE](https://github.com/Deimos-Wizard101/bots/blob/main/LICENSE).
