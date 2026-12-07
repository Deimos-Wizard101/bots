# bots
**The approved bot registry for [Deimos](https://github.com/Deimos-Wizard101/Deimos-Wizard101).**

## Structure
- All bots are located in [bots/](https://github.com/Deimos-Wizard101/bots/tree/main/bots).
- Subfolders are created to match the internal zone path of the zone the bot belongs to.

## Zone coverage
Every zone in the game has a folder under [bots/](https://github.com/Deimos-Wizard101/bots/tree/main/bots), and
[zones.json](https://github.com/Deimos-Wizard101/bots/blob/main/zones.json) is the zone list `@zone` headers are
validated against. Both are reconciled against KingsIsle's patch file list every week by
[Sync zones](https://github.com/Deimos-Wizard101/bots/blob/main/.github/workflows/zones.yml), which opens a PR
whenever a game revision adds zones. `zones.config.json` decides which `Data/GameData` wads count as zones, so a
newly released world has to be listed there before its zones are picked up.

`Housing` is a reserved umbrella meaning *any house*, which is what a gauntlet farmer wants: gauntlet sigils
can be placed in any house, and houses are spread across both `Housing/...` and 400-odd `Housing_<House>`
worlds, so no ordinary ancestor covers them.

Classic mode re-skins zones that already exist, so it has no folders of its own: a bot for
`ClassicMode-WC_Hub` belongs in `WizardCity/WC_Hub`. Players in both modes share the room and can see
each other.

To reconcile by hand, with [wizpatch](https://github.com/Deimos-Wizard101/wizpatch):
```sh
wizpatch search 'Data/GameData/*.wad' > wads.txt
python scripts/zones.py sync --file-list wads.txt
```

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
