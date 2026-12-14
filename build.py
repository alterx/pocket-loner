"""Build dist/index.html: the app template with every Loner pack embedded in English and Spanish, so it runs fully offline.

Packs come from aigm's import of the Loner SRD (CC BY-SA 4.0, Roberto Bisceglie / Zotiquest Games).
Run with aigm's venv (needs PyYAML):  ../aigm/.venv/bin/python build.py
"""

import datetime
import hashlib
import json
import pathlib
import re
import shutil

HERE = pathlib.Path(__file__).parent
PACKS = HERE.parent / "aigm/data/rulesets/loner4e/packs"
DIST = HERE / "dist"


SEED_LIKE = re.compile(r"adventure hooks|investigation hooks|quest hook|job offer|mission objective", re.I)

# Genre families: a pack borrows scene material from its kin when its own tables run thin.
FAMILIES = {
    "sword": ["fantasy", "steel_and_sorcery", "legends_of_camelot", "savage_blades_of_xylandra", "dungeoneer",
              "cozy_fantasy", "norse_saga", "arabian_nights_adventures", "tales_and_tumbles"],
    "stars": ["space", "spacer", "galaxy_drifter", "the_shattered_reach", "mech_requiem", "cyberpunk", "postapoc"],
    "dark": ["horror", "cthulhu", "paranormal_files", "mystery", "kwaidan_revised"],
    "pulp": ["pulp_adventures", "pulp_heroes", "action_adventure", "spy", "crime", "superheroes", "cog_compass",
             "western", "pirates"],
}


def slim(pack: dict, meters: list) -> dict:
    tables = {t["_id"]: t for t in pack["tables"]}
    traits = {k: tables[v]["name"] for k, v in (pack.get("traits") or {}).items() if v in tables}
    seeds = tables.get(pack.get("seeds") or "", {}).get("name")
    if not seeds:  # packs without a seeds table: use their adventure / investigation / quest hooks instead
        seeds = next((t["name"] for t in pack["tables"] if SEED_LIKE.search(t.get("en", t["name"]))), None)
    return {
        "key": pack["key"],
        "name": pack["name"],
        "summary": pack.get("summary", ""),
        "source": pack.get("source", ""),
        "sections": [{"name": s["name"], "kind": s["kind"], "text": s["text"]} for s in pack["sections"] if s["text"].strip()],
        "tables": [{"name": t["name"], "section": t["section"], "dice": t["dice"],
                    "rows": [[r["min"], r["max"], r["text"]] for r in t["rows"]]} for t in pack["tables"]],
        "cast": [{"name": c["name"], "kind": c["kind"], "tags": {t["key"]: t["text"] for t in c.get("tags", [])}, "text": c.get("text", "")}
                 for c in pack["cast"]],
        "places": [{"name": p["name"], "text": p["text"]} for p in pack["places"]],
        "traits": traits,
        "seeds": seeds,
        "family": next((f for f, keys in FAMILIES.items() if pack["key"] in keys), ""),
        "meters": [{k: m[k] for k in ("key", "label", "min", "max", "start", "steps", "note") if k in m} for m in meters],
    }


def translate(pack: dict, es: dict) -> dict:
    """The pack with aigm's Spanish overlay applied (keyed by _id; rows and tags by position).
    Each table keeps its English name in "en", which the app's scene director matches against."""
    pack = json.loads(json.dumps(pack))
    top = es.get(pack["_id"], {})
    for k in ("name", "summary"):
        if top.get(k):
            pack[k] = top[k]
    for kind in ("sections", "tables", "cast", "places"):
        for x in pack[kind]:
            o = es.get(x["_id"], {})
            if kind == "tables":
                x["en"] = x["name"]
            for k in ("name", "text"):
                if o.get(k):
                    x[k] = o[k]
            for key, mine in (("rows", "rows"), ("tags", "tags")):
                for a, b in zip(x.get(mine) or [], o.get(key) or []):
                    if b and b.get("text"):
                        a["text"] = b["text"]
    return pack


def meters_es(meters: list) -> list:
    out = []
    for m in meters:
        m = dict(m)
        m["label"] = m.get("es") or m["label"]
        m["note"] = m.get("note_es") or m.get("note", "")
        if m.get("steps_es"):
            m["steps"] = m["steps_es"]
        out.append(m)
    return out


ENGINE = HERE / "src/engine"
HOOK_SLOTS = {"who", "foe", "ally", "thread", "place", "lost", "faction", "goal", "nemesis", "hero", "trouble", "rumour"}
LINE_SLOTS = HOOK_SLOTS | {"x", "X", "o", "self"}
READ_SLOTS = {"item", "gear", "who", "faction", "thread", "cond", "track", "trouble"}
VOICE_SLOTS = {"hero", "self"}
GM_SLOTS = LINE_SLOTS | {"focus", "Focus", "detail", "Detail", "topic", "Topic", "want", "item", "rumor", "O"}


