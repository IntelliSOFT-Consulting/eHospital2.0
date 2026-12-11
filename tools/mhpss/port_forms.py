"""Copy LIME EMR mental-health forms (+ en/fr translations) into eHospital, pointing
answers that duplicate CIEL concepts at the CIEL concepts eHospital already ships: by CIEL UUID, or by
"CIEL:<code>" where the UUID depends on OCL import order (see ciel_refs.py)."""
import json, re, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ciel_refs import order_dependent_codes
LIME, EH, WORK = sys.argv[1], sys.argv[2], sys.argv[3]
FORMS = ["F29-MHPSS_Baseline_v2", "F30-MHPSS_Follow-up_v2", "F31-mhGAP_Baseline_v2",
         "F32-mhGAP_Follow-up_v2", "F33-MHPSS_Closure_v2", "F34-mhGAP_Closure_v2", "F35-MH-PHQ-9_v2"]
BY_MAPPING = order_dependent_codes(EH)
ciel = lambda code: f"CIEL:{code}" if code in BY_MAPPING else code + "A" * (36 - len(code))
raw = json.load(open(f"{WORK}/subset_raw.json"))
remap = json.load(open(f"{WORK}/remap.json"))
sub = {}
for c in raw["concepts"]:
    if c["id"] in remap:
        for k in (c.get("external_id"), c.get("uuid")):
            if k and len(k) == 36: sub[k] = ciel(remap[c["id"]])
# LIME CSV concepts Yes/No/Unknown -> CIEL 1065/1066/1067
sub.update({"681cf0bc-5213-492a-8470-0a0b3cc324dd": ciel("1065"),
            "a5c5563e-df0e-4742-a335-b24fb63664ee": ciel("1066"),
            "ccb4c50d-13e0-46a2-bd5e-51c86d042ad8": ciel("1067")})
pat = re.compile("|".join(map(re.escape, sub)))
n = 0
for f in FORMS:
    txt = open(f"{LIME}/ampathforms/{f}.json", encoding="utf-8").read()
    txt, k = pat.subn(lambda m: sub[m.group(0)], txt); n += k
    d = json.loads(txt)
    d["description"] = d.get("description", "") + " | Adapted from LIME EMR (MSF OCG / Madiro), GPL-3.0"
    json.dump(d, open(f"{EH}/ampathforms/{f}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    for loc in ("en", "fr"):
        src = f"{LIME}/ampathformstranslations/{f}_translations_{loc}.json"
        os.makedirs(f"{EH}/ampathformstranslations", exist_ok=True)
        open(f"{EH}/ampathformstranslations/{f}_translations_{loc}.json", "w", encoding="utf-8").write(open(src, encoding="utf-8").read())
print("forms", len(FORMS), "uuid substitutions", n, "distinct remapped uuids", len(sub))
