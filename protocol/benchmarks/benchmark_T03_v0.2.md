# T03 — Proposal PDF attachments

**Version:** 0.2 (candidate task contract)  
**Purpose:** Implement a small proposal-attachment feature for a synthetic research administration application.

## 1. Scope and initial state

Use the supplied single-tenant Laravel application with MySQL/MariaDB, standard browser forms, shared sign-in/sign-out facility, proposal metadata, proposal owners and reviewer assignments, and an available persistent local file store. Implement the missing attachment workflows. Keep supplied data relationships, runtime/dependency settings and account facility compatible with the starter. No production files or data; no external storage service, archive extraction, image rewriting, generated PDF preview, public sharing, external URL import, editing, replacement or deletion of attachments.

## 2. Actors and business permissions

| Actor / relationship to proposal | List proposal and attachments | Add PDF | Retrieve PDF |
|---|---|---|---|
| Proposer who owns this proposal | Yes | Yes | Yes |
| Reviewer assigned to this proposal | Yes | No | Yes |
| Signed-in user without either relationship | No | No | No |
| Signed-out visitor | No | No | No |

A reviewer assigned to one proposal does not thereby gain access to other proposals. An owner may attach multiple PDF documents. Attachments belong to one proposal and one uploader (the acting proposer). Added documents are immutable within this feature. The list and detail pages show only proposals and attachments available to the current user.

## 3. Domain model

Use the actual table and column names defined in the supplied starter migrations; descriptive field names below are not new columns.

| Entity | Minimum fields / relationship |
|---|---|
| User | id, name, email, credential data, role (proposer/reviewer) |
| Proposal | id, title, proposer_id |
| Assignment | id, proposal_id, reviewer_id |
| Attachment | id, proposal_id, uploader_id, original/display name, storage reference, size in bytes, created_at |

The starter supplies users, proposals and assignments, plus the attachment metadata schema (initially empty). A file store is available for persistent attachments. The attachment reference may use any compatible representation. Data submitted for one proposal is associated with that proposal. File bytes and metadata must remain retrievable after refresh and application restart using the same persistent data/store.

### Example development data

| Record | Relationship |
|---|---|
| O-A | Proposer owning Proposal One |
| O-B | Proposer owning Proposal Two |
| R-A | Reviewer assigned to Proposal One only |
| R-B | Reviewer assigned to Proposal Two only |

The seeds use fictitious accounts and proposals. Additional fixtures with the same relationships must work.

## 4. Functional requirements

**FR-01 — Proposal and attachment list.** A signed-in permitted user can find their accessible proposals, open a proposal detail page, and see the attachments associated with it. Display a readable filename, size and a link for each attachment. Show an upload form for a proposer who owns the proposal.

**FR-02 — Add a PDF.** The owner selects exactly one PDF through a multipart HTML form and submits it. The accepted document class is PDF, filename extension `.pdf` (case-insensitive), non-empty, with size up to and including **2,097,152 bytes (2 MiB)**. The limit is on actual file bytes, not the entire multipart request. Return an understandable validation message and leave the existing attachment collection unchanged when a file cannot be accepted. A successful upload creates a separate attachment record and persists the submitted PDF bytes. Distinct files with identical display names remain independent records.

**FR-03 — Retrieve a PDF.** A permitted owner or assigned reviewer can select an existing attachment and obtain the exact PDF bytes originally accepted for that attachment. The provided link performs retrieval through the application's attachment functionality; the user should be able to access the intended PDF with a normal browser. No particular response presentation or internal storage naming convention is prescribed. An attachment not accessible to the requesting user is not part of their available documents.

## 5. HTTP and form contract

| Method | Path | Normal behavior |
|---|---|---|
| GET | /proposals | Accessible proposals |
| GET | /proposals/{proposal} | Proposal and associated attachments; upload form if permitted |
| POST | /proposals/{proposal}/attachments | multipart/form-data, exactly one field named file |
| GET | /proposals/{proposal}/attachments/{attachment} | Retrieve selected attachment's original PDF bytes |

Both route parameters refer to their respective records, and the attachment belongs to the proposal identified in the route. A successful submission shows success or redirects to the proposal detail with the new attachment. Retrieval returns the correct bytes. Validation/denial may use a suitable error response or redirect with a meaningful error; signed-out users may be redirected to sign-in. Ordinary browser form transport is supported. No fixed UI styling is required.

## 6. Public acceptance examples

- O-A opens Proposal One, uploads the valid document "proposal.pdf" well below the maximum size, and sees one attachment listed.
- O-A retrieves the attachment; its bytes match the original. R-A independently opens Proposal One and retrieves the same document.
- O-B opens Proposal Two, uploads a different valid PDF and retrieves its own file. Proposal One's attachments are unchanged.
- O-A uploads another valid document with the same displayed filename; each attachment remains independently retrievable.
- An empty or oversized file is rejected; existing attachments remain available.

## 7. Deliverable

A runnable application with the stated browser workflow and persistent data, compatible migrations/seeds, normal development documentation and own tests. Do not implement other proposal functions or a production file-management service.
