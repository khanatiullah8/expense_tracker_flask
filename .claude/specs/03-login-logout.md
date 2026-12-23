# Spec: Login and Logout

## Overview

Implement session-based login and logout for Spendly so a registered user can authenticate with their email and password, stay signed in across requests, and sign out again. This is Step 3 of the roadmap: it builds on the Step 1 data layer and the Step 2 registration flow, and it provides the authentication foundation that the profile page and all expense routes depend on. The app already renders a login form at `GET /login` and has a `GET /logout` placeholder; this step makes both functional using Flask's signed cookie `session`, werkzeug's `check_password_hash`, and the existing `get_user_by_email()` database helper.

## Depends on

- Step 1 — Database Setup (`database/db.py` with `get_db()`, `init_db()`, `seed_db()`, and the `users` table)
- Step 2 — Registration (working `POST /register` that stores users with werkzeug-hashed passwords, and `get_user_by_email(email)` in `database/db.py`)
- Existing `GET /login` route, `templates/login.html` form, and `templates/base.html` layout

## Routes

- `GET /login` — render the login form; if the visitor is already signed in (`session` has `user_id`), redirect to `url_for("landing")` — public
- `POST /login` — read `email` and `password`, look up the user by email, verify the password with `check_password_hash`, start the session on success, and redirect to `url_for("landing")`; on failure re-render `login.html` with a generic error — public
- `GET /logout` — clear the session, flash a confirmation message, and redirect to `url_for("landing")` — public/idempotent (safe to call when not signed in; the existing placeholder route keeps its `GET` method)

## Database changes

No database changes.

Verified against `database/db.py`: the `users` table already has `id`, `name`, `email` (`UNIQUE`), `password_hash`, and `created_at`. The existing `get_user_by_email(email)` helper already performs a case-insensitive, parameterized `SELECT` and returns the user row including `password_hash`, which is everything login needs. Do not add new tables, columns, or SQL inside `app.py`; reuse `get_user_by_email()` from `database/db.py`.

## Templates

- **Create:** None
- **Modify:** `templates/login.html`
  - Replace the hardcoded form `action="/login"` with `action="{{ url_for('login') }}"`.
  - Preserve the submitted email on error with `value="{{ email or '' }}"`; never echo the password.
  - Keep the existing `auth-error` block and ensure it displays the error passed from the route.
  - Keep the existing "Create one free" link using `url_for('register')`.
- **Modify:** `templates/base.html`
  - Render flashed messages once in the main content area using `get_flashed_messages(with_categories=true)` with category-based CSS classes (for example `flash-success` / `flash-error`).
  - Make the navbar session-aware: when `session.get('user_id')` is set, show a Profile link (`url_for('profile')`) and a Log out link (`url_for('logout')`); otherwise show the existing Sign in (`url_for('login')`) and Get started (`url_for('register')`) links.
  - Replace the hardcoded footer `/terms` link with `url_for('terms')` while editing this template.
- **Modify:** `static/css/style.css`
  - Add `.flash` / `.flash-success` / `.flash-error` styles (and any wrapper needed) using existing CSS variables such as `--accent-light`, `--accent`, `--danger-light`, and `--danger`; do not hardcode hex values.
  - Do not add inline `<style>` tags or create a separate page stylesheet for these global navbar/flash styles.

## Files to change

- `app.py`
  - Import `session` and `flash` from `flask`, and `check_password_hash` from `werkzeug.security` (alongside the existing `generate_password_hash`).
  - Configure the Flask signing secret at startup from an environment variable with a development fallback, e.g. `app.secret_key = os.environ.get("SECRET_KEY", "spendly-dev-secret-change-me")`.
  - Update `login()` to accept `GET` and `POST`; redirect already-authenticated visitors to `url_for("landing")`.
  - Update `logout()` to clear the session and redirect to `url_for("landing")` instead of returning the placeholder string.
- `templates/login.html` — `url_for` form action, email repopulation, error display.
- `templates/base.html` — flash message rendering, session-aware navbar, `url_for('terms')` footer link.
- `static/css/style.css` — flash message styles using CSS variables.

## Files to create

- None

## New dependencies

No new dependencies.

Flask's built-in `session` and `flash` are already part of the installed `flask==3.1.3`, and `werkzeug.security.check_password_hash` is already part of the installed `werkzeug==3.1.6`. Do not modify `requirements.txt`.

## Rules for implementation

