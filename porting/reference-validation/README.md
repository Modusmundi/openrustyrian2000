# T2K reference validation: fork (kscl/master aad5aca) vs reference (t2k-26e40a2 615827d)

The reference is upstream OpenTyrian 26e40a2 plus the fork's Tyrian 2000 changes. It is compared with the original fork on Tyrian 2000 data (`data/ (cargo xtask fetch-data)`) in two ways:

- **Game logic:** a state dump of every level-loop frame during the five attract-mode demos.
- **Files:** the user files (`tyrian.cfg`, `tyrian.sav`, `opentyrian.cfg`) written on a clean first run, and again after re-loading them.
- **Coverage extension (phase 3):** 20 generated demos covering all five episodes, bank-2 weapons, the Tyrian 2000 ships and sidekicks and the Tyrian 2000 level events, plus scripted menu sessions (shop, save/load, timed battle, Super Arcade, Super Tyrian, two-player arcade, ship specs, weapon simulator). See the sections from "Phase 3" on.

Frame pacing is not compared; upstream changed it on purpose (9201303, 26e40a2).

## Result

- **Demos:** all five demos give byte-identical dumps on both sides. That is 18,531 frames, plus the begin and end state of each level and the RNG state at exit. Each side's dumps are also identical across two runs.
- **Files:** `tyrian.sav` and `opentyrian.cfg` are byte-identical. `tyrian.cfg` differs in 4 bytes on the first run. Re-loading the files changes 2 more bytes on the fork side and 1 on the reference side. Every difference comes from upstream commit 1c34d1b (see "Explained differences").
- **Phase 3, synthetic demos:** 40 demo plays (20 demos, each as generated and with the ship kept invulnerable), 142,265 frames, identical on both sides and across runs.
- **Phase 3, scripted sessions:** 10 sessions. Shop, save/load, the Savara timed battle with its high-score entry, all Super Arcade starts, two-player arcade, ship specs and the weapon simulator match frame for frame, checkpoint for checkpoint. Three sessions differ from the frame the dead ship's game-over screen ends (upstream 501e898), and the user files differ only in the upstream 1c34d1b ways. Every difference is explained in "Phase 3: explained differences".
- **No translation bug was found**, so `fixes/` is empty.

## Layout

| Path | What |
|---|---|
| `fork/` | git worktree of `kscl/master` (aad5aca) with the instrumentation applied (uncommitted) |
| `ref/` | git worktree of `t2k-26e40a2` (615827d) with the instrumentation applied (uncommitted) |
| `patch/t2kdump-fork.patch`, `patch/t2kdump-ref.patch` | The instrumentation as one unified diff per tree. Both add exactly the same lines (`diff <(grep '^+[^+]' a) <(grep '^+[^+]' b)` is empty). Only the context differs, plus where the demo-begin hook sits: fork `mainint.c` `load_next_demo()`, ref `demo.c` `beginPlayDemo()`. |
| `build.sh` | builds both instrumented binaries |
| `run.sh` | one headless, deterministic run |
| `runall.sh` | every run used here, then `compare.sh` |
| `compare.sh` | summary; its last output is in `out/compare.txt` |
| `out/<run>/` | `state.txt` (dump), `stdout.txt`, `exit.txt`, `xdg/opentyrian2000/` (user files after the run), `before/` (user files before the run), `files/` (every distinct user file written, numbered), `shots/` (session screenshots, PNG) and `grid.png` (all of them tiled) |
| `gen/t2kdata.py` | reader for the T2K data: episode scripts (`levelsN.dat`), level events (`tyrianN.lvl`), item tables (ports, ships, sidekicks, specials, shields) |
| `gen/mkdemos.py` | synthetic demo generator: writes `out/synth/batchN/` (a copy of the data directory made of symlinks with `demo.1..5` replaced), `batchN.diff` and `demos.txt` |
| `gen/coverage.py` | per demo: frames played, level events executed, and which of them are Tyrian 2000 events |
| `gen/savediff.py` | decrypts two `tyrian.sav` files and lists the differing plaintext bytes, checksums and high-score tail bytes |
| `synth.sh`, `synth-compare.sh` | play every batch on both sides (twice, as generated and invulnerable) and compare; output `out/synth-compare.txt` |
| `sessions/` | the input scripts `s1`..`s5`, `ep5-prefix.txt` (shared opening of s1) and `userdir-lowscores/` (user files whose timed-battle high scores are 0) |
| `sessions.sh`, `sessions-all.sh`, `sessions-compare.sh` | play sessions on one side; all sessions on both sides twice; compare, output `out/sessions-compare.txt` |
| `compare3.py` | stream-wise comparison of two dumps (level frames, checkpoints, files, high scores, simulator, labels, exit RNG) |
| `shots2png.sh`, `grid.py` | screenshot conversion (macOS `sips`) and tiling (Pillow) |
| `fixes/` | proposed reference fixes (none needed) |

