"""Generate the PCL-5 form, its concepts and its en/fr translations for eHospital.

Run from the repo root:  python3 tools/pcl5/gen_pcl5.py
Writes:
  distro/configuration/concepts/pcl5.csv
  distro/configuration/ampathforms/PCL-5.json
  distro/configuration/ampathformstranslations/PCL-5_translations_{en,fr}.json

Scoring (PCL-5, US National Center for PTSD): 20 items scored 0-4, total 0-80.
Cluster subscores: B = items 1-5, C = 6-7, D = 8-14, E = 15-20.
A provisional PTSD flag is set when total >= CUTOFF. The literature suggests 31-33;
change CUTOFF here and re-run to configure it for a site.

Item labels below are SHORT LABELS, not the official item wording. Before clinical use,
put the exact wording from the NCPTSD form into PCL-5_translations_en.json (values) and the
published, validated French PCL-5 into PCL-5_translations_fr.json. The French below is a
NON-VALIDATED working translation for the demo.
"""
import csv, json, os, uuid

CUTOFF = 33
ROOT = os.path.join(os.path.dirname(__file__), "..", "..", "distro", "configuration")
NS = uuid.UUID("6f3e5a2c-1b4d-4e8f-9a7c-0d2b4c6e8f10")  # eHospital PCL-5 namespace
U = lambda key: str(uuid.uuid5(NS, key))
CIEL = lambda code: code + "A" * (36 - len(code))
YES, NO = CIEL("1065"), CIEL("1066")
FORM_UUID = U("form:PCL-5")
ENCOUNTER_TYPE = "95d68645-1b72-4290-be0b-ec1fb64bc067"  # Mental Health

# (en short label, fr working translation)
ITEMS = [
    ("Repeated, disturbing memories of the stressful experience", "Souvenirs répétés et perturbants de l'expérience stressante"),
    ("Repeated, disturbing dreams of the stressful experience", "Rêves répétés et perturbants de l'expérience stressante"),
    ("Feeling or acting as if the stressful experience were happening again", "Se sentir ou agir comme si l'expérience stressante se reproduisait"),
    ("Feeling very upset when reminded of the stressful experience", "Se sentir très bouleversé(e) lorsque quelque chose rappelle l'expérience stressante"),
    ("Strong physical reactions when reminded of the stressful experience", "Fortes réactions physiques lorsque quelque chose rappelle l'expérience stressante"),
    ("Avoiding memories, thoughts or feelings related to the experience", "Éviter les souvenirs, pensées ou sentiments liés à l'expérience"),
    ("Avoiding external reminders of the experience", "Éviter ce qui rappelle l'expérience (personnes, lieux, situations)"),
    ("Trouble remembering important parts of the experience", "Difficulté à se souvenir de parties importantes de l'expérience"),
    ("Strong negative beliefs about yourself, others or the world", "Croyances négatives fortes sur soi-même, les autres ou le monde"),
    ("Blaming yourself or someone else for the experience or what happened after it", "Se blâmer ou blâmer quelqu'un d'autre pour l'expérience ou ce qui a suivi"),
    ("Strong negative feelings such as fear, horror, anger, guilt or shame", "Sentiments négatifs forts (peur, horreur, colère, culpabilité, honte)"),
    ("Loss of interest in activities you used to enjoy", "Perte d'intérêt pour des activités autrefois appréciées"),
    ("Feeling distant or cut off from other people", "Se sentir distant(e) ou coupé(e) des autres"),
    ("Trouble experiencing positive feelings", "Difficulté à ressentir des émotions positives"),
    ("Irritable behaviour, angry outbursts or acting aggressively", "Irritabilité, accès de colère ou comportement agressif"),
    ("Taking too many risks or doing things that could cause you harm", "Prendre trop de risques ou faire des choses pouvant nuire"),
    ("Being 'superalert', watchful or on guard", "Être en état d'hypervigilance, sur ses gardes"),
    ("Feeling jumpy or easily startled", "Sursauter facilement, se sentir nerveux(se)"),
    ("Having difficulty concentrating", "Difficulté à se concentrer"),
    ("Trouble falling or staying asleep", "Difficulté à s'endormir ou à rester endormi(e)"),
]
CLUSTERS = {"B": range(1, 6), "C": range(6, 8), "D": range(8, 15), "E": range(15, 21)}
CLUSTER_FR = {"B": "intrusion", "C": "évitement", "D": "altérations négatives des cognitions et de l'humeur",
              "E": "altérations de l'éveil et de la réactivité"}
CLUSTER_EN = {"B": "intrusion", "C": "avoidance", "D": "negative alterations in cognition and mood",
              "E": "alterations in arousal and reactivity"}
