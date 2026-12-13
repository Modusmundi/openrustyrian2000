"""Reader for the Tyrian 2000 data files used by the synthetic-demo generator."""
import os, struct

KEY = bytes([204, 129, 63, 255, 71, 19, 25, 62, 1, 99])

def decrypt(b):
    s = bytearray(b)
    for i in range(len(s) - 1, -1, -1):
        s[i] ^= KEY[i % 10]
        if i > 0:
            s[i] ^= s[i - 1]
    return bytes(s)

def episode_script(data, ep):
    raw = open(os.path.join(data, f"levels{ep}.dat"), "rb").read()
    out, p = [], 0
    while p < len(raw):
        n = raw[p]; out.append(decrypt(raw[p + 1:p + 1 + n]).decode("latin-1")); p += 1 + n
    return out

def episode_levels(data, ep):
    """]L[ lines in script order: (name, song, lvlFileNum, raw line, section)."""
    res, section = [], None
    for s in episode_script(data, ep):
        if s.startswith("*"):
            section = s
        if s.startswith("]L["):
            def num(a, b):
                t = s[a:b].strip()
                return int(t) if t.lstrip("-").isdigit() else 0
            res.append(dict(name=s[13:22], song=num(22, 25), file=num(25, 28), line=s, section=section))
    return res

def lvl_positions(data, ep):
    f = open(os.path.join(data, f"tyrian{ep}.lvl"), "rb").read()
    n = struct.unpack_from("<H", f, 0)[0]
    pos = list(struct.unpack_from(f"<{n}i", f, 2))
    return f, pos

def level_events(data, ep, filenum):
    f, pos = lvl_positions(data, ep)
    p = pos[(filenum - 1) * 2]
    p += 2 + 6
    nen = struct.unpack_from("<H", f, p)[0]; p += 2 + 2 * nen
    nev = struct.unpack_from("<H", f, p)[0]; p += 2
    ev = []
    for _ in range(nev):
        t, typ, d, d2, d3, d5, d6, d4 = struct.unpack_from("<HBhhbbbB", f, p); p += 11
        ev.append((t, typ, d, d2, d3, d5, d6, d4))
    return ev

def items(data, ep):
    """Ports, ships, options (sidekicks), shields, specials, powers for an episode."""
    if ep <= 3:
        f = open(os.path.join(data, "tyrian.hdt"), "rb").read()
        p = struct.unpack_from("<i", f, 0)[0]
    else:
        f, pos = lvl_positions(data, ep)
        p = pos[len(pos) - 1]  # lvlPos[lvlNum-1]
    def rd(fmt):
        nonlocal p
        v = struct.unpack_from("<" + fmt, f, p); p += struct.calcsize("<" + fmt); return v
    def name():
        nonlocal p
        n = f[p]; s = f[p + 1:p + 1 + min(n, 30)].decode("latin-1"); p += 31; return s
    counts = rd("7H")
    for bank in ((0, 818), (1000, 1818)):
        for i in range(bank[0], bank[1] + 1):
            rd("HBBHBBBB8B8B8b8b8b8b8Hbb4B")
    ports = []
    for i in range(61):
        nm = name(); opnum, = rd("B"); op = rd("22H"); cost, ig, pu = rd("3H")
        ports.append(dict(id=i, name=nm, opnum=opnum, op=op, cost=cost, poweruse=pu))
    specials = []
    for i in range(55):
        nm = name(); ig, pwr, st, wpn = rd("HBBH"); specials.append(dict(id=i, name=nm, stype=st, wpn=wpn))
    powers = []
    for i in range(7):
        nm = name(); ig, pw, sp, cost = rd("HBbH"); powers.append(dict(id=i, name=nm, power=pw))
    ships = []
    for i in range(19):
        nm = name(); sg, ig, ani, spd, dmg, cost, big = rd("HHBbBHB"); ships.append(dict(id=i, name=nm, shipgraphic=sg, cost=cost))
    opts = []
    for i in range(38):
        nm = name(); pwr, ig, cost, tr, option, opspd, ani = rd("BHHBBbB"); gr = rd("20H"); wport, wpnum, ammo, stop, icongr = rd("BHBBB")
        opts.append(dict(id=i, name=nm, pwr=pwr, cost=cost, tr=tr, option=option, wport=wport, wpnum=wpnum, ammo=ammo))
    shields = []
    for i in range(12):
        nm = name(); tp, mp, ig, cost = rd("BBHH"); shields.append(dict(id=i, name=nm, tpwr=tp, mpwr=mp))
    return dict(counts=counts, ports=ports, specials=specials, powers=powers, ships=ships, options=opts, shields=shields)
