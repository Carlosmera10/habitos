"""Comprueba el Establo contra un simulador independiente de Habitica (reglas de website/common/script/ops/feed.js y content/stable.js):
da de comer pieza a pieza y mira si llega a montura; y, en establos pequeños, prueba todos los órdenes para ver cuántas se convierten a la vez."""
import json, random, itertools, os, datetime as dt
from playwright.sync_api import sync_playwright
URL = os.environ.get("HABITOS_URL", "http://localhost:8765/index.html?nosw")
results = []
def check(name, cond, info=""): results.append((bool(cond), name, info))
DROP_POT = ['Base','White','Desert','Red','Shade','Skeleton','Zombie','CottonCandyPink','CottonCandyBlue','Golden']
PREMIUM = ['RoyalPurple','Cupid','Shimmer','Fairy','Floral','Aquatic','Ember','Thunderstorm','Spooky','Ghost','Holly','Peppermint','StarryNight','Rainbow','Glass','Glow','Frost','IcySnow','RoseQuartz','Celestial','Sunshine','Bronze','Watery','Silver','Shadow','Amber','Aurora','Ruby','BirchBark','Fluorite','SandSculpture','Windup','Turquoise','Vampire','AutumnLeaf','BlackPearl','StainedGlass','PolkaDot','MossyStone','Sunset','Moonglow','SolarSystem','Onyx','Porcelain','PinkMarble','RoseGold','Koi','Gingerbread','Jade','Balloon','Opal']
WACKY = ['Veggie','Dessert','VirtualPet','TeaShop','Fungi','Cryptid','Alien']
DROP_EGGS = ['Wolf','TigerCub','PandaCub','LionCub','Fox','FlyingPig','Dragon','Cactus','BearCub']
QUEST_EGGS = ['Gryphon','Hedgehog','Deer','Egg','Rat','Octopus','Seahorse','Parrot','Rooster','Spider','Owl','Penguin','TRex','Rock','Bunny','Slime','Sheep','Cuttlefish','Whale','Cheetah','Horse','Frog','Snake','Unicorn']
SPECIAL = ['Wolf-Veteran','Wolf-Cerberus','Dragon-Hydra','BearCub-Polar','Fox-Veteran','Dragon-Veteran','Cactus-Veteran']
FOOD = {'Meat':'Base','Milk':'White','Potatoe':'Desert','Strawberry':'Red','Chocolate':'Shade','Fish':'Skeleton','RottenMeat':'Zombie','CottonCandyPink':'CottonCandyPink','CottonCandyBlue':'CottonCandyBlue','Honey':'Golden'}
for p in DROP_POT:
    for k in ('Cake', 'Candy', 'Pie'): FOOD[f'{k}_{p}'] = p

def ptype(key):   # como content/stable.js
    if key in SPECIAL: return 'special'
    e, p = key.split('-')
    if e in DROP_EGGS and p in DROP_POT: return 'drop'
    if e in DROP_EGGS and p in PREMIUM: return 'premium'
    if e in QUEST_EGGS and p in DROP_POT: return 'quest'
    if e in DROP_EGGS and p in WACKY: return 'wacky'
    return None
def feedable(key, v, mounts):   # como ops/feed.js
    return v > 0 and ptype(key) in ('drop', 'premium', 'quest') and not mounts.get(key)
def feed_one(key, v, stock, avoid=()):
    """Da de comer pieza a pieza: primero la favorita (+5); después la que no evita (+5 si es mágica, si no +2). Devuelve la comida gastada o None."""
    pot = key.split('-')[1]; prem = ptype(key) == 'premium'; used = {}; st = dict(stock)
    def give(k):
        nonlocal v
        v += 5 if (FOOD[k] == pot or prem) else 2; st[k] -= 1; used[k] = used.get(k, 0) + 1
    favs = sorted([k for k in st if st[k] > 0 and FOOD[k] == pot], key=lambda k: -st[k])
    for k in favs:
        while st[k] > 0 and v < 50: give(k)
    others = sorted([k for k in st if FOOD[k] != pot], key=lambda k: (FOOD[k] in avoid, -st[k]))
    for k in others:
        while st[k] > 0 and v < 50: give(k)
    return used if v >= 50 else None
def ref_individual(it):
    return {k for k, v in it['pets'].items() if feedable(k, v, it['mounts']) and feed_one(k, v, {f: n for f, n in it['food'].items() if f != 'Saddle'})}
