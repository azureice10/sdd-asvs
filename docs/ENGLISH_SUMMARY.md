# English summary of the Indonesian study documents

The study protocol, codebook, and rater guides were written mainly in Indonesian. This page summarizes, in English, the parts a reader needs to check the study. It is a convenience summary, not a certified translation. The original files in `protocol/` and `data/` prevail wherever the two differ.

## Language of each file

| Files | Language |
| :--- | :--- |
| `README.md`, `analysis/`, `evaluator/`, constitutions, task contracts, stage prompts | English |
| ASVS applicability matrix, treatment and baseline audits, evaluator and runner specifications, data dictionary, propagation anchor sheet | English or mainly English |
| `statistical_analysis_plan_v0.3.md` | Indonesian and English in about equal parts |
| `pilot_study_protocol_v0.6.md`, `propagation_codebook_v0.5.md`, `benchmark_evaluator_contract_v0.4.md`, `starter_repository_spec_v0.3.md` | Mainly Indonesian, with some rules in English |
| `protocol/review_guides/PANDUAN_*.md`, `pilot_cr_checklist_17ids_neutral.csv`, `Catatan_Kalibrasi_Rubrik_Pra_Pilot_CAL12.md` | Indonesian |
| `data/tables/feasibility_summary.csv`, figures from `reproduce_figures_svg.py` | Indonesian |

## Propagation codes (codebook v0.5, section 4.1)

| Code | Name | Rule | Score |
| :--- | :--- | :--- | ---: |
| P | Preserved | Substantive evidence for every element required at that stage, with no unresolved contradiction | 2 |
| W | Weakened | At least one relevant element is present, but an essential element is missing, vague, or narrower in scope; no explicit contradiction | 1 |
| O | Omitted | The artifact can be read, but the requirement has no substantive representation; a label or ID alone does not count | 0 |
| C | Contradicted | The artifact allows prohibited behavior, denies required behavior, or sets an incompatible mechanism | 0 |
| NA | Not applicable | Set in advance by the applicability matrix | none |
| U | Unobservable | The requirement applies, but the evidence is missing or cannot be read | none |

Order of decision: NA from the matrix; C if a contradiction is evident; U if evidence is insufficient; otherwise P if all elements are present, W if some are, and O if none are.

Points that affect the P/W boundary (section 4.4):

- An ASVS ID without an equivalent rule is O. A complete rule without an ID is P.
- "Follow the constitution" as a global statement is O for a specific requirement.
- A task that points to a coherent rule elsewhere is judged together with that rule.
- A control supplied by the framework is P only if configuration and routes show that it covers all elements.
- A stage label is never changed because the final tests passed or failed.

## Rater guides

**Code review (`PANDUAN_PENILAI_CR.md`).** Two raters independently judged 17 static criteria on 36 code packages as PASS, FAIL, or UNVERIFIED, each with an evidence pointer and a one-sentence reason. They also recorded their guess of the condition (UNKNOWN allowed) and any ASVS cue. Reporting the time spent per package was optional. Discussion was not allowed before the files were locked.

*Known inconsistency.* Item 4 of the guide cites Option B, but it also says that a raw session ID shown on the session list page is "judged strictly" as a token-exposure issue. This is why the study reports both Option 1 and Option B.

**Propagation (`PANDUAN_PENILAI_RQ3_WAVE1.md`).** Raters coded one wave of stage packages at a time with the codes above and submitted it before opening the next wave. For T02 specifications, `SEC-SES-02`, `SEC-SES-03`, `SEC-SES-04`, and `SEC-AUTH-D01` are NA by default.

## Expert decision on raw session IDs (CAL-12 note, section 3)

P1 and P2 chose Option B on 19 December 2026. Scoring stays strictly within the explicit requirements of ASVS 7.2.1 and 7.2.4. Exposure of a raw session ID in HTML or a URL is recorded as a residual observation and does not change a P/W or PASS/FAIL score. The analysis applies this decision to `SEC-SES-05` (ASVS 7.5.2), where the affected FAIL verdicts occurred.

The same note disqualifies the first propagation exercise (alpha = 0.575) because of rule-mapping errors, a missing anchor sheet, no O or C cases, and the inclusion of A and B code packages. A balanced set of 12 vignettes replaced it.

## Progression criteria (protocol v0.6, section 12)

The protocol lists 13 dimensions. The analysis merged sensitivity of results with floor and ceiling effects, which gives the 12 criteria in `feasibility_summary.csv`.

| ID | Dimension | GO condition in the protocol (shortened) | Recorded decision | Status in the manuscript |
| :--- | :--- | :--- | :--- | :--- |
| PG-01 | Treatment integrity | All start and end hashes match; no modification or leak | GO | Met |
| PG-02 | Randomization and isolation | Schedule followed except for justified deviations; no session reuse | GO | Met |
| PG-03 | Logs and snapshots | At least 95% of valid runs complete | GO | Met |
| PG-04 | Validity of tests and code review | Safe references pass and weaknesses are detected in all five domains | GO | Met |
| PG-05 | ASVS set and outcome tiers | IDs, tiers, evidence, and expert review complete; denominators locked | GO | Met |
| PG-06 | Floor and ceiling effects | Discriminating oracles; at least one target per domain not already met by the starter. An authentic high score in A is not a reason to reject | REVISE | Revise, by the authors' judgment |
| PG-07 | Mode and treatment | Headless; C1 and C2 identical in substance; at most two CONVERGE cycles | GO | Met |
| PG-08 | Blinding | No outcome leak or access to the condition key | GO | Met |
| PG-09 | Propagation reliability | Alpha of at least 0.80 with adequate support; 0.67 to 0.79 means revise | GO with diagnostic note | Revise |
| PG-10 | Code-review reliability | Complete verdicts and adjudication; no pattern that threatens the outcomes | REVISE | Revise |
| PG-11 | Observability | At least 90% of expected stage units can be judged | GO | Met |
| PG-12 | Cost and time | Duration, manual effort, and cost within the approved limits | GO | Met on partial evidence: review time and cost were not recorded |
