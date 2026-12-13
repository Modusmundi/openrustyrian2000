# OpenTyrian2000 onto upstream 26e40a2: merge report

## Summary

| Item | Value |
|---|---|
| Repository | `a clone of github.com/Modusmundi/opentyrian2000` |
| Branch | `t2k-26e40a2` (not pushed) |
| Merge commit | `79d1ebf` = `git merge --no-ff kscl/master` (aad5aca) onto 26e40a2. |
| Follow-up commit | `615827d`: parse the T2K high-score block only after the encrypted block's checksum passes (see `loadSaves` below). The compile, save-byte and re-save checks were re-run on this commit with the same results. |
| `git diff 26e40a2 t2k-26e40a2 -- src` | 39 files, +1236 / −434 (after `615827d`) |
| Fork-only delta `git diff 967c12e kscl/master -- src` | 38 files, +1241 / −436 |

The extra file in our diff is `file.c`: upstream moved the user-directory code there from `config.c`.

Results:

- **Oracle flags:** all 49 TUs compile with zero errors.
- **`-Wall -Wextra`:** no new warnings versus 26e40a2. Both trees produce the same 272 warnings, all `-Wmissing-field-initializers`.
- **T2K smoke run:** the reference runs the title screen and two demo cycles with no crash and no `logFatal`, the same sequence as the fork.
- **Save file:** under a fixed seed, `tyrian.sav` is byte-identical to the fork's (4722 bytes).

Scratch files used for the checks are in `/tmp/t2kw/`:

- `build.sh`: oracle-flag compile
- `obj-*`: objects and per-TU logs
- `ot2k-ref`, `ot2k-fork`: the two binaries
- `lldb*.txt` / `lldb*.log`: traced runs
- `cfg*`: user directories from the runs
- worktrees: `/tmp/t2kw/wt-up` (26e40a2) and `/tmp/t2kw/wt-fork` (kscl/master)

## Method

1. Ran `git merge --no-ff --no-commit kscl/master` on `t2k-26e40a2`.
2. Resolved the 18 conflicted files. `config.c` and `episodes.c` were rebuilt from 26e40a2 with the fork delta applied by hand, because the conflicts were too fragmented to resolve hunk by hunk.
3. Audited every cleanly merged file. I diffed the merged result against 26e40a2 for each file and checked it hunk by hunk against `git diff 967c12e kscl/master`. I also grepped for fork code calling APIs that upstream removed after 967c12e: `service_SDL_events`, `newkey`/`newmouse`/`lastmouse_*`, `mousedown`, `setDelay`/`wait_delay`, `JE_anyButton`, `wait_noinput`, `draw_font_hv*`, `fread_*_die`, `mouse_has_three_buttons`.
   - `menus.c` merged cleanly but was semantically wrong: `timedBattleSelect` used the old input API.
   - `mainint.c` had the same problem in the timed-battle part of `JE_endLevelAni`. Those lines were not in a conflict hunk.
   - Clang rejects implicit declarations, so any call to a removed API that I missed would have been a compile error.
4. Checked every added upstream line (967c12e..26e40a2) that uses a constant the fork changed: WEAP/ENEMY/SA/V_*/MENU_MAX/HELPTEXT_*/PCX_NUM/SFX_COUNT/palettes. All of them are either count-tolerant or identical to fork code.
5. Compared each resolved function with pr28 by extracting function bodies (column-0 brace parser).
   - Normally I compared pr28's function text with mine directly.
   - For `JE_menuFunction`, `main` and `JE_main`, upstream also changed them between 624e2f2 and 26e40a2, so I compared deltas instead: `diff(624e2f2, pr28)` against `diff(26e40a2, mine)`.

## Per conflicted file and function

Each entry lists the fork change, the upstream change, my resolution, and the pr28 comparison.

### src/opentyr.h

- **Fork:** `TYRIAN_VERSION "2.1"` → `"2000"`.
- **Upstream:** deleted the macro; its only user was the data-not-found message in `file.c`, which was rewritten.
- **Resolution:** kept `#define TYRIAN_VERSION "2000"` and used it in the two remaining `logFatal` data messages in `main` (rule 4).
- **pr28:** drops the macro and hard-codes "Tyrian 2000" in the strings. The strings are equivalent except for the first message: pr28 changed "The Tyrian data files were not found" to "The Tyrian 2000 data files were not found"; I kept upstream's first sentence.

### src/opentyr.c — `main`

- **Fork:**
  - `opentyrian_str` is "OpenTyrian2000" (merged cleanly).
  - Adds the copyright line "Copyright (C) 2022 Kaito Sinclaire".
  - Reorders startup: `JE_paramCheck`, then `if (!override_xmas) xmas = xmas_time()`, then `JE_loadHelpText`, then `JE_loadConfiguration`.
  - `xmas && !override_xmas && !xmas_prompt()`.
