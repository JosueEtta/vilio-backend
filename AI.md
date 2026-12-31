# AI Project Guide — Vilio Backend

This file provides working instructions for AI coding assistants and contributors working in this repository. Read it before inspecting, planning, or changing code.

## 1. Project overview

Vilio is an Africa-focused digital book platform. This repository contains the backend API used by the Android-first Flutter application and the planned web application.

The backend uses:

- Python
- Django
- Django REST Framework (DRF)
- PostgreSQL
- drf-spectacular for OpenAPI documentation

The main Django business apps are:

| App | Responsibility |
|---|---|
| `users` | User accounts, authentication, and account-related operations |
| `books` | Books, editions, categories, and book-related operations |
| `payments` | Orders, payment attempts, and payment-related operations |
| `drm` | Digital rights management and protected book access |
| `notifications` | User notifications and notification-related operations |
| `common` | Shared backend utilities and infrastructure; not a business domain app |
| `config` | Django project configuration, settings, and URL routing |

Do not reorganize these apps or create additional apps without a task or explicit approval.

## 2. Source of truth and decision precedence

Before implementing a feature, inspect the relevant issue and the project documentation already present in the repository.

Use this order when resolving requirements:

1. The user's latest explicit decision or clarification.
2. Approved Vilio requirements, API, and database design documents.
3. The acceptance criteria of the GitHub issue being implemented.
4. Existing code and established project conventions.
5. General framework or industry conventions.

If two authoritative sources conflict, do not silently choose one. Explain the conflict and ask for a decision before implementing the disputed behavior.

Do not invent requirements, database fields, status values, endpoints, permission rules, or business workflows. If a required detail is not documented, identify the gap.

A GitHub issue defines the scope of the current task. Do not bundle unrelated improvements into its implementation.

## 3. Important product and domain rules

The following are established Vilio decisions. Preserve them unless the user explicitly changes them or an approved source document supersedes them.

### Accounts and roles

- The product has reader, author, and admin capabilities.
- A reader can also become an author; author capability is not a separate mutually exclusive account identity.
- The custom user model uses the `is_author` capability for author access.
- Django's `is_superuser` represents administrative access.
- User accounts use soft deletion where specified by the approved design.
- First and last names are editable; email addresses are not changeable under the current product decision.
- Do not reintroduce the rejected `user_profile`, `author_identity`, or `social_account` model design.

### Books, editions, and ownership

- A book has one author.
- A publishable edition uses one supported content format: PDF or EPUB.
- Required book metadata, a valid category, and a supported format must be present before publication.
- Soft-deleting a book must not remove a purchaser's legitimate access.
- Deleting or deactivating an author must not delete their books, purchaser entitlements, or relevant history.
- Edition pricing defaults to zero where the approved design specifies it.
- Preserve price history when edition prices change.
- Do not add the rejected `version_ownership.acquisition_type` field.

### Payments

- The payment provider selected for Vilio is Flutterwave.
- A failed or retried checkout reuses the order token according to the approved idempotency design; a retry creates a new payment attempt.
- The payment timeout decision is six minutes.
- The platform deduction is 10%, with the remaining author share handled through the approved payout flow.
- Do not invent payment states, verification shortcuts, or payout behavior. Follow the approved payment design and issue acceptance criteria.

### DRM and protected files

- Vilio uses a custom DRM design; do not substitute Readium LCP.
- PDF and EPUB protection uses AES-256 as specified by the approved design.
- One encryption key is associated with a published edition and shared across its supported formats.
- Android Keystore is part of the client-side key-protection design.
- The device limit is five devices per account.
- Offline access is intended to be indefinite under the approved entitlement rules.
- OpenBao is planned for master-key wrapping.
- Treat DRM, key management, device registration, and file delivery as security-sensitive. Never weaken them to make a test pass.

## 4. API conventions

### Response envelope

Follow the established response envelope:

- The top-level object contains `status` and `result`.
- Successful responses use `status: "success"`; each result item contains a human-readable `message` and `data`.
- Failed responses use `status: "failure"`; each error result item contains a human-readable `message`, a stable machine-readable `code`, and `details` when applicable.

Use the shared response and exception-handling utilities where appropriate. Do not create a different response envelope for an individual app.

Clients must be able to rely on stable error codes. Do not make client behavior depend on message wording.

### Error codes

Reuse the existing shared error-code definitions. Relevant established codes include:

- `AUTHENTICATION_REQUIRED`
- `INVALID_CREDENTIALS`
- `ACCOUNT_NOT_VERIFIED`
- `ACCOUNT_INACTIVE`
- `PERMISSION_DENIED`
- `RESOURCE_NOT_FOUND`
- `DUPLICATE_RESOURCE`
- `INVALID_STATE_TRANSITION`
- `OWNERSHIP_REQUIRED`
- `EDITION_UNAVAILABLE`
- `DEVICE_LIMIT_REACHED`
- `DEVICE_NOT_REGISTERED`
- `PAYMENT_PENDING`
- `PAYMENT_VERIFICATION_FAILED`
- `IDEMPOTENCY_CONFLICT`
- `FILE_PROTECTION_FAILED`
- `UNSUPPORTED_FILE_FORMAT`
- `RATE_LIMITED`
- `INTERNAL_ERROR`

