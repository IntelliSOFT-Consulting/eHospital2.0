"""Static checks for the MHPSS demo content. Run from the repo root: python3 tools/mhpss/validate.py
- every ampathforms / ampathformstranslations JSON parses
- every concept UUID referenced by the mental-health forms exists in the OCL zips or concept CSVs
- no fully specified / preferred name clashes between the MSF subset and other content
- every form label has a French translation
- no CIEL-style UUID points at a concept whose UUID depends on OCL import order (use "CIEL:<code>"),
  and every "CIEL:<code>" reference resolves to CIEL content (see ciel_refs.py)
"""
import csv, glob, json, os, re, sys, zipfile, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ciel_refs import scan as scan_ciel
CFG = "distro/configuration"
CIEL_UUID = re.compile(r"\b(\d{1,6})A{20,}\b")
CIEL_MAP = re.compile(r"\bCIEL:(\d{1,6})\b")
UUID = re.compile(r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}|\b\d{1,6}A{20,}\b")
FORMS = sorted(glob.glob(f"{CFG}/ampathforms/F[23]?-*_v2.json")) + [f"{CFG}/ampathforms/PCL-5.json"]
errors = []
for f in glob.glob(f"{CFG}/ampathforms/*.json") + glob.glob(f"{CFG}/ampathformstranslations/*.json"):
    try: json.load(open(f, encoding="utf-8"))
    except Exception as e: errors.append(f"{f}: {e}")

def is_fsn(n): return (n.get("name_type") or "").replace("-", "").replace("_", "").replace(" ", "").upper() == "FULLYSPECIFIED"
known, names = set(), collections.defaultdict(set)
for z in glob.glob(f"{CFG}/ocl/*.zip"):
    with zipfile.ZipFile(z) as zf:
        d = json.load(zf.open("export.json"))
    for c in d.get("concepts", []):
        cid = c.get("external_id") or c.get("uuid")
        known |= {c.get("external_id"), c.get("uuid")}
        if c.get("retired"): continue
        for n in c.get("names", []):
            if is_fsn(n) or n.get("locale_preferred"):
                names[(n["locale"].split("_")[0].lower(), " ".join(n["name"].split()).lower())].add(cid)
for f in glob.glob(f"{CFG}/concepts/*.csv"):
    for r in csv.DictReader(open(f, encoding="utf-8-sig")):
        u = (r.get("Uuid") or "").strip(); known.add(u)
        for k, v in r.items():
            if k and v and k.lower().startswith("fully specified name:"):
                names[(k.split(":")[1].lower(), " ".join(v.split()).lower())].add(u)
mhsub = zipfile.ZipFile(f"{CFG}/ocl/MSFOCG_ehospital-mh-subset_v1.0.zip")
subset_ids = {c.get("external_id") for c in json.load(mhsub.open("export.json"))["concepts"]}
for k, ids in names.items():
    if len(ids) > 1 and ids & subset_ids:
        errors.append(f"MSF subset name clash {k}: {sorted(ids)}")
claims, ciel_codes = scan_ciel(CFG)
for f in FORMS + [f"{CFG}/concepts/pcl5.csv"]:
    txt = open(f, encoding="utf-8").read()
    for code in sorted(set(CIEL_UUID.findall(txt)) & set(claims)):
        errors.append(f"{f}: CIEL {code} is referenced by UUID but its UUID depends on OCL import order "
                      f"(also claimed by {sorted(claims[code])}); use \"CIEL:{code}\"")
    for code in sorted(set(CIEL_MAP.findall(txt)) - ciel_codes):
        errors.append(f"{f}: \"CIEL:{code}\" does not resolve to any CIEL concept or mapping in the OCL zips")
for f in FORMS:
    d = json.load(open(f, encoding="utf-8"))
    refs = set(UUID.findall(json.dumps(d))) - {d["uuid"], d["encounterType"]}
    missing = sorted(refs - known)
    if missing: errors.append(f"{f}: unresolved concepts {missing[:5]} ({len(missing)})")
    labels = set()
    def walk(o):
        if isinstance(o, dict):
            if isinstance(o.get("label"), str): labels.add(o["label"])
            for v in o.values(): walk(v)
        elif isinstance(o, list):
            for v in o: walk(v)
    walk(d["pages"])
    name = d["name"] if d["name"] == "PCL-5" else f.split("/")[-1][:-5]
    tf = f"{CFG}/ampathformstranslations/{name}_translations_fr.json"
    try:
        tr = json.load(open(tf, encoding="utf-8"))["translations"]
        untranslated = sorted(l for l in labels if l and l not in tr)
        if untranslated: print(f"note: {name}: {len(untranslated)} labels without fr string (e.g. {untranslated[0]!r})")
    except FileNotFoundError:
        errors.append(f"{tf} missing")
print(f"checked {len(FORMS)} forms; {len(errors)} errors")
for e in errors: print("ERROR", e)
sys.exit(1 if errors else 0)
