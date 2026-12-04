"""Ruime gnome-huisjes: bruikbare binnenruimtes (5x4 tot 7x5 plus hoge plafonds/zolders), alles in een Room-model
zodat bedden, het ene vat en de werkplekken gegarandeerd binnen het gebouw staan."""
from structlib import *
import random, math

FS = "gnomehollow:fieldstone"; PL = "gnomehollow:plaster"; TP = "gnomehollow:timber_plaster"
LAMP = "gnomehollow:toadstool_lamp"
YARD = 3
CHECKS = []      # (template, [(kind, x, y, z)], info) voor de controle achteraf
ENTR_N = "gnomehollow:entrance"

def new_rng(name): return random.Random(sum(ord(c)*(i+7) for i, c in enumerate(name)))

class Room:
    """Binnenruimte van een verdieping: set van vloercellen + gereserveerde cellen (deur, ladder)."""
    def __init__(s, cells, reserved=()): s.cells = set(cells); s.res = set(reserved); s.taken = set()
    def edge(s):
        return [c for c in sorted(s.cells, key=lambda c: (c[1], c[0])) if any((c[0]+dx, c[1]+dz) not in s.cells for dx, dz in ((1,0),(-1,0),(0,1),(0,-1)))]
    def free(s, c): return c in s.cells and c not in s.res and c not in s.taken
    def bed_spot(s):
        for (x, z) in s.edge():
            if s.free((x, z)) and s.free((x, z+1)): s.taken |= {(x, z), (x, z+1)}; return (x, z)
        return None
    def slot(s):
        for c in s.edge():
            if s.free(c): s.taken.add(c); return c
        return None
    def center_free(s):
        cx = sum(c[0] for c in s.cells)/len(s.cells); cz = sum(c[1] for c in s.cells)/len(s.cells)
        for c in sorted(s.cells, key=lambda c: (c[0]-cx)**2 + (c[1]-cz)**2):
            if s.free(c): return c
        return None

def furnish(t, room, y, bed_color=None, beds=0, loot=None, stations=(), table=True, lamps=2, rec=None):
    rec = rec if rec is not None else []
    for _ in range(beds):
        sp = room.bed_spot()
        if sp: t.bed(sp[0], y, sp[1], bed_color, "south"); rec.append(("bed", sp[0], y, sp[1])); rec.append(("bed", sp[0], y, sp[1]+1))
    if loot:
        c = room.slot()
        if c: t.barrel(c[0], y, c[1], loot); rec.append(("barrel", c[0], y, c[1]))
    for item in stations:
        c = room.slot()
        if not c: break
        kind, arg = item
        if kind == "block": t.set(c[0], y, c[1], arg)
        elif kind == "blockp": t.set(c[0], y, c[1], arg[0], **arg[1])
        rec.append(("station", c[0], y, c[1]))
    if table:
        c = room.center_free()
        if c:
            room.taken.add(c); t.set(c[0], y, c[1], "dark_oak_fence"); t.set(c[0], y+1, c[1], "spruce_pressure_plate"); rec.append(("table", c[0], y, c[1]))
            for dx, f in ((-1, "west"), (1, "east")):
                cc = (c[0]+dx, c[1])
                if room.free(cc): room.taken.add(cc); t.stairs(cc[0], y, cc[1], "spruce_stairs", f); rec.append(("chair", cc[0], y, cc[1]))
    n = 0
    for c in room.edge()[::-1]:
        if n >= lamps: break
        if c not in room.res: t.set(c[0], y+3, c[1], LAMP); n += 1
    return rec

