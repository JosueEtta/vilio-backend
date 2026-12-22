# Tigris Data Storage

This guide describes the setup and local testing approach for Vilio's private PDF and EPUB storage using [Tigris Data](https://www.tigrisdata.com/) and its S3-compatible API.

## Purpose

Tigris stores book and edition files. The Vilio backend validates uploads, stores object keys and file metadata, and authorizes file retrieval.

- Supported formats: PDF and EPUB.
- Objects must remain private.
- Do not configure public-read ACLs or expose permanent public object URLs.
- File access must go through authorized backend endpoints.
- Uploading to Tigris is separate from the DRM encryption and protected-delivery workflow.

## Prerequisites

1. A Tigris account.
2. A private bucket for Vilio files.
3. An access key and secret key with access to that bucket.
4. The project's S3 integration dependencies, `django-storages` and `boto3`.

Keep public access disabled for the bucket.

## Environment setup

Create your local environment file if necessary:

```bash
cp .env.example .env
```

Add your actual Tigris values to `.env`:

```env
TIGRIS_ACCESS_KEY_ID=your_actual_access_key
TIGRIS_SECRET_ACCESS_KEY=your_actual_secret_key
TIGRIS_ENDPOINT_URL=https://t3.storage.dev
TIGRIS_REGION=auto
TIGRIS_BUCKET_NAME=your_private_bucket_name
```

Replace the placeholders with the values for your account and bucket. Use the endpoint and region specified for your Tigris setup.

**Never commit `.env`, access keys, secret keys, or production credentials.** Keep placeholders only in `.env.example`. In production, configure these values using the hosting platform's environment variables or secret manager.

## Local development without Tigris credentials

Ordinary local development and automated tests should not require a live Tigris account.

- Mock S3-compatible storage in upload and storage tests.
- Use fake credentials only if the storage client requires values to initialize.
- Tests must not make network requests to a real bucket.
- Keep tests isolated from production data and objects.
- Developers working on unrelated features should not need Tigris credentials unless they invoke a live storage operation.

Run project checks from the directory containing `manage.py`:

```bash
python manage.py check
python manage.py test
```

Storage integration tests should use the project's mocked storage configuration. Do not point automated tests at a production bucket.

## Security and implementation requirements

1. **Private objects:** Never set public-read ACLs or expose public object URLs.
2. **Authorization:** Check authentication and the relevant book/edition access rules before serving a file.
3. **Validation:** Accept only valid PDF and EPUB files. Check extension, MIME type, and file contents; reject empty or malformed files.
4. **Size limits:** Enforce the configured upload size limit.
5. **Object keys:** Generate unique, non-guessable keys. Do not include names, email addresses, or other private user data.
6. **Database consistency:** Persist file metadata and storage keys only after a successful upload. A failed upload must not create a misleading successful or published record.
7. **Cleanup:** Handle failed or incomplete uploads and remove objects created by an operation that cannot be completed.
8. **Safe errors:** Do not expose credentials or sensitive internal storage responses to API clients.
9. **Secrets:** Load credentials and endpoint configuration from environment variables, never source code.

## VIL-010 verification checklist

| # | Test | Expected result |
|---|---|---|
| 1 | Upload a valid PDF | Private object and metadata record are created. |
| 2 | Upload a valid EPUB | Private object and metadata record are created. |
| 3 | Upload unsupported extension or MIME type | Request is rejected. |
| 4 | Upload invalid or empty file | Request is rejected. |
| 5 | Upload without authentication | Request is rejected. |
| 6 | Simulate storage failure | Safe error; no false success or orphan database record. |
| 7 | Attempt unauthenticated direct object access | Access is denied; object is not public. |

## Scope note

This README documents configuration, security expectations, and local testing. It does not claim that the upload endpoints, model integration, validation, cleanup, or tests are already implemented. Those must be completed and verified against the VIL-010 acceptance criteria.
