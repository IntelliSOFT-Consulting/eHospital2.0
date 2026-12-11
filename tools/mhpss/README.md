# MHPSS content tooling

Rebuilds the MSF concept subset and re-ports the LIME EMR mental-health forms.

1. Clone eHospital2.0 and LIME EMR; unzip each OCL zip into `WORK/lime_ocl/<name>/` and `WORK/eh_ocl/<name>/`
   (paths are hard-coded at the top of `analyze.py` / `subset.py`).
2. `python3 analyze.py` → `missing.json` (431 UUIDs referenced, none in eHospital).
3. `python3 subset.py` → `subset_raw.json` (489 concepts, 1,033 mappings, closure over Q-AND-A / CONCEPT-SET).
4. Produce `remap.json` (MSF id → CIEL code) for clashing MSF answer concepts that have a SAME-AS
   mapping to the exact CIEL concept they clash with (74 concepts).
5. `python3 build_subset.py WORK EH_CONFIG OUT.zip` → 415 concepts, 588 mappings, 19 concepts suffixed "(MSF)".
6. `python3 port_forms.py LIME_INITIALIZER_CONFIG EH_CONFIG WORK` → forms + en/fr translations with CIEL UUIDs,
   or `CIEL:<code>` where the CIEL UUID depends on OCL import order (`ciel_refs.py`).

Note: `subset.py`'s clash check only matched the `FULLY_SPECIFIED` spelling. MSF exports also use
`Fully-Specified` and `Fully Specified`; `build_subset.py` normalises these and also checks
locale-preferred names (OpenMRS rejects duplicates of either). That is why the real clash count was 93
concepts, not 11.

Known gap: 53 Q-AND-A mappings from MSF questions to the CIEL-remapped answers were dropped, because
the OCL importer cannot point MSF-source mappings at concepts it did not import. The forms list their
answers explicitly, so data entry is unaffected; only concept-dictionary answer lists are shorter.