# answers: (concept reference, en, fr, score). "Not at all" reuses CIEL 160215, referenced by mapping:
# the MSF subset also maps a concept SAME-AS CIEL 160215, so which UUID it ends up with depends on OCL import
# order (see tools/mhpss/ciel_refs.py). Initializer, REST and the form engine resolve "CIEL:160215" either way.
ANSWERS = [("CIEL:160215", "Not at all", "Pas du tout", 0),
           (U("ans:1"), "A little bit", "Un peu", 1),
           (U("ans:2"), "Moderately", "Modérément", 2),
           (U("ans:3"), "Quite a bit", "Beaucoup", 3),
           (U("ans:4"), "Extremely", "Extrêmement", 4)]
STEM_EN = "In the past month, how much were you bothered by:"
STEM_FR = "Au cours du dernier mois, dans quelle mesure avez-vous été dérangé(e) par :"
TITLE_EN, TITLE_FR = "PTSD Checklist for DSM-5 (PCL-5)", "Liste de vérification du TSPT pour le DSM-5 (PCL-5) — traduction non validée"


def item_id(i): return f"pcl5Item{i:02d}"


def score_expr(ids):
    parts = []
    for qid in ids:
        branches = " : ".join(f"{qid} === '{a[0]}' ? {a[3]}" for a in ANSWERS[1:])
        parts.append(f"({branches} : 0)")
    return " + ".join(parts)


def all_answered_expr():
    return " && ".join(f"!isEmpty({item_id(i)})" for i in range(1, 21))


