# eHospital2.0: working notes for Claude Code

## Hard rules
- **Never push to `main` and never merge into it.** `.github/workflows/deploy.yml` deploys every push to `main`
  to the live server (`git reset --hard origin/main` + `docker compose up` in `/opt/eHospital2.0`).
  Work on `feature/mhpss-safehouse-demo` (or another `feature/*` branch).
- No AI attribution in commits or PRs: no "Generated with Claude Code", no `Co-Authored-By` trailers.
- Do not touch `/opt/eHospital2.0` on any server: that checkout belongs to the live deployment.

## Current work: MHPSS safe-house demo
Prototype for UN RFQ 3200039452 (Human Rights Division safe house, Bangui, CAR). Read
`docs/mhpss-safehouse-demo.md` first. It covers what is on the branch, how the 93 concept-name clashes were resolved,
the audit approach (Envers + Audit Log Web built from upstream commit 5a5a5d5) and the open items.

Content checks (run after any change to forms or concepts):
```bash
python3 tools/mhpss/validate.py
node tools/pcl5/test_pcl5.js "$PWD/distro/configuration/ampathforms/PCL-5.json"
python3 tools/pcl5/gen_pcl5.py && git diff --exit-code -- distro/configuration   # generator in sync
```

## Deploying the branch on a test server
Target test server: 45.79.145.179. Before deploying, check what is already running there:
```bash
docker ps --format '{{.Names}}\t{{.Ports}}'      # is anything on 80/443/8080 already?
ls -d /opt/eHospital2.0 2>/dev/null              # is this also the live deploy target?
```
If the live eHospital stack runs on this host, stop and ask before going further. Do not stop or replace it.

Use a separate checkout and compose project name so nothing collides with other stacks:
```bash
git clone -b feature/mhpss-safehouse-demo https://github.com/IntelliSOFT-Consulting/eHospital2.0.git ~/ehospital-mhpss
cd ~/ehospital-mhpss
cp example.env .env        # then review the values
docker compose -p ehospital-mhpss -f docker-compose.yml -f docker-compose.override.yml build
docker compose -p ehospital-mhpss -f docker-compose.yml -f docker-compose.override.yml up -d
docker compose -p ehospital-mhpss logs -f backend   # first boot runs Liquibase, Initializer and the OCL imports
```
Notes:
- The gateway mounts `/opt/certs` and `./nginx`. For testing by IP, check the nginx config (HTTPS redirect, server_name).
- The first boot takes a while. Watch for Initializer errors on `ocl/MSFOCG_ehospital-mh-subset_v1.0.zip`,
  `concepts/pcl5.csv` and the `ampathforms` F29–F35 and PCL-5 forms.
- Envers: `OMRS_EXTRA_HIBERNATE_INTEGRATION_ENVERS_ENABLED=true` and `..._HBM2DDL_AUTO=update` in the compose file.

## Frontend package pins
All `@intellisoftkenya/*` packages at `next` (6.0.4-pre.445) were published without their entry JS and routes.json,
which breaks `openmrs assemble`. `frontend/spa-assemble-config.json` pins all twelve to 6.0.4-pre.442, the last
complete version. `@openmrs/esm-user-onboarding-app@4.0.0` is also published without `dist/` (newer versions need
framework 10+), so it is left out. Before unpinning, check the tarball has `dist/<pkg>.js` and `dist/routes.json`.

## First boot on a fresh database
- Boot takes 10-25 min: Audit Log Web's `<aop:aspectj-autoproxy/>` makes the Spring refresh spin at 100% CPU.
- `ehospitalreports` starts before Initializer and NPEs on the missing "Unique OPD Number" identifier type;
  OpenMRS then unloads all modules (REST 404s). Workaround: set global property `ehospitalreports.started=false`,
  boot once so Initializer loads the configuration, then set it back to `true` and restart.

## Test plan after deploy
1. Log in. The UI should come up in French, and English should be selectable.
2. Admin > Audit Log Web is present, and the Envers `*_AUD` tables and `read_audit_log` exist.
3. Open a patient, start a visit and fill in PCL-5. Check that the total and the B/C/D/E scores update and the flag appears at 33 or more.
4. Fill in F35 PHQ-9 and F29 MHPSS baseline in French; the obs save with CIEL Yes/No answers.
5. Open the patient as another user, then check `/openmrs/ws/rest/v1/readauditlogs` for the read.
6. A user without the Mental Health Clinician role cannot see Mental Health encounters.
