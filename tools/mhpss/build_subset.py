"""Build the eHospital mental-health concept subset from subset_raw.json.
Resolves fully-specified / locale-preferred name clashes (against eHospital OCL + CSV
content and within the subset) by appending ' (MSF)'. Writes an OCL export zip."""
import csv, glob, json, sys, zipfile, collections, copy
WORK, EH, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
def is_fsn(n):
    t = (n.get("name_type") or "").replace("-", "").replace("_", "").replace(" ", "").upper()
    return t == "FULLYSPECIFIED"
def guarded(n):  # names OpenMRS checks for duplicates
    return is_fsn(n) or bool(n.get("locale_preferred"))
key = lambda loc, name: (loc.split("_")[0].lower(), " ".join(name.split()).lower())
taken = collections.defaultdict(set)
for f in glob.glob(f"{WORK}/eh_ocl/*/export.json"):
    for c in json.load(open(f)).get("concepts", []):
        if c.get("retired"): continue
        for n in c.get("names", []):
            if guarded(n): taken[key(n["locale"], n["name"])].add(c.get("external_id") or c["id"])
for f in glob.glob(f"{EH}/concepts/*.csv"):
    for row in csv.DictReader(open(f, encoding="utf-8-sig")):
        for k, v in row.items():
            if k and v and k.lower().startswith("fully specified name:"):
                taken[key(k.split(":")[1], v)].add(row.get("Uuid") or row.get("uuid") or f)
raw = json.load(open(f"{WORK}/subset_raw.json"))
# Option B where it is exact: MSF answer concepts with a SAME-AS mapping to the very CIEL
# concept they clash with are dropped; forms are pointed at the CIEL concept (see port_forms.py).
remap = json.load(open(f"{WORK}/remap.json"))  # MSF id -> CIEL code
concepts = [copy.deepcopy(c) for c in raw["concepts"] if c["id"] not in remap]
mappings = [m for m in raw["mappings"] if m["from_concept_code"] not in remap
            and not (m["map_type"] in ("Q-AND-A", "CONCEPT-SET") and m["to_concept_code"] in remap)]
dropped_qa = [m for m in raw["mappings"] if m["map_type"] in ("Q-AND-A", "CONCEPT-SET") and m["to_concept_code"] in remap]
report = []
own = collections.defaultdict(set)
for c in concepts:
    cid = c.get("external_id") or c["id"]
    for n in c["names"]:
        if not guarded(n): continue
        k = key(n["locale"], n["name"])
        if (taken.get(k, set()) - {cid}) or (own.get(k, set()) - {cid}):
            old = n["name"]; n["name"] = old.rstrip() + " (MSF)"
            report.append((c["id"], cid, n["locale"], old, n["name"], sorted(taken.get(k, set()) | own.get(k, set()))[:2]))
            k = key(n["locale"], n["name"])
        own[k].add(cid)
# keep display_name consistent with renamed en FSN
for c in concepts:
    for n in c["names"]:
        if n["locale"] == "en" and is_fsn(n) and n["name"].endswith(" (MSF)"): c["display_name"] = n["name"]
head = json.load(open(glob.glob(f"{WORK}/lime_ocl/MSFOCG_iraq-mosul*/export.json")[0]))
hdr = {k: v for k, v in head.items() if k not in ("concepts", "mappings", "references")}
hdr.update({"id": "1.0", "version": "1.0", "short_code": "ehospital-mh-subset", "name": "eHospital MH subset",
            "full_name": "eHospital mental-health subset (from MSF OCG Iraq-Mosul v1.72 / LIME EMR v1.10)",
            "description": "Subset for LIME EMR mental-health forms; clashing names suffixed (MSF)",
            "default_locale": "en", "references": []})
hdr["concepts"], hdr["mappings"] = concepts, mappings
with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
    z.writestr("export.json", json.dumps(hdr, ensure_ascii=False))
json.dump({"remapped_to_ciel": remap, "dropped_qa": [(m["from_concept_code"], m["to_concept_code"]) for m in dropped_qa]}, open(f"{WORK}/remap_report.json", "w"), indent=1)
json.dump(report, open(f"{WORK}/renames.json", "w"), ensure_ascii=False, indent=1)
print("concepts", len(concepts), "mappings", len(mappings), "dropped Q-AND-A to CIEL-remapped answers", len(dropped_qa), "renamed names", len(report),
      "distinct concepts", len({r[0] for r in report}))