# ------------------------------------------------------------------ cottage (parametrisch, vaulted)
def cottage(name, W, D, wall="plaster", roof="thatch", ridge="x", chim=None, porch=True, bed="red", beds=1,
            gnomes=(("nitwit", 25),), loot="pantry", stations=(), floors=1, yard=None, lamps=2):
    rng = new_rng(name)
    sx, sz = W+2, D+2+YARD
    wall_top = G + 4 + 5*(floors-1); yb = wall_top + 1
    span = (D if ridge == "x" else W) + 2
    sy = yb + span//2 + 4
    t = Tpl(name, sx, sy, sz)
    x0, x1, z0, z1 = 1, W, 1, D; cx = (sx-1)//2
    clear(t, 0, sx-1, 0, sz-1, sy-1)
    foundation(t, x0, x1, z0, z1)
    for y in range(G, wall_top+1):
        for x in range(x0, x1+1):
            for z in range(z0, z1+1):
                ring = x in (x0, x1) or z in (z0, z1); corner = x in (x0, x1) and z in (z0, z1)
                sep = floors == 2 and y == G+5
                if not ring:
                    t.set(x, y, z, "spruce_planks" if (y == G or sep) else "air"); continue
                if y <= G+1: b = FS
                elif sep or y == wall_top: b = "dark_oak_planks" if wall != "stone" else FS
                elif wall == "plaster": b = "dark_oak_log" if corner else PL
                elif wall == "timber": b = "dark_oak_log" if corner else TP
                elif wall == "log": b = "stripped_spruce_log" if corner else "spruce_log"
                else: b = "stripped_spruce_log" if corner else FS
                if b.endswith("_log"): t.set(x, y, z, b, axis="y")
                else: t.set(x, y, z, b)
    t.door(cx, G+1, z1, "spruce_door", "south"); t.set(cx, G+3, z1, "dark_oak_planks")
    for f in range(floors):
        wy = G + 2 + 5*f
        for wx in (cx-2, cx+2):
            if x0+1 <= wx <= x1-1:
                for dy in (0, 1): t.pane(wx, wy+dy, z1, "x")
        if x0+1 <= cx <= x1-1:
            for dy in (0, 1): t.pane(cx, wy+dy, z0, "x")
        zm = (z0+z1)//2
        for dy in (0, 1): t.pane(x0, wy+dy, zm, "z"); t.pane(x1, wy+dy, zm, "z")
    xi0, xi1, zi0, zi1 = x0+1, x1-1, z0+1, z1-1
    lane = {(cx, zi1), (cx, zi1-1)}
    cells = [(x, z) for x in range(xi0, xi1+1) for z in range(zi0, zi1+1)]
    rec = []
    if floors == 2:
        lad = (xi1, zi0)
        t.set(lad[0], G+5, lad[1], "air")
        for y in range(G+1, G+10): t.set(lad[0], y, lad[1], "ladder", facing="south", waterlogged=False)
        upper = Room(cells, {lad}); furnish(t, upper, G+6, bed, beds, None, (), table=False, lamps=lamps, rec=rec)
        lower = Room(cells, lane | {lad}); furnish(t, lower, G+1, None, 0, loot, stations, True, lamps, rec); room = lower
    else:
        room = Room(cells, lane); furnish(t, room, G+1, bed, beds, loot, stations, True, lamps, rec)
    fill = {"timber": TP, "stone": FS, "log": "spruce_planks"}.get(wall, PL)
    top = gable_roof(t, (x0 if ridge == "x" else z0), (x1 if ridge == "x" else z1), (z0 if ridge == "x" else x0), (z1 if ridge == "x" else x1), yb, ridge, roof, fill)
    if ridge == "z": t.pane(cx, yb+1, z1, "x"); t.pane(cx, yb+2, z1, "x")
    if chim: chimney(t, x1 if chim == "r" else x0-1, z0+1, G+1, top)
    if porch:
        for dx in (-1, 1):
            for dy in (1, 2): t.set(cx+dx, G+dy, z1+1, "dark_oak_fence")
        for dx in (-1, 0, 1): t.slab(cx+dx, G+3, z1+1, ROOFS[roof]["slab"])
        t.set(cx+2, G+1, z1+1, "dark_oak_fence"); t.set(cx+2, G+2, z1+1, "lantern", hanging=False)
    # pad van de deur tot de straat (altijd een ononderbroken pad)
    for z in range(z1+1, sz): t.set(cx, G, z, "dirt_path")
    for z in range(z1+2, sz):
        for dx in (-1, 1): t.set(cx+dx, G, z, "dirt_path" if rng.random() < .8 else "coarse_dirt")
    g = dict(t=t, rng=rng, x0=x0, x1=x1, z0=z0, z1=z1, cx=cx, sx=sx, sz=sz, top=top, W=W, D=D)
    if yard: yard(t, g)
    free = [c for c in sorted(cells, key=lambda c: (-c[1], c[0])) if c not in room.taken and c not in room.res]
    for k, (prof, keep) in enumerate(gnomes):
        c = free[(k*3) % len(free)]; t.gnome(prof, c[0], G+1, c[1], keep=keep)
    t.jigsaw(cx, G, sz-1, "south", ENTR_N, ENTR_N, "minecraft:empty")
    CHECKS.append((name, rec, dict(kind="rect", cells=cells, y=G+1, door=(cx, z1), jig=(cx, sz-1))))
    return g