def ref_together(it, ready):
    best = 0; ks = sorted(ready)
    for perm in itertools.permutations(ks):
        st = {f: n for f, n in it['food'].items() if f != 'Saddle'}; c = 0
        for i, k in enumerate(perm):
            avoid = {x.split('-')[1] for x in perm[i + 1:] if ptype(x) != 'premium'}
            u = feed_one(k, it['pets'][k], st, avoid)
            if u:
                c += 1
                for f, n in u.items(): st[f] -= n
        best = max(best, c)
    return best

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get("CHROME", "/usr/bin/google-chrome"), args=["--no-sandbox"])
    pg = b.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(URL); pg.wait_for_function("() => (window.__habitos && window.__habitos.state)")
    app = lambda it: pg.evaluate("it=>{ const s=window.__habitos.stableInfo(it); return {ready:s.mountable.map(g=>g.key),together:s.together,plans:s.mountable.map(g=>[g.key,g.plan])}; }", it)

    # 1. Un establo como el de Carlos: 18 mágicas recién nacidas, muchas de misión y normales a 5, poca comida y de dulces
    magic = PREMIUM[:18]; quest = [f"{e}-{pp}" for e in QUEST_EGGS[:8] for pp in ['Desert', 'Red', 'Zombie', 'Base']]
    it = {"pets": dict({f"BearCub-{m}": 5 for m in magic}, **{q: 5 for q in quest}, **{"PandaCub-Desert": 5, "FlyingPig-Desert": 5, "BearCub-Red": 5, "FlyingPig-Zombie": 5, "Cactus-Zombie": 5, "Wolf-Veteran": 5}),
          "mounts": {f"BearCub-{m}": True for m in PREMIUM[18:24]}, "food": {"Cake_Desert": 3, "Cake_Red": 3, "Cake_Zombie": 2, "RottenMeat": 1, "Saddle": 1}}
    r = app(it); ref = ref_individual(it)
    check("establo como el tuyo: las mismas que el simulador", set(r["ready"]) == ref, (sorted(set(r["ready"]) ^ ref)))
    check("establo como el tuyo: las 18 mágicas, cada una con 9 piezas", all(f"BearCub-{m}" in r["ready"] for m in magic) and len(ref) == 18, len(ref))
    check("establo como el tuyo: a la vez, 1 (9 piezas)", r["together"] == 1, r["together"])
    it["food"] = {"Cake_Desert": 10, "Cake_Red": 3, "Cake_Zombie": 2, "RottenMeat": 1, "Honey": 20}
    r = app(it); ref = ref_individual(it)
    check("con más comida: las mismas que el simulador (mágicas y de misión del Desierto)", set(r["ready"]) == ref and "Gryphon-Desert" in ref, sorted(set(r["ready"]) ^ ref))
    check("con más comida: a la vez como el mejor orden posible", r["together"] == 4, r["together"])
    # Oso solar del mensaje: 5 → 9 piezas cualesquiera → montura
    u = feed_one("BearCub-Sunshine", 5, {"Cake_Desert": 3, "Cake_Red": 3, "Cake_Zombie": 2, "RottenMeat": 1})
    check("oso solar: 9 piezas cualesquiera lo convierten (simulador)", u is not None and sum(u.values()) == 9, u)

    # 2. Miles de establos al azar: cada mascota, igual que el simulador; los planes, válidos
    rnd = random.Random(7); bad = []; badplan = []
    for n in range(2000):
        pets = {}; mounts = {}
        for _ in range(rnd.randint(1, 12)):
            kind = rnd.random()
            if kind < .35: key = f"{rnd.choice(DROP_EGGS)}-{rnd.choice(PREMIUM)}"
            elif kind < .6: key = f"{rnd.choice(QUEST_EGGS)}-{rnd.choice(DROP_POT)}"
            elif kind < .85: key = f"{rnd.choice(DROP_EGGS)}-{rnd.choice(DROP_POT)}"
            elif kind < .93: key = f"{rnd.choice(DROP_EGGS)}-{rnd.choice(WACKY)}"
            else: key = rnd.choice(SPECIAL)
            pets[key] = rnd.choice([5, 5, 5, 10, 20, 35, 45, 49, -1, 0])
            if rnd.random() < .2: mounts[key] = True
        food = {k: rnd.randint(1, 12) for k in rnd.sample(list(FOOD), rnd.randint(0, 6))}
        it = {"pets": pets, "mounts": mounts, "food": food}
        r = app(it); ref = ref_individual(it)
        if set(r["ready"]) != ref: bad.append((it, sorted(set(r["ready"]) ^ ref)))
        for k, plan in r["plans"]:
            st = dict(food); v = pets[k]; pot = k.split('-')[1]; prem = ptype(k) == 'premium'
            for f, c in plan: st[f] = st.get(f, 0) - c; v += c * (5 if FOOD[f] == pot or prem else 2)
            if v < 50 or any(x < 0 for x in st.values()): badplan.append((k, plan, pets[k]))
    check("2000 establos al azar: cada mascota igual que el simulador", not bad, bad[:2])
    check("2000 establos al azar: cada plan llega a 50 con comida que tienes", not badplan, badplan[:3])

    # 3. A la vez: establos pequeños, contra todos los órdenes posibles
    rnd = random.Random(11); worse = []; better = []
    for n in range(400):
        pets = {}
        for _ in range(rnd.randint(1, 6)):
            kind = rnd.random()
            key = f"{rnd.choice(DROP_EGGS[:4])}-{rnd.choice(PREMIUM[:5])}" if kind < .45 else f"{rnd.choice(QUEST_EGGS[:4])}-{rnd.choice(DROP_POT[:3])}"
            pets[key] = rnd.choice([5, 5, 20, 35, 45])
        food = {k: rnd.randint(1, 10) for k in rnd.sample(['Meat', 'Milk', 'Potatoe', 'Cake_Base', 'Honey'], rnd.randint(1, 4))}
        it = {"pets": pets, "mounts": {}, "food": food}
        r = app(it); best = ref_together(it, ref_individual(it))
        if r["together"] < best: worse.append((it, r["together"], best))
        if r["together"] > best: better.append((it, r["together"], best))
    check("a la vez: nunca más de lo posible", not better, better[:2])
    check(f"a la vez: como el mejor orden posible ({400 - len(worse)} de 400)", len(worse) == 0, worse[:2])
    check("sin errores", not errs, errs)
    b.close()
ok = sum(1 for r in results if r[0])
for r in results:
    if not r[0]: print("FALLO:", r[1], "→", str(r[2])[:900])
print(f"{ok}/{len(results)} correctas")