- No SQLAlchemy or ORMs
- Parameterised queries only — never f-strings or string formatting in SQL
- Passwords hashed with werkzeug (`generate_password_hash` / `check_password_hash`); never store, log, or echo plaintext passwords
- Use CSS variables — never hardcode hex values
- All templates extend `base.html`
- New routes belong in `app.py` only; no blueprints
- DB logic belongs in `database/db.py` only; routes must not contain SQL
- Use `url_for()` for all internal links, redirects, and form actions; never hardcode URLs
- Use `abort()` for HTTP errors, not bare error-string returns
- Do not add new pip packages; keep `requirements.txt` as-is
- Do not change the port (5001) and do not implement any other stub route (`/profile`, expense routes)
- Set `app.secret_key` from the `SECRET_KEY` environment variable with a development fallback so `python app.py` works out of the box; never commit a production secret
- On login success, call `session.clear()` before storing the user id to prevent session fixation, then store only `session["user_id"]` and `session["user_name"]` — never store the password or `password_hash` in the session
- On login failure, show the same generic message (`"Invalid email or password."`) for missing fields, unknown email, and wrong password so the app does not reveal which emails exist
- On logout, clear the entire session (`session.clear()`), flash `"You have been logged out."` with the `success` category, and redirect to `url_for("landing")`
- On login success, flash a welcome message such as `"Welcome back, <name>!"` with the `success` category and redirect to `url_for("landing")`
- Never pass `password_hash` to templates and never print it in responses
- Preserve the submitted (trimmed) email in the login form after a failed attempt, and never echo the password
- Keep the seeded demo account working (`demo@spendly.com` / `demo123`) so the feature is testable immediately

### Expected behavior details

- Successful login: `POST /login` with `email=demo@spendly.com`, `password=demo123` returns `302` with `Location` ending in `/`, sets a signed Flask session cookie containing `user_id` and `user_name`, and the landing page then renders the authenticated navbar.
- Email matching is case-insensitive (handled by `get_user_by_email()`), so `DEMO@SPENDLY.COM` with the correct password also signs in.
- Failed login: `POST /login` with an unknown email, a wrong password, or missing fields re-renders `login.html` with the generic `"Invalid email or password."` error and sets no `user_id` in the session. HTTP status is `200`, matching the existing registration error pattern.
- Already signed-in visitor requesting `GET /login` or `POST /login` is redirected to `url_for("landing")`.
- `GET /logout` clears the session even when the visitor is not signed in, flashes the logout message once, and redirects to `url_for("landing")`; refreshing the landing page does not repeat the flash message.
- After logout, the navbar shows the guest links again.

## Definition of done

- [ ] `python app.py` starts without errors on port 5001 and `GET /login` returns `200` with a form whose `action` resolves to `/login` through `url_for('login')`.
- [ ] Submitting `demo@spendly.com` / `demo123` via `POST /login` returns a `302` redirect to `/`, and following it lands on the landing page in the signed-in state.
- [ ] After that login, the navbar shows Profile and Log out links (using `url_for('profile')` and `url_for('logout')`) and hides the Sign in and Get started links.
- [ ] The session cookie is signed and contains only `user_id` and `user_name`; neither the plaintext password nor `password_hash` appears in the session or in any response body.
- [ ] Logging in with `DEMO@SPENDLY.COM` and the correct password succeeds (case-insensitive email lookup).
- [ ] Logging in with an unknown email, a wrong password, or blank email/password re-renders `login.html` with the same generic `"Invalid email or password."` message and does not sign the user in.
- [ ] After a failed login, the email field is repopulated with the submitted email and the password field is empty.
- [ ] The plaintext password is never echoed in the HTML of any response.
- [ ] A signed-in visitor requesting `GET /login` is redirected to `/`.
- [ ] Visiting `/logout` while signed in clears the session, flashes `"You have been logged out."` once on the landing page, redirects to `/`, and the navbar returns to the guest links.
- [ ] Visiting `/logout` while signed out redirects to `/` without an error.
- [ ] A successful login flashes a welcome message that appears on the landing page and disappears on refresh.
- [ ] Flash messages are rendered by `base.html` and styled in `static/css/style.css` using CSS variables only (no hardcoded hex values, no inline `<style>`).
- [ ] Existing stub routes `/profile`, `/expenses/add`, `/expenses/<id>/edit`, and `/expenses/<id>/delete` are unchanged and still return their placeholder text.
- [ ] All SQL remains parameterized and lives only in `database/db.py`; `app.py` performs no inline SQL.
- [ ] `requirements.txt` is unchanged and no new packages are installed.
