# Spec: Registration

## Overview

Implement user registration for Spendly so a new visitor can create an account with a name, email, and password. This is Step 2 of the roadmap: it builds on the Step 1 data layer (`users` table and `get_db()` helpers) and supplies the accounts that later authentication, profile, and expense features depend on. The `GET /register` page already renders a form, so this step makes it functional by validating input, checking for duplicate emails, hashing passwords with werkzeug, and persisting the new user.

## Depends on

- Step 1 — Database Setup (`database/db.py` with `get_db()`, `init_db()`, `seed_db()` and the `users` table)
- Existing `GET /register` route and `templates/register.html` form

## Routes

- `GET /register` — render the registration form (already exists; keep working) — public
- `POST /register` — validate submitted `name`, `email`, `password`, reject duplicate email, hash the password, create the user, and redirect to the login page — public

## Database changes

No database changes.

Verified against `database/db.py`: the `users` table already has `id INTEGER PRIMARY KEY AUTOINCREMENT`, `name TEXT NOT NULL`, `email TEXT UNIQUE NOT NULL`, `password_hash TEXT NOT NULL`, and `created_at TEXT DEFAULT (datetime('now'))`. No new tables or columns are needed.

New DB helper functions to add in `database/db.py` (so routes contain no inline SQL):

- `get_user_by_email(email)` — returns the matching user row (or `None`) using a parameterized `SELECT`.
- `create_user(name, email, password_hash)` — inserts a user using a parameterized `INSERT` and commits, returning the new user id (or row) and rolling back on error.

## Templates

- **Create:** None
- **Modify:** `templates/register.html`
  - Replace the hardcoded form `action="/register"` with `action="{{ url_for('register') }}"`.
  - Add `minlength="8"` to the password input to match the "Min. 8 characters" placeholder.
  - Preserve the submitted `name` and `email` values in the inputs when re-rendering after a validation or duplicate-email error, while never echoing the password.
  - Keep the existing `auth-error` block; ensure it renders the error message passed from the route.

## Files to change

- `app.py` — import `request`, `redirect`, `url_for` from Flask and the new DB helpers; change `/register` to accept `GET` and `POST`; add validation and error handling.
- `database/db.py` — add `get_user_by_email(email)` and `create_user(name, email, password_hash)` following the existing `get_db()` / `try` / `commit` / `rollback` / `close` pattern.
- `templates/register.html` — use `url_for('register')`, preserve name/email on error, add `minlength` on password.

## Files to create

- None

## New dependencies

No new dependencies.

## Rules for implementation

- No SQLAlchemy or ORMs
- Parameterised queries only — never f-strings or string formatting in SQL
- Passwords hashed with werkzeug (`generate_password_hash` / `check_password_hash`); never store or log plaintext passwords
- Use CSS variables — never hardcode hex values
- All templates extend `base.html`
- New routes belong in `app.py` only; no blueprints
- DB logic belongs in `database/db.py` only; routes must not contain SQL
- Use `url_for()` for all internal links and form actions; never hardcode URLs
- Use `abort()` for HTTP errors, not bare error-string returns
- Do not add new pip packages; `requirements.txt` stays as-is
- Do not change the port (5001) or implement other stub routes
- Enforce `UNIQUE` email handling gracefully (check before insert and handle `sqlite3.IntegrityError`)
- Validation rules: `name` required (trimmed, non-empty), `email` required and basic email format (contains `@` and a dot after it), `password` required with minimum length 8 characters

### Expected behavior details

- On success: insert user with hashed password, redirect to `url_for('login')`.
- On invalid input: re-render `register.html` with a clear error message and HTTP 200 (or 400), preserving name and email.
- On duplicate email: re-render `register.html` with "An account with this email already exists." and do not insert.
- Emails are compared case-insensitively or normalized to lowercase before lookup/insert so duplicates differing only by case are rejected.

## Definition of done

- [ ] `GET /register` still returns 200 and renders the registration form.
- [ ] Submitting the form with valid name, unique email, and password of at least 8 characters creates a row in `users` and redirects to `/login`.
- [ ] The stored `password_hash` is a werkzeug hash and is not equal to the plaintext password.
- [ ] The new user has a `created_at` timestamp populated by the schema default.
- [ ] Submitting an email that already exists (including the seeded `demo@spendly.com`) re-renders the form with a duplicate-email error and inserts no new row.
- [ ] Submitting with a missing/blank name, invalid email, or password shorter than 8 characters re-renders the form with an error and inserts no new row.
- [ ] Name and email values are preserved in the form after an error, and the password field is empty.
- [ ] The form `action` resolves through `url_for('register')` and the "Sign in" link resolves through `url_for('login')`.
- [ ] All SQL statements use `?` placeholders and all DB access goes through `database/db.py` helpers.
- [ ] `pytest` (if tests exist) and `python app.py` start without errors on port 5001.