# ------------------------------------------------------------------ erven (alleen eigen grond: pad, akker, vijver, planters)
def planter(t, x, z, rng):
    for dx in range(-1, 2):
        for dz in range(-1, 2):
            if (dx, dz) == (0, 0): t.set(x, G, z, "podzol"); t.set(x, G+1, z, rng.choice(FLOWERS))
            elif abs(dx)+abs(dz) == 1: t.set(x+dx, G+1, z+dz, "spruce_planks" if (dx+dz) % 2 else "dark_oak_planks")

def farm_yard(t, g):
    rng = g["rng"]; z1, sz, sx, cx = g["z1"], g["sz"], g["sx"], g["cx"]
    for x in range(1, cx-1):
        for z in range(z1+2, sz):
            if (x, z) == (2, z1+3): t.set(x, G, z, "water", level=0); continue
            t.set(x, G, z, "farmland", moisture=7); c = rng.choice(["wheat", "carrots", "potatoes", "beetroots"])
            t.set(x, G+1, z, c, age=3 if c == "beetroots" else 7)
    t.set(sx-2, G+1, z1+2, "dark_oak_fence"); t.set(sx-2, G+2, z1+2, "hay_block", axis="y"); t.set(sx-2, G+3, z1+2, "carved_pumpkin", facing="south")
    t.set(sx-3, G+2, z1+2, "dark_oak_fence"); t.set(sx-1, G+2, z1+2, "dark_oak_fence")
def fish_yard(t, g):
    rng = g["rng"]; z1, sz, sx, cx = g["z1"], g["sz"], g["sx"], g["cx"]
    px0, px1, pz0, pz1 = 1, cx-2, z1+1, sz-2          # vijver links van het pad; het pad (kolom cx) blijft vrij
    for x in range(px0-1, px1+2):
        for z in range(pz0-1, pz1+2):
            inside = px0 <= x <= px1 and pz0 <= z <= pz1
            if inside:
                for y in range(G-2, G+1): t.set(x, y, z, "water", level=0)
                t.set(x, G-3, z, "clay")
                if rng.random() < .25: t.set(x, G+1, z, "lily_pad")
            else:
                for y in range(G-3, G): t.set(x, y, z, "clay")
                if (x, z) != (cx-1, z1+2) and 0 <= x < sx: t.set(x, G, z, "coarse_dirt")
    for x in range(px0, cx):                           # steiger vanaf het pad het water op
        t.set(x, G, z1+2, "spruce_planks")
    t.set(px0, G+1, z1+2, "dark_oak_fence"); t.set(px0, G+2, z1+2, "lantern", hanging=False)
    for k in range(2): t.set(sx-2-k, G+1, z1+1, "dark_oak_fence"); t.set(sx-2-k, G+2, z1+1, "dried_kelp_block")
def herb_yard(t, g):
    rng = g["rng"]; planter(t, 1, g["z1"]+2, rng); planter(t, g["sx"]-2, g["z1"]+2, rng)
def guard_yard(t, g):
    sx, z1 = g["sx"], g["z1"]
    t.set(1, G+1, z1+2, "hay_block", axis="y"); t.set(1, G+2, z1+2, "target"); t.set(sx-2, G+1, z1+2, "hay_block", axis="y"); t.set(sx-2, G+2, z1+2, "target")
def build_yard(t, g):
    z1, sz, sx = g["z1"], g["sz"], g["sx"]
    t.fill(1, G+1, z1+1, 2, G+1, z1+2, "stripped_spruce_log", axis="x"); t.set(1, G+2, z1+1, "stripped_spruce_log", axis="x")
    for y in range(G+1, G+4): t.set(sx-2, y, z1+2, "scaffolding", bottom=(y == G+1), distance=0, waterlogged=False)
    t.fill(sx-3, G+1, z1+1, sx-2, G+1, z1+1, "stone_bricks"); t.set(sx-3, G+2, z1+1, "stone_bricks")
def smith_yard(t, g):
    z1, sx, rng = g["z1"], g["sx"], g["rng"]
    t.set(1, G+1, z1+2, "coal_block"); t.set(2, G+1, z1+2, "coal_block"); t.set(1, G+2, z1+2, "coal_block")
    t.set(sx-2, G+1, z1+2, "water_cauldron", level=3)

