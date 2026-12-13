# T2K reference validation: fork (kscl/master aad5aca) vs reference (t2k-26e40a2 615827d)

The reference is upstream OpenTyrian 26e40a2 plus the fork's Tyrian 2000 changes. It is compared with the original fork on Tyrian 2000 data (`data/ (cargo xtask fetch-data)`) in two ways:

- **Game logic:** a state dump of every level-loop frame during the five attract-mode demos.
- **Files:** the user files (`tyrian.cfg`, `tyrian.sav`, `opentyrian.cfg`) written on a clean first run, and again after re-loading them.

Frame pacing is not compared; upstream changed it on purpose (9201303, 26e40a2).

## Result

- **Demos:** all five demos give byte-identical dumps on both sides. That is 18,531 frames, plus the begin and end state of each level and the RNG state at exit. Each side's dumps are also identical across two runs.
- **Files:** `tyrian.sav` and `opentyrian.cfg` are byte-identical. `tyrian.cfg` differs in 4 bytes on the first run. Re-loading the files changes 2 more bytes on the fork side and 1 on the reference side. Every difference comes from upstream commit 1c34d1b (see "Explained differences").
- **No translation bug was found.**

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
| `out/<run>/` | `state.txt` (dump), `stdout.txt`, `exit.txt`, `xdg/opentyrian2000/` (user files after the run), `before/` (user files before the run) |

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

Each run uses this environment:

- **Clean environment:** `env -i`.
- **Fresh user directory:** `HOME`/`XDG_CONFIG_HOME=out/<run>/xdg`.
- **Headless:** `SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy`.
- **Fixed clock:** `TZ=UTC T2K_TIME=946684800` (2000-01-01). Both `time()` calls are pinned: the RNG seed and `xmas_time()`. Today is in December, which would otherwise enable Christmas mode and block on `xmas_prompt`.
- **Command line:** `-t data/ (cargo xtask fetch-data)`.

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

- **What the demos exercise:** five single-player episode-1 data levels (`ep=1`), keyboard-replay input, `difficultyLevel` 2 at level start (it drops to 1 partway through demos 2 and 3, identically on both sides), and no super-arcade, two-player, galaga, timed-battle, shop, bonus-level or Destruct paths. A translation bug confined to those paths would not show up here.
- **Demos seem to desync** [INFERENCE]: the player dies in demos 1–3 (`alive=0` at `END`) on both sides and in the unseeded fork. That suggests the recordings desync from the original DOS game in OpenTyrian itself. It is the same on both sides, so it does not affect this comparison.
- **Cash carries over between demos** on both sides (demo n starts with demo n−1's cash). This is fork behaviour that the reference keeps.
- **Build flags:** the instrumentation was built with each tree's own Makefile flags (`-O2`, Apple clang), not the oracle flags in `crates/oracle/build.rs`.