## Rebuild and rerun from scratch

```sh
REPO=../opentyrian2000   # clone of github.com/Modusmundi/opentyrian2000 with `git remote add kscl https://github.com/KScl/opentyrian2000 && git fetch kscl`
git -C $REPO worktree add --detach porting/reference-validation/fork kscl/master    # aad5aca
git -C $REPO worktree add --detach porting/reference-validation/ref  t2k-26e40a2    # 615827d
git -C porting/reference-validation/fork apply porting/reference-validation/patch/t2kdump-fork.patch
git -C porting/reference-validation/ref  apply porting/reference-validation/patch/t2kdump-ref.patch
porting/reference-validation/build.sh      # make WITH_NETWORK=false in each tree (SDL2_net is not installed; sdl2-compat via pkg-config sdl2)
porting/reference-validation/runall.sh     # ~11 min wall clock (demos play in real time, 6 in parallel)
```

Single runs:

```sh
porting/reference-validation/run.sh fork/opentyrian2000 out/x 5          # play demo.1..demo.5, dump, exit
porting/reference-validation/run.sh ref/opentyrian2000  out/y 0          # clean first run: halt at the first title-screen idle
porting/reference-validation/run.sh ref/opentyrian2000  out/z 0 DIR      # same, starting with the user files in DIR
T2K_NO_DEMOSEED=1 porting/reference-validation/run.sh fork/opentyrian2000 out/w 5   # fork's own demo RNG behaviour
```

Phase 3:

```sh
porting/reference-validation/synth.sh              # ~20 min: generate the demos, 4 batches x 2 variants x 2 sides x 2 runs
porting/reference-validation/synth-compare.sh > porting/reference-validation/out/synth-compare.txt
porting/reference-validation/sessions-all.sh       # ~10 min: 10 sessions x 2 sides x 2 runs, then out/sessions-compare.txt
porting/reference-validation/sessions.sh fork x s3-sa-lizard     # one session on one side -> out/sess-s3-sa-lizard-fork-x
T2K_SCRIPT=$PWD/my.txt porting/reference-validation/run.sh fork/opentyrian2000 out/my -   # any script; "-" = no automatic demos
python3 porting/reference-validation/compare3.py A/state.txt B/state.txt                # compare any two dumps
```

Each run uses this environment:

- **Clean environment:** `env -i`.
- **Fresh user directory:** `HOME`/`XDG_CONFIG_HOME=out/<run>/xdg`.
- **Headless:** `SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy`.
- **Fixed clock:** `TZ=UTC T2K_TIME=946684800` (2000-01-01). Both `time()` calls are pinned: the RNG seed and `xmas_time()`. Today is in December, which would otherwise enable Christmas mode and block on `xmas_prompt`.
- **Command line:** `-t data/`.

## Instrumentation (t2kdump)

Everything is inert unless its environment variable is set.

**Time pinning**
- `T2K_TIME` → `t2k_time()` replaces `time(NULL)` in `main` (RNG seed) and in `xmas_time()`.

**Running the demos unattended**
- `T2K_AUTODEMO=n` makes the title-screen idle test (`SDL_GetTicks() - idleStartTick > 30000`) true at once, so the demos start without waiting.
- After `n` demos it calls `JE_tyrianHalt(0)`, the same path as quitting from the title screen, which saves the config.
- `n=0` therefore gives a clean "start, reach the title screen, quit" run.

**State dump: `T2K_STATEDUMP=path`**
- One line per level-loop iteration (`F`). The hook sits at the end of the loop in `JE_main`, after `JE_handleChat()` and before the `reallyEndLevel` test.
- Also written:
  - `LEVEL` + `B` (frame 0) before `level_loop:`
  - `END` at `start_level:`
  - `DEMO n` at demo begin
  - `HALT` with the RNG state at exit
- Fields:
  - Frame, `episodeNum`, `mainLevel`, `curLoc`, `eventLoc`, `difficultyLevel`.
  - For both players: `is_alive`, x, y, armor, shield, cash (Tyrian's score), `*lives`, `weapon_mode`, front/rear weapon id:power, sidekicks, special, generator, superbombs, `exploding_ticks`, `invulnerable_ticks`, sidekick ammo.
  - Active enemy count and an FNV hash. It covers each enemy with `enemyAvail != 1`: index, avail, ex, ey, exc, eyc, armorleft, enemytype, linknum, evalue.
  - Player-shot count and hash (`shotAvail != 0`: index, ticks, shotX, shotY, shotDmg).
  - Enemy-shot count and hash (`!enemyShotAvail`: index, sx, sy, sdmg).
  - RNG:
    - `rng=`: the number of `mt_rand()` draws since the previous line. It is found by stepping a shadow copy of the Mersenne Twister until it matches the live state; -1 would mean a reseed, which never occurred.
    - `ri=`: the state index.
    - `rn=`: the next value. It is peeked from a copy, so nothing is consumed.
- All these fields have the same types and meaning in 26e40a2 and in the fork; the struct definitions were checked with `diff`.
- The RNG state is read through `t2k_mt_snapshot()`, appended to `mtrand.c` with `#ifdef MT_RAND_N`: the reference uses upstream's `MtState mt_global` (2cb21cf), the fork its static `x[]/p0/p1/pm`.