# ------------------------------------------------------------------ hobbit-heuvel ("mount home"): steile, ronde heuvel met hoog gewelf
def burrow(name, farm=False, shop=None, gnomes=(("nitwit", 25),), bed="green", loot="pantry", stations=()):
    rng = new_rng(name); sx, sz = 11, 11+YARD; Hh = 8
    cx = cz = 5; rx, rz = 5.0, 4.7; irx, irz = 3.6, 3.3
    t = Tpl(name, sx, G+Hh+8, sz); clear(t, 0, sx-1, 0, sz-1, G+Hh+7)
    outer = {}
    for x in range(sx):
        for z in range(cz-5, cz+5):
            if not (0 <= z < sz): continue
            d = math.hypot((x-cx)/rx, (z-cz)/rz)
            if d <= 1.0: outer[(x, z)] = G + 1 + int(7*(1-d**3))
    for (x, z) in outer:                                   # fundering alleen onder de heuvel zelf (geen vierkant)
        t.set(x, G-1, z, FS); t.set(x, G-2, z, FS)
        for y in range(0, G-2): t.set(x, y, z, "dirt")
    inner = {}
    for (x, z), h in outer.items():
        di = math.hypot((x-cx)/irx, (z-cz)/irz)
        if di <= 1.0: inner[(x, z)] = min(G + 3 + int((1-di)*2.5), h-2)
    for (x, z), h in outer.items():
        for y in range(G, h): t.set(x, y, z, "dirt")
        t.set(x, h, z, "moss_block" if rng.random() < .15 else ("podzol" if rng.random() < .2 else "grass_block"))
        if rng.random() < .22 and h >= G+3: t.set(x, h+1, z, rng.choice(FLOWERS + SHROOMS + ["fern", "azalea_leaves"]))
    for (x, z), c in inner.items():
        t.set(x, G, z, "spruce_planks")
        for y in range(G+1, c+1): t.set(x, y, z, "air")
        t.set(x, c+1, z, "dark_oak_planks")
    for (x, z), h in outer.items():       # binnenwand bekleden
        if (x, z) in inner: continue
        for y in range(G+1, h):
            if any((x+dx, z+dz) in inner and y <= inner[(x+dx, z+dz)] for dx, dz in ((1,0),(-1,0),(0,1),(0,-1))): t.set(x, y, z, "spruce_planks")
    zf = max(z for (x, z) in outer if x == cx)
    zi = max(z for (x, z) in inner if x == cx)
    for z in range(zi, zf+1):
        for y in range(G+1, G+3): t.set(cx, y, z, "air")
        t.set(cx, G, z, "spruce_planks")
        t.set(cx, G+3, z, "dirt") if (cx, z) in outer and outer[(cx, z)] >= G+3 else None
    t.door(cx, G+1, zf, "spruce_door", "south")
    for (dx, dy) in ((-1,1),(-1,2),(1,1),(1,2),(0,3)): t.set(cx+dx, G+dy, zf, "stripped_spruce_log", axis="y" if dx else "x")
    t.set(cx-1, G+3, zf, "moss_block"); t.set(cx+1, G+3, zf, "moss_block")
    t.set(cx+2, G+1, zf+1, "dark_oak_fence"); t.set(cx+2, G+2, zf+1, "lantern", hanging=False)
    for dx in (-3, 3):                      # ronde raampjes
        wx = cx+dx; zz = max((z for (x, z) in outer if x == wx), default=None)
        if zz is not None and (wx, zz-1) in inner:
            t.set(wx, G+2, zz, "glass_pane", east=True, west=True); t.set(wx, G+3, zz, "glass_pane", east=True, west=True)
    cells = list(inner.keys()); lane = {(cx, z) for z in range(zi-2, zi+1)}
    room = Room(cells, lane); rec = []
    furnish(t, room, G+1, bed, 1, loot, list(stations) + ([("block", "composter")] if farm else []), True, 2, rec)
    if shop == "healer":
        for kind, arg in (("block", "brewing_stand"), ("block", "brewing_stand"), ("blockp", ("water_cauldron", {"level": 3}))):
            c = room.slot()
            if c: (t.set(c[0], G+1, c[1], arg) if kind == "block" else t.set(c[0], G+1, c[1], arg[0], **arg[1])); rec.append(("station", c[0], G+1, c[1]))
    cc = (cx+2, cz-3)
    if cc in outer:
        h = outer[cc]
        for y in range(h, h+3): t.set(cc[0], y, cc[1], "stone_bricks")
        t.set(cc[0], h+3, cc[1], "campfire", facing="north", lit=True, signal_fire=False, waterlogged=False)
    for z in range(zf+1, sz): t.set(cx, G, z, "dirt_path")
    for z in range(zf+2, sz):
        for dx in (-1, 1): t.set(cx+dx, G, z, "dirt_path")
    if farm:
        for x in range(1, 4):
            for z in range(zf+1, zf+4):
                if (x, z) == (2, zf+2): t.set(x, G, z, "water", level=0); continue
                t.set(x, G, z, "farmland", moisture=7); c = rng.choice(["wheat", "carrots", "potatoes"]); t.set(x, G+1, z, c, age=7)
    for k, (prof, keep) in enumerate(gnomes):
        c = room.center_free() or (cx, cz); t.gnome(prof, c[0], G+1, c[1], keep=keep)
    t.jigsaw(cx, G, sz-1, "south", ENTR_N, ENTR_N, "minecraft:empty")
    CHECKS.append((name, rec, dict(kind="cells", cells=cells, y=G+1, door=(cx, zf), jig=(cx, sz-1))))
    return t