- **Upstream:**
  - printf → logInfo, and years removed from the copyright line.
  - `loadConfiguration(); loadSaves();` now run before `JE_paramCheck`.
  - New `findDataFiles()` check.
  - New `tyrian.shp` count check: 11 (v1.x data) → `logFatal`, 13 (T2K data) → `logFatal("The Tyrian 2000 data files were found…")`.
- **Resolution:**
  - Copyright line: `logInfo("Copyright (C) 2022 Kaito Sinclaire")`. This keeps the fork string verbatim, year included.
  - `loadConfiguration` stays where upstream has it.
  - `JE_loadHelpText` moves to just after the data checks, followed by `loadSaves`. This keeps the fork's reason for reordering (default names must be loaded before saves).
  - The `temp == 13` rejection is removed (rule 3). The `temp == 11` rejection is kept, because 1.x data is not T2K data and the fork has no opinion on it. Its message now says OpenTyrian2000 / Tyrian 2000.
  - `xmas = xmas_time()` stays before `JE_paramCheck` as upstream has it. The result is identical to the fork's `if (!override_xmas)` form, because `JE_paramCheck` overwrites `xmas` whenever it sets `override_xmas`.
- **Why this order is equivalent:**
  - `JE_paramCheck` touches nothing that `loadConfiguration` reads or writes.
  - `loadConfiguration` makes no `mt_rand` calls.
  - So the `mt_rand` sequence is the same as the fork's: seed → `JE_loadHelpText` → save defaults.
  - Exit paths before `loadSaves` (data missing) return or exit without saving, as in the fork.
- **pr28:** the same order. Two differences:
  1. pr28 adds `else if (temp == 12) logFatal("The Tyrian v2.0/v2.1 data files were found…")`. That is new behaviour the fork does not have; the fork starts with 2.1 data and fails later (see the smoke results). I did not add it.
  2. pr28's copyright line drops "2022".

### src/palette.c

- **Fork:** `PALETTE_COUNT 24`.
- **Upstream:** `Palette palettes[23]; size_t palettesCount;` with a MIN-clamped loader.
- **Resolution:** `palettes[24]`.
- **pr28:** same.

### src/sprite.c — `JE_loadMainShapeTables`

- **Fork:** `SHP_NUM 13`; the 13th table goes into `spriteSheetT2000`.
- **Upstream:** File API with count clamping.
- **Resolution:** the T2K table is loaded with `positions[]`/`&file`.
- **Behaviour on 2.1 data:** with 12 tables, positions 12–13 are the file length, so `spriteSheetT2000` is empty, as in the fork.
- **pr28:** same.

### src/varz.c — `JE_tyrianHalt` (plus cleanly merged table changes)

- **Fork:** the trentWin printf text changes to "…YESXMAS parameter in Dos." / "Type: File0001 YESXMAS" / " Press a Key to Quit".
- **Upstream:** printf → logInfo, and the YESXMAS/2.1-patch lines are deleted.
- **Resolution:** upstream's logInfo lines plus the fork's text as logInfo lines.
- **pr28:** omits the " Press a Key to Quit" line. Mine keeps every fork string.
- **Clean merges, verified:**
  - the SA tables
  - `shipCombos[19]`
  - `JE_getShipInfo`: T2K ship sheet when `shipgraphic > 500`
  - `JE_setupExplosion`: 54 entries, type 198
  - `JE_playerDamage`: timed battle keeps `levelTimer`

### src/keyboard.h / src/keyboard.c — `handleSdlEvents` (fork: `service_SDL_events`)

- **Fork:**
  - `mouse_pressed[3]` → `[4]`.
  - On `SDL_MOUSEBUTTONDOWN`/`UP`, the physical L/R/M button is mapped through `mouseSettings[0..2]` to action slots: 1 main, 2 left sidekick, 3 right sidekick, 4 both, 5 rear mode. `mouse_pressed[slot]` is set to down/up.
- **Upstream:** removed `mouse_pressed` and the old `newmouse`/`lastmouse_*`/`mousedown` globals, replacing them with the `mouseButtonsDown` bitmask and a queue.
- **Resolution:**
  - Kept `JE_boolean mouse_pressed[4]` (declared in keyboard.h).
  - In `handleSdlEvents`, MOUSEBUTTONDOWN falls through to the fork's mapping block, with `mousedown = (ev.type == SDL_MOUSEBUTTONDOWN)`.
  - Upstream's queue push and `mouseButtonsDown` bookkeeping are unchanged.
  - This keeps the fork's edge-triggered, last-writer-wins semantics exactly. For example: two buttons are mapped to the same action, both are pressed, and one is released. The fork then clears the action while the other button is still held; a level-based bitmask reading would not.
  - The old globals are not reintroduced.
- **pr28:** leaves `handleSdlEvents` untouched. In `JE_playerMovement` it rebuilds the actions from `mouseButtonsDown` each frame (level-based). That differs from the fork in the overlapping-mapping case above, and when settings are changed while a button is held. Mine is the faithful one.

### src/mainint.c