def merge(a, b):
    """Deep merge: dicts merge, lists add up."""
    for k, v in b.items():
        if isinstance(v, dict):
            merge(a.setdefault(k, {}), v)
        elif isinstance(v, list):
            a.setdefault(k, []).extend(v)
        else:
            a[k] = v
    return a


def engine() -> dict:
    """The story engine's words: src/engine/<set>[-part].<lang>.json per language, <set>.voices.json paired."""
    out = {"en": {}, "es": {}, "voices": {}}
    for path in sorted(ENGINE.glob("*.json")):
        name, kind = path.name.split(".")[0], path.name.split(".")[1]
        data = json.loads(path.read_text())
        group = name.split("-")[0]
        if kind == "voices":
            syms = data.pop("symbols", {})
            merge(out["voices"].setdefault(group, {}), data)
            for lang, s in syms.items():
                merge(out[lang].setdefault(group, {}), {"symbols": s})
        else:
            merge(out[kind].setdefault(group, {}), data)
    # every template puts a colon after {#word}, whatever its writer did
    for lang in ("en", "es"):
        for d in out[lang].values():
            for pool in ("hooks", "lines"):
                for k, v in d.get(pool, {}).items():
                    d[pool][k] = [re.sub(r"\{#word\}(?!:)\s*", "{#word}: ", t) for t in v]
    # templates put a colon after {#word}: "Word is: …", so its entries must not end in "that"/"que" or a colon
    for lang in ("en", "es"):
        for d in out[lang].values():
            w = d.get("symbols", {}).get("word")
            if w:
                d["symbols"]["word"] = [re.sub(r"[\s,:]*((that|que)[\s,:]*)?$", "", x) for x in w]
    check(out)
    return out


def check(eng: dict):
    """Warn about symbols that are never defined, unknown slots and unpaired voices."""
    warn = []
    for lang in ("en", "es"):
        core = eng[lang].get("core", {})
        for group, d in eng[lang].items():
            syms = set(core.get("symbols", {})) | set(d.get("symbols", {}))
            def scan(where, texts, slots):
                for t in texts:
                    for h, k in re.findall(r"\{(#?)(\w+)\}", t):
                        if h and k not in syms and k[:1].lower() + k[1:] not in syms:  # {#Word} is {#word}, capitalised
                            warn.append(f"{lang}/{group} {where}: undefined symbol #{k}: {t[:70]}")
                        elif not h and k not in slots:
                            warn.append(f"{lang}/{group} {where}: unknown slot {k}: {t[:70]}")
            for name, vals in d.get("symbols", {}).items():
                scan(f"symbols.{name}", vals, set())
            for kind, vals in d.get("hooks", {}).items():
                scan(f"hooks.{kind}", vals, HOOK_SLOTS)
            for kind, vals in d.get("lines", {}).items():
                scan(f"lines.{kind}", vals, LINE_SLOTS)
            for kind, vals in d.get("reads", {}).items():
                scan(f"reads.{kind}", vals, READ_SLOTS)
            scan("twist", d.get("twist", []), {"x", "X"})
            for name, vals in d.get("cast", {}).items():
                scan(f"cast.{name}", vals, LINE_SLOTS)
            for kind, vals in d.get("tables", {}).items():
                scan(f"tables.{kind}", vals, set())
            gm = d.get("gm", {})
            for grp in ("speech", "react", "open"):
                for kind, vals in gm.get(grp, {}).items():
                    scan(f"gm.{grp}.{kind}", vals, GM_SLOTS)
            for dom, outcomes in gm.get("oracle", {}).items():
                for outk, vals in outcomes.items():
                    scan(f"gm.oracle.{dom}.{outk}", vals, GM_SLOTS)
            for grp in ("clues", "lore"):
                scan(f"gm.{grp}", gm.get(grp, []), GM_SLOTS)
    for group, d in eng["voices"].items():
        for k in ("style", "habit"):
            for i, v in enumerate(d.get(k, [])):
                for lang in ("en", "es"):
                    if lang not in v:
                        warn.append(f"voices/{group} {k}[{i}] has no {lang}")
                        continue
                    syms = set(eng[lang].get("core", {}).get("symbols", {}))
                    for t in v[lang].get("pre", []) + v[lang].get("post", []):
                        for h, s in re.findall(r"\{(#?)(\w+)\}", t):
                            if (h and s not in syms) or (not h and s not in VOICE_SLOTS):
                                warn.append(f"voices/{group} {k}[{i}].{lang}: {{{h}{s}}} in {t[:60]}")
        for i, v in enumerate(d.get("secret", [])):
            if not (v.get("en") and v.get("es")):
                warn.append(f"voices/{group} secret[{i}] is not paired")
    for w in warn[:40]:
        print("  warning:", w)
    if len(warn) > 40:
        print(f"  … and {len(warn) - 40} more warnings")


