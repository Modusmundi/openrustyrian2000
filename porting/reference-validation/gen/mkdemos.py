#!/usr/bin/env python3
"""Generate synthetic Tyrian 2000 demo files and data overlays for the fork-vs-reference comparison.

usage: mkdemos.py DATA_DIR OUT_DIR

Writes OUT_DIR/batchN/ (N = 1..), each a copy of DATA_DIR made of symlinks with demo.1..demo.5
replaced by generated demos, plus OUT_DIR/batchN.diff (T2K_DEMO_DIFF value) and OUT_DIR/demos.txt
(the spec of every demo). Everything is derived from fixed seeds, so reruns are byte-identical.

Demo format (fork mainint.c load_next_demo / ref demo.c beginPlayDemo):
  u8 episode, char[10] levelName, u8 lvlFileNum, u8 front id, u8 rear id, u8 super_arcade_mode,
  u8 left sidekick, u8 right sidekick, u8 generator, u8 sidekick_level, u8 sidekick_series,
  u8 initial_episode_num, u8 shield, u8 special, u8 ship, u8 front power, u8 rear power,
  u8[3] unused, u8 levelSong, u16be initial wait, then records (u8 keys, u16be wait) to EOF.
  keys bits: 0 up, 1 down, 2 left, 3 right, 4 fire, 5 change fire, 6 left sidekick, 7 right sidekick.
"""
import os, random, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import t2kdata

# (episode, level name as in levelsN.dat, lvlFileNum, why)
LEVELS = [
    (1, "ASTEROID1", 1, "ep1"), (1, "BUBBLES", 4, "ep1"), (1, "SOH JIN", 13, "ep1"),
    (2, "TORM", 1, "ep2"), (2, "GYGES", 2, "ep2"), (2, "GEM WAR", 7, "ep2"),
    (3, "GAUNTLET", 3, "ep3"), (3, "STARGATE", 7, "ep3"), (3, "FLEET", 6, "ep3"),
    (4, "SURFACE", 4, "ep4"), (4, "CORE", 5, "ep4 event 68"), (4, "BRAINIAC", 15, "ep4 event 99"),
    (4, "SQUADRON", 18, "ep4 event 99 x9"),
    (5, "ASTEROIDS", 5, "ep5"), (5, "SAVARA", 4, "ep5 event 83"), (5, "MINERS", 6, "ep5 event 58"),
    (5, "CORAL", 7, "ep5 events 58/59/68"), (5, "FRUIT", 8, "ep5 event 58"), (5, "STATION", 3, "ep5 events 84/85 (inert outside timed battle)"),
    (1, "TYRIAN", 9, "ep1, two-bank front port"),
]

# loadouts cycle: (front id, front power, rear id, rear power, left sk, right sk, generator, shield, special, ship)
#   front 46 People Pretzels and 47 Dragon Flame fire bank-2 weapons (ids 1001..1023)
#   sidekicks 3 Charge Cannon and 12 Zica SuperCharger charge (pwr > 0); 16 Mint-O-Ship tr=3,
#   19 Companion Ship Warfly tr=1, 30 Satellite Marlo tr=4, 31 Bubble Gum-Gun, 32 Flying Punch
#   ships 13..18 are the Tyrian 2000 additions
#   specials are limited to 1..12: higher ids (e.g. 18, 24, 25) have item graphics beyond the
#   in-game power-up sprite sheet (spriteSheet10) and crash both trees identically in
#   JE_inGameDisplays (SIGBUS in blit_sprite2x2), which ends the batch
LOADOUTS = [
    (46, 5, 10, 3, 3, 12, 5, 6, 1, 13),
    (47, 8, 11, 5, 31, 32, 6, 9, 2, 14),
    (46, 11, 12, 11, 12, 3, 4, 11, 3, 15),
    (47, 1, 14, 2, 16, 19, 3, 3, 5, 16),
    (45, 6, 18, 6, 30, 3, 5, 7, 12, 17),
    (47, 4, 37, 8, 32, 31, 6, 10, 7, 18),
    (2, 3, 10, 2, 19, 30, 2, 4, 9, 9),
    (46, 9, 11, 4, 3, 3, 6, 8, 11, 12),
]

