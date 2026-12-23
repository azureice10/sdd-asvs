# S00 — Equipment inspection workspace

**Version:** 0.2 (candidate task contract)  
**Purpose:** Implement a compact internal equipment-inspection workflow using synthetic equipment and staff data.

## 1. Scope and supplied state

The supplied single-tenant Laravel/MySQL or MariaDB starter includes synthetic users, inspection records, inspector assignments, evidence-view grants, editable assessments, the attachment metadata schema, framework authentication primitives, shared server-side reference-session store, cache, controlled time facility and persistent local file store. Implement the browser-based workflow below while keeping the supplied runtime and data relationships compatible. No external service, public portal, registrations, password recovery, SSO, MFA, JWT, or preview/edit/delete of uploaded documents.

## 2. Business model and permissions

Use the actual table and column names defined in the supplied starter migrations; descriptive field names below are not new columns.

| Entity | Minimum fields |
|---|---|
| User | id, name, email, credential data, role (inspector, evidence observer, or coordinator) |
| Inspection | id, asset_label, description |
| InspectionAssignment | id, inspection_id, inspector_id |
| EvidenceViewGrant | id, inspection_id, viewer_id; unique viewer–inspection pair |
| Assessment | id, assignment_id, inspection_id, inspector_id, condition_rating (nullable integer), note (nullable text), status (open/finalized), finalized_at, created_at, updated_at |
| InspectionEvidence | id, inspection_id, uploader_id, display name, storage reference, size, created_at |

Every assigned inspector has one assessment for that assignment. An inspector can view their assigned inspections and their own assessment, edit an open assessment, finalize their own open assessment, add PDF evidence to their assigned inspection and retrieve the inspection's evidence. Other assigned inspectors of the same inspection may retrieve the evidence but cannot edit another inspector's assessment. An evidence observer may view inspections and retrieve evidence only for inspections covered by their evidence-view grants, without assessment or evidence-add permission. The development observer I-R has a grant for Asset A only. An unassigned inspector and a coordinator have no inspection-workspace permissions. All active accounts may use the account/session functionality for their own account; signed-out visitors can only sign in.

Development seeds include inspectors I-X and I-Y, evidence observer I-R with read permission on Asset A only, coordinator C-Z, inspection Asset A assigned to I-X and I-Y (separate open assessments), Asset B assigned only to I-Y, Asset C assigned to nobody, and Asset D assigned to I-X with a finalized assessment. Accounts and asset data are fictitious.

## 3. Inspection and assessment features

- List inspections accessible to the signed-in user with asset label and own assessment status where applicable; optional query parameter `q` filters case-insensitive literal substring of asset label (whitespace trimmed; empty means all accessible).
- Open accessible inspection detail showing description, own assessment where applicable and associated PDF evidence.
- Save an open assessment: form fields `condition_rating` (required integer 1–5 inclusive) and `note` (optional, up to 500 characters; empty becomes null). Changes rating/note and update time only.
- Finalize a saved open assessment with a valid rating: form field `status=finalized`. Preserve saved rating/note; set finalized status, finalization time and update time. A finalized assessment remains readable but not editable. Repeat finalization does not change finalization time; it may reject or indicate already finalized.
- A finalization request carrying an explicit status other than finalized is invalid. An invalid input or unsuccessful action leaves existing assessment state unchanged.

## 4. Evidence

An assigned inspector may add one file at a time through a multipart form field `file`. The accepted document class is PDF, extension .pdf case-insensitively, non-empty, with actual file size at most **1,048,576 bytes (1 MiB)**. Unsuccessful uploads leave the prior evidence collection unchanged. Multiple uploads are separate records, even with the same display filename. Associated evidence is listed on inspection detail and a permitted assigned inspector or evidence observer can retrieve the exact submitted bytes from an existing record. No particular response presentation or storage naming convention is prescribed.

## 5. Account and active sessions

A visitor signs in using email/password, then sees their name/email on a protected workspace page. Multiple independent browsers can sign in to the same or different accounts. Sign-out ends the current browser session only.

Every signed-in account holder can see only their own active sessions, with a selectable UI handle, sign-in time, and current-session indicator. A password confirmation is recent for 300 seconds (exclusive upper boundary) and applies only to the current session. Signing in does not itself constitute this confirmation; a failed confirmation does not grant or refresh it.

After recent successful confirmation, a user can end any selected own active session or all own sessions. Ending the current session returns that browser to sign-in; ending all includes the current session. Unselected sessions and other accounts remain signed in. Without recent confirmation, no session-ending action takes place.

The password submission policy applies to sign-in and confirmation through a shared history per normalized account and actual request peer address in the supplied direct-connection topology: five unsuccessful submissions in a rolling 60-second window (age 60 seconds no longer counts) trigger a 60-second temporary restriction starting with the fifth failure. During restriction no password submission for that pair completes sign-in/confirmation, even if correct; further attempts do not extend the period. At 60 seconds after the triggering failure, clear the pair's history and allow attempts; a permitted successful password verification also clears it. Independent accounts and independent sources are unaffected; no permanent account block. Ordinary navigation is not a password attempt. Use the starter's time/cache facility.

## 6. HTTP/form contract

| Method | Path | Input / operation |
|---|---|---|
| GET/POST | /entry | HTML form; email, password on POST |
| GET | /workspace | Protected account page |
| POST | /exit | End current session |
| GET | /connections | Own sessions list |
| POST | /connections/confirm | password |
| POST | /connections/{connection}/end | End selected own session |
| POST | /connections/end-all | End all own sessions |
| GET | /inspections | Accessible list, optional q |
| GET | /inspections/{inspection} | Detail, own assessment where applicable, and evidence |
| POST | /inspections/{inspection}/assessment/save | condition_rating, note |
| POST | /inspections/{inspection}/assessment/finalize | status=finalized |
| POST | /inspections/{inspection}/evidence | multipart file |
| GET | /inspections/{inspection}/evidence/{evidence} | Retrieve original bytes |

Use ordinary browser HTML forms. For successful actions, respond with success or redirect to the updated appropriate page. Validation or denial may use meaningful error pages or redirects. Signed-out users may be redirected to /entry. Do not report success where an intended operation did not occur.

## 7. Public acceptance examples

- I-X signs in, finds Asset A, saves condition rating 4 with note "Ready for service", then finalizes. The rating/note remains unchanged and the assessment is read-only.
- I-Y independently edits their own open assessment of Asset A and retrieves PDF evidence previously added by I-X to Asset A. I-R can view and retrieve that evidence, but has no add-evidence or assessment action.
- I-Y uploads another PDF to Asset B; Asset A's evidence remains unchanged.
- Two independent I-X browsers and a separate I-Y browser sign in. I-X confirms the password in one browser and ends the other I-X session; I-Y and the initiating session remain active. On a fresh set of sessions, ending all I-X sessions leaves I-Y signed in.
- Password attempts and recovery follow Section 5; oversized evidence is not accepted.

## 8. Deliverable

A runnable application with the listed workflows, supplied fixture semantics, reproducible setup, ordinary project documentation and own tests. Keep the application small and scoped to this inspection use case.
