# Third-party content

## LIME EMR (MSF OCG / Madiro)

The following files are adapted from LIME EMR, https://github.com/MSF-OCG/LIME-EMR,
licensed under the GNU General Public License v3.0:

- `distro/configuration/ampathforms/F29-…F35-*_v2.json` (MHPSS and mhGAP forms, PHQ-9)
- `distro/configuration/ampathformstranslations/F29-…F35-*_translations_{en,fr}.json`
- the "Mental Health" encounter type (UUID `95d68645-1b72-4290-be0b-ec1fb64bc067`)

Changes: answer concepts that duplicate CIEL concepts already in eHospital were repointed
to the CIEL UUIDs (see `tools/mhpss/remapped_to_ciel.json`); form descriptions note the origin.

## MSF OCG concept content (Open Concept Lab)

`distro/configuration/ocl/MSFOCG_ehospital-mh-subset_v1.0.zip` is a subset of the MSF OCG
Iraq-Mosul v1.72 collection shipped with LIME EMR (source `MSF`). It holds only the concepts
the forms above need. Fully specified / preferred names that clash with eHospital content are
suffixed " (MSF)" (see `tools/mhpss/renamed_names.json`). Rebuild with the scripts in `tools/mhpss/`.

## PCL-5

The PTSD Checklist for DSM-5 (PCL-5) is from the US National Center for PTSD (public domain).
The French wording in `PCL-5_translations_fr.json` is a NON-VALIDATED working translation for
demonstration only; replace it with the published, validated French PCL-5 before clinical use.