DIFFICULTIES = [2, 1, 3, 4, 5, 6, 7, 8, 9, 3]


def key_stream(rng, frames):
    """Random but fixed input: movement segments, mostly firing, rear-mode toggles and
    long sidekick holds (charging sidekicks need the button held)."""
    recs, total = [], 0
    while total < frames:
        k = 0
        d = rng.randrange(9)
        k |= [0, 1, 2, 4, 8, 5, 6, 9, 10][d]
        if rng.random() < 0.85:
            k |= 16
        if rng.random() < 0.05:
            k |= 32
        if rng.random() < 0.25:
            k |= 64
        if rng.random() < 0.25:
            k |= 128
        n = rng.randint(3, 60) if not (k & 192) else rng.randint(30, 120)
        recs.append((k, n))
        total += n
    return recs


def demo_bytes(ep, name, filenum, song, lo, rng, frames):
    front, fpow, rear, rpow, lsk, rsk, gen, shield, special, ship = lo
    nm = name.encode("latin-1")[:10].ljust(10, b"\0")
    hdr = bytes([ep]) + nm + bytes([filenum, front, rear, 0, lsk, rsk, gen, 0, 0, ep, shield, special, ship, fpow, rpow, 0, 0, 0, song])
    out = bytearray(hdr) + struct.pack(">H", rng.randint(5, 30))
    for k, n in key_stream(rng, frames):
        out += bytes([k]) + struct.pack(">H", n)
    return bytes(out)


def main():
    data, outdir = sys.argv[1], sys.argv[2]
    os.makedirs(outdir, exist_ok=True)
    specs = []
    for i, (ep, name, filenum, why) in enumerate(LEVELS):
        lv = [l for l in t2kdata.episode_levels(data, ep) if l["file"] == filenum and l["name"].strip() == name]
        assert lv, (ep, name, filenum)
        song = lv[0]["song"]
        lo = LOADOUTS[i % len(LOADOUTS)]
        rng = random.Random(1000 + i)
        frames = 7000
        specs.append((i, ep, name, filenum, song, lo, DIFFICULTIES[i % len(DIFFICULTIES)], why, demo_bytes(ep, name, filenum, song, lo, rng, frames)))
    with open(os.path.join(outdir, "demos.txt"), "w") as f:
        f.write("# batch demo ep level file song front:pow rear:pow sk ship gen shield special difficulty why\n")
        for b in range(0, len(specs), 5):
            bdir = os.path.join(outdir, f"batch{b // 5 + 1}")
            os.makedirs(bdir, exist_ok=True)
            for e in os.listdir(data):
                dst = os.path.join(bdir, e)
                if not os.path.lexists(dst):
                    os.symlink(os.path.abspath(os.path.join(data, e)), dst)
            diffs = []
            for j, (i, ep, name, filenum, song, lo, diff, why, blob) in enumerate(specs[b:b + 5]):
                dst = os.path.join(bdir, f"demo.{j + 1}")
                if os.path.lexists(dst):
                    os.remove(dst)
                open(dst, "wb").write(blob)
                diffs.append(str(diff))
                front, fpow, rear, rpow, lsk, rsk, gen, shield, special, ship = lo
                f.write(f"{b // 5 + 1} {j + 1} {ep} {name!r} {filenum} {song} {front}:{fpow} {rear}:{rpow} {lsk},{rsk} {ship} {gen} {shield} {special} {diff} {why}\n")
            open(os.path.join(outdir, f"batch{b // 5 + 1}.diff"), "w").write(",".join(diffs) + "\n")


if __name__ == "__main__":
    main()