- **`JE_playerMovement`**
  - Fork: `button[0..3] |= mouse_pressed[0..3]`, which drops `mouse_has_three_buttons`. Also merged cleanly here:
    - `SA_LASTSHIP` (from 3e395df)
    - the dfe1050 charge rule `(button[0] && !this_option->pwr) || button[1 + i]`
  - Upstream: reads `mouseButtonsDown` masks.
  - Resolution: the fork's lines.
  - pr28: see the keyboard.c section.
- **`JE_highScoreScreen`**
  - Fork: 8 pages (5 episodes + 3 timed battles), `t2kHighScores` boards, `buffer[64]`, `boardTwoPlayer = -1` for timed battles, and the "disabled" dimming is removed.
  - Upstream: `draw_font_hv_shadow` → `drawFontHvShadowAligned(…, FONT_NORMAL, ALIGN_CENTER, …)`, plus the input-queue rewrite.
  - Resolution: the fork's logic with upstream's font calls.
  - pr28: identical.
- **`JE_highScoreCheck`**
  - Fork: `t2kHighScores` tables, timed-battle table/score/no-cancel/pic 13/no song 33.
  - Upstream: `SDL_Start/StopTextInput`, the input queue, and removal of `wait_noinput`.
  - Resolution: `SDL_StopTextInput()` followed by the fork's `if (!cancel || timedBattleMode)`.
  - pr28: identical.
- **`JE_playCredits`**
  - Fork: 126 lines.
  - Upstream: `char credstr[131][66]` read with the File API.
  - Resolution: `credstr[126][65 + 1]`.
  - pr28: identical apart from a comment.
- **`JE_endLevelAni`** (merged textually, semantically wrong)
  - The timed-battle lives animation used `setDelay`/`JE_anyButton`/`wait_delay`.
  - Translated exactly the way upstream translated the neighbouring data-cube loop: `setFrameCount(frameCountMax)` … `JE_showVGA()`; `if (waitUntilGetInputOrElapsed()) frameCountMax = 0;`.
  - pr28: identical.
- **`JE_operation`**, **`JE_inGameDisplays`**, **`JE_nextEpisode`**, **`JE_initPlayerData`**, **`JE_sortHighScores`**, `JE_sort` removed, **`JE_playerCollide`** (sprintf → snprintf): clean merges, checked.

### src/game_menu.c

- **Statics:** the conflict was upstream deleting `keyboardUsed` next to the fork adding `weaponSimTime`. Resolved to `weaponSimTime` only.
  - pr28: same.
- **`JE_saveRequest`** (fork-new; merged textually on the old API)
  - The fork's function is a copy of 967c12e's `JE_quitRequest` with different text and return value. Its beginning is `JE_clearKeyboard(); JE_wipeKey(); wait_noinput(true,true,true);`.
  - Upstream rewrote that same `JE_quitRequest` template:
    - dropped the three clearing calls
    - replaced `has_mouse ? … : JE_showVGA()` with an unconditional `JE_mouseStart`/`JE_showVGA`/`JE_mouseReplace`
    - uses the `waitUntilElapsed`/`hasInput` loop and `mouseGetInput`/`keyboardGetInput`
  - Resolution: applied the fork's diff (quitRequest → saveRequest) onto 26e40a2's `JE_quitRequest`.
  - pr28: adds `keyboardClearInput(); mouseClearInput();` at entry as a stand-in for the fork's clearing.
    - Neither version is exactly the fork: the fork blocks until all keys and buttons are released.
    - I followed upstream's own translation of the identical template in `JE_quitRequest`, so the two dialogs behave alike on 26e40a2.
    - This is a judgement call. If you prefer pr28's form, it is a two-line change in `JE_saveRequest`.
- **`JE_menuFunction`, `JE_itemScreen`, `JE_drawMenuChoices`, `JE_drawMainMenuHelpText`, `JE_drawItem`, `JE_drawShipSpecs`, `JE_weaponSimUpdate`, `JE_weaponViewFrame`, `draw_ship_illustration`:** clean merges, checked.
  - pr28 delta for `JE_menuFunction`: identical after accounting for upstream drift.

### src/helptext.h / src/helptext.c — `JE_loadHelpText`

- **Fork:**
  - new counts/sizes (MENU_MAX 15, …) and new arrays `licensingInfo`/`orderingInfo`/`superTyrianText`
  - `menuInt_entries` with `[3]=9`, `[12]=7`, `[15]=6`
  - a trailing-separator skip after menu 14
  - then timed-battle names, 10 skipped setup blocks `{10,5,4,4,5,7,7,21,3,3}`, mouse menu, licensing, 39 default high-score names, 10 team names, ordering info and Super Tyrian text
  - the `menuText` "Setup" shift
- **Upstream:** `readEncryptedString(&file, …)` with NULL/0 for skips; `static const` table.
- **Resolution:** the fork's sequence on `readEncryptedString`. Added `#include "config.h"` for the name arrays.
- **pr28:** for team names, pr28 reads into a 256-byte temporary, strips trailing spaces, and copies with `strlcpy`. The fork reads directly into `[25]`, truncating with no stripping. That is new pr28 behaviour; mine follows the fork.

