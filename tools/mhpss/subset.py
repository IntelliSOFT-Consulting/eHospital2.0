"""Build a mental-health concept subset (OCL export format) from the MSF OCL exports.

Takes every concept the LIME mental-health forms reference, adds the concepts their
answers and set members point to (transitively), and writes an OCL export.json that
the openconceptlab module can import. Also reports fully-specified-name clashes with
concepts eHospital already ships.
"""
import glob, json, os, sys, zipfile

WORK = "/home/claude/work"
missing = set(json.load(open(f"{WORK}/missing.json")))

src = {}
heads = {}
for f in glob.glob(f"{WORK}/lime_ocl/*/export.json"):
    d = json.load(open(f))
    heads[f] = d
    for c in d.get("concepts", []):
        src[c["id"]] = c
        if c.get("external_id"):
            src[c["external_id"]] = c
maps = []
for d in heads.values():
    maps += d.get("mappings", [])

# index internal mappings by from-concept id
by_from = {}
for m in maps:
    fc = (m.get("from_concept_code") or "")
    by_from.setdefault(fc, []).append(m)

need = {src[c]["id"] for c in missing if c in src}
frontier = list(need)
while frontier:
    cid = frontier.pop()
    for m in by_from.get(cid, []):
        if m.get("map_type") in ("Q-AND-A", "CONCEPT-SET") and m.get("to_source_url", "").startswith(src[cid]["source_url"].rsplit("/", 2)[0]) is not None:
            to = m.get("to_concept_code")
            if to in src and to not in need and m.get("to_source_name") == src[cid].get("source"):
                need.add(to)
                frontier.append(to)

concepts = {}
for cid in need:
    c = src[cid]
    concepts[c["id"]] = c
mappings = [m for m in maps if m.get("from_concept_code") in concepts and (
    m.get("map_type") not in ("Q-AND-A", "CONCEPT-SET") or m.get("to_concept_code") in concepts)]
print("concepts", len(concepts), "mappings", len(mappings),
      "sources", sorted({c.get("source") for c in concepts.values()}))

# name clash check against eHospital OCL content
eh_names = {}
for f in glob.glob(f"{WORK}/eh_ocl/*/export.json"):
    for c in json.load(open(f)).get("concepts", []):
        for n in c.get("names", []):
            if n.get("name_type") == "FULLY_SPECIFIED" or n.get("locale_preferred"):
                eh_names.setdefault((n["locale"], n["name"].strip().lower()), set()).add(c.get("external_id") or c["id"])
clash = []
for c in concepts.values():
    for n in c.get("names", []):
        if n.get("name_type") == "FULLY_SPECIFIED":
            k = (n["locale"], n["name"].strip().lower())
            other = eh_names.get(k, set()) - {c.get("external_id"), c["id"]}
            if other:
                clash.append((c["id"], c.get("external_id"), n["locale"], n["name"], sorted(other)[:2]))
print("FSN clashes with eHospital content:", len(clash))
for x in clash[:25]:
    print("  ", x)
locs = {}
for c in concepts.values():
    for n in c.get("names", []):
        locs[n["locale"]] = locs.get(n["locale"], 0) + 1
print("name locales", locs)
json.dump({"concepts": list(concepts.values()), "mappings": mappings, "clash": clash},
          open(f"{WORK}/subset_raw.json", "w"))