# ------------------------------------------------------------------ hoog paddenstoelhuis (2 niveaus + hoed)
def mushroom_house(name, kind="home", loot="pantry", bed="pink", gnomes=(("nitwit", 25),), stations=()):
    rng = new_rng(name); sx, sz = 11, 11+YARD; R = 4.7; Ri = 3.5; cx = cz = 5
    t = Tpl(name, sx, G+17, sz); clear(t, 0, sx-1, 0, sz-1, G+16)
    d = lambda x, z: math.hypot(x-cx, z-cz)
    ring = [(x, z) for x in range(sx) for z in range(sz) if Ri < d(x, z) <= R]
    interior = [(x, z) for x in range(sx) for z in range(sz) if d(x, z) <= Ri]
    for (x, z) in ring + interior:
        for y in range(0, G-2): t.set(x, y, z, "dirt")
        t.set(x, G-2, z, FS); t.set(x, G-1, z, FS)
    for (x, z) in ring:
        for y in range(G, G+9): t.set(x, y, z, FS if (kind == "smith" and y <= G+2) else "gnomehollow:gnome_stem")
    for (x, z) in interior:
        t.set(x, G, z, "spruce_planks")
        for y in range(G+1, G+9): t.set(x, y, z, "air")
        t.set(x, G+5, z, "spruce_planks")                  # zolder-vloer
    lad = (cx, cz-3)
    t.set(lad[0], G+5, lad[1], "air")
    for y in range(G+1, G+8): t.set(lad[0], y, lad[1], "ladder", facing="south", waterlogged=False)
    for (y, r) in ((G+9, 5.6), (G+10, 4.9), (G+11, 3.9), (G+12, 2.7), (G+13, 1.5), (G+14, 0.8)):
        for x in range(sx):
            for z in range(sz):
                if d(x, z) <= r: t.set(x, y, z, "gnomehollow:toadstool_cap")
    zf = cz + 4
    t.door(cx, G+1, zf, "spruce_door", "south")
    for dx in (-1, 1):
        for dy in (1, 2): t.set(cx+dx, G+dy, zf, "stripped_spruce_log", axis="y")
    t.set(cx, G+3, zf, "stripped_spruce_log", axis="x"); t.set(cx-1, G+3, zf, "gnomehollow:gnome_stem"); t.set(cx+1, G+3, zf, "gnomehollow:gnome_stem")
    t.set(cx+2, G+1, zf+1, "dark_oak_fence"); t.set(cx+2, G+2, zf+1, "lantern", hanging=False)
    for (wx, wz, al) in ((cx-4, cz, "z"), (cx+4, cz, "z"), (cx, cz-4, "x"), (cx-3, cz+2, "x"), (cx+3, cz+2, "x")):
        for yy in (G+2, G+3, G+7):
            if kind == "smith" and yy in (G+2, G+3): t.set(wx, yy, wz, "iron_bars")
            else: t.pane(wx, yy, wz, al)
    lane = {(cx, z) for z in range(cz+1, zf)} | {lad}
    ground_room = Room(interior, lane); loft_room = Room(interior, {lad}); rec = []
    furnish(t, loft_room, G+6, bed, 2 if kind == "smith" else 1, None, (), table=False, lamps=1, rec=rec)
    gstations = list(stations)
    if kind == "smith":
        gstations = [("blockp", ("anvil", {"facing": "east"})), ("blockp", ("grindstone", {"face": "floor", "facing": "north"})), ("blockp", ("furnace", {"facing": "south", "lit": False})),
                     ("blockp", ("blast_furnace", {"facing": "south", "lit": False})), ("block", "lava_cauldron")]
    furnish(t, ground_room, G+1, None, 0, loot, gstations, kind != "smith", 2, rec)
    if kind == "smith":      # schoorsteen door de hoed
        hx, hz = cx+3, cz-3
        for y in range(G+9, G+16): t.set(hx, y, hz, "stone_bricks")
        t.set(hx, G+16, hz, "campfire", facing="north", lit=True, signal_fire=False, waterlogged=False)
    for z in range(zf+1, sz): t.set(cx, G, z, "dirt_path")
    for z in range(zf+2, sz):
        for dx in (-1, 1): t.set(cx+dx, G, z, "dirt_path")
    for (mx, mz) in ((1, zf+1), (9, zf+1)):
        t.set(mx, G, mz, "podzol"); t.set(mx, G+1, mz, "gnomehollow:gnome_stem")
        for dx in (-1, 0, 1):
            for dz in (-1, 0, 1):
                if 0 <= mz+dz < sz: t.slab(mx+dx, G+2, mz+dz, "gnomehollow:toadstool_cap_slab")
    for k, (prof, keep) in enumerate(gnomes):
        c = ground_room.center_free() or (cx, cz); t.gnome(prof, c[0], G+1, c[1], keep=keep)
    t.jigsaw(cx, G, sz-1, "south", ENTR_N, ENTR_N, "minecraft:empty")
    CHECKS.append((name, rec, dict(kind="cells2", cells=interior, y=G+1, door=(cx, zf), jig=(cx, sz-1))))
    return t

