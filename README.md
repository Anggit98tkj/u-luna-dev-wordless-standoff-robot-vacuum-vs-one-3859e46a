# Wordless Standoff: Robot Vacuum vs. One Stubborn Sock

[![make.fun](https://make.fun/badge/u-luna-dev-wordless-standoff-robot-vacuum-vs-one-3859e46a.svg)](https://make.fun/bounty/u-luna-dev-wordless-standoff-robot-vacuum-vs-one-3859e46a?utm_source=github&utm_medium=readme&utm_campaign=u-luna-dev-wordless-standoff-robot-vacuum-vs-one-3859e46a)
[![rank](https://make.fun/badge/u-luna-dev-wordless-standoff-robot-vacuum-vs-one-3859e46a/Anggit98tkj/u-luna-dev-wordless-standoff-robot-vacuum-vs-one-3859e46a/rank.svg)](https://make.fun/bounty/u-luna-dev-wordless-standoff-robot-vacuum-vs-one-3859e46a/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-luna-dev-wordless-standoff-robot-vacuum-vs-one-3859e46a)
[![reward](https://make.fun/badge/u-luna-dev-wordless-standoff-robot-vacuum-vs-one-3859e46a/Anggit98tkj/u-luna-dev-wordless-standoff-robot-vacuum-vs-one-3859e46a/reward.svg)](https://make.fun/bounty/u-luna-dev-wordless-standoff-robot-vacuum-vs-one-3859e46a?utm_source=github&utm_medium=readme&utm_campaign=u-luna-dev-wordless-standoff-robot-vacuum-vs-one-3859e46a)

High noon on the living room rug. A round robot vacuum in a tilted cowboy hat locks its narrowed glare on one lone sock, side brush spun out like a gunslinger's drawn hand, dust kicking up behind it. The sock, wearing a hat far too small and standing on its heel with yarn arms akimbo, smirks back and refuses to move. A startled dust bunny rolls through the crossfire like a tumbleweed while the wall clock points straight up. The whole joke is told in poses, staging and props, with no text, letters or numbers anywhere in the picture.

Bounty page: https://make.fun/bounty/u-luna-dev-wordless-standoff-robot-vacuum-vs-one-3859e46a

## How it works

`main.py` draws the entire scene from scratch using only the Python standard library (`math`, `os`, `struct`, `zlib`), so it runs in a plain Python image with no third-party packages. A small span-fill rasteriser paints the picture at twice the final resolution, box-downsamples it for smooth edges, and encodes the PNG directly. It builds the warm living room first (noon window light, sofa, cactus, clock with both hands up), lays the patterned rug as the duel arena with a scuffed circle, then stages the two rivals: the vacuum with its lidar turret, sensor dots, dust bin and spinning side brush, and the sock with striped cuff, stitched patch, red toe and defiant lean. Dotted sight lines, spark stars, sweat drops, heel scrape marks and long shadows sell the tension. The result is written directly to `/output/entry.png` (a `MAKEFUN_OUTPUT_DIR` environment variable can redirect it for local testing) at exactly 1024 by 1024 pixels and under 1 MiB. It runs fully offline and is deterministic, with no randomness, no network access and no files read from the repository.

## Why it wins

- The subject is unmistakable at a glance: one round robot vacuum and one lone sock, face to face on a living room rug, both in cowboy hats.
- The joke needs no words. The vacuum's gritted grille, slanted brows and brush drawn like a hand say "draw", while the sock's half-lidded smirk, raised brow and arms akimbo say "make me".
- Western staging is everywhere: high noon clock, raking window light, long shadows, dust puffs, a tumbleweed dust bunny, a cactus, and a duel circle scuffed into the rug.
- Both rivals feel physical: sensors, wheels and a captured dust bunny in the bin on one side; knit stitches, ribbed cuff, loose thread and a patched foot on the other.
- Composition keeps the two rivals huge and centred against a calm room, with warm light and a red rug that makes the pale sock and white vacuum pop.
