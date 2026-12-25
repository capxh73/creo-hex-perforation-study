# Creo Hexagonal Perforation Study

**Technical Report v1.0 | 2026-12-25 | capxh73**

An independent CAD study comparing three strategies for generating 310 hexagonal through-holes and edge notches in Creo Parametric 10.0. All 18 balanced-order runs passed independent geometric verification.

[中文技术报告](REPORT.zh-CN.md) · [Download full verification bundle](https://github.com/capxh73/creo-hex-perforation-study/releases/download/v1.0.0/creo-hex-perforation-study-v1.0.zip) · [CSV](repeat-results.csv) · [Statistics](repeat-summary.json) · [References](references.md) · [Contributors / 贡献者](CONTRIBUTORS.md)

![Comparison of the actual STEP outputs and fixed hole plan](hex-perforation-geometry-demo.gif)

The GIF is a visualization of actual STEP geometry, not a Creo screen recording or timing measurement.

## Key results

| Strategy | Dual-track passes | Median | Min–max |
| --- | ---: | ---: | ---: |
| A: one rigid cut | 6/6 | 67.076 s | 64.119–73.430 s |
| B: two rigid cuts | 6/6 | 44.967 s | 44.666–50.007 s |
| C: general point pattern + rigid edge cut | 6/6 | **8.274 s** | 7.919–8.333 s |

Strategy C was **8.11× as fast** as A on this single fixed fixture, with 87.7% lower median elapsed time. No universal cutoff is claimed. Timing excludes startup, import, save, STEP export and independent verification.

A separate native save/reopen experiment ran C, saved, reopened and regenerated the model in a second Creo process. Both STEP exports passed: each cap matched 292/292 complete and original openings; global Boolean difference was below 0.1 mm³ in each direction. This separate run is not included in the 18 timing results.

## Browse the study

- [Synthetic fixtures](fixtures/) – native-independent STEP inputs, expected solids and fixed hole plans.
- [Verification code](verification/) – read and run the independent geometric checks.
- [Experiments and evidence](experiments/) – protocol, provenance, statistics and individual run summaries.
- [Complete v1.0.0 release](https://github.com/capxh73/creo-hex-perforation-study/releases/tag/v1.0.0) – all measured STEP files and exact archived evidence.

## Verify the evidence

The [complete v1.0 bundle](https://github.com/capxh73/creo-hex-perforation-study/releases/download/v1.0.0/creo-hex-perforation-study-v1.0.zip) includes:
- F01 and F02 synthetic before/expected STEP fixtures and fixed CSV hole plans;
- 18 timed exports and per-run independent geometry checks, as well as earlier single-run observations;
- the separate save/reopen outputs and independent checks;
- CadQuery fixture generation, combined verification, negative tests, statistics scripts, report, references and SHA-256 manifest.

For a small standalone check, clone/download this repository and run from its root:

```bash
python -m pip install -r requirements.txt
python verification/check_result.py fixtures/F01-small experiments/F01-personal-creo10/F01-rigid-actual.stp
python verification/test_negative.py
```

For the larger measurement data and exact repeat analysis, extract the release archive and run from its root using Python with CadQuery 2.7.0 installed:

```bash
python -m pip install -r requirements.txt
python verification/check_result.py fixtures/F02-medium-offset experiments/repeat-runs/R1-A/actual.stp
python verification/check_result.py fixtures/F02-medium-offset experiments/native-persistence/reopen.step
python experiments/repeat-analysis.py experiments/repeat-results.csv
python verification/test_negative.py
```

The SHA-256 of the archive is:

```text
d878d2e0108b2b08b49a44be743b1f1ef3815cb2ae2119794ddba9357a0b1ff2
```

## Scope and limitations

- Synthetic fixtures only; not a universal performance claim.
- Same-session failure recovery and feature-by-feature editing after reload remain unverified.
- The native execution plugin and native saved model are retained privately. External readers can independently verify the geometry and statistics but cannot replay the private Creo implementation.
- No customer/company assets, private code, SDK binaries, license files or original third-party models are included.
- Technical report, not a peer-reviewed publication. AI research collaborator: **dot (ChatGPT / OpenAI)**. See [Contributors](CONTRIBUTORS.md) for the respective contributions.

