# Standings

The selected node identifies its latest Commander FID. Standings combines that commander's events across all nodes in timestamp order, preserving history when commanders switch and later return. Histories without a FID stay node-local; matching commander names alone never combines accounts.

Open **SHIP → Standings** for the selected node's reputation, current-system factions, career/navy ranks, and permits. The page refreshes every five seconds. Rank progress and superpower reputation are session-start journal snapshots: return to the game's main menu and load back in to refresh them after donations or missions.

## Permits

Permits display as system names flowing left to right, five across on desktop and two across on narrow screens. A small label distinguishes confirmed entries from rank-inferred ones; hover or focus to see the requirement and any recorded award date. Rank inference is not proof that the game has granted the permit.

The list combines three inputs:

- **Commander confirmed:** permits explicitly supplied by the user, stored against the journal Commander FID.
- **Rank unlock:** achieved Federation/Empire ranks and Elite career ranks automatically add their system permits. Both startup Rank and later Promotion events count; 100% Progress and reputation alone do not. CQC Elite does not imply CQC Prestige.
- **Journal award:** MissionCompleted.PermitsAwarded adds newly recorded awards.

Names are deduplicated without regard to case. If both a journal award and a manual confirmation name the same permit, the recorded award and its date take precedence. Current-system permits are bold. Double-click, tap, or focus a system and press Enter to open Controls with the system filled in. Plotting/travel still requires the operator's action. On a hub, that link carries the selected node and Controls keeps it as the browser's viewed node.

There is no verified complete permit inventory in the local game exports. Special/event permits absent from the journal require confirmation; the app cannot detect their revocation or expiry.

## Confirm an existing permit

Run this on the hub or standalone server, using its configured journal database and the commander's FID from a Commander event:

```sh
uv run python3 tools/confirm_permits.py --db .control_room_journal.sqlite3 --commander F12345678 "Sol" "Example Permit Alpha"
```

The command adds or updates only the named confirmations. It refuses to create a missing database. Confirmations live in the database's `confirmed_permit` table, separately from raw journal events, and survive restarts. Back up this database before rebuilding or replacing it: journal replay and snapshot imports do not restore confirmations. Nodes using the same FID in that database share confirmations. A separate hub database needs the confirmations entered there; they are not peer journal events and are not synced through the journal outbox.

Navy permit thresholds follow the [NEWP rank guide](https://newp.io/superpowerrank). Summerland stays at Baron (rank 7): a [first-hand permit report at Baron](https://www.reddit.com/r/EliteDangerous/comments/m8epzx) supports this, while an [older Fuel Rats table](https://confluence.fuelrats.com/plugins/viewsource/viewpagesrc.action?pageId=55133294) lists Lord. Treat rank-derived entries as inference until the game confirms them. Elite career unlocks follow the [permit reference](https://elite-dangerous.fandom.com/wiki/Permits/Independent). Mission awards are documented in [Frontier's Journal Manual](https://hosting.zaonce.net/community/journal/v38/Journal_Manual_v38.pdf), section 8.22.