### src/config.h / src/config.c

- **Fork additions (all kept):**
  - `MouseSettings`/`defaultMouseSettings {1,4,5}`
  - the mouse name/value tables
  - `T2KHighScoreType t2kHighScores[20][3]`
  - `defaultHighScoreNames[39][23]` / `defaultTeamNames[10][25]` as non-const arrays filled from help text; upstream's hard-coded 34/22 tables are deleted
  - `timeBattleSelection`, `mouseSettings`, `timedBattleMode`
  - in `JE_loadGame`: `timedBattleMode = false` and `SA_LASTSHIP`
- **`loadOpenTyrianConfig` / `saveOpenTyrianConfig`:** the fork's `[mouse]` section, placed where the fork had it: defaults memcpy at the top, parse after `[keyboard]`, write after `[keyboard]`.
  - pr28: identical apart from `!= 0`.
- **`loadConfiguration`:**
  - Fork: invalid cfg sets `versionNum = 3`; a valid cfg keeps the file's value.
  - Upstream: added "Game resets version number; ShipEdit doesn't" with `versionNum = 2` on the valid path.
  - Resolution: 3 in both branches (rule 3).
    - Fork-written cfgs always contain 3, so the fork and the reference write the same byte for every cfg the fork can produce.
    - A literal 2 would flip a fresh T2K cfg from 3 to 2 on the second run.
  - pr28: identical.
- **`loadSaves` / `saveSaves`** (fork: inside `JE_loadConfiguration` / `JE_saveConfiguration`)
  - Format: after the 2502-byte encrypted block (unchanged), 2220 unencrypted bytes follow.
    - Tables 0–9: `s32 score, u8 len, char[29], u8 difficulty`.
    - Tables 10–19: the same with an extra `s32` after the score. It is skipped on read and written as `0x12345678`.
  - Read path: `fileReadExactly` of both blocks into buffers, then a MemReader. The fork's unchecked `playerName[len] = '\0'` is kept.
  - Short files:
    - Fork: a short read in the tail exits the process through `fread_die`.
    - Upstream: converted the identical `fread_die` of the main block into "invalid → defaults".
    - Resolution: I applied upstream's conversion to the tail. Any short file is invalid, and all defaults are regenerated: the 2.1 defaults, then the fork's T2K defaults loop, in the fork's `mt_rand` order.
    - The tail is parsed only if the whole file was read **and** the encrypted block passed its checksum (follow-up `615827d`; the merge commit parsed it before the checksum test). The fork exits on a short read or a bad checksum before it reaches the tail, so it never parses the tail in those cases. Parsing it anyway would run the kept unchecked `playerName[len]` write on unvalidated bytes. A save with one corrupted byte now logs "'tyrian.sav' is invalid or missing" and loads defaults.
  - Write path: a MemWriter; `memWriteCharArray` writes the raw 29 bytes, the same bytes the fork's fwrite writes.
  - Load guard: `configuration_loaded` is set at the end of `loadSaves`, which is the end of the fork's combined load. It guards both `saveConfiguration` and `saveSaves`, as the fork's guard covered `JE_saveConfiguration`, which wrote cfg, sav and opentyrian.cfg.
  - pr28 differences:
    1. It keeps a separate `t2kInvalid` flag: a valid 2.1 block with a short tail loads the 2.1 saves and regenerates only the T2K scores. The fork never reaches that state.
    2. It clamps `playerName[MIN(len, 29)]`, which fixes a fork bug (rule 2: not done).
    3. It sets `difficulty = 0` in the defaults. This makes no observable difference at startup because the array is zero-initialized.
    4. Its guard covers only `saveSaves`, not `saveConfiguration`; the fork guarded both.
- **`determineUserDirPath`** (file.c; fork: `get_user_directory`)
  - XDG/HOME directory name `opentyrian2000`, per the fork.
  - APPDATA `OpenTyrian2000`: the fork used "." on Windows; upstream's APPDATA branch is new, and I renamed it so a T2K build never shares OpenTyrian's directory.
  - pr28: identical.

### src/episodes.c — `JE_loadItemDat`, `JE_initEpisode`

- **Fork:** weapons in two banks, 0..818 and 1000..1818; enemies in two banks, 0..850 and 1001..1850; `%hhu` in `JE_initEpisode`.
- **Upstream:** File API and header asserts against `WEAP_NUM`/`ENEMY_NUM`.
- **Resolution:** the asserts compare `counts[0]` with `WEAP_END1` and `counts[6]` with `ENEMY_END1` (rule 3; T2K header = 818/60/6/18/37/11/850). The bank loops use `size_t` indices.
- **pr28:**
  - Same loops and asserts.
  - pr28 keeps `%d` in `JE_initEpisode`; I took the fork's `%hhu`. The output is identical for a `JE_byte`.

### src/tyrian2.c