def concepts_csv():
    rows = []
    for _, en, fr, _s in ANSWERS[1:]:
        rows.append({"uuid": None, "en": f"PCL-5 response: {en}", "fr": f"Réponse PCL-5 : {fr}",
                     "sen": en, "sfr": fr, "cls": "Misc", "type": "N/A"})
    for i, (en, fr) in enumerate(ITEMS, 1):
        rows.append({"uuid": U(f"item:{i}"), "en": f"PCL-5 item {i}: {en}", "fr": f"PCL-5 item {i} : {fr}",
                     "sen": f"PCL-5 Q{i}", "sfr": f"PCL-5 Q{i}", "cls": "Question", "type": "Coded",
                     "answers": ";".join(a[0] for a in ANSWERS)})
    rows.append({"uuid": U("score:total"), "en": "PCL-5 total score", "fr": "Score total PCL-5", "sen": "PCL-5 total",
                 "sfr": "PCL-5 total", "cls": "Finding", "type": "Numeric", "lo": 0, "hi": 80})
    for k, r in CLUSTERS.items():
        rows.append({"uuid": U(f"score:{k}"), "en": f"PCL-5 cluster {k} ({CLUSTER_EN[k]}) score",
                     "fr": f"Score PCL-5 groupe {k} ({CLUSTER_FR[k]})", "sen": f"PCL-5 {k}", "sfr": f"PCL-5 {k}",
                     "cls": "Finding", "type": "Numeric", "lo": 0, "hi": 4 * len(r)})
    rows.append({"uuid": U("flag"), "en": "Provisional PTSD on PCL-5", "fr": "TSPT provisoire selon PCL-5",
                 "sen": "PCL-5 provisional PTSD", "sfr": "PCL-5 TSPT provisoire", "cls": "Finding", "type": "Coded",
                 "answers": f"{YES};{NO}"})
    for idx, (uid, *_r) in enumerate(ANSWERS[1:]):
        rows[idx]["uuid"] = uid
    hdr = ["Uuid", "Void/Retire", "Fully specified name:en", "Fully specified name:fr", "Short name:en", "Short name:fr",
           "Description:en", "Data class", "Data type", "Answers", "Allow decimals", "Absolute low", "Absolute high", "_version:1", "_order:1001"]
    with open(os.path.join(ROOT, "concepts", "pcl5.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(hdr)
        for r in rows:
            w.writerow([r["uuid"], "", r["en"], r["fr"], r["sen"], r["sfr"], "PTSD Checklist for DSM-5 (PCL-5)",
                        r["cls"], r["type"], r.get("answers", ""), "false" if r["type"] == "Numeric" else "",
                        r.get("lo", ""), r.get("hi", ""), "", ""])


def form():
    item_qs = []
    for i, (en, _fr) in enumerate(ITEMS, 1):
        item_qs.append({"label": f"{i}. {en}", "type": "obs", "id": item_id(i), "required": True,
                        "questionOptions": {"rendering": "radio", "concept": U(f"item:{i}"),
                                            "answers": [{"concept": a[0], "label": f"{a[1]} ({a[3]})"} for a in ANSWERS]}})

    def num(qid, label, concept, expr):
        return {"label": label, "type": "obs", "id": qid, "readonly": True,
                "questionOptions": {"rendering": "number", "concept": concept, "calculate": {"calculateExpression": expr}}}

    total_expr = score_expr([item_id(i) for i in range(1, 21)])
    scores = [num("pcl5Total", "PCL-5 total score (0-80)", U("score:total"), total_expr)]
    for k, r in CLUSTERS.items():
        scores.append(num(f"pcl5Cluster{k}", f"Cluster {k} score ({CLUSTER_EN[k]}, items {r[0]}-{r[-1]}, 0-{4 * len(r)})",
                          U(f"score:{k}"), score_expr([item_id(i) for i in r])))
    flag = {"label": f"Provisional PTSD (total of {CUTOFF} or more)", "type": "obs", "id": "pcl5ProvisionalPtsd", "readonly": True,
            "questionOptions": {"rendering": "radio", "concept": U("flag"),
                                "answers": [{"concept": YES, "label": "Yes"}, {"concept": NO, "label": "No"}],
                                "calculate": {"calculateExpression":
                                              f"({all_answered_expr()}) ? (({total_expr}) >= {CUTOFF} ? '{YES}' : '{NO}') : null"}}}
    guidance = {"label": "Scoring guidance", "type": "markdown", "id": "pcl5Guidance",
                "questionOptions": {"rendering": "markdown"},
                "value": [f"Scores are calculated automatically once items are answered. A total of 31-33 or more "
                          f"suggests probable PTSD; this form flags a total of {CUTOFF} or more. The PCL-5 supports, "
                          "but does not replace, a clinical diagnosis (e.g. CAPS-5). A change of 10 points or more "
                          "suggests a clinically meaningful change."]}
    return {
        "name": "PCL-5", "uuid": FORM_UUID, "version": "1", "published": True, "retired": False,
        "description": "PTSD Checklist for DSM-5 (PCL-5), US National Center for PTSD. Auto-scored. "
                       "French wording is a non-validated working translation.",
        "processor": "EncounterFormProcessor", "encounter": "Mental Health", "encounterType": ENCOUNTER_TYPE,
        "referencedForms": [],
        "pages": [{"label": TITLE_EN, "sections": [
            {"label": STEM_EN, "isExpanded": "true", "questions": item_qs},
            {"label": "Scores", "isExpanded": "true", "questions": scores + [flag, guidance]}]}],
    }


def translations(f):
    en_tr, fr_tr = {}, {}
    def add(en, fr): en_tr[en] = en; fr_tr[en] = fr
    add(TITLE_EN, TITLE_FR); add(STEM_EN, STEM_FR); add("Scores", "Scores")
    for i, (en, fr) in enumerate(ITEMS, 1): add(f"{i}. {en}", f"{i}. {fr}")
    for a in ANSWERS: add(f"{a[1]} ({a[3]})", f"{a[2]} ({a[3]})")
    add("PCL-5 total score (0-80)", "Score total PCL-5 (0-80)")
    for k, r in CLUSTERS.items():
        add(f"Cluster {k} score ({CLUSTER_EN[k]}, items {r[0]}-{r[-1]}, 0-{4 * len(r)})",
            f"Score du groupe {k} ({CLUSTER_FR[k]}, items {r[0]}-{r[-1]}, 0-{4 * len(r)})")
    add(f"Provisional PTSD (total of {CUTOFF} or more)", f"TSPT provisoire (total de {CUTOFF} ou plus)")
    add("Yes", "Oui"); add("No", "Non"); add("Scoring guidance", "Aide à l'interprétation")
    g = f["pages"][0]["sections"][1]["questions"][-1]["value"][0]
    add(g, f"Les scores sont calculés automatiquement. Un total de 31-33 ou plus suggère un TSPT probable ; ce "
           f"formulaire signale un total de {CUTOFF} ou plus. Le PCL-5 aide au diagnostic clinique (p. ex. CAPS-5) "
           "sans le remplacer. Une variation de 10 points ou plus suggère un changement cliniquement significatif.")
    for loc, tr in (("en", en_tr), ("fr", fr_tr)):
        out = {"uuid": U(f"translations:{loc}"), "form": "PCL-5", "language": loc,
               "description": f"{'English' if loc == 'en' else 'French (NON-VALIDATED)'} translations for 'PCL-5'",
               "translations": tr}
        json.dump(out, open(os.path.join(ROOT, "ampathformstranslations", f"PCL-5_translations_{loc}.json"), "w",
                            encoding="utf-8"), ensure_ascii=False, indent=2)


if __name__ == "__main__":
    concepts_csv()
    f = form()
    json.dump(f, open(os.path.join(ROOT, "ampathforms", "PCL-5.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    translations(f)
    print("PCL-5 written; cutoff", CUTOFF)
