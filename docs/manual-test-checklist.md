# Manual test checklist

Run at every release candidate (`v1.0.0-rc.N`) on the draft release's
artifacts, before publishing. Copy this list into the release issue, tick each
item, and note the OS, hardware and anything unexpected next to it. An item
passes only if every listed criterion holds; anything else is a failure with a
note.

Tester: ______  Release: ______  OS / machine: ______

## Install
- [ ] **Artifact for your OS.** Download the archive for your platform from the
  draft release and check it against `SHA256SUMS` (`shasum -a 256 -c` /
  `sha256sum -c` / `Get-FileHash`).
  *Pass:* the checksum matches; the archive unpacks to `openrustyrian2000/`
  (Linux, Windows) holding the binary, `get-data.sh` (`get-data.ps1` on
  Windows), `README.txt`, `COPYING` (`COPYING.txt` on Windows) and
  `licenses/SDL2.txt`, or (macOS) to `OpenRustyrian2000.app` with
  `get-data.sh` and `README.txt` beside it; no archive contains `data/` or any
  Tyrian file.
- [ ] **No data yet.** Before installing the data, start the game (macOS:
  right-click → Open once, since builds are not notarized).
  *Pass:* it exits with "The Tyrian data files were not found." followed by a
  second message naming https://www.camanis.net/tyrian/tyrian2000.zip and the
  user data directory (`~/.config/openrustyrian2000/data`, or under
  `$XDG_CONFIG_HOME`; `%APPDATA%\openrustyrian2000\data` on Windows).
- [ ] **Data install.** Run `sh get-data.sh` (Linux, macOS) or
  `powershell -ExecutionPolicy Bypass -File get-data.ps1` (Windows) as
  `README.txt` says; on one OS, also install by hand instead (download the
  zip, extract its files flat into the user data directory).
  *Pass:* the script downloads the zip, reports a matching SHA-256 and the
  files it installed; the user data directory then holds `tyrian1.lvl` …
  `tyrian5.lvl` with lowercase names; the game started from any directory
  (and the macOS app opened from Finder) shows the logos and then the title
  menu, and the macOS app still passes `codesign --verify --deep`.

## Play
- [ ] **Episode 1, levels 1–3, keyboard.** New game, episode 1, Normal; play
  through levels 1, 2 and 3 using the keyboard only, visiting the shop between
  levels.
  *Pass:* each level loads, plays and ends with the level-complete screen; ship
  movement, fire, sidekicks and the shop respond; no crash, hang or visual
  corruption.
- [ ] **Episode 1, levels 1–3, gamepad.** Repeat with a gamepad (set it up in
  Setup if needed).
  *Pass:* as above, with every action reachable from the gamepad.
- [ ] **Every scaler, windowed and fullscreen.** In Setup → Graphics, select
  each scaler (None, 2x, 3x, 4x, Scale2x, Scale3x, hq2x, hq3x, hq4x) and each
  scaling mode, once windowed and once fullscreen, and play a few seconds of a
  level with each.
  *Pass:* the picture is correct for each (no garbage, no stretching beyond the
  chosen mode); switching never crashes; the choice is kept after restarting
  the game.
- [ ] **Audio and music.** Play with music and sound effects on; change both
  volumes in Setup → Sound.
  *Pass:* the title and level songs play without dropouts or distortion;
  effects play with weapons, explosions and menus; the volume changes are
  audible and persist after a restart.
- [ ] **Episode 5.** New game, episode 5 (Hazudra Fodder); play its first
  level to the end and visit the shop.
  *Pass:* the episode is offered, its levels, enemies and music load and play
  without crash or corruption.
- [ ] **Timed battle.** Choose Timed Battle from the game-mode menu, pick a
  battle and play it until the timer ends; then open the high scores.
  *Pass:* the battle runs with its timer, ends with a score (the cash
  collected), and the score appears on that battle's high-score board, which
  persists after a restart.
- [ ] **Super arcade ships.** Win a one-player arcade game (or use a code
  from a previous run): the end screen names the next ship
  ("Type … at Title"); type that code on the title screen.
  *Pass:* the code starts a super arcade game with that ship and its special
  weapons; picking up weapons in it gives the ship's own arcade weapons.
- [ ] **Mouse buttons.** Setup → Mouse: change the action of each button,
  play a few seconds of a level using the mouse, then reset to defaults.
  *Pass:* every button does the configured action in game; the mapping
  persists after a restart and the reset restores the defaults.
- [ ] **Save and load.** Save the game from the Game Menu, once in a free
  slot and once over an existing save, quit to the title, and load the slots.
  *Pass:* saving over a used slot asks "Are you sure you want to save?",
  showing the new and the original save name, and No keeps the old save;
  the loaded game has the same episode, level, cash and ship equipment as
  when saved, and a save made by the C reference (`vendor/opentyrian`, same
  `tyrian.sav` format) loads as well.
- [ ] **Jukebox.** Setup → Jukebox: step through songs, stop, restart, play
  sound effects.
  *Pass:* every song plays and the controls do what the on-screen help says.
- [ ] **Destruct.** Type `DESTRUCT` on the title menu and play one round.
  *Pass:* the game starts, the round ends with a winner, and Escape returns to
  the title.
- [ ] **LAN netplay, openrustyrian2000 against openrustyrian2000.** On two
  machines on one LAN, run the release on both with
  `--net=<other host> --net-player-number=<1|2> --net-port=<port>`; play
  episode 1 level 1 together.
  *Pass:* both connect, the level stays in step on both screens to its end, and
  neither reports "unsynchronized".
- [ ] **Netplay against the C reference.** `cargo xtask crossplay` at the
  release tag (the C reference `vendor/opentyrian` as player 1, the Rust
  engine as player 2, over UDP on 127.0.0.1).
  *Pass:* it reports success: both connect and the simulation stays equal
  through the level. KScl's OpenTyrian2000 builds and upstream OpenTyrian are
  not checked as peers: their game (2.1 data) or netcode differs from the merged
  reference the port follows.

## Performance
- [ ] **Frame time on the dev Mac.** Run
  `openrustyrian2000 --perf-log perf.csv --input-script tests/scenarios/demo-menu.ots --until-ms 60000`
  windowed on the development Mac, then take the 99th percentile of
  `sim_us + render_us` over the frames of `perf.csv`. Those two columns are
  the game's own work; time blocked in `SDL_Delay` (`delay_us`) and in the
  vsync-paced `SDL_RenderPresent` (`present_us`) is logged separately.
  *Pass:* p99 < 5 ms (5000 µs). Record the measured p99 in the release issue.

## Result
- [ ] All items pass, and the results are recorded in the release issue.