- **`JE_main`**
  - Fork: `moveTyrianLogoUp = true` when a demo ends.
  - Upstream: `endPlayDemo()`/`endRecordDemo()` and `playDemo` naming.
  - Resolution: `endPlayDemo(); moveTyrianLogoUp = true; stop_song(); fade_black(10);`. The backup save is skipped when `timedBattleMode` is set.
  - pr28: delta identical after accounting for upstream drift.
- **`titleScreen`**
  - Fork: V_DANGER (numerically the old V_DATA_CUBE, 37), `if (newSuperTyrianGame()) return true; restart = true;`, the 2000(tm) logo, and the Setup override moved to helptext. The logo hunk merged cleanly on `setFrameCount`/`waitUntilElapsed`.
  - Upstream: restructured the code-entry loop.
  - Resolution: the fork's branch body in upstream's loop.
  - pr28: identical.
- **`JE_loadMap`** (`]T[`, `]q[`, `specialName[SA_DESTRUCT-1]`), **`newGame`**, **`newSuperArcadeGame`**, **`newSuperTyrianGame`**, **`JE_makeEnemy`**, **`JE_createNewEventEnemy`**, **`JE_eventSystem`** (83, 58, 59/68, 84, 85, 99), **`draw_boss_bar`**: merged cleanly, checked.
  - `newSuperTyrianGame` already sits on upstream's wait-for-input loop, followed by the fork's `fade_black(1); episodeSelect()` flow.

### src/menus.c — `timedBattleSelect` (merged textually, semantically wrong)

- **Fork:** a copy of 967c12e's `difficultySelect` without the lord/shift/difficulty logic. On action it calls `JE_initEpisode(selectedIndex == 0 ? 1 : 5)` and sets `timeBattleSelection`.
- **Resolution:** rebuilt from 26e40a2's `difficultySelect` with the same removals, which puts it on the `drawFontHv*`/`waitUntilHasInput`/`mouseGetInput` APIs. The action block is the fork's.
- **pr28:** equivalent. pr28 drops the redundant in-bounds re-check on left click, which is already inside the same bounds test.

### Non-source files

- **Makefile:** upstream structure (WIN32 `RES`, README.md) with the fork's target, install names, icons and man/desktop paths. The resource rule depends on `tyrian2000.ico`.
- **README:** upstream renamed it to README.md, so `README` was deleted. The fork's renames, data link and network/links text were applied to README.md.
- **visualc/resources.rc:** upstream's manifest structure with `tyrian2000.ico`.

## Upstream behaviours kept or changed for T2K data (rule 3)

| # | Upstream behaviour | Decision for T2K data |
|---|---|---|
| 1 | T2K data rejected via the `tyrian.shp` count of 13 | **Removed.** |
| 2 | 1.x data rejected (count 11) | **Kept.** |
| 3 | 2.1 data (count 12) | **No rejection added**, because the fork has none. |
| 4 | Header-count asserts | Compare against the bank-1 ends. |
| 5 | `versionNum` reset on load | Reset to **3**. |
| 6 | Short or corrupt save → defaults | Kept. The fork exits: code 1 on a short read, 255 on a bad checksum. Upstream's policy is extended to the T2K tail. |
| 7 | APPDATA user directory | Renamed to OpenTyrian2000. |
| 8 | Default volumes 223 (fork 191); tyrian.cfg bytes 18–19 written from `inputDevice1/2` (fork: `inputDevice[0..1]`) | Upstream's 26e40a2 behaviour, untouched by T2K. Visible as cfg byte differences (see the smoke results). |
| 9 | Loaders clamp mismatched counts (`loadSounds`, palettes, shapes) | Upstream robustness. Changes only how 2.1 data fails (see the smoke results). |

## Fork bugs noticed (none fixed)

