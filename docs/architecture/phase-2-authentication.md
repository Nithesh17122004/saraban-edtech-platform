# Phase 2 — Authentication and institution membership

## Delivered in this milestone

- Custom Django user model using unique email addresses as the login identifier.
- Django password hashing and configured password validators.
- Institution registration creates the institution, first institution administrator and membership in one database transaction.
- Bearer-token login, logout and current-user profile endpoints.
- Membership roles: institution administrator, teacher, student and parent.
- Tenant context is selected with the `X-Institution-Slug` request header and accepted only when the authenticated user has an active membership in that active institution.
- An institution-context endpoint demonstrates the membership guard.
- Django admin support for users, institutions and memberships.
- Backend tests cover registration, password hashing, login, profile access and tenant membership denial.
- CI now provisions PostgreSQL, checks migration consistency, applies migrations and runs the account tests.

## API endpoints

| Method | Endpoint | Authentication |
|---|---|---|
| POST | `/api/auth/register-institution/` | Public (initial onboarding) |
| POST | `/api/auth/login/` | Public |
| POST | `/api/auth/logout/` | Bearer token |
| GET | `/api/auth/me/` | Bearer token |
| GET | `/api/auth/institution-context/` | Bearer token + active institution membership |

For institution-scoped calls, send both headers:

```http
Authorization: Bearer <token>
X-Institution-Slug: <institution-slug>
```

The backend checks the authenticated user's membership. A client-provided slug alone never grants access.

## Important production work still required

This milestone is a development foundation, not a production security certification. Before a real institution is onboarded, add verified email ownership, institution approval or invitation controls, account recovery, stronger token lifecycle/expiry and revocation, audit events, security monitoring, HTTPS-only deployment settings, and penetration/security testing. Do not expose unrestricted public registration in production without abuse controls.

## Verification

Phase 2 is complete only after the GitHub Actions backend job confirms migration consistency, migrations, Django checks and all account tests, and both frontend builds pass. Final local end-to-end testing remains scheduled for the end of the overall project as requested.
