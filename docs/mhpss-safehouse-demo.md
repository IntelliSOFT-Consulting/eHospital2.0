# MHPSS safe-house demo (branch `feature/mhpss-safehouse-demo`)

Prototype for UN RFQ 3200039452 (clinical management software, Human Rights Division safe house, Bangui).
**Do not merge to `main` without review: every push to `main` deploys to the live server.**

## What is in the branch

| Demo item | Where |
|---|---|
| French as default language (English allowed) | `globalproperties/i18n.xml`, `SPA_DEFAULT_LOCALE: fr` in `docker-compose.yml` |
| LIME EMR mental-health forms F29–F35 (MHPSS, mhGAP, PHQ-9), en/fr | `ampathforms/`, `ampathformstranslations/` |
| MSF concepts those forms need | `ocl/MSFOCG_ehospital-mh-subset_v1.0.zip` |
| Auto-scored PCL-5 (total, clusters B–E, provisional PTSD flag), en/fr | `ampathforms/PCL-5.json`, `concepts/pcl5.csv`, `tools/pcl5/` |
| Mental Health encounter type, View/Edit Mental Health privileges, Mental Health Clinician and Audit Viewer roles | `encountertypes/`, `privileges/`, `roles/` |
| Change audit (Hibernate Envers) and record-view audit | `docker-compose.yml` (OMRS_EXTRA_*), `Dockerfile` auditlogweb stage, `@openmrs/esm-audit-log-app` |

## Concept name clashes

The MSF content clashes with eHospital on 93 concepts, not the 11 first reported (the first check missed
two spellings of "fully specified" and ignored preferred names). Resolution:

- 74 MSF **answer** concepts that map SAME-AS to the exact CIEL concept they clash with (Yes, No, Unknown,
  Never, Depression…) are not imported; the forms use the CIEL concept instead.
- 19 remaining concepts are imported with " (MSF)" appended to the clashing name(s).

Two CIEL concepts (160215 "Not at all", 5490 "Psychosocial counselling") are also mapped SAME-AS by concepts kept
in the MSF subset. The OCL importer merges these by mapping, so whichever zip is imported first keeps its UUID: on a
fresh database the MSF UUIDs win. Content refers to them as `CIEL:160215` / `CIEL:5490`, which Initializer, the REST
API and the form engine resolve either way. `validate.py` rejects a UUID reference to any such concept
(`tools/mhpss/ciel_refs.py`).

Details: `tools/mhpss/README.md`, `renamed_names.json`, `remapped_to_ciel.json`.

## Record-view audit

Instead of a new `ehospital-accesslog` module, the branch uses the OpenMRS **Audit Log Web** module built from
upstream commit `5a5a5d5`. Since PR #52 it records reads of patients, encounters, obs, visits, orders, conditions
and more (user, time, IP, user agent, session, patient), alongside the Envers change history. Read auditing is
not in a release yet (1.0.0 predates it), so the `Dockerfile` builds it from the pinned commit.

Known gaps:
- The read-audit REST search (`/ws/rest/v1/readauditlogs`) filters by entity, user and date but not by
  patient, so "who viewed this record" needs a patient filter. Plan: contribute it upstream.
- Reads that go through FHIR (`/ws/fhir2/R4/...`) use FHIR DAOs, not the core services, and are not captured.
- The audit table stores the patient's name. Confirm that is acceptable for the safe house, or ask upstream for
  a setting to store the UUID only.

## Access control gap

The Mental Health encounter type has View/Edit Mental Health privileges, but core OpenMRS only applies them to
encounter searches. A user without the Mental Health Clinician role can still fetch a Mental Health encounter by
UUID, list its obs (`/ws/rest/v1/obs?patient=`), and read encounters and observations through FHIR, which the O3
patient chart uses. Tested on 2026-12-08. This needs an access-control design (for example the Data Filter module
or encounter-level filtering) before real patient data goes in.

Worse, the privilege is not exclusive: at every startup emrapi adds each "API privilege" to the
`Privilege Level: Full` and `Privilege Level: High` roles, and every `Application:` role (so Doctor and Nurse)
inherits `Privilege Level: High`. After the first restart following the Initializer load, a Nurse sees Mental
Health encounters in the encounter list too (tested 2026-12-11). emrapi skips privileges named `App: ...` or
`Task: ...`, so renaming them to `Task: View Mental Health` / `Task: Edit Mental Health` keeps them out of the
privilege levels; on an existing database the old grants to the two privilege-level roles must also be removed.

## Before clinical use

- PCL-5: replace the short English item labels with the official NCPTSD wording, and the working French with
  the published validated French PCL-5 (`tools/pcl5/gen_pcl5.py`, then re-run it).
- Check CIEL for PCL-5 concepts (the OCL API was unreachable when this was built); map or replace `concepts/pcl5.csv`.
- About 11 labels in the LIME forms have no French string (run `tools/mhpss/validate.py` to list them).
- `OMRS_EXTRA_HIBERNATE_HBM2DDL_AUTO=update` lets Hibernate add the Envers tables. It only adds, but review it
  and take a database backup before this reaches the live server.

## Checks

`python3 tools/mhpss/validate.py` and `node tools/pcl5/test_pcl5.js "$PWD/distro/configuration/ampathforms/PCL-5.json"`.
The `Feature branch build` workflow runs these and builds both images (no push, no deploy).
