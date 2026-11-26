# Bit Jumper

80s arcade style jump & run for the Badgeware Tufty 2350, played with the QwSTPad. Guide Bit the robot through three side-scrolling levels (MEADOW, SUNSET, CASTLE) of rising difficulty to the checkered flag.

**Controls:** ◀/▶ run · A jump (hold = higher) · B held sprint · + start/pause · − (paused) quit, (title) leave
**Without a pad:** badge A = left, C = right, B = jump, DOWN = sprint, UP = start

Stomp blobs and bats, jump over spiky beetles, and bump star blocks for coins, a shield battery or an extra life. Every level has a checkpoint and a time limit. The QwSTPad LEDs show your lives (4). Top 5 scores with initials are saved to `/state/bit_jumper.json`. On battery the badge sleeps after 5 minutes without input (`powersave.py`); A/B/C/UP/DOWN wake it.

**Install:** copy this folder to `TUFTY/apps/bit_jumper` (double-tap RESET for disk mode). Keep the folder name.