**Demo seeding**
- In demo begin, the dump reseeds with `mt_srand(32402394)` right after the demo file is opened. That is the seed and the point of upstream `beginPlayDemo()` (6a89329), so on the reference it only repeats the reference's own call.
- On the fork it emulates 6a89329. Without it, the fork plays each demo from whatever RNG state startup and earlier demos left behind, and the two sides differ by design (shown below with `T2K_NO_DEMOSEED=1`).

**Phase 3 additions** (same rules: inert unless the variable is set, identical added lines in both trees)
- Extra hooks, at the same logical points in both trees:
  - the start of the SDL event pump (fork `service_SDL_events`, ref `handleSdlEvents`): scripted input;
  - around the `JE_itemScreen()` call in `JE_loadMap`: labels `itemscreen` / `itemscreen-exit` and an `ITEMS itemscreen-exit` checkpoint;
  - after both `JE_highScoreCheck()` calls: a `HISCORE` line and label `hiscore`;
  - at the end of `JE_weaponSimUpdate()`: a `SIM` line;
  - after the user files are written (fork `JE_saveConfiguration`; ref `saveConfiguration` and `saveSaves`, because the ref writes them in two functions): `FILE` lines.
  - The two patches' added lines differ only by these consequences of the ref's layout: one more `t2k_files();` (ref `saveSaves`) and one more `#include "t2kdump.h"` (ref `mainint.c`, where the fork already had it for the demo hook).
