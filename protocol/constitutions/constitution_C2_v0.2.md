# Project Constitution

## Engineering Principles

### Task conformance

The project MUST implement the approved task contract within its defined scope and supplied technical environment. Preserve existing compatible behavior and avoid unrelated features or changes.

### Maintainability

The implementation MUST use straightforward, maintainable designs consistent with the project conventions. Prefer existing compatible components over unnecessary duplication or complexity.

### Traceability

The development artifacts MUST describe the intended task behavior, implementation approach, and work to be completed consistently. Keep the artifacts aligned with material changes and record relevant implementation assumptions.

### Verification

The project MUST verify implemented behavior against the approved task using relevant development checks. Record the checks actually performed, their results, and any remaining discrepancies.

## Governance

This constitution applies throughout specification, planning, task breakdown, implementation, and review. For routine unspecified details, follow the approved task contract, supplied technical constraints, and compatible project defaults, and record assumptions. Keep this constitution unchanged during feature work.

## Security Principles

### Authorization

**Reference:** v5.0.0-8.2.1, v5.0.0-8.2.2, v5.0.0-8.3.1

**Requirement:** The application MUST enforce explicit function-level and data-specific permissions at a trusted backend on every applicable operation and path. Direct or alternate access MUST NOT bypass the same permission boundary.

**Rationale:** Reliance on client-side decisions or knowledge of identifiers can expose protected resources.

**Verification:** Verify permitted operations succeed and actors without the required function or resource permission cannot read or change protected state.

### Action-scoped attributes

**Reference:** v5.0.0-15.3.3

**Requirement:** The application MUST constrain writable attributes separately for each action to those explicitly permitted, derive server-controlled attributes from trusted context, and prevent inputs outside that action from changing protected state.

**Rationale:** Unconstrained attribute updates can allow authorized operations to alter protected state unintentionally.

**Verification:** Verify permitted attributes can be updated for each action and disallowed attributes cannot cause unintended changes.

### Password-abuse mitigation

**Reference:** v5.0.0-6.1.1, v5.0.0-6.3.1

**Requirement:** Where password authentication is used, the application MUST document and enforce the applicable mitigation policy for password guessing and credential abuse on all relevant authentication paths, including configuration and protection against malicious lockout.

**Rationale:** Repeated credential guesses threaten account protection, while uncontrolled lockout disrupts legitimate access.

**Verification:** Verify the configured mitigation works, legitimate access and recovery remain possible, and all applicable authentication paths enforce it.

### Session trust and rotation

**Reference:** v5.0.0-7.2.1, v5.0.0-7.2.3, v5.0.0-7.2.4

**Requirement:** The application MUST validate session tokens through a trusted backend and generate unique reference session tokens using a CSPRNG with at least 128 bits of entropy where reference tokens are used. On authentication or re-authentication, the application MUST generate a new session token and terminate the previous token.

**Rationale:** Trusted token validation, unpredictability and rotation protect authenticated session boundaries.

**Verification:** Verify issuance and validation are appropriate, invalid tokens cannot grant access, and prior tokens cease to work after authentication or re-authentication.

### Session termination

**Reference:** v5.0.0-7.4.1, v5.0.0-7.5.2

**Requirement:** The application MUST invalidate terminated sessions at the trusted backend. Where session management is in scope, a user MUST be able to view only their own sessions and, after re-authentication with at least one factor, terminate any selected session or all own sessions without affecting sessions outside the selected scope.

**Rationale:** Session control requires actual invalidation and prevents unauthorized session disruption.

**Verification:** Verify terminated tokens are no longer usable, own-session management enforces re-authentication and permissions, and sessions outside the selected scope are not invalidated.

### Upload constraints

**Reference:** v5.0.0-5.2.1, v5.0.0-5.2.2

**Requirement:** Where files are accepted, the application MUST enforce size bounds compatible with safe processing, accept only expected extensions, and validate correspondence between actual content and expected file type.

**Rationale:** Unsafe file acceptance can bypass resource limits or disrupt normal processing.

**Verification:** Verify valid in-scope files are accepted and oversized or mismatched files are rejected without unsafe processing or unintended persistence.

### Storage paths

**Reference:** v5.0.0-5.3.2

**Requirement:** The application MUST construct file-operation paths using internally generated or trusted identifiers, or strictly validate and sanitize necessary user-supplied path-related metadata, so a file operation cannot escape its authorized storage scope.

**Rationale:** User-controlled paths can target unintended storage locations or files.

**Verification:** Verify that legitimate file operations work and that user-supplied filenames or path metadata cannot cause access to or alteration of filesystem storage outside the permitted scope.
