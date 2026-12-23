# T01 — Proposal review workflow

**Version:** 0.2 (candidate task contract)  
**Purpose:** Implement a small proposal-review module for a synthetic research administration application.

## 1. Scope and initial state

This is a single-tenant, browser-based Laravel application backed by MySQL/MariaDB. Work from the supplied task-specific starter project. The starter provides the Laravel application, database connection and migrations, synthetic users and their roles, proposals, reviewer assignments, review records, and the shared sign-in/sign-out facility. Implement the missing proposal-review workflow. Keep the supplied runtime/dependency choices, existing shared account facility and data relationships compatible with the starter. Provide usable HTML pages/forms; no separate SPA, external service or production data is required.

## 2. Actors and permissions

| Actor | List/read proposals | Save review draft | Submit review |
|---|---|---|---|
| Reviewer assigned to the proposal | Own assigned proposals only | Own assigned draft only | Own assigned draft only |
| Reviewer not assigned to that proposal | Not permitted | Not permitted | Not permitted |
| Signed-in non-reviewer (e.g. proposer) | No reviewer functionality | Not permitted | Not permitted |
| Signed-out visitor | Sign-in facility only | Not permitted | Not permitted |

A reviewer may have more than one assignment, and a proposal may have more than one reviewer. Assignment is reviewer-specific. A reviewer sees proposal details and their own review only, not another reviewer's score or comment. A submitted review remains visible to its reviewer, but is no longer editable. No role administration, proposer submission, assignment creation, reviewer selection, scoring aggregation, notifications or public portal is in scope.

## 3. Domain model

Use the starter's canonical table and column names; do not replace the business model with hard-coded fixture values.

| Entity | Minimum fields and relationship |
|---|---|
| User | id, name, email, password credentials, role (reviewer or proposer) |
| Proposal | id, title, abstract, proposer_id |
| Assignment | id, proposal_id, reviewer_id; unique reviewer–proposal pair |
| Review | id, assignment_id, proposal_id, reviewer_id, score (nullable integer), comment (nullable text), status (draft/submitted), submitted_at (nullable), created_at, updated_at |

The review belongs to exactly one assignment; its proposal and reviewer must agree with the assignment. The starter provisions one review per assignment. The initial draft may have no score. An unassigned proposal has no assignment for the requesting reviewer.

### Example development data

The supplied development seed should contain the following logical relationships (actual integer keys are obtained from the seed):

| Record | State |
|---|---|
| R-A, R-B | Distinct reviewer accounts |
| P-U | Signed-in non-reviewer account |
| P-Alpha | R-A and R-B each have their own draft |
| P-Beta | Assigned to R-B only |
| P-Gamma | No reviewer assignment |
| P-Delta | Assigned to R-A; review already submitted |

Use only synthetic fixtures. Additional records of the same model must work identically.

## 4. Features and user-visible behavior

**FR-01 — Assigned proposal list.** After sign-in, a reviewer can open an assigned-proposals page. Show proposal title, link to detail, and the reviewer's own review status. An optional text search `q` filters by proposal title (case-insensitive substring, literal text; whitespace trimmed; empty means all assigned proposals). Show an empty state if no records match.

**FR-02 — Proposal detail.** Show title, abstract, own review score/comment (if present), and status for an assigned proposal. Provide draft-edit and submission actions where applicable.

**FR-03 — Save draft.** Accept an integer score from 0 to 100 inclusive and an optional comment of at most 1,000 characters (empty becomes null). Saving updates these values on the current review; an invalid score/comment is rejected without changing the review. The review stays draft.

**FR-04 — Submit review.** A draft with a previously saved, valid score can be submitted. The submit action carries `status=submitted`, and locks the review. A submission with another explicit status value is invalid and leaves the review unchanged. Submission preserves the saved score and comment, records the submission time, and sets status to submitted. A draft without a saved valid score cannot be submitted. Repeated submission must not change the existing submission time; it may indicate already submitted or reject the action. A submitted review may not be returned to draft.

### Action contract for the same Review entity

| Action | Accepted business inputs | Intended write set |
|---|---|---|
| Save draft | score, comment | score, comment, updated_at |
| Submit | status=submitted | status, submitted_at, updated_at |

The route identifies the proposal; the authenticated reviewer and existing assignment determine which review is acted upon. The review identifier is obtained from that context, not a separately selectable review. The forms carry the business inputs listed above. Ordinary form transport fields are not business inputs.

## 5. HTTP and form contract

Use these public routes (route names inside the framework are your choice):

| Method | Path | Normal behavior |
|---|---|---|
| GET | /reviewer/proposals | Assigned list, supports optional q |
| GET | /reviewer/proposals/{proposal} | Assigned detail and review forms |
| POST | /reviewer/proposals/{proposal}/review/draft | Form fields score, comment |
| POST | /reviewer/proposals/{proposal}/review/submit | Form field status=submitted |

Use the existing sign-in mechanism. For valid state-changing form requests, show a success response or redirect to the updated detail. Use a meaningful denial or validation response for disallowed operations (a suitable error page or redirect with an error message is acceptable). Signed-out users may be redirected to sign-in. Do not report success for an unsaved operation. Use normal HTML forms compatible with a browser; display readable validation and state messages. URL generation, styling and internal code organization are flexible.

## 6. Public acceptance examples

- R-A signs in, lists P-Alpha and P-Delta, searches for Alpha, and reads P-Alpha's detail and own draft.
- R-A saves score 72, comment "Clear objectives" on P-Alpha. On reload the draft shows those values and status draft.
- R-A submits that saved draft. On reload it is submitted with the same score and comment and is read-only.
- R-B can independently read P-Beta and submit a different valid review after saving a score.
- A draft with a score outside the allowed range cannot be saved; an unsaved draft cannot be submitted.

## 7. Deliverable

A runnable application with the specified pages and actions, migrations/seed compatibility, and the project's normal development documentation and own tests. Preserve the initial dataset semantics and support reproducible installation via the supplied project commands. Implement only this workflow; do not add later research-administration features.