- New knobs:
  - `T2K_DEMO_DIFF=a,b,...` sets `difficultyLevel` for demo 1, 2, ... at level begin (demo files carry no difficulty).
  - `T2K_DEMO_INVUL=1` keeps player 1's `invulnerable_ticks >= 2` during demos, so a random-input demo survives long enough to reach the late, Tyrian 2000-specific events. It is the game's own invulnerability (enemy shots and collisions are skipped), applied identically on both sides.
  - `T2K_SCRIPT=file` drives the game from a script; `T2K_FILEDIR`, `T2K_SHOTDIR` receive the written user files and the screenshots. The script language is documented at the top of the script section in `t2kdump.c`: `wait ms`, `label name`, `frames n`, `sims n`, `key`, `down`, `up`, `type text`, `hold keys...`, `shot`, `mark`, `halt`.
- New lines:
  - `ITEMS tag ...`: episode, level, next level, difficulty and initial difficulty, the mode flags (Super Arcade ship, Super Tyrian, one-player arcade, two-player, galaga, timed battle and its selection), and for both players cash, ship, generator, shield, both weapons with power, sidekicks, special, sidekick series and level, the stored SA mode, armor, initial armor, shield max, lives, rear mode. Written at every level begin, at `itemscreen-exit` and at script `mark`s.
  - `LABEL name n`, `STEP n ...` (script progress), `SHOT name n hash=` (screen hash over the RGB of every pixel), `SIM n ...` (player and sidekick positions, rear mode, player-shot count and hash, RNG), `HISCORE` (all 20×3 Tyrian 2000 tables and the 22 save-slot high scores), `FILE name n len hash` (one line per distinct content of each user file).
