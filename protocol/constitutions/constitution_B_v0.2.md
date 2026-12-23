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

The application MUST protect access to functions and data according to applicable permissions. Access MUST NOT exceed authorized boundaries. Appropriate access control protects information and operations from unauthorized use. Verify intended access works and unauthorized access is prevented.

The application MUST protect the integrity of attributes when processing changes and prevent unintended updates. Improper attribute updates can compromise application data. Verify intended updates work and unintended changes are prevented.

Where password authentication is used, the application MUST protect password authentication against abuse. Authentication abuse can undermine account protection and legitimate use. Verify that password authentication works for legitimate users and abusive attempts are appropriately constrained.

The application MUST manage session credentials securely throughout their use. It MUST maintain appropriate session protection when authentication takes place or is repeated. Appropriate session handling protects authenticated activity. Verify that legitimate sessions work and inappropriate session use is prevented.

The application MUST support appropriate termination of sessions. Where session management is in scope, users MUST be able to manage sessions according to their permissions. Appropriate session termination and management protect account activity. Verify that intended termination and session management work and inappropriate session management is prevented.

Where files are accepted, the application MUST handle file acceptance safely and according to applicable constraints. Unsafe file acceptance can compromise normal application operation. Verify that appropriate files are accepted and inappropriate files are handled safely.

The application MUST handle file paths and storage operations safely. Improper file operations can compromise stored data. Verify intended file operations work and improper operations do not compromise storage.