Before adding a code, check whether an existing code already represents the condition. Add or change shared codes only when justified by the requirements.

### Pagination

The current shared pagination decision is:

- Default page size: 25.
- Maximum page size: 25.
- Keep the configured page-size value in the existing shared configuration point (`common/pagination.py`).

Do not independently introduce different page-size limits in individual list endpoints unless explicitly required.

### API versioning

Do not introduce, remove, or change API versioning as part of an unrelated feature. Follow the routing convention already established in the repository and the approved API design. If an issue or document does not make the intended versioning clear, raise the question before changing routes.

### OpenAPI

Use drf-spectacular conventions already established in the project. Document implemented endpoints, request parameters, authentication requirements, success responses, and error responses. Do not claim that an endpoint or authentication mechanism is implemented merely because a dependency is installed.

## 5. Code organization and service layer

Follow the existing app structure and inspect neighboring code before creating files.

- Keep HTTP concerns in views/viewsets, serializers, URL configuration, and permission classes.
- Keep database structure and model-level invariants in models and migrations where appropriate.
- Put reusable business workflows in a service module when the workflow needs to be shared, is substantial, or should be tested independently of HTTP.
- A service should not be created automatically for every model or endpoint. Simple operations do not need an unnecessary abstraction.
- Do not put business rules directly into views when they need to be reused by multiple entry points.
- Do not create a `services` directory merely to satisfy a naming convention. First establish that the issue requires business logic that belongs there, then follow the app's existing conventions.

Prefer small, focused changes that fit the repository's current architecture. Avoid premature abstractions and unrelated refactoring.

## 6. Security and configuration

- Never commit secrets, credentials, private keys, tokens, or a real `.env` file.
- Keep `.env.example` limited to variable names and safe placeholder values.
- Read configuration from the project's established environment configuration.
- Validate and authorize requests on the server; never rely only on Flutter or web-client checks.
- Enforce ownership and role permissions at the API boundary and in the relevant business workflow.
- Use Django ORM parameterization; do not build SQL by concatenating untrusted input.
- Do not expose protected file locations, encryption keys, payment secrets, or internal exception details to clients.
- Do not log passwords, access tokens, payment credentials, or DRM key material.
- Do not disable security controls, permission checks, or validation to make tests pass.
- Add tests for authorization and ownership boundaries when implementing protected operations.

## 7. Database and migrations

- Inspect the existing models and migrations before changing database structure.
- Follow the approved database design; do not add speculative fields or relationships.
- Prefer explicit constraints and indexes when required by the approved design.
- Make migrations intentional and review their operations before committing.
- Do not edit an already-applied migration to change history. Create a new migration instead.
- Consider existing records and data integrity when changing constraints or deletion behavior.
- Do not use destructive cascade behavior where it would violate purchaser access, ownership history, or the approved soft-delete rules.

## 8. Tests and verification

For every issue:

1. Read the issue and identify each acceptance criterion.
2. Inspect the relevant implementation and existing tests.
3. Add or update tests for the behavior being introduced.
4. Include permission, validation, failure, and boundary cases where relevant.
5. Run the narrow relevant tests first, then broader checks when practical.
6. Report the exact commands run and their actual outcomes.

Common project checks include:

```bash
python manage.py check
python manage.py test
```

Use the repository's actual test layout and CI workflow; do not assume these are the only required checks.

Never claim tests passed, migrations succeeded, or a feature works unless the command output or CI result confirms it. If a check was not run, say so clearly. Do not hide warnings or failures.

## 9. GitHub issue and pull-request workflow

- Work on the branch associated with the current issue; do not make unrelated changes on another feature branch.
- Follow the repository's existing branch naming convention. Existing examples use names such as `feature/VIL-007-category-management`.
- Keep commits focused and use clear commit messages.
- A pull request should state the issue being addressed, summarize the changes, list verification performed, and identify known limitations.
- Link the relevant issue and use the appropriate closing keyword only when the issue is genuinely completed by that PR.
- Do not mark a PR ready or claim an issue is complete while required acceptance criteria remain unresolved.
- Do not merge a PR unless the user explicitly asks you to do so.
- Never claim to have pushed code, opened a PR, or changed GitHub state without confirmation from the relevant tool or GitHub.

## 10. Working with the user

- Explain plans in clear, simple language before making substantial or architecture-changing edits.
- Ask one focused question when a missing decision blocks correct implementation.
- Do not ask the user to repeat information already present in the approved project documentation or current issue.
- Make the smallest change that correctly satisfies the task.
- Do not silently change approved product behavior or expand issue scope.
- When reporting work, distinguish clearly between what was inspected, changed, tested, and not yet verified.

## 11. Final checklist

Before considering a task complete, verify:

- [ ] The implementation matches the issue's acceptance criteria.
- [ ] The implementation respects approved Vilio requirements and database design.
- [ ] Existing API response and error conventions are preserved.
- [ ] Permissions, ownership, and security rules are enforced.
- [ ] Migrations are correct and non-destructive.
- [ ] Relevant tests and checks were run, with results reported accurately.
- [ ] OpenAPI documentation is updated when applicable.
- [ ] No secrets or unrelated files were added.
- [ ] Remaining limitations are documented honestly.