1. **Unchecked `playerName[len] = '\0'`** in the T2K high-score load. `len` comes from the file and can be up to 255, against `playerName[30]`, so it is an out-of-bounds write. Kept.
2. **Double endian swap** in the T2K score load and save: `fread_s32_die`/`fwrite_s32_die` already swap, then `SDL_SwapLE32` swaps again. It has no effect on little-endian and is wrong on big-endian. The translation does one LE read/write: identical on LE, correct on BE.
3. **Stale bytes in saves:** the save writes all 29 raw `playerName` bytes, so bytes after the NUL left over from an earlier, longer name reach the file. Faithfully kept, because the file bytes depend on history.
4. **Unknown dword overwritten:** the extra dword in episode high-score entries is discarded on read and always written as `0x12345678`. A round trip changes original T2K saves.
5. **Short save is fatal:** a 2.1-sized `tyrian.sav` (2502 bytes) in the T2K user directory makes the fork exit with code 1 at startup (fork-only; the reference treats it as invalid).
6. **`JE_highScoreScreen` mutates scores:** it overwrites any `difficulty > 9` with 0 while displaying, and that change is persisted on save.
7. **`JE_highScoreCheck` row position:** the list is drawn at `(i*12)+65` instead of 2.1's `((i+1)*12)+65`, so every row sits one line higher than in 2.1.
8. **`JE_createNewEventEnemy` rewrites event data:** an X of −200 is replaced permanently in `eventRec` by `mt_rand() % 208 + 24`. A re-run event reuses the first random value, and the extra `mt_rand` call shifts the RNG stream.
9. **Duplicate `break; break;`** after event case 59/68. Harmless.
10. **Sticky mouse actions:** `mouse_pressed` is edge-driven. Changing mouse settings while a button is held leaves an action stuck until the next event for that action, and overlapping mappings clear on the first release.
11. **Timed Battle episode is a guess:** `timedBattleSelect` hard-codes episode 1 or 5. The fork's own comment says this is a guess.
12. **Misleading prompt:** the `JE_tyrianHalt` text says "Press a Key to Quit" but does not wait.
13. **Stale version string:** `opentyrian_version` is still "v2.1.???" in fork builds without VCS.
14. **English-only override:** `menuText[4] = "Setup"` is hard-coded English inside `JE_loadHelpText`.
15. **Stale comments:** `defaultTeamNames[10][25]` is commented "[1..22]", and `shipCombos[19][3]` is commented "[0..12…]".

## Compile results

The oracle flags are: `-std=c99 -DTARGET_UNIX -DNDEBUG -DWITH_NETWORK -DTYRIAN_DIR="/nonexistent" -fwrapv -fno-strict-aliasing -fsigned-char -ffp-contract=off -ftrivial-auto-var-init=zero -O1`, plus the SDL2 cflags and `-I crates/oracle/shim/include`. I did not use `-include ot_shim.h`, because that generated shim is tied to the 26e40a2 symbol set. The compiler is Apple clang 21.

| Build | Result |
|---|---|
| t2k-26e40a2, oracle flags | 49/49 TUs, 0 errors |
| t2k-26e40a2, oracle flags + `-Wall -Wextra` | 272 warnings, all `-Wmissing-field-initializers` in jukebox.c (1), mainint.c (1), opentyr.c (11), palette.c (2), tyrian2.c (1), vga_palette.c (256) |
| 26e40a2, oracle flags + `-Wall -Wextra` | the identical multiset (file + message): **no new warnings** |
| kscl/master (worktree) | 49/49 TUs, 0 errors, with the same flags plus `-DTYRIAN_DIR` |

## Smoke runs

### Setup

- **Binaries:** both linked against Homebrew SDL2 (sdl2-compat over SDL3), built with `-UWITH_NETWORK -g` because SDL2_net is absent. Paths are `/tmp/t2kw/ot2k-ref` and `/tmp/t2kw/ot2k-fork`.
- **Environment:** `SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy`, a fresh `XDG_CONFIG_HOME`, `--data=/tmp/t2k/d/tyrian2000`.
- **`--no-xmas` was needed:** today (Dec 12) is inside the Christmas window, so without it both binaries sit in `xmas_prompt` waiting for a key. A `sample` of the reference showed `main` → `xmas_prompt` → `waitUntilElapsed`.

### T2K data, 60 s, plain run (with the Christmas prompt)

- Reference: alive at the timeout (exit 124). It logged the expected missing-file warnings for cfg/sav and no fatal error.
- Fork: alive (124).

### T2K data, 300 s under lldb, `--no-xmas`

I put auto-continue breakpoints on `titleScreen`, `JE_loadMap`, `logFatal` and `JE_tyrianHalt`. Both binaries showed this sequence:

1. title screen (`playDemo` = 0)
2. after the 30 s idle: `JE_loadMap` for demo 1 (mainLevel 1, demo flag 1)
3. title screen again
4. `JE_loadMap` for demo 2 (`tyrian1.lvl`, demo flag 1), still playing at the 300 s cutoff

There was no `logFatal`, no `JE_tyrianHalt`, and no crash signal in either run.

### Save and config bytes, fixed seed (T2K data)

I used lldb to force the `mt_srand` seed to 12345, then called the save functions at `JE_scanForEpisodes`: `saveConfiguration(); saveSaves();` in the reference and `JE_saveConfiguration()` in the fork.

