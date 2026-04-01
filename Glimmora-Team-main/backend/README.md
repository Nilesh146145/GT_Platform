# Glimmora FastAPI Auth Backend

This backend is the new live auth service for:

- manual contributor registration
- manual enterprise registration
- required MFA activation before first access
- password login with MFA challenge
- future Google and Microsoft OAuth with MFA gating

## Current status

Implemented in this first slice:

- FastAPI service scaffold
- PostgreSQL/SQLAlchemy auth models
- security helpers for passwords, JWTs, encryption, TOTP, recovery code generation
- manual contributor registration endpoint
- manual enterprise registration endpoint
- password login endpoint that branches into MFA
- MFA setup verification endpoint
- MFA login challenge verification endpoint

## Quick start

1. Create a Python virtual environment.
2. Install dependencies:

```bash
pip install -e .
```

3. Copy `.env.example` to `.env` and fill in the values.
4. Create the database schema:

```bash
python -m app.db.init_db
```

5. Run the API:

```bash
uvicorn app.main:app --reload
```

## Important note

`init_db` is only a bootstrap helper for now. We should move to Alembic migrations before shipping anything beyond local development.

## Next implementation slices

- add OTP send/verify service for email and SMS
- add OAuth start/callback flows for Google and Microsoft
- add recovery-code login path
- add refresh/logout/session revocation endpoints
- connect the Next.js frontend to these endpoints
