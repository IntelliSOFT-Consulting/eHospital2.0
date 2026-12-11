"""CIEL references whose concept UUID depends on OCL import order.

When a concept in one OCL zip has its own UUID and a SAME-AS mapping to CIEL:<code>, and another zip ships
CIEL <code> itself, the OCL importer merges the two by mapping. Whichever zip is imported first keeps its UUID.
Initializer imports zips in file-name order, so on a fresh database "MSFOCG_..." wins over "openmrs_CIEL..."
and a reference to the CIEL-style UUID (<code>AAAA...) fails; on a database that already had the CIEL concept
it is the other way round. Content must refer to such concepts by mapping ("CIEL:<code>"), which Initializer,
the REST API and the O3 form engine all resolve whichever UUID won.
"""
import glob, json, zipfile, collections


def ciel_uuid(code):
    return code + "A" * (36 - len(code))


def scan(cfg):
    """Return (claims, ciel_codes): claims maps a CIEL code to the set of non-CIEL UUIDs that claim it via a
    SAME-AS mapping; ciel_codes is every CIEL code that is a concept or a SAME-AS target in the OCL zips."""
    claims, codes = collections.defaultdict(set), set()
    for z in sorted(glob.glob(f"{cfg}/ocl/*.zip")):
        with zipfile.ZipFile(z) as zf:
            d = json.load(zf.open("export.json"))
        url2uuid = {}
        for c in d.get("concepts", []):
            url2uuid[c.get("url")] = c.get("external_id") or c.get("uuid")
            if "/sources/CIEL/" in (c.get("url") or "") and not c.get("retired"):
                codes.add(c["id"])
        for m in d.get("mappings", []):
            if m.get("map_type") != "SAME-AS" or m.get("to_source_name") != "CIEL" or m.get("retired"):
                continue
            code = m["to_concept_code"]
            codes.add(code)
            u = url2uuid.get(m.get("from_concept_url"))
            if u and u != ciel_uuid(code):
                claims[code].add(u)
    return claims, codes


def order_dependent_codes(cfg):
    return set(scan(cfg)[0])