| File | Result |
|---|---|
| `tyrian.sav` | **Byte-identical**, 4722 bytes (2502 + 2220) |
| `opentyrian.cfg` | Identical, including the `[mouse]` section |
| `tyrian.cfg` | Differs in bytes 15 and 17: music/fx volume 223 vs 191 (upstream default) |
| `tyrian.cfg` | Differs in bytes 19 and 20: `inputDevice1/2` = 0,0 vs fork 1,2 (upstream's compat fields) |

Further save checks:

- Copying the fork-written files into a new user directory and running the reference with seed 999 gave no warnings (the file is valid), and the reference re-saved `tyrian.sav` **byte-identical**.
- A 2.1-sized (2502 B) `tyrian.sav`:
  - Reference: "Failed to read … Unexpected end of file" and "'tyrian.sav' is invalid or missing", then defaults.
  - Fork: "error: An unexpected problem occurred while reading from a file", exit 1.

### Tyrian 2.1 data (`rustyrian/data`, `--no-xmas`)

- **Fork:** exits with code 1 during startup, in `loadSndFile`, with "error: Unexpected data was read from a file". `tyrian.snd` has 29 SFX and the fork requires 31.
- **Reference:** gets further, because upstream's loaders clamp counts:
  - `JE_loadHelpText` reads past the 2.1 sections into unrelated bytes without error, so it produces garbage strings.
  - The title screen comes up.
  - At the first demo, `JE_loadItemDat` hits EOF reading bank 2 and calls `logFatal("Failed to read from file 'tyrian.hdt'")`, exit 1 (bt: `beginPlayDemo` → `JE_initEpisode` → `JE_loadItemDat`).
- **Conclusion:** both refuse 2.1 data. The fork fails at startup; the reference fails at the first level load. The difference comes from upstream's tolerant loaders, not from T2K code.

## Function-level provenance: `git diff 26e40a2 t2k-26e40a2 -- src`

How the tags were found:

- Commits from `git log --no-merges 967c12e..kscl/master -L :<fork function>:<file>`.
- Where `-L` failed, I used pickaxe (`-G`/`-S`) on the fork's added lines instead. This applies to static functions, multi-line signatures, and functions upstream renamed.
- The fork names used for upstream-renamed functions are given in parentheses.
- Every commit listed is fork-authored: 967c12e is the merge base, so the range contains no upstream commits.

| File | Function | Kind | Fork commit(s) |
|---|---|---|---|
| config.c | loadConfiguration (JE_loadConfiguration) | changed: versionNum 3 | 73eab84 |
| config.c | loadSaves (JE_loadConfiguration) | changed: T2K tail, defaults, configuration_loaded | 832f2d0, 73eab84, 63956f0 |
| config.c | saveConfiguration (JE_saveConfiguration) | changed: guard | 63956f0 |
| config.c | saveSaves (JE_saveConfiguration) | changed: guard, T2K tail | 832f2d0, 63956f0 |
| config.c | loadOpenTyrianConfig (load_opentyrian_config) | changed: [mouse] | 73eab84, 42ae4f2 |
| config.c | saveOpenTyrianConfig (save_opentyrian_config) | changed: [mouse] | 73eab84 |
| config.c | JE_loadGame | changed | d21207b, 3e395df |
| config.c | data: defaultMouseSettings, mouseSettingNames/Values added; defaultHighScoreNames/defaultTeamNames → help-text arrays; t2kHighScores, timeBattleSelection, mouseSettings, timedBattleMode | data | 73eab84, 832f2d0, c0782f0 |
| file.c | determineUserDirPath (get_user_directory) | changed: opentyrian2000 | 832f2d0 |
| destruct.c | JE_introScreen | changed | c0782f0 |
| episodes.c | JE_loadItemDat | changed | c0782f0, e1b86fc |
| episodes.c | JE_initEpisode | changed: %hhu | e1b86fc |
| game_menu.c | JE_itemScreen | changed | e1b86fc, 73eab84, 3896d6c, 7bf22d9 |
| game_menu.c | JE_menuFunction | changed | 26f40e7, d21207b, 73eab84 |
| game_menu.c | JE_saveRequest | added | e750f3d |
| game_menu.c | JE_drawItem | changed | c0782f0 |
| game_menu.c | JE_drawMenuChoices | changed | 73eab84 |
| game_menu.c | JE_drawMainMenuHelpText | changed | d21207b |
| game_menu.c | JE_drawShipSpecs | changed | 26f40e7 |
| game_menu.c | JE_weaponSimUpdate | changed | 26f40e7, 3896d6c |
| game_menu.c | JE_weaponViewFrame | changed | 26f40e7 |
| game_menu.c | draw_ship_illustration | changed | c0782f0, 26f40e7, d21207b |
| game_menu.c | data: MENU_MOUSE_CONFIG, weaponSimTime, menuChoicesDefault, menuEsc | data | 73eab84, 26f40e7 |
| helptext.c | JE_loadHelpText | changed | c0782f0, 73eab84 |
| helptext.c | data: menuHelp, licensingInfo/orderingInfo/superTyrianText | data | 73eab84, c0782f0 |
| keyboard.c | handleSdlEvents (service_SDL_events) | changed: mouse mapping | 73eab84 |
| keyboard.c | data: mouse_pressed[4] | data | 73eab84 |
| lvlmast.c | data: shapeFile[36] | data | c0782f0 |
| mainint.c | JE_playerMovement | changed | 73eab84, d21207b (mouse_has_three_buttons removal), 3e395df (SA_LASTSHIP), dfe1050 |
| mainint.c | JE_highScoreScreen | changed | 832f2d0 |
| mainint.c | JE_highScoreCheck | changed | 832f2d0, 3e395df |
| mainint.c | JE_sortHighScores | changed | 832f2d0 |
| mainint.c | JE_sort | removed | 832f2d0 |
| mainint.c | JE_endLevelAni | changed | 832f2d0, 85a5a22 |
| mainint.c | JE_operation | changed | e750f3d |
| mainint.c | JE_inGameDisplays | changed | 7afd981 |
| mainint.c | JE_initPlayerData | changed | 3e395df |
| mainint.c | JE_nextEpisode | changed | 5e842da |
| mainint.c | JE_playCredits | changed | e1b86fc |
| mainint.c | JE_playerCollide | changed | ef0bc8d |
| menus.c | gameplaySelect | changed | c0782f0 |
| menus.c | timedBattleSelect | added | c0782f0, 832f2d0 |
| menus.c | data: gameplay_name[6], timed_battle_name | data | c0782f0 |
| mouse.c | data: mouse_has_three_buttons removed | data | d21207b |
| opentyr.c | main | changed | c0782f0 (TYRIAN_VERSION "2000" in the data messages; fork accepts T2K data), 2dcce3c (Kaito Sinclaire copyright line), 73eab84 (help text before saves), d9904c1 (override_xmas) |
| opentyr.c | data: opentyrian_str "OpenTyrian2000" | data | c0782f0, 4b5cf06 |
| params.c | JE_paramCheck | changed | d9904c1 |
| palette.c | data: palettes[24] | data | c0782f0 |
| pcxmast.c | data: pcxpal[14] | data | c0782f0 |
| shots.c | player_shot_create | changed | 0bfca44 |
| shots.c | player_shot_move_and_draw | changed | 0bfca44 |
| sndmast.c | data: soundTitle (MARS3, NEEDLE2) | data | c0782f0 |
| sprite.c | JE_loadMainShapeTables | changed | c0782f0 |
| sprite.c | data: spriteSheetT2000 | data | c0782f0 |
| tyrian2.c | JE_main | changed | c0782f0 (moveTyrianLogoUp), 832f2d0, c954184, 7a3ff18, 83812e0 |
| tyrian2.c | JE_loadMap | changed | 832f2d0 (]T[, ]q[), c0782f0 (SA_DESTRUCT) |
| tyrian2.c | titleScreen | changed | c0782f0, 73eab84 |
| tyrian2.c | newGame | changed | c0782f0, 3e395df, 73eab84 |
| tyrian2.c | newSuperArcadeGame | changed | c0782f0, 832f2d0, 3e395df |
| tyrian2.c | newSuperTyrianGame | changed | c0782f0, 73eab84 |
| tyrian2.c | JE_makeEnemy | changed | e376530 |
| tyrian2.c | JE_createNewEventEnemy | changed | c0782f0 |
| tyrian2.c | JE_eventSystem | changed | 832f2d0, 7a3ff18, e376530, 62f58dc, 10a5752 |
| tyrian2.c | draw_boss_bar | changed | 832f2d0 |
| varz.c | JE_getShipInfo | changed | c0782f0 |
| varz.c | JE_setupExplosion | changed | e1b86fc, 0bfca44 |
| varz.c | JE_playerDamage | changed | 832f2d0 |
| varz.c | JE_tyrianHalt | changed | e1b86fc |
| varz.c | data: SANextShip/SASpecialWeapon(B)/SAShip/SAWeapon, shipCombos[19] | data | e1b86fc, c0782f0 |
| video.c | init_video | changed | c0782f0 |
| xmas.c | data: override_xmas | data | d9904c1 |
| headers | config.h, episodes.h, fonthand.h (+fonthand.c data), game_menu.h, helptext.h, keyboard.h, lvlmast.h, menus.h, mouse.h, opentyr.h, pcxmast.h, sndmast.h, sprite.h, tyrian2.h, varz.h, xmas.h | declarations/constants | c0782f0, e1b86fc, 832f2d0, 73eab84, e750f3d, d21207b, d9904c1 |

### Functions changed for API translation, not new behaviour

Each row above traces to a fork commit. The following functions carry no behaviour beyond the fork's T2K change; the extra lines only restate that change on the 26e40a2 API:

- loadSaves/saveSaves (MemReader/MemWriter)
- handleSdlEvents (fall-through into the fork's mapping block)
- JE_saveRequest / timedBattleSelect / JE_endLevelAni (input-queue and frame-count API)
- JE_highScoreScreen (drawFontHv*)
- main (TYRIAN_VERSION strings, removed T2K rejection)

## Not done / caveats

- The oracle's generated layer (`ot_shim.h`, intercepted symbols, statics list) was not regenerated, because it is outside this repository. That is needed before this tree can serve as the oracle.
- The network build (`-DWITH_NETWORK`) was compiled but not linked or run, because SDL2_net is not installed. The smoke binaries are `-UWITH_NETWORK`.
- No interactive gameplay was exercised: no Timed Battle, no saving through the menu, no mouse-mapping menu. Only startup, the title screen, demos, and save/config bytes were checked.
