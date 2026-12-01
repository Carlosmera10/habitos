import random, datetime as dt

def synthetic(seed=7, today="2026-11-17"):
    """Un año de datos con semilla fija."""
    rnd = random.Random(seed)
    t = dt.date.fromisoformat(today); start = t - dt.timedelta(days=364)
    specs = [("Leer 20 minutos", "book", "c1", {"type": "daily"}, "check", None, 0.85, "cat3"),
             ("Beber agua", "drop", "c6", {"type": "daily"}, "count", {"amount": 8, "unit": "vasos"}, 0.7, "cat1"),
             ("Gimnasio", "dumbbell", "c3", {"type": "timesPerWeek", "times": 3}, "check", None, 0.5, "cat2"),
             ("Meditar", "leaf", "c2", {"type": "weekdays", "days": [1, 3, 5]}, "check", None, 0.75, "cat3"),
             ("Regar las plantas", "home", "c8", {"type": "everyN", "n": 3}, "check", None, 0.9, "cat4"),
             ("Dormir antes de las 23:30", "bed", "c5", {"type": "daily"}, "check", None, 0.6, "cat1"),
             ("Revisar el correo personal", "briefcase", "c9", {"type": "weekdays", "days": [1, 2, 3, 4, 5]}, "check", None, 0.8, "cat5"),
             ("Llamar a la familia", "users", "c7", {"type": "timesPerWeek", "times": 1}, "check", None, 0.8, "cat6")]
    habits, logs, skips = [], [], []
    for i, (name, icon, color, sch, kind, target, p, cat) in enumerate(specs):
        hid = f"h{i}"
        habits.append({"id": hid, "name": name, "icon": icon, "color": color, "schedule": sch, "kind": kind, "target": target,
                       "startDate": start.isoformat(), "order": i, "categoryId": cat, "tags": ["t1"] if i % 3 == 0 else []})
        d = start
        while d < t:
            if rnd.random() < p:
                v = rnd.choice([6, 7, 8, 8, 9, 10]) if kind == "count" else 1
                logs.append({"habitId": hid, "date": d.isoformat(), "value": v})
            d += dt.timedelta(days=1)
    for k in range(5):
        d = t - dt.timedelta(days=120 - k)
        for i in range(len(specs)):
            skips.append({"habitId": f"h{i}", "date": d.isoformat(), "reason": "Vacaciones"})
    ayer = (t - dt.timedelta(days=1)).isoformat()
    logs = [l for l in logs if not (l["habitId"] == "h0" and l["date"] == ayer)]
    logs.append({"habitId": "h0", "date": ayer, "value": 1, "note": "Capítulo 4"})
    return {"habits": habits, "logs": logs, "skips": skips, "tags": [{"id": "t1", "name": "mañana"}],
            "settings": {"lastBackup": "2026-11-15T10:00:00Z", "createdAt": "2025-11-01T10:00:00Z"}}



def synthetic_v2(seed=11, today="2026-11-17"):
    """Datos con momento del día, señal, versión mínima, ánimo y frecuencias nuevas."""
    d = synthetic(seed, today)
    tods = {"h0": "evening", "h1": "any", "h2": "afternoon", "h3": "morning", "h4": "any", "h5": "evening", "h6": "morning", "h7": "any"}
    for h in d["habits"]:
        h["tod"] = tods.get(h["id"], "any")
    d["habits"][0].update(cue="Al meterme en la cama", mini="Leer una página", identity="Soy una persona que lee cada día")
    d["habits"][3].update(cue="Después del café", mini="Tres respiraciones")
    t = dt.date.fromisoformat(today); start = t - dt.timedelta(days=364)
    rnd = random.Random(seed)
    d["habits"].append({"id": "m1", "name": "Cena fuera en pareja", "icon": "utensils", "color": "c7", "schedule": {"type": "timesPerMonth", "times": 2}, "startDate": start.isoformat(), "order": 30, "categoryId": "cat6"})
    d["habits"].append({"id": "y1", "name": "Revisar las cuentas", "icon": "briefcase", "color": "c9", "schedule": {"type": "monthDays", "days": [1, 15]}, "startDate": start.isoformat(), "order": 31, "categoryId": "cat4"})
    moods = []
    x = start
    while x < t:
        done = sum(1 for l in d["logs"] if l["date"] == x.isoformat())
        if rnd.random() < 0.85:
            v = max(1, min(5, round(1.5 + done * 0.35 + rnd.uniform(-1, 1))))
            moods.append({"date": x.isoformat(), "value": v})
        if x.day in (5, 19) and rnd.random() < 0.8:
            d["logs"].append({"habitId": "m1", "date": x.isoformat()})
        if x.day in (1, 15) and rnd.random() < 0.85:
            d["logs"].append({"habitId": "y1", "date": x.isoformat()})
        x += dt.timedelta(days=1)
    d["moods"] = moods
    return d
