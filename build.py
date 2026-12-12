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

import yaml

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


def main():
    meters = yaml.safe_load((PACKS / "meters.yaml").read_text()) or {}
    packs = {"en": [], "es": []}
    for path in sorted(PACKS.glob("*.json")):
        if ".es." in path.name:
            continue
        pack = json.loads(path.read_text())
        mt = meters.get(pack["key"], [])
        en = slim(pack, mt)
        packs["en"].append(en)
        es_path = path.with_name(path.stem + ".es.json")
        if es_path.exists():
            es = slim(translate(pack, json.loads(es_path.read_text())), meters_es(mt))
            es["tables"] = [dict(t, en=pt["name"]) for t, pt in zip(es["tables"], pack["tables"])]
        else:
            es = en
        packs["es"].append(es)
    data = json.dumps(packs, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    html = (HERE / "src/app.html").read_text().replace("/*PACKS*/{}", data)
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
