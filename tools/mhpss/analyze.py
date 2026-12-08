"""Find which concept UUIDs the LIME mental-health forms use, and whether eHospital already has them."""
import csv, glob, json, os, re, sys

LIME = "/home/claude/msf-ocg/lime-emr/distro/configs/openmrs/initializer_config"
EH = "/home/claude/ehospital2.0/distro/configuration"
FORMS = ["F29-MHPSS_Baseline_v2", "F30-MHPSS_Follow-up_v2", "F31-mhGAP_Baseline_v2",
         "F32-mhGAP_Follow-up_v2", "F33-MHPSS_Closure_v2", "F34-mhGAP_Closure_v2", "F35-MH-PHQ-9_v2"]
UUID = re.compile(r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}|\b\d{1,6}A{20,}\b")


def walk(o, out):
    if isinstance(o, dict):
        for k, v in o.items():
            if k in ("concept", "answers", "conceptMappings") or k == "questionOptions":
                pass
            walk(v, out)
            if k == "concept" and isinstance(v, str):
                out.add(v)
    elif isinstance(o, list):
        for x in o:
            walk(x, out)


def form_concepts(path):
    d = json.load(open(path))
    s = set()
    walk(d, s)
    # also every uuid-looking string (answers, expressions)
    txt = json.dumps(d)
    s |= set(UUID.findall(txt))
    return d, s


def ocl_ids(root):
    ids = {}
    for f in glob.glob(f"{root}/*/export.json"):
        d = json.load(open(f))
        for c in d.get("concepts", []):
            ids[c.get("external_id") or c.get("id")] = (os.path.basename(os.path.dirname(f)), c)
            ids[c.get("id")] = ids[c.get("external_id") or c.get("id")]
    return ids


def csv_ids(root):
    ids = set()
    for f in glob.glob(f"{root}/**/*.csv", recursive=True):
        try:
            for row in csv.DictReader(open(f, encoding="utf-8-sig")):
                for k, v in row.items():
                    if k and k.strip().lower() == "uuid" and v:
                        ids.add(v.strip())
        except Exception:
            pass
    return ids


if __name__ == "__main__":
    lime_ocl = ocl_ids("/home/claude/work/lime_ocl")
    eh_ocl = ocl_ids("/home/claude/work/eh_ocl")
    lime_csv = csv_ids(f"{LIME}/concepts")
    eh_csv = csv_ids(f"{EH}/concepts")
    allc = set()
    for f in FORMS:
        d, s = form_concepts(f"{LIME}/ampathforms/{f}.json")
        allc |= s
        print(f, "encounterType:", d.get("encounterType"), "concepts:", len(s))
    in_eh = {c for c in allc if c in eh_ocl or c in eh_csv}
    in_lime_ocl = {c for c in allc if c in lime_ocl}
    in_lime_csv = {c for c in allc if c in lime_csv}
    missing = allc - in_eh
    print("total", len(allc), "already in eHospital", len(in_eh), "missing", len(missing))
    print("missing found in LIME OCL", len(missing & in_lime_ocl), "in LIME csv", len(missing & in_lime_csv),
          "nowhere", len(missing - in_lime_ocl - in_lime_csv))
    srcs = {}
    for c in missing & in_lime_ocl:
        srcs[lime_ocl[c][0]] = srcs.get(lime_ocl[c][0], 0) + 1
    print(srcs)
    print("nowhere sample", sorted(missing - in_lime_ocl - in_lime_csv)[:15])
    json.dump(sorted(missing), open("/home/claude/work/missing.json", "w"))