# ------------------------------------------------------------------ wachttoren (3 niveaus)
def tower(name):
    rng = new_rng(name); sx, sz = 9, 7+2+YARD; x0, x1, z0, z1 = 1, 7, 1, 7; cx = 4
    t = Tpl(name, sx, G+26, sz); clear(t, 0, sx-1, 0, sz-1, G+25)
    foundation(t, x0, x1, z0, z1)
    for y in range(G, G+12):
        for x in range(x0, x1+1):
            for z in range(z0, z1+1):
                ring = x in (x0, x1) or z in (z0, z1); corner = x in (x0, x1) and z in (z0, z1)
                if ring: t.set(x, y, z, "stripped_spruce_log" if corner else FS, **({"axis": "y"} if corner else {}))
                else: t.set(x, y, z, "spruce_planks" if y == G else "air")
    for fy in (G+5, G+10):
        for x in range(x0+1, x1):
            for z in range(z0+1, z1): t.set(x, fy, z, "spruce_planks")
    lad = (x1-1, z0+1)
    for fy in (G+5, G+10): t.set(lad[0], fy, lad[1], "air")
    for y in range(G+1, G+12): t.set(lad[0], y, lad[1], "ladder", facing="south", waterlogged=False)
    for wy in (G+2, G+3, G+7, G+8):
        for (wx, wz, al) in ((cx, z0, "x"), (x0, 4, "z"), (x1, 4, "z")): t.pane(wx, wy, wz, al)
    t.door(cx, G+1, z1, "spruce_door", "south"); t.set(cx, G+3, z1, "dark_oak_planks")
    gy = G+11
    for x in range(x0-1, x1+2):
        for z in range(z0-1, z1+2):
            if x in (x0-1, x1+1) or z in (z0-1, z1+1): t.set(x, gy, z, "spruce_planks"); t.set(x, gy+1, z, "dark_oak_fence")
    for x in range(x0, x1+1):
        for z in range(z0, z1+1):
            if x in (x0, x1) or z in (z0, z1): t.set(x, gy, z, "spruce_planks")
    for (x, z) in ((x0-1, z0-1), (x1+1, z0-1), (x0-1, z1+1), (x1+1, z1+1)):
        for y in range(gy+1, gy+4): t.set(x, y, z, "dark_oak_log", axis="y")
    ry = gy+4
    for r, s in enumerate((11, 9, 7, 5, 3)):
        lo = cx - s//2; hi = cx + s//2; zlo = 4 - s//2; zhi = 4 + s//2
        for x in range(lo, hi+1):
            for z in range(zlo, zhi+1):
                ex = x in (lo, hi); ez = z in (zlo, zhi)
                if not (ex or ez):
                    if s <= 3: t.set(x, ry+r, z, "gnomehollow:gnome_shingles")
                    continue
                if ex and ez: t.set(x, ry+r, z, "gnomehollow:gnome_shingles"); continue
                f = "south" if z == zlo else "north" if z == zhi else "east" if x == lo else "west"
                t.stairs(x, ry+r, z, ROOFS["shingle"]["stairs"], f)
    cells = [(x, z) for x in range(x0+1, x1) for z in range(z0+1, z1)]
    lane = {(cx, z1-1), (cx, z1-2)} | {lad}; rec = []
    r1 = Room(cells, lane); furnish(t, r1, G+1, "red", 2, "warrior", [("block", "target")], True, 1, rec)
    r2 = Room(cells, {lad}); furnish(t, r2, G+6, None, 0, None, [("blockp", ("red_banner", {"rotation": 0})), ("block", "target")], False, 1, rec)
    f1 = [c for c in sorted(cells, key=lambda c: (-c[1], c[0])) if c not in r1.taken and c not in r1.res]
    f2 = [c for c in sorted(cells, key=lambda c: (c[1], c[0])) if c not in r2.taken and c not in r2.res]
    t.set(cx, gy+1, z0-1, "red_banner", rotation=8)
    for z in range(z1+1, sz): t.set(cx, G, z, "dirt_path")
    t.set(cx+2, G+1, z1+1, "dark_oak_fence"); t.set(cx+2, G+2, z1+1, "lantern", hanging=False)
    t.gnome("warrior", f1[0][0], G+1, f1[0][1]); t.gnome("warrior", f2[0][0], G+6, f2[0][1]); t.gnome("warrior", cx, G+11, 4)
    t.jigsaw(cx, G, sz-1, "south", ENTR_N, ENTR_N, "minecraft:empty")
    CHECKS.append((name, rec, dict(kind="cells", cells=cells, y=G+1, door=(cx, z1), jig=(cx, sz-1), ymax=G+9)))
    return t