# Meters whose pack rules name a check question and say how far each answer moves the meter.
# Asking that question (or tapping the meter's check button) moves it for you.
CHECKS = {
    ("cthulhu", "sanity"): {"en": "Do I maintain my composure?", "es": "¿Mantengo la compostura?",
                            "d": {"yes_but": 1, "no_but": 1, "no": 1, "no_and": 2}},
    ("horror", "sanity"): {"en": "Does my mind withstand the encounter?", "es": "¿Resiste mi mente el encuentro?",
                           "d": {"no_but": -1, "no": -2, "no_and": -3}},
    ("kwaidan_revised", "chi"): {"en": "Does my chi hold?", "es": "¿Resiste mi chi?",
                                 "d": {"yes_and": 1, "yes_but": -1, "no_but": -1, "no": -2, "no_and": -3}},
    ("kwaidan_revised", "corruption"): {"en": "Do I resist the corruption?", "es": "¿Resisto la corrupción?",
                                        "d": {"yes_and": -1, "yes_but": 1, "no": 2, "no_and": 3}},
}


def add_checks(pack: dict, lang: str) -> dict:
    for m in pack["meters"]:
        c = CHECKS.get((pack["key"], m["key"]))
        if c:
            m["check"] = {"q": c[lang], "d": c["d"]}
    return pack


def load_packs() -> dict:
    try:
        can_read = PACKS.exists() and (PACKS / "meters.yaml").exists()
    except OSError:
        can_read = False
    if can_read:
        import yaml
        meters = yaml.safe_load((PACKS / "meters.yaml").read_text()) or {}
        packs = {"en": [], "es": []}
        for path in sorted(PACKS.glob("*.json")):
            if ".es." in path.name:
                continue
            pack = json.loads(path.read_text())
            mt = meters.get(pack["key"], [])
            en = slim(pack, mt)
            packs["en"].append(add_checks(en, "en"))
            es_path = path.with_name(path.stem + ".es.json")
            if es_path.exists():
                es = slim(translate(pack, json.loads(es_path.read_text())), meters_es(mt))
                es["tables"] = [dict(t, en=pt["name"]) for t, pt in zip(es["tables"], pack["tables"])]
            else:
                es = en
            packs["es"].append(add_checks(json.loads(json.dumps(es)), "es"))
        return packs
    prev = DIST / "index.html"
    if prev.exists():
        m = re.search(r'<script type="application/json" id="packs">(.*?)</script>', prev.read_text(), re.S)
        if m:
            return json.loads(m.group(1).replace("<\\/", "</"))
    raise FileNotFoundError(f"Could not read packs from {PACKS} or existing {prev}")


def main():
    packs = load_packs()
    # Spanish contracts "de el" and "a el" before a common noun ("del rey", "al mercado"); the translations sometimes don't
    packs["es"] = json.loads(re.sub(r'(?<![\w])(de|a) el (?=[a-záéíóúñ])', lambda m: "del " if m.group(1) == "de" else "al ",
                                    json.dumps(packs["es"], ensure_ascii=False)))
    data = json.dumps(packs, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    html = (HERE / "src/app.html").read_text().replace("/*PACKS*/{}", data)
    eng = json.dumps(engine(), ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    html = html.replace("/*ENGINE*/{}", eng)
    html = html.replace("/*BUILT*/", datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"))
    DIST.mkdir(exist_ok=True)
    (DIST / "index.html").write_text(html)
    files = ["manifest.webmanifest", "icon.svg", "icon-192.png", "icon-512.png", "icon-maskable-512.png", "apple-touch-icon.png"]
    for name in files:
        shutil.copy(HERE / "src" / name, DIST / name)
    # The service worker's cache is named after this build, so an installed app picks up each new version.
    stamp = hashlib.sha256(html.encode() + b"".join((DIST / n).read_bytes() for n in files)).hexdigest()[:10]
    sw = (HERE / "src/sw.js").read_text().replace("/*BUILD*/", stamp).replace("/*FILES*/[]", json.dumps(["./", "./index.html"] + ["./" + n for n in files]))
    (DIST / "sw.js").write_text(sw)
    print(f"{len(packs['en'])} packs in English, {len(packs['es'])} in Spanish, index.html {len(html) // 1024} KB")


if __name__ == "__main__":
    main()