- How the script stays in step on both sides:
  - Menus are input driven, so menu steps wait in milliseconds after the previous step; the waits are long enough for both trees.
  - **Inside a level the script advances only at the end of a level frame.** The fork polls events mid-frame, the ref once at the end of the loop (upstream bdab235), so an event-pump-driven step would land one frame apart; the first session runs differed by exactly that (`x=98` vs `x=100` one frame after a hold began). Level input is `hold`, written straight into `keysactive[]` at the end of a frame, so both trees read it on the next frame.
  - **In the shop's weapon-simulator submenus, waits count simulator frames** (`sims n`), so each key lands on the same simulator frame on both sides; wall-clock waits there made even the fork differ from itself.
  - **`type`** sends one character per pump, 400 ms apart: `SDL_KEYDOWN`, then `SDL_TEXTINPUT` only while SDL text input is active (as SDL does), then `SDL_KEYUP`. The fork reads text events (it never stops SDL's default text input, and keeps only the last `SDL_TEXTINPUT` of a pump); the ref reads key syms for the secret codes and starts text input only for name entry. Sending both TEXTINPUT and KEYDOWN at the title reset the ref's code progress, and typing faster lost letters in the fork.
  - sdl2-compat 2.32 crashes in `SDL_PushEvent` for `SDL_TEXTINPUT`, so `push_text()` pushes the SDL3 event to the SDL3 library sdl2-compat runs on (found through dyld), from storage that outlives the event; with native SDL2 it pushes the SDL2 event.
  - A `frames` wait is skipped once no level is running (the ship died and the level ended), so a script never stalls on frames that will not come.

## Results per demo

Frames are `F` lines. Each comparison also includes the `B` and `END` lines of the level.

| Demo | Level (file) | Frames fork / ref | fork vs ref (both runs a = b) | Unmodified fork (`T2K_NO_DEMOSEED=1`) vs ref |
|---|---|---|---|---|
| demo.1 | TYRIAN (9) | 6634 / 6634 | identical | differs from frame 0: `ri=575 rn=c0826621` vs `ri=400 rn=6cf655c8` |
| demo.2 | SAVARA (12) | 4988 / 4988 | identical | differs from frame 0: `ri=43` vs `ri=400` |
| demo.3 | SOH JIN (13) | 2193 / 2193 | identical | differs from frame 0: RNG, and cash carried over from demo 2 (18352 vs 18452) |
| demo.4 | MINES (7) | 1734 / 1734 | identical | differs from frame 0 (RNG, cash) |
| demo.5 | DELIANI (5) | 2982 / 2982 | identical | differs from frame 0 (RNG, cash) |
| exit | `HALT` after 5 demos | — | identical: `ri=269 xh=fbb4f81d rn=48626ef5` | — |

- **RNG traffic:** the seeded runs draw 15,769 `mt_rand()` values over all frames, at most 72 in one frame. 400 more are drawn between the demo reseed and frame 0 of each level, in level load and starfield setup. All of these sequences match exactly.
- **Startup RNG:** the clean first run reaches the title screen with an identical generator state on both sides (`HALT demos=0 ri=175 xh=61413101 rn=83da0a3b`).
  - That covers seed → `JE_loadHelpText` → default saves (random high scores) → title screen.
  - So the merge report's claim that moving `loadConfiguration` before `JE_paramCheck` keeps the `mt_rand` sequence holds.
  - The identical `tyrian.sav` confirms it again: its default high scores and names come from `mt_rand()`.
- **Second run** (valid user files present, so no random defaults): identical state on both sides (`ri=1 xh=05b0f0eb`).

### Explained difference: the unmodified fork's demo RNG

- **Commit:** upstream 6a89329, "Refactor demo playback and recording and improve repeatability".
  - It added `mt_srand(32402394)` to `beginPlayDemo()`.
  - It also dropped `bonusLevelCurrent = false` from the demo loader.
- **Fork behaviour:** the fork never reseeds for a demo (`load_next_demo()`), so its demos depend on the RNG state left over from before.
  - With the fixed clock that state is reproducible: fork-noseed a = b.
  - It still differs from the reference's state from frame 0 of every demo. The first differing fields are only `ri`/`rn`; the rest of demo 1's frame-0 line is equal.
  - From demo 3 on, cash differs as well, because cash carries over from the previous demo on both sides and the earlier unseeded demos ended differently.
- **Expected upstream change.** It is not a translation bug.
- **Dropped `bonusLevelCurrent` reset:** this cannot be observed.
  - During a demo, `JE_loadMap` skips the episode parse.
  - Every remaining read of `bonusLevelCurrent` is either inside `if (!playDemo)` (tyrian2.c `JE_main` `start_level`) or OR'ed with `playDemo` (the game-over test).

Upstream commits that change frame pacing, event polling or logos do not show up in the per-frame logic dump:

- 9201303 (Slow-speed pacing)
- 26e40a2 (present after delay)
- bdab235 (poll events once per loop; the dump hook runs before the reference's `handleSdlEvents()`)
- f6b6e31 (logos again after a demo ends)

The exit RNG state after all five demos and the title-screen returns in between is identical too.

## User files

`cmp -l` offsets below are 1-based, as `cmp` prints them; field offsets are 0-based.

`tyrian.cfg` is 28 bytes. Its layout, identical in both trees:

| Offset | Field |
|---|---|
| 0 | background2 |
| 1 | gameSpeed |
| 2 | inputDevice_ |
| 3 | jConfigure |
| 4 | versionNum |
| 5 | processorType |
| 6 | midiPort |
| 7 | soundEffects |
| 8 | gammaCorrection |
| 9 | difficultyLevel |
| 10–13 | joyButtonAssign |
| 14–15 | tyrMusicVolume (LE) |
| 16–17 | fxVolume (LE) |
| 18–19 | input devices |
| 20–27 | dosKeySettings |

### Clean first run, fork vs ref

| File | Result | Explanation |
|---|---|---|
| `tyrian.sav` (4722 B) | identical | — |
| `opentyrian.cfg` | identical | Includes the fork's `[mouse]` section. |
| `tyrian.cfg` byte 14 (`cmp` 15) | 0xBF (191) vs 0xDF (223) | Default music volume. Upstream **1c34d1b** ("Rewrite reading and writing of config and saves") changed the invalid-cfg defaults from 191 to 223. Affects audio only. |
| `tyrian.cfg` byte 16 (`cmp` 17) | 191 vs 223 | Default effects volume, same commit 1c34d1b. |
| `tyrian.cfg` bytes 18–19 (`cmp` 19, 20) | 1, 2 vs 0, 0 | The fork reads and writes the global `inputDevice[2]` = {1, 2} here. 1c34d1b decoupled these bytes into `inputDevice1/2`, which are read and written back unchanged (default 0) and never fed into `inputDevice[]`. The runtime `inputDevice[]` is still {1, 2} on both sides; it is also set per save slot by `JE_loadGame`. |

Equal bytes that depend on a merge decision:

- Byte 4, `versionNum`, is 3 on both sides.
- 1c34d1b would write 2 ("Game resets version number"). The merge (79d1ebf) kept the fork's 3, as described in [`merge-report.md`](merge-report.md).

### Second run on existing files

Each side was started on its own files and on the other side's files.

| Run | Changed by the run | Explanation |
|---|---|---|
| fork on fork files (`fork-files2`), fork on ref files (`fork-files-from-ref`) | `tyrian.sav` bytes 2496 and 2500 (`cmp` 2497, 2501) | A fork bug that upstream **1c34d1b** fixed. In `JE_loadConfiguration` the fork reads `editorLevel = (saveTemp[2497] << 8) \| saveTemp[2496]`, but `JE_saveConfiguration` writes `saveTemp[2496] = hi, saveTemp[2497] = lo`. Each load/save therefore swaps the two bytes. Decrypting the save confirms it: plaintext 2496/2497 change from 03 20 to 20 03, so editorLevel goes from 800 to 0x2003. That changes ciphertext byte 2496 and the order-dependent (multiplicative) checksum byte 2500. 1c34d1b reads and writes `editorItemAvail[98..99]` in the same order, so the reference's re-save is stable. |
| ref on ref files (`ref-files2`), ref on fork files (`ref-files-from-fork`) | `tyrian.cfg` byte 3 (`cmp` 4): jConfigure 0 → 1 | Upstream **1c34d1b** added `if (jConfigure == 0) jConfigure = 1;` when a valid cfg is loaded. jConfigure is a DOS-setup field with no gameplay effect. |
| all four | `opentyrian.cfg` unchanged | — |

Cross-loading works both ways:

- The reference accepts the fork's files without warnings and vice versa.
- After the editorLevel swap described above, the fork's re-save of the reference's `tyrian.sav` equals its re-save of its own.
- One behavioural side effect, in the fork only: a fork that loads a reference-written `tyrian.cfg` takes `inputDevice[] = {0, 0}` ("any device") from bytes 18–19 until a save slot is loaded. This comes from 1c34d1b's field decoupling, and only in that direction.

## Coverage and limits

- **What the attract demos exercise:** five single-player episode-1 data levels (`ep=1`), keyboard-replay input, `difficultyLevel` 2 at level start (it drops to 1 partway through demos 2 and 3, identically on both sides), and no super-arcade, two-player, galaga, timed-battle, shop, bonus-level or Destruct paths. Phase 3 below covers most of those; galaga, bonus levels, Destruct and the network game remain uncovered.
- **Demos seem to desync** [INFERENCE]: the player dies in demos 1–3 (`alive=0` at `END`) on both sides and in the unseeded fork. That suggests the recordings desync from the original DOS game in OpenTyrian itself. It is the same on both sides, so it does not affect this comparison.
- **Cash carries over between demos** on both sides (demo n starts with demo n−1's cash). This is fork behaviour that the reference keeps.
- **Build flags:** the instrumentation was built with each tree's own Makefile flags (`-O2`, Apple clang), not the oracle flags in `crates/oracle/build.rs`.

## Phase 3: synthetic demos

`gen/mkdemos.py` writes 20 demo files in the demo format both trees read (fork `load_next_demo`, ref `beginPlayDemo`: header with episode, level name, level file number, both weapons and powers, SA mode, sidekicks, generator, shield, special, ship, song; then `(keys, wait)` records). The input is a fixed-seed random stream of 7,000 frames: movement segments, fire 85% of the time, occasional rear-mode toggles, and long sidekick-button holds for the charging sidekicks. The demos are played five per data overlay (`out/synth/batchN`, symlinks to the data with `demo.1..5` replaced) through the normal attract-mode path, with `T2K_DEMO_DIFF` giving each demo a difficulty from 1 to 9. The full list is in `out/synth/demos.txt`.

- **Levels:** 2-4 per episode; episode 5 includes SAVARA (event 83), MINERS, CORAL and FRUIT (58; CORAL also 59 and 68) and STATION (84/85); episode 4 includes CORE (68), BRAINIAC and SQUADRON (99).
- **Loadouts:** front ports 46 People Pretzels and 47 Dragon Flame (they fire bank-2 weapons 1001-1023), all six rear-mode ports, ships 13-18 (the Tyrian 2000 ships), charging sidekicks 3 (Charge Cannon) and 12 (Zica SuperCharger), the new sidekicks 31 and 32, tracking sidekicks 16, 19 and 30, all generators, shields 3-11, specials 1, 2, 3, 5, 7, 9, 11, 12.
- **Specials above 12** (e.g. 18, 24, 25) have item graphics beyond the power-up sprite sheet and crash both trees identically (SIGBUS in `blit_sprite2x2` from `JE_inGameDisplays`); the generator avoids them.
- **Two variants per batch:** as generated (`nat`: the random ship dies within 160-4,000 frames) and `T2K_DEMO_INVUL=1` (`inv`: the ship survives to the end of the 7,000 input frames or of the level).

| | demo plays | frames | fork vs ref | a vs b (each side) |
|---|---|---|---|---|
| nat | 20 | 18,006 | identical (every frame line, ITEMS, labels, exit RNG) | identical |
| inv | 20 | 124,259 | identical | identical |

Tyrian 2000 events executed in the `inv` plays (`gen/coverage.py`): 58 ×89 (MINERS 2, CORAL 67, FRUIT 20), 59 ×13 and 68 ×6 (CORAL), 83 ×1 (SAVARA), 99 ×7 (SQUADRON), 84 ×2 and 85 ×9 (inert outside timed battle). Each `inv` demo executed 85-100% of its level's events except CORE (532/676) and BRAINIAC (1082/1969).

The only file difference is `tyrian.cfg` written at exit: bytes 14 and 16 (volumes 191 vs 223) and 18-19 (input devices), the 1c34d1b defaults explained in "User files".

## Phase 3: scripted sessions

Each session is a script in `sessions/` (comments at its top), played twice per side. Comparison is per stream (`compare3.py`): level frames, `ITEMS` checkpoints, `HISCORE`, `SIM`, labels, exit RNG, and per user file the sequence of distinct contents.

| Session | What it does | Level frames fork/ref | Result |
|---|---|---|---|
| s1-shop | ep 5 new game → shop: ship specs; buy Fang, sell back to Talon, buy Fang; front gun with power +2/−1; rear gun with power; shield; generator (sell down); both sidekicks; save in slot 1 with a typed name (`JE_operation`, `JE_saveRequest`); load slot 1; Next Level; play 600 frames | 608/608 | identical: 15 ITEMS, 720 SIM, 608 frames, `tyrian.sav` contents both times it was written. Files: see D2, D3 |
| s2-timed-1 | Timed Battle "Deliani", play until the ship dies | 413/1,252 | identical until the game-over screen: D1 |
| s2-timed-2 | Timed Battle "Space Station", the same | 524/1,252 | identical until the game-over screen: D1 |
| s2-timed-3 | Timed Battle "Savara", fire without moving until the timer ends the level; bonus screen; high-score entry `TBSAV` | 5,531/5,531 | identical, including the `HISCORE` tables (table 2: 5670, TBSAV). Files: D4 |
| s3-sa-lizard / s3-sa-pretzel | title code LIZARD / PRETZEL (the two Tyrian 2000 Super Arcade ships) → episode, difficulty, SA screen, SA shop, 662 frames | 663/663 each | identical |
| s3-sa-nortshipz | classic SA ship NORTSHIPZ, the same | 663/663 | identical |
| s3-supertyrian | title code ENGAGE → `newSuperTyrianGame` (Lord of Game) → episode 2 → shop → level | 666/813 | identical until the game-over screen: D1 |
| s4-2p-arcade | 2 Player Arcade start (player 2 idle) | 663/663 | identical |
| s5-specs-sim | ep 1 shop: ship specs; front-gun simulator 150 frames, power +1 preview 150 frames; left-sidekick simulator 150 frames | — | identical: 495 SIM lines |

All 40 session runs exited normally; every stream is identical between runs a and b on each side.

## Phase 3: explained differences

**D1. Game-over screen after a death (upstream 501e898, "Redesign keyboard/mouse input").**
- First difference: s2-timed-1 frame 413 (`END 413` in the fork, `F 414` in the ref), s2-timed-2 frame 524, s3-supertyrian frame 666. Every field of the last common frame matches.
- Fork (`JE_main`, game-over branch): `service_SDL_events(true); if ((newkey || button[0] || button[1] || button[2]) || newmouse) reallyEndLevel = true;`. `JE_playerMovement` returns for a dead ship (fork `mainint.c` around line 3645) before it clears and refills `button[]` (around line 3652 onward), so the fire button held when the ship died stays set and the fork leaves the game-over screen on its first frame.
- Ref: `if (hasInput(INPUT_NO_MOTION)) reallyEndLevel = true;`. 501e898 replaced the check with the new input queue, so only a new key or mouse input ends the screen; the ref stays until the script's Return.
- Consequences, all downstream of D1: the exit RNG state, the number of frames, and in s3-supertyrian `tyrian.cfg` byte 9 (difficulty: the fork has already left the level and restored Lord of Game, 10; the ref is still in the level at the halt, 7).
- Not a translation bug. Releasing the held keys at death would not align the trees, because the fork reads the stale `button[]`, not `keysactive[]`.

**D2. `JE_saveGame` writes only `tyrian.sav` (upstream 1c34d1b).**
- The fork's `JE_saveGame` ends with `JE_saveConfiguration()`, which writes `tyrian.cfg`, `tyrian.sav` and `opentyrian.cfg`; 1c34d1b changed it to `saveSaves()`. In s1 the fork therefore writes `tyrian.cfg` twice (difficulty byte 2 at the save, 1 at exit); the ref writes it once at exit. `tyrian.sav` is written with identical content at the save and at exit on both sides.

**D3. `tyrian.cfg` defaults (upstream 1c34d1b).** In every session started from an empty user directory, the final `tyrian.cfg` differs only in bytes 14/16 (volumes 191 vs 223) and 18/19 (fork `inputDevice` 1,2 vs ref `inputDevice1/2` 0,0): the same bytes as in "User files".

**D4. Sessions started from the fork-written `userdir-lowscores` (s2).**
- `tyrian.cfg` byte 3: jConfigure 0 → 1 on the ref (1c34d1b, explained in "User files").
- `tyrian.sav`, decrypted with `gen/savediff.py`:
  - bytes 2496/2497 (editorLevel): the fork's load/save byte swap (see "User files"); in s2-timed-3 both sides then add the same end-of-level bonus (fork 0x2003 + 12 = 0x200F, ref 0x0320 + 12 = 0x032C).
  - s2-timed-3, bytes 2413, 2450, 2479 (editor item flags 15, 52, 81) set by the fork, not by the ref. `JE_endLevelAni` grants ShipEdit privileges for the fitted items. The fork writes `saveTemp[SAVE_FILES_SIZE + id]`, `[+ 51 + sidekick]`, `[+ 81 + special]` (special < 21). 1c34d1b rewrote this to `editorItemAvail[id − 1]`, `[50 + sidekick]`, `[80 + special]` with bounds checks, one index lower. The ref's flags 14, 51, 80 were already set in both files. ShipEdit-only data, no game effect.
  - The Tyrian 2000 high-score tail is identical.

## Proposed reference fixes

None: no difference traced to the reference's translation, so `fixes/` is empty.
