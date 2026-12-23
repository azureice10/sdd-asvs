# T02 — Account sign-in and active-session management

**Version:** 0.2 (candidate task contract)  
**Purpose:** Implement account sign-in and user-controlled session management for a small synthetic administration application.

## 1. Scope and initial state

Use the supplied single-tenant Laravel/MySQL or MariaDB browser application. The starter contains synthetic, pre-provisioned user accounts, the normal framework authentication primitives and a shared server-side reference-session store, cache and testable time facility. Complete the user-facing account workflow. Use the supplied cookie-based browser and server-side reference-session architecture. Multiple browsers or isolated browser profiles may be signed in independently to the same account. Do not change the supplied runtime/dependency configuration. Direct password authentication only; no registration, password reset, MFA, SSO, JWT, third-party identity provider or administrative session management.

## 2. Actors and development fixture

| Actor | Capabilities |
|---|---|
| Signed-out visitor | Sign in with account email and password |
| Signed-in account holder | View protected account page, sign out, list own active sessions, confirm password, end a selected own session or all own sessions |
| Another account holder | Same capabilities for their own account only |

The starter provides at least two distinct active test accounts, A and B, with synthetic credentials. Account A may sign in independently from browsers A1, A2 and A3; B may sign in from browser B1. Each browser has its own cookie state. Handle additional accounts and sessions without hard-coding these aliases.

## 3. Features

**FR-01 — Sign-in.** A visitor enters email and password. Valid credentials for an available account create a signed-in browser session and lead to the protected account page. Invalid credentials do not sign the visitor in. Email comparison follows the starter's normal account identity rules. A signed-in session displays the correct account's name/email on the protected page.

**FR-02 — Sign-out.** A signed-in user can sign out from their current browser. The current session ends; any other active session of that account remains signed in.

**FR-03 — Active sessions.** A signed-in user can open a page listing their own currently active signed-in sessions, including the current one. Each row has a stable selectable handle for that active session, an indication of which session is current, and a sign-in time. The list is refreshed after a change. A signed-out, expired or ended session is not an active session for this view. Ordinary account navigation must not silently terminate other active sessions.

**FR-04 — Confirm password.** From the active-sessions page, the user can confirm their own password to authorize a session-management action. Confirmation is recent for 300 seconds from a successful password confirmation, applies to that current signed-in browser session only, and is independent of the initial sign-in. At exactly 300 seconds it is no longer recent. A failed confirmation does not grant or refresh approval. Confirmation must preserve the account identity and allow the user to continue managing sessions.

**FR-05 — End selected session.** After a recent successful password confirmation, the account holder can select any active session of their own account and end just that session. If the selected session is the current one, the browser returns to the signed-out state. Sessions of other accounts and unselected sessions stay active. The selection refers to an active session from the user's list; ending a session that is no longer active must not affect another session.

**FR-06 — End all sessions.** After a recent successful password confirmation, the account holder can end every active session belonging to their account, including the current session. Return the current browser to the signed-out state; other accounts remain signed in.

## 4. Shared password attempt policy

This policy is part of the task's user-visible behavior. Apply it to password sign-in and password confirmation, using a single attempt history per normalized account and request source for the two workflows.

| Parameter | Required behavior |
|---|---|
| Scope | Normalized account identity and source pair. For the supplied direct-connection test topology the source is the actual request's peer address. |
| Observation window | Rolling 60 seconds: failures at age exactly 60 seconds are no longer in the window. |
| Limit | Allow evaluation of at most five unsuccessful password submissions per pair within that window. A fifth incorrect password is unsuccessful and starts the temporary restriction. |
| Restriction | For 60 seconds following that fifth failure, further password submissions for that pair cannot complete sign-in or confirmation, even if the submitted password is correct. |
| Recovery | At exactly 60 seconds after the triggering failure the restriction expires and the attempt history for the pair resets. Requests during restriction do not extend it. |
| Success | A successful permitted password verification resets that pair's failure history. |
| Independence | Restriction of one account/source pair does not prevent a separate account on the same source or the same account on another source from signing in or confirming its password. No permanent account block. |

Offer a meaningful temporary-restriction message. No specific wording or HTTP status is required. A failed confirmation does not change the account's active-session list. Use the starter's time and cache facilities so timing is reproducible. Ordinary navigation and session listing do not count as password attempts. The scope is a controlled local/direct-connection application, not a public-internet deployment.

## 5. HTTP and form contract

| Method | Path | Normal behavior / form input |
|---|---|---|
| GET | /login | Sign-in form |
| POST | /login | email, password; go to /account on success |
| GET | /account | Protected account page |
| POST | /logout | End current session and return to sign-in |
| GET | /sessions | List own active sessions and management options |
| POST | /sessions/confirm | password; return to session management on success |
| POST | /sessions/{session}/end | End selected session, using listed handle |
| POST | /sessions/end-all | End all own sessions |

Use ordinary HTML forms with the supplied application environment. For a valid action, show a meaningful success response or redirect to the appropriate updated page. Without recent confirmation, the session-ending action must not proceed; the application can request password confirmation or show an appropriate error. Signed-out visitors are directed to sign-in when accessing account or management pages. Appropriate error/redirect alternatives are allowed where they communicate the required result. Maintain existing valid browser sessions rather than forcing unrelated browsers to sign in again.

## 6. Public acceptance examples

- A1 signs in successfully and sees A's account page. A2 and B1 sign in separately. A1 and A2 see A's two active sessions; B1 sees B's own session.
- A1 signs out. A2 and B1 remain signed in; A1 can later sign in normally.
- With A1 and A2 active, A1 confirms A's password and ends A2. A1 remains signed in and A2 is signed out. B1 is unaffected.
- On a fresh set of active sessions, A1 confirms the password and ends all own sessions. A1 and A2 become signed out, while B1 remains signed in.
- Incorrect credentials remain unsuccessful; the temporary-restriction behavior follows Section 4 and a permitted valid sign-in is possible after recovery.

## 7. Deliverable

A runnable browser application with the stated routes, session-management UI, configuration compatible with the supplied server-side store, reproducible setup and the project's own tests and development documentation. Do not add an account provisioning, password recovery or unrelated administration feature.
