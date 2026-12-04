import sys, json, glob, os
sys.path.insert(0, "/home/claude/gen")
import structlib as S
import gen_structs, gen_houses as H
from collections import deque
REG = S.REGISTRY; G = S.G; errs = []; warn = []

def name_at(t, x, y, z):
    b = t.blocks.get((x, y, z)); return None if b is None else b[0].replace("minecraft:", "")
def passable(n): return n is None or n in ("air", "ladder", "lantern", "spruce_pressure_plate", "red_carpet", "short_grass", "fern", "poppy", "dandelion", "red_mushroom", "brown_mushroom") or "banner" in n

def flood_from(t, start, limit=6000, ymax=999):
    sx, sy, sz = t.size; seen = {start}; q = deque([start])
    while q and len(seen) < limit:
        x, y, z = q.popleft()
        for dx, dy, dz in ((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)):
            n = (x+dx, y+dy, z+dz)
            if n in seen or n[1] > ymax: continue
            if not (0 <= n[0] < sx and 0 <= n[1] < sy and 0 <= n[2] < sz): return None, True
            if passable(name_at(t, *n)):
                seen.add(n); q.append(n)
    return seen, False

for (name, rec, info) in H.CHECKS:
    t = REG[name]; kind = info["kind"]
    if kind == "open": continue
    cells = set(info["cells"]); y0 = info["y"]
    for (k, x, y, z) in rec:
        if (x, z) not in cells: errs.append(f"{name}: {k} op ({x},{y},{z}) staat buiten de binnenruimte")
    beds = sum(1 for (k, *_ ) in rec if k == "bed")//2
    start = None
    for c in sorted(cells):
        if name_at(t, c[0], y0, c[1]) in (None, "air"): start = (c[0], y0, c[1]); break
    if start is None: errs.append(f"{name}: geen vrije binnencel"); continue
    seen, leak = flood_from(t, start, 6000, info.get('ymax', 999))
    if leak: errs.append(f"{name}: binnenruimte is niet afgesloten (lekt naar buiten)")
    else:
        floor_air = [c for c in seen if c[1] == y0]; head = [c for c in floor_air if (c[0], y0+1, c[2]) in seen and (c[0], y0+2, c[2]) in seen]
        if len(floor_air) < 16 or len(head) < 14: errs.append(f"{name}: te weinig bruikbare ruimte ({len(floor_air)} vloer, {len(head)} met 3 hoogte)")
    for (x, y, z, eid, anchor, keep) in t.ents:
        if (x, z) not in cells and y == y0: errs.append(f"{name}: gnome op ({x},{y},{z}) staat buiten de binnenruimte")
        if name_at(t, x, y, z) not in (None, "air") or name_at(t, x, y+1, z) not in (None, "air"): errs.append(f"{name}: gnome zit in een blok op ({x},{y},{z})")
    bar = sum(1 for (_, _, _), (n, _, _) in t.blocks.items() if n == "minecraft:barrel"); ch = sum(1 for (_, _, _), (n, _, _) in t.blocks.items() if n == "minecraft:chest")
    if name != "house_market" and bar != 1: errs.append(f"{name}: {bar} vaten (moet 1 zijn)")
    if ch: errs.append(f"{name}: {ch} kisten")
    if beds < 1 and name not in ("house_library",): warn.append(f"{name}: geen bed")
    jx, jz = info["jig"]; dx, dz = info["door"]
    for z in range(dz+1, jz+1):
        n = name_at(t, jx, G, z)
        if n not in ("dirt_path", "jigsaw"): errs.append(f"{name}: pad onderbroken op z={z} ({n})")
        if name_at(t, jx, G+1, z) not in (None, "air") or name_at(t, jx, G+2, z) not in (None, "air"): errs.append(f"{name}: obstakel op het pad z={z}")
for name, t in REG.items():
    if name.startswith("street"): continue
    sx, sy, sz = t.size
    for (x, y, z), (n, pr, nb) in t.blocks.items():
        if n == "minecraft:water" and y == G:
            for dx, dz in ((1,0),(-1,0),(0,1),(0,-1)):
                nx, nz = x+dx, z+dz
                if 0 <= nx < sx and 0 <= nz < sz and (nx, G, nz) not in t.blocks: errs.append(f"{name}: water op ({x},{z}) kan wegvloeien naar ({nx},{nz})")
                if not (0 <= nx < sx and 0 <= nz < sz): errs.append(f"{name}: water op rand ({x},{z})")
def has(t, *names): return any(n.replace("minecraft:", "") in names for (n, _, _) in t.blocks.values())
for name, t in REG.items():
    if name.startswith("house_warrior") and has(t, "anvil", "grindstone"): errs.append(f"{name}: bevat nog aambeeld/slijpsteen")
for name in ("house_smithy", "house_smithy_b"):
    t = REG[name]
    for need in ("anvil", "grindstone", "furnace"):
        if not has(t, need): errs.append(f"{name}: mist {need}")
POOLS = {os.path.basename(p)[:-5]: json.load(open(p)) for p in glob.glob(f"{S.ROOT}/worldgen/template_pool/village/*.json")}
OUTW = {"north": lambda x,z,sx,sz: z == 0, "south": lambda x,z,sx,sz: z == sz-1, "west": lambda x,z,sx,sz: x == 0, "east": lambda x,z,sx,sz: x == sx-1}
for name, t in REG.items():
    sx, sy, sz = t.size
    for (x, y, z, f, nm, tg, pool) in t.jig:
        if not OUTW[f](x, z, sx, sz): errs.append(f"{name}: jigsaw ({x},{z}) {f} niet op de rand")
        if pool != "minecraft:empty":
            pn = pool.split("/")[-1]
            if pn not in POOLS: errs.append(f"{name}: pool {pool} bestaat niet"); continue
            for el in POOLS[pn]["elements"]:
                if el["element"]["element_type"].endswith("empty_pool_element"): continue
                tn = el["element"]["location"].split("/")[-1]
                if tn not in REG: errs.append(f"pool {pn}: template {tn} ontbreekt"); continue
                if not any(j[4] == tg for j in REG[tn].jig): errs.append(f"pool {pn}: {tn} heeft geen jigsaw '{tg}'")
print("FOUTEN (%d):" % len(errs)); [print(" -", e) for e in errs[:40]]
print("waarschuwingen:", warn)