# ------------------------------------------------------------------ gemeenschappelijke gebouwen
def library():
    return cottage("house_library", 9, 7, "plaster", "toadstool", "x", "r", gnomes=(("nitwit", 25),), bed="purple", loot="library",
                   stations=[("block", "lectern"), ("block", "lectern"), ("block", "bookshelf"), ("block", "bookshelf")], yard=herb_yard)
def market():
    rng = new_rng("house_market"); sx, sz = 9, 8; t = Tpl("house_market", sx, G+8, sz); clear(t, 0, sx-1, 0, sz-1, G+7); cx = 4
    for z in range(sz): t.set(cx, G, z, "dirt_path")
    for z in range(sz-3, sz):
        for dx in (-1, 1): t.set(cx+dx, G, z, "dirt_path")
    for sxp in (1, 6):
        for z in (1, 4):
            for y in range(G+1, G+3): t.set(sxp, y, z, "dark_oak_fence"); t.set(sxp+1, y, z, "dark_oak_fence")
            for dx in range(0, 2):
                for dz in range(0, 3): t.set(sxp+dx, G+3, z+dz-(1 if z == 4 else 0), "gnomehollow:toadstool_cap" if (dx+dz) % 2 == 0 else "white_wool")
    t.set(1, G+1, 2, "loom", facing="east"); t.set(7, G+1, 3, "loom", facing="west")
    t.barrel(1, G+1, 1, "market"); t.barrel(7, G+1, 1, "market"); t.set(1, G+1, 4, "hay_block", axis="y")
    t.gnome("nitwit", 4, G+1, 3, keep=25)
    t.jigsaw(cx, G, sz-1, "south", ENTR_N, ENTR_N, "minecraft:empty")
    CHECKS.append(("house_market", [], dict(kind="open")))
    return t
def garden():
    rng = new_rng("house_garden"); sx, sz = 9, 8; t = Tpl("house_garden", sx, G+6, sz); clear(t, 0, sx-1, 0, sz-1, G+5); cx = 4
    for x in range(1, 8):
        for z in range(1, 5):
            if (x, z) in ((3, 2), (5, 3)): t.set(x, G, z, "water", level=0); continue
            t.set(x, G, z, "farmland", moisture=7); c = rng.choice(["wheat", "carrots", "potatoes", "beetroots", "wheat"])
            t.set(x, G+1, z, c, age=3 if c == "beetroots" else 7)
    for x in range(0, 9): t.set(x, G+1, 0, "dark_oak_fence")
    for z in range(0, 5): t.set(0, G+1, z, "dark_oak_fence"); t.set(8, G+1, z, "dark_oak_fence")
    t.set(cx, G+1, 0, "air")
    for z in range(0, sz): t.set(cx, G, z, "dirt_path")
    t.set(cx, G+1, 5, "air"); t.set(1, G+1, 6, "composter", level=0); t.stairs(7, G+1, 6, "spruce_stairs", "north"); t.stairs(6, G+1, 6, "spruce_stairs", "north")
    t.gnome("nitwit", 6, G+1, 5, keep=25)
    t.jigsaw(cx, G, sz-1, "south", ENTR_N, ENTR_N, "minecraft:empty")
    CHECKS.append(("house_garden", [], dict(kind="open")))
    return t

