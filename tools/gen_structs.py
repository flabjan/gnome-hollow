"""Genereert het kabouterdorp: organische pleinen, terrein-volgende straten, ruime compacte huizen, decor, pools, loot en worldgen-JSON."""
import json, os, math, random, shutil
from structlib import *
import gen_houses as H

OUT = ROOT
shutil.rmtree(f"{OUT}/structure", ignore_errors=True)
shutil.rmtree(f"{OUT}/worldgen", ignore_errors=True)
shutil.rmtree(f"{OUT}/loot_table/chests", ignore_errors=True)
STREET = "gnomehollow:street"; ENTR = "gnomehollow:entrance"
P = lambda n: f"gnomehollow:village/{n}"
STREET_TEMPLATES = set()

# ====================================================================== STRATEN (terrain-matching: elke kolom volgt het terrein, zoals vanilla)
def street_base(name, sx, sz, h=6, edge=True):
    STREET_TEMPLATES.add(name)
    t = Tpl(name, sx, h, sz); rng = random.Random(sum(map(ord, name)))
    for x in range(sx):
        for z in range(sz):
            c = "dirt_path" if (x == sx//2 or not edge) else rng.choice(["dirt_path"]*5 + ["coarse_dirt", "gravel"])
            t.set(x, 0, z, c)
            for y in range(1, h): t.set(x, y, z, "air")
    return t, rng

def straight(name, L, side_z, lamp_at=None, sides=True):
    t, rng = street_base(name, 3, L)
    t.jigsaw(1, 0, 0, "north", STREET, STREET, P("streets")); t.jigsaw(1, 0, L-1, "south", STREET, STREET, P("streets"))
    if sides:
        t.jigsaw(0, 0, side_z, "west", ENTR, ENTR, P("houses")); t.jigsaw(2, 0, side_z, "east", ENTR, ENTR, P("houses"))
    if lamp_at: lamp_post(t, lamp_at[0], lamp_at[1], 1, 2)
    return t

def build_streets():
    straight("street_straight_12", 12, 6)
    straight("street_straight_16", 16, 8, lamp_at=(2, 13))
    straight("street_plain_12", 12, 0, sides=False)
    t, _ = street_base("street_corner", 3, 3, edge=False)
    t.jigsaw(1, 0, 2, "south", STREET, STREET, P("streets")); t.jigsaw(0, 0, 1, "west", STREET, STREET, P("streets"))
    t, _ = street_base("street_t", 3, 3, edge=False)
    t.jigsaw(1, 0, 2, "south", STREET, STREET, P("streets")); t.jigsaw(0, 0, 1, "west", STREET, STREET, P("streets")); t.jigsaw(2, 0, 1, "east", STREET, STREET, P("streets"))
    t, _ = street_base("street_cross", 3, 3, edge=False)
    for (x, z, f) in ((1, 2, "south"), (0, 1, "west"), (2, 1, "east"), (1, 0, "north")): t.jigsaw(x, 0, z, f, STREET, STREET, P("streets"))
    t.set(1, 1, 1, "gnomehollow:gnome_stem"); t.set(1, 2, 1, "gnomehollow:toadstool_lamp")
    t, rng = street_base("street_end", 3, 3)
    t.jigsaw(1, 0, 0, "north", STREET, STREET, "minecraft:empty")
    t.set(0, 1, 2, rng.choice(FLOWERS)); t.set(2, 1, 2, rng.choice(SHROOMS)); t.stairs(1, 1, 2, "spruce_stairs", "south")

# ====================================================================== PLEINEN (rigid, onregelmatige cirkel; alleen paden en bouwdelen, geen vierkante plaat)
N = 25; C = 12
SLOTS = [(5, 0, "north"), (19, 0, "north"), (24, 5, "east"), (24, 19, "east"), (5, 24, "south"), (19, 24, "south"), (0, 5, "west"), (0, 19, "west")]
STREETS = [(C, 0, "north"), (N-1, C, "east"), (C, N-1, "south"), (0, C, "west")]
def plaza_base(name, slot_pools, seed):
    rng = random.Random(seed); t = Tpl(name, N, G+14, N)
    phase = [rng.uniform(0, 6.28) for _ in range(3)]
    radius = lambda a: 6.4 + 0.9*math.sin(2*a+phase[0]) + 0.6*math.sin(3*a+phase[1])
    cells = set()
    for x in range(N):
        for z in range(N):
            if math.hypot(x-C, z-C) <= radius(math.atan2(z-C, x-C)): cells.add((x, z))
    def lane(x, z, f, wide):
        out = []
        for k in range(6):
            xx, zz = {"north": (x, k), "south": (x, N-1-k), "east": (N-1-k, z), "west": (k, z)}[f]
            out.append((xx, zz))
            if wide: out += [(xx-1, zz), (xx+1, zz)] if f in ("north", "south") else [(xx, zz-1), (xx, zz+1)]
        return out
    for (x, z, f) in SLOTS: cells.update(lane(x, z, f, False))
    for (x, z, f) in STREETS: cells.update(lane(x, z, f, True))
    for (x, z) in cells:
        if not (0 <= x < N and 0 <= z < N): continue
        t.set(x, G, z, "dirt_path" if rng.random() > .12 else "coarse_dirt")
        for y in range(G+1, G+12): t.set(x, y, z, "air")        # alleen boven de paden/het plein
    for (x, z, f), pool_ in zip(SLOTS, slot_pools): t.jigsaw(x, G, z, f, ENTR, ENTR, pool_)
    for (x, z, f) in STREETS: t.jigsaw(x, G, z, f, STREET, STREET, P("street_first"))
    return t, rng, cells
def bench(t, x, z, face): t.stairs(x, G+1, z, "spruce_stairs", face)
def ring_benches(t, c, rad, n, start=0):
    for k in range(n):
        a = start + k*2*math.pi/n; x = c + round(rad*math.cos(a)); z = c + round(rad*math.sin(a))
        dx, dz = x-c, z-c
        bench(t, x, z, ("east" if dx > 0 else "west") if abs(dx) >= abs(dz) else ("south" if dz > 0 else "north"))

def plaza_a(pools):
    t, rng, cells = plaza_base("plaza_a", pools, 11); c = C
    for x in range(c-1, c+2):
        for z in range(c-1, c+2):
            for y in (G-2, G-1, G): t.set(x, y, z, "water" if (x, z) == (c, c) else "gnomehollow:fieldstone", **({"level": 0} if (x, z) == (c, c) else {}))
            if (x, z) != (c, c): t.set(x, G+1, z, "gnomehollow:fieldstone")
    for (x, z) in ((c-1, c-1), (c+1, c-1), (c-1, c+1), (c+1, c+1)):
        for y in range(G+2, G+5): t.set(x, y, z, "dark_oak_fence")
    for x in range(c-2, c+3):
        for z in range(c-2, c+3):
            if abs(x-c) == 2 and abs(z-c) == 2: continue
            t.set(x, G+5, z, "gnomehollow:toadstool_cap")
    for x in range(c-1, c+2):
        for z in range(c-1, c+2): t.set(x, G+6, z, "gnomehollow:toadstool_cap")
    t.slab(c, G+7, c, "gnomehollow:toadstool_cap_slab")
    t.set(c, G+4, c, "bell", facing="north", attachment="ceiling", powered=False)
    ring_benches(t, c, 4.6, 6, 0.5); H.planter(t, c+6, c-3, rng); H.planter(t, c-6, c+3, rng)
    lamp_post(t, c+5, c+5, G+1, 2)
    t.gnome("nitwit", c-3, G+1, c+2, anchor=True); t.gnome("nitwit", c+3, G+1, c+2, keep=25); t.gnome("nitwit", c, G+1, c+4, keep=25)
    finish(t)
def plaza_b(pools):
    t, rng, cells = plaza_base("plaza_b", pools, 22); c = C
    for x in range(c-2, c+3):
        for z in range(c-2, c+3):
            if max(abs(x-c), abs(z-c)) == 2: t.set(x, G+1, z, "gnomehollow:fieldstone")
            elif max(abs(x-c), abs(z-c)) < 2: t.set(x, G, z, "coarse_dirt")
    t.set(c, G+1, c, "campfire", facing="north", lit=True, signal_fire=False, waterlogged=False)
    ring_benches(t, c, 4.4, 8, 0.2)
    for x in range(c-3, c+4):
        for z in range(c+5, c+7): t.set(x, G+1, z, "spruce_planks"); t.set(x, G, z, "dirt_path")
    for x in (c-3, c+3):
        for y in range(G+2, G+4): t.set(x, y, c+5, "dark_oak_fence")
    t.set(c-2, G+2, c+6, "note_block"); t.set(c+2, G+2, c+6, "jukebox")
    t.set(c+6, G+1, c-2, "gnomehollow:fieldstone"); t.set(c+6, G+2, c-2, "bell", facing="north", attachment="floor", powered=False)
    H.planter(t, c-6, c-2, rng); lamp_post(t, c-5, c+6, G+1, 2)
    t.gnome("nitwit", c-2, G+2, c+5, anchor=True); t.gnome("nitwit", c+2, G+2, c+5, keep=25); t.gnome("nitwit", c, G+1, c-3, keep=25)
    finish(t)
def plaza_c(pools):
    t, rng, cells = plaza_base("plaza_c", pools, 33); c = C
    for (x, z) in list(cells):
        d = math.hypot(x-c, z-c)
        if d <= 3.6:
            for y in range(G-2, G+1): t.set(x, y, z, "water", level=0)
            t.set(x, G-3, z, "clay")
            if rng.random() < .12: t.set(x, G+1, z, "lily_pad")
        elif d <= 4.6:
            t.set(x, G, z, "gnomehollow:fieldstone")
            if (x+z) % 3: t.slab(x, G+1, z, "gnomehollow:fieldstone_slab")
    for x in range(c-1, c+2):
        for z in range(c-1, c+2): t.set(x, G, z, "gnomehollow:fieldstone"); t.set(x, G+1, z, "gnomehollow:fieldstone")
    for y in (G+2, G+3, G+4): t.set(c, y, c, "gnomehollow:plaster")
    t.set(c, G+3, c+1, "white_wool"); t.set(c, G+2, c+1, "white_wool"); t.set(c-1, G+3, c, "dark_oak_fence"); t.set(c+1, G+3, c, "dark_oak_fence")
    t.set(c, G+5, c, "gnomehollow:toadstool_cap"); t.slab(c, G+6, c, "gnomehollow:toadstool_cap_slab")
    for k in range(-3, 0): t.set(c, G, c+k, "spruce_planks")
    t.set(c+5, G+1, c+1, "gnomehollow:fieldstone"); t.set(c+5, G+2, c+1, "bell", facing="north", attachment="floor", powered=False)
    ring_benches(t, c, 6.0, 5, 0.9); H.planter(t, c-6, c+3, rng); lamp_post(t, c+6, c-5, G+1, 2)
    t.gnome("nitwit", c-4, G+1, c+4, anchor=True); t.gnome("nitwit", c+4, G+1, c+4, keep=25); t.gnome("healer", c-2, G+1, c+6)
    finish(t)
def finish(t):
    support(t); t.save()

# ====================================================================== DECOR
def decor_base(name, sx=7, sz=6):
    rng = random.Random(sum(map(ord, name))); t = Tpl(name, sx, G+9, sz); clear(t, 0, sx-1, 0, sz-1, G+8)
    cx = (sx-1)//2
    for z in range(sz): t.set(cx, G, z, "dirt_path")
    t.jigsaw(cx, G, sz-1, "south", ENTR, ENTR, "minecraft:empty")
    return t, rng, cx
def build_decor():
    t, rng, cx = decor_base("decor_mushrooms")
    for (mx, mz, h) in ((1, 1, 2), (5, 2, 3), (2, 3, 1)):
        t.set(mx, G, mz, "podzol")
        for y in range(G+1, G+1+h): t.set(mx, y, mz, "gnomehollow:gnome_stem")
        for dx in (-1, 0, 1):
            for dz in (-1, 0, 1): t.slab(mx+dx, G+1+h, mz+dz, "gnomehollow:toadstool_cap_slab")
        t.set(mx, G+1+h, mz, "gnomehollow:toadstool_cap")
    finish(t)
    t, rng, cx = decor_base("decor_campfire")
    t.set(3, G+1, 2, "campfire", facing="north", lit=True, signal_fire=False, waterlogged=False); t.set(3, G, 2, "coarse_dirt")
    for (x, z) in ((1, 2), (5, 2), (3, 0)): t.set(x, G, z, "coarse_dirt"); bench(t, x, z, "south")
    t.set(2, G+1, 3, "cauldron"); t.set(2, G, 3, "coarse_dirt"); t.gnome("nitwit", 4, G+1, 3, keep=20); finish(t)
    t, rng, cx = decor_base("decor_statue")
    for x in range(2, 5):
        for z in range(1, 3): t.set(x, G, z, "gnomehollow:fieldstone"); t.set(x, G+1, z, "gnomehollow:fieldstone")
    for y in (G+2, G+3): t.set(3, y, 1, "gnomehollow:plaster")
    t.set(3, G+2, 2, "white_wool"); t.set(3, G+4, 1, "gnomehollow:toadstool_cap"); t.slab(3, G+5, 1, "gnomehollow:toadstool_cap_slab")
    finish(t)
    t, rng, cx = decor_base("decor_hives", 7, 6)
    for x in (2, 4): t.set(x, G+1, 1, "dark_oak_fence"); t.set(x, G+2, 1, "beehive", facing="south"); t.set(x, G, 1, "podzol")
    for x in range(1, 6):
        for z in range(2, 4):
            if x != 3 and rng.random() < .7: t.set(x, G, z, "podzol"); t.set(x, G+1, z, rng.choice(["dandelion", "poppy", "cornflower", "azure_bluet", "allium"]))
    finish(t)
    t, rng, cx = decor_base("decor_pond")
    for x in range(1, 6):
        for z in range(0, 4):
            inside = 2 <= x <= 4 and 1 <= z <= 2
            if inside:
                for y in range(G-2, G+1): t.set(x, y, z, "water", level=0)
                t.set(x, G-3, z, "clay")
                if rng.random() < .3: t.set(x, G+1, z, "lily_pad")
            else:
                for y in range(G-3, G): t.set(x, y, z, "clay")
                t.set(x, G, z, "coarse_dirt")
    bench(t, 2, 4, "north"); bench(t, 4, 4, "north"); t.set(2, G, 4, "coarse_dirt"); t.set(4, G, 4, "coarse_dirt")
    t.gnome("nitwit", 3, G+1, 4, keep=20); finish(t)
    t, rng, cx = decor_base("decor_hay")
    for (x, z, h) in ((1, 1, 3), (2, 1, 2), (5, 2, 2), (4, 1, 1)):
        t.set(x, G, z, "podzol")
        for y in range(G+1, G+1+h): t.set(x, y, z, "hay_block", axis="y")
    finish(t)

# ====================================================================== POOLS
def pool(name, elements, fallback="minecraft:empty"):
    out = []
    for (tpl, w, proj) in elements:
        if tpl is None: out.append({"weight": w, "element": {"element_type": "minecraft:empty_pool_element"}})
        else: out.append({"weight": w, "element": {"element_type": "minecraft:single_pool_element", "location": f"gnomehollow:village/{tpl}", "processors": "minecraft:empty", "projection": proj}})
    p = f"{OUT}/worldgen/template_pool/village/{name}.json"; os.makedirs(os.path.dirname(p), exist_ok=True)
    json.dump({"fallback": fallback, "elements": out}, open(p, "w"), indent=2)

HOUSES = [("house_cottage_thatch", 2), ("house_cottage_cap", 1), ("house_cottage_wide", 1), ("house_cottage_shingle", 1), ("house_cottage_log", 1),
          ("house_twostory", 1), ("house_burrow", 1), ("house_mushroom", 1),
          ("house_healer_a", 2), ("house_healer_b", 2), ("house_warrior_a", 2), ("house_warrior_b", 2), ("house_farmer_a", 2), ("house_farmer_b", 2),
          ("house_fisherman_a", 2), ("house_fisherman_b", 2), ("house_builder_a", 2), ("house_builder_b", 2), ("house_smithy", 3), ("house_smithy_b", 2)]
DECOR = ["decor_mushrooms", "decor_campfire", "decor_statue", "decor_hives", "decor_pond", "decor_hay"]
def build_pools():
    R, M = "rigid", "terrain_matching"
    pool("town_centers", [("plaza_a", 1, R), ("plaza_b", 1, R), ("plaza_c", 1, R)])
    pool("street_first", [("street_plain_12", 1, M)])
    pool("streets", [("street_straight_12", 4, M), ("street_straight_16", 3, M), ("street_corner", 4, M), ("street_t", 3, M), ("street_cross", 1, M), ("street_end", 3, M)], fallback=P("street_ends"))
    pool("street_ends", [("street_end", 1, M)])
    pool("market", [("house_market", 1, R)]); pool("library", [("house_library", 1, R)]); pool("garden", [("house_garden", 1, R)])
    pool("houses", [(n, w, R) for n, w in HOUSES] + [(d, 1, R) for d in DECOR] + [(None, 6, R)])
    pool("slot_houses", [(n, w, R) for n, w in HOUSES] + [(d, 1, R) for d in DECOR] + [(None, 3, R)])

# ====================================================================== LOOT (max 50% van de plaatsen, beperkt stapelen: alleen basis-items tot 10, rest tot 3)
def loot(name, rolls, entries, rare=(), basic=()):
    def mk(es):
        ents = []
        for e in es:
            item, w = e[0], e[1]; cnt = e[2] if len(e) > 2 else (1, 1); extra = e[3] if len(e) > 3 else None
            hi = min(cnt[1], 10 if item in basic else 3); lo = min(cnt[0], hi)
            d = {"type": "minecraft:item", "name": item if ":" in item else f"minecraft:{item}", "weight": w}
            fn = [{"function": "minecraft:set_count", "count": {"min": lo, "max": hi}}]
            if extra: fn.append(extra)
            d["functions"] = fn; ents.append(d)
        return ents
    pools = [{"rolls": {"min": rolls[0], "max": rolls[1]}, "entries": mk(entries)}]
    if rare: pools.append({"rolls": {"min": 0, "max": 1}, "bonus_rolls": 0.0, "entries": mk(rare) + [{"type": "minecraft:empty", "weight": 12}]})
    assert rolls[1] + (1 if rare else 0) <= 6          # hooguit 6 stapels in een vat van 27 plaatsen (< 50%)
    p = f"{OUT}/loot_table/chests/{name}.json"; os.makedirs(os.path.dirname(p), exist_ok=True)
    json.dump({"type": "minecraft:chest", "pools": pools}, open(p, "w"), indent=2)
def potion(i): return {"function": "minecraft:set_potion", "id": f"minecraft:{i}"}
def build_loot():
    common = [("bread", 10), ("apple", 8), ("carrot", 6), ("baked_potato", 6), ("sweet_berries", 6), ("red_mushroom", 5), ("brown_mushroom", 5), ("cookie", 5), ("honey_bottle", 3),
              ("candle", 3), ("book", 2), ("emerald", 3), ("lantern", 2), ("rabbit_stew", 1), ("milk_bucket", 1), ("flower_pot", 2), ("string", 3)]
    rare = [("golden_apple", 2), ("emerald", 4, (2, 3)), ("name_tag", 2), ("diamond", 1), ("gnomehollow:toadstool_lamp", 3)]
    loot("pantry", (2, 4), [(i[0], i[1], (1, 3)) for i in common], rare)
    loot("market", (2, 5), [(i[0], i[1], (1, 3)) for i in common] + [("cod", 4), ("glow_berries", 4), ("wheat", 4, (2, 10)), ("gnomehollow:thatch", 3, (2, 10)), ("gnomehollow:plaster", 3, (2, 10)), ("bucket", 1), ("shears", 1)], rare, basic={"wheat", "gnomehollow:thatch", "gnomehollow:plaster"})
    loot("library", (2, 5), [("book", 10, (1, 3)), ("paper", 8, (2, 10)), ("ink_sac", 5), ("feather", 5), ("candle", 4), ("name_tag", 1), ("map", 1), ("compass", 1), ("clock", 1), ("glow_ink_sac", 1)],
         [("enchanted_book", 3), ("emerald", 3, (1, 3)), ("experience_bottle", 2)], basic={"paper"})
    loot("healer", (2, 5), [("potion", 6, (1, 1), potion("healing")), ("potion", 5, (1, 1), potion("regeneration")), ("potion", 3, (1, 1), potion("swiftness")),
        ("potion", 2, (1, 1), potion("night_vision")), ("glass_bottle", 8, (2, 8)), ("glow_berries", 6), ("spider_eye", 4), ("golden_carrot", 4), ("red_mushroom", 5, (2, 10)),
        ("emerald", 3), ("honey_bottle", 3), ("nether_wart", 2), ("redstone", 3), ("sugar", 3)], [("golden_apple", 2), ("potion", 2, (1, 1), potion("strong_healing")), ("experience_bottle", 2)],
        basic={"glass_bottle", "red_mushroom"})
    loot("warrior", (2, 5), [("iron_sword", 2), ("arrow", 10, (4, 10)), ("bow", 2), ("shield", 2), ("iron_nugget", 8, (3, 10)), ("iron_ingot", 4), ("bread", 8), ("cooked_beef", 5),
        ("bone", 5), ("leather", 5), ("golden_carrot", 3), ("emerald", 3), ("chainmail_boots", 1), ("stick", 4, (2, 8)), ("flint", 4, (2, 8)), ("crossbow", 1)],
        [("iron_chestplate", 2), ("iron_helmet", 2), ("diamond", 1)], basic={"arrow", "iron_nugget", "stick", "flint"})
    loot("farmer", (2, 5), [("wheat", 10, (3, 10)), ("wheat_seeds", 10, (3, 10)), ("carrot", 8, (2, 8)), ("potato", 8, (2, 8)), ("beetroot", 6, (2, 8)), ("beetroot_seeds", 5, (2, 10)),
        ("bread", 8), ("hay_block", 3), ("bone_meal", 8, (2, 10)), ("pumpkin_pie", 3), ("melon_slice", 4, (2, 8)), ("pumpkin_seeds", 4, (2, 10)), ("emerald", 3),
        ("gnomehollow:thatch", 3, (2, 8)), ("egg", 4), ("leather", 2)], [("golden_carrot", 3), ("cake", 2), ("emerald", 3, (2, 3))],
        basic={"wheat", "wheat_seeds", "carrot", "potato", "beetroot", "beetroot_seeds", "bone_meal", "pumpkin_seeds", "melon_slice", "gnomehollow:thatch"})
    loot("fisher", (2, 5), [("cod", 10, (1, 6)), ("salmon", 8, (1, 5)), ("cooked_cod", 6), ("cooked_salmon", 5), ("string", 8, (2, 10)), ("fishing_rod", 2), ("pufferfish", 2),
        ("tropical_fish", 2), ("lily_pad", 5, (1, 6)), ("ink_sac", 3), ("emerald", 3), ("kelp", 4, (2, 8)), ("bucket", 1), ("stick", 3, (2, 6)), ("bowl", 3)],
        [("nautilus_shell", 3), ("name_tag", 2), ("emerald", 3, (2, 3))], basic={"cod", "salmon", "string", "lily_pad", "kelp", "stick"})
    loot("builder", (2, 5), [("stone_bricks", 8, (4, 10)), ("cobblestone", 8, (6, 10)), ("spruce_planks", 8, (6, 10)), ("clay_ball", 6, (4, 10)), ("brick", 5, (2, 8)),
        ("iron_nugget", 5, (2, 8)), ("copper_ingot", 4), ("lantern", 4), ("glass", 6, (2, 8)), ("gnomehollow:plaster", 6, (4, 10)), ("gnomehollow:thatch", 5, (4, 10)),
        ("gnomehollow:fieldstone", 5, (4, 10)), ("gnomehollow:gnome_shingles", 4, (3, 8)), ("gnomehollow:timber_plaster", 3), ("emerald", 3), ("stick", 4, (2, 8)),
        ("dark_oak_planks", 4, (3, 10)), ("scaffolding", 2)], [("shears", 2), ("iron_pickaxe", 1), ("emerald", 3, (2, 3))],
        basic={"stone_bricks", "cobblestone", "spruce_planks", "clay_ball", "brick", "iron_nugget", "glass", "gnomehollow:plaster", "gnomehollow:thatch", "gnomehollow:fieldstone", "gnomehollow:gnome_shingles", "stick", "dark_oak_planks"})
    loot("smith", (2, 5), [("iron_nugget", 10, (3, 10)), ("coal", 9, (3, 10)), ("iron_ingot", 5), ("flint", 4, (2, 8)), ("stick", 4, (2, 8)), ("iron_axe", 2), ("iron_shovel", 2), ("iron_pickaxe", 1),
        ("iron_hoe", 2), ("shears", 2), ("bucket", 2), ("flint_and_steel", 2), ("emerald", 3), ("lava_bucket", 1), ("charcoal", 4, (2, 8)), ("copper_ingot", 3)],
        [("iron_sword", 2), ("shield", 2), ("diamond", 1), ("iron_chestplate", 1)], basic={"iron_nugget", "coal", "flint", "stick", "charcoal"})
    loot("nitwit", (2, 4), [("cookie", 10, (2, 8)), ("firework_rocket", 6), ("note_block", 3), ("poppy", 8, (2, 6)), ("dandelion", 8, (2, 6)), ("gold_nugget", 5, (2, 6)),
        ("honey_bottle", 3), ("emerald", 4), ("sweet_berries", 5), ("gnomehollow:timber_plaster", 3), ("bell", 1), ("lead", 2), ("cake", 1), ("pumpkin_pie", 2)],
        [("music_disc_13", 1), ("golden_apple", 1), ("name_tag", 2)], basic={"cookie", "poppy", "dandelion", "gold_nugget"})

# ====================================================================== WORLDGEN
def build_worldgen():
    def wj(rel, obj):
        p = f"{OUT}/{rel}"; os.makedirs(os.path.dirname(p), exist_ok=True); json.dump(obj, open(p, "w"), indent=2)
    wj("worldgen/structure/gnome_village.json", {
        "type": "minecraft:jigsaw", "biomes": "#gnomehollow:has_structure/gnome_village", "step": "top_layer_modification", "spawn_overrides": {},
        "terrain_adaptation": "beard_thin", "start_pool": P("town_centers"), "size": 5,
        "start_height": {"absolute": -G}, "project_start_to_heightmap": "WORLD_SURFACE_WG", "max_distance_from_center": 40, "use_expansion_hack": False})
    wj("worldgen/structure_set/gnome_villages.json", {"structures": [{"structure": "gnomehollow:gnome_village", "weight": 1}],
        "placement": {"type": "minecraft:random_spread", "spacing": 40, "separation": 18, "salt": 1827364509,
                      "exclusion_zone": {"other_set": "minecraft:villages", "chunk_count": 10}}})
    wj("tags/worldgen/biome/has_structure/gnome_village.json", {"replace": False, "values": [
        "minecraft:forest", "minecraft:birch_forest", "minecraft:old_growth_birch_forest", "minecraft:dark_forest"]})

# ====================================================================== RUN
build_streets(); H.all_houses()
plaza_a([P("market"), P("slot_houses"), P("slot_houses"), P("library"), P("slot_houses"), P("garden"), P("slot_houses"), P("slot_houses")])
plaza_b([P("slot_houses"), P("garden"), P("slot_houses"), P("market"), P("library"), P("slot_houses"), P("slot_houses"), P("slot_houses")])
plaza_c([P("library"), P("slot_houses"), P("market"), P("slot_houses"), P("slot_houses"), P("slot_houses"), P("garden"), P("slot_houses")])
build_decor(); build_pools(); build_loot(); build_worldgen()
for name, t in REGISTRY.items():
    if not os.path.exists(f"{OUT}/structure/village/{name}.nbt"):
        if name not in STREET_TEMPLATES: support(t)
        t.save()
print(len(REGISTRY), "templates opgeslagen")