# ------------------------------------------------------------------ alle huizen
N40 = ("nitwit", 25)
def all_houses():
    cottage("house_cottage_thatch", 7, 7, "plaster", "thatch", "x", "r", gnomes=(N40,), bed="red")
    cottage("house_cottage_cap", 7, 7, "plaster", "toadstool", "x", "l", gnomes=(N40,), bed="pink", loot="nitwit")
    cottage("house_cottage_wide", 9, 6, "timber", "thatch", "x", None, gnomes=(N40, N40), bed="white", beds=2)
    cottage("house_cottage_shingle", 7, 7, "timber", "shingle", "z", "l", gnomes=(N40,), bed="blue")
    cottage("house_cottage_log", 9, 7, "log", "thatch", "x", "r", gnomes=(N40, N40), bed="brown", beds=2)
    cottage("house_twostory", 7, 7, "timber", "shingle", "x", "r", gnomes=(N40, N40), bed="yellow", beds=2, floors=2)
    burrow("house_burrow", gnomes=(N40,)); mushroom_house("house_mushroom", gnomes=(N40,), loot="nitwit")
    cottage("house_healer_a", 9, 6, "plaster", "toadstool", "x", "r", gnomes=(("healer", 100),), bed="green", loot="healer",
            stations=[("block", "brewing_stand"), ("block", "brewing_stand"), ("blockp", ("water_cauldron", {"level": 3}))], yard=herb_yard)
    mushroom_house("house_healer_b", loot="healer", bed="green", gnomes=(("healer", 100),),
                   stations=[("block", "brewing_stand"), ("block", "brewing_stand"), ("blockp", ("water_cauldron", {"level": 3}))])
    cottage("house_warrior_a", 9, 7, "stone", "shingle", "x", "r", porch=False, gnomes=(("warrior", 100), ("warrior", 100)), bed="red", beds=2, loot="warrior",
            stations=[("block", "target"), ("blockp", ("red_banner", {"rotation": 0}))], yard=guard_yard)
    tower("house_warrior_b")
    cottage("house_farmer_a", 9, 7, "plaster", "thatch", "x", "l", gnomes=(("farmer", 100), ("farmer", 100)), bed="lime", beds=2, loot="farmer",
            stations=[("blockp", ("composter", {"level": 0})), ("blockp", ("hay_block", {"axis": "y"}))], yard=farm_yard)
    burrow("house_farmer_b", farm=True, gnomes=(("farmer", 100),), bed="lime", loot="farmer")
    cottage("house_fisherman_a", 9, 7, "timber", "shingle", "z", "r", gnomes=(("fisherman", 100),), bed="blue", loot="fisher",
            stations=[("blockp", ("water_cauldron", {"level": 3}))], yard=fish_yard)
    cottage("house_fisherman_b", 9, 6, "log", "thatch", "x", None, gnomes=(("fisherman", 100),), bed="cyan", loot="fisher", yard=fish_yard)
    cottage("house_builder_a", 9, 7, "log", "shingle", "x", "r", gnomes=(("builder", 100), ("builder", 100)), bed="orange", beds=2, loot="builder",
            stations=[("blockp", ("stonecutter", {"facing": "south"})), ("block", "crafting_table")], yard=build_yard)
    cottage("house_builder_b", 9, 6, "timber", "thatch", "z", "l", gnomes=(("builder", 100),), bed="orange", loot="builder",
            stations=[("blockp", ("stonecutter", {"facing": "south"}))], yard=build_yard)
    mushroom_house("house_smithy", kind="smith", loot="smith", bed="red", gnomes=(("blacksmith", 100),))
    cottage("house_smithy_b", 9, 7, "stone", "toadstool", "x", "r", porch=False, gnomes=(("blacksmith", 100),), bed="red", loot="smith",
            stations=[("blockp", ("anvil", {"facing": "east"})), ("blockp", ("grindstone", {"face": "floor", "facing": "north"})), ("blockp", ("furnace", {"facing": "south", "lit": False})),
                      ("block", "lava_cauldron")], yard=smith_yard)
    library(); market(); garden()
