# Saffron Table — Restaurant Management System

Python Batch 10, Module 31. A Django REST Framework backend with a React / React Router frontend for customer ordering and restaurant operations.

**Verified:** 20 API tests pass; Django system checks and migration consistency pass; React production build passes. **Submission still needs:** genuine UI screenshots and a recorded short demonstration. The authoring environment's preview relay was unavailable, so browser/visual testing could not be performed. The walkthrough below is a script for recording, not a recording.

**Public source repository:** [https://github.com/FahadAhammed19/restaurant-management-system](https://github.com/FahadAhammed19/restaurant-management-system)

## Included features

- Customer registration, hashed passwords, token login/logout and profile updates.
- Manager-only category/menu/table/customer management; customer accounts cannot promote themselves.
- Menu search, categories, food detail pages, image upload (up to 5 MB) and availability control.
- Server-persisted carts, quantity editing/removal and backend-calculated prices.
- Atomic checkout, original item price/name snapshots, duplicate-submit protection, table claim/release.
- Private customer order history and bills; manager-wide order view.
- Pending → Confirmed → Preparing → Ready → Completed, or cancellation before completion.
- Cash, card and mobile banking selection; simulated manager-recorded payment. No card/bank data is collected.
- Dashboard totals, recent orders, status counts and daily sales. Sales only include paid completed orders.
- Responsive React interface, reusable UI components, loading/error states and guarded routes.
- Local SVG food illustrations (included, no image download required); managers can upload actual food photos.

## Requirements

Python **3.12+**, Node.js **22+** and npm. Exact tested Python versions are in `backend/requirements.txt`; npm dependencies are locked in `frontend/package-lock.json`. SQLite is used locally. You do not need a paid API key or payment account.

## Run locally

Extract the ZIP. Open a terminal inside `restaurant-management`.

### 1. Backend

```sh
python -m venv .venv
```

Activate the virtual environment:

```powershell
# Windows PowerShell
.\.venv\Scripts\Activate.ps1
```

```sh
# macOS / Linux
source .venv/bin/activate
```

Then:

```sh
python -m pip install -r backend/requirements.txt
python backend/manage.py migrate
python backend/manage.py seed_menu
python backend/manage.py createsuperuser
python backend/manage.py runserver
```

Choose your own manager username and password at the prompt. No credentials are supplied or committed. `seed_menu` adds eight fictional dishes and eight tables, and is safe to run again. It does not create accounts or modify existing dishes. The server runs at `http://127.0.0.1:8000`.

### 2. React (second terminal)

```sh
cd frontend
npm ci
npm run dev
```

Open the exact localhost URL Vite prints (normally `http://localhost:5173`). The frontend proxies `/api` and `/media` to Django. Keep both terminals running. Register a customer from the app, or sign in using the manager account created above.

If port 8000 changes, update `frontend/vite.config.js` to match it. No CORS changes are needed for this local proxy setup. Tokens are stored in the browser tab's session storage; logout revokes the server token. Use HTTPS for any real hosted deployment.

### 3. Verification

From the project root with the Python environment active:

```sh
python backend/manage.py check
python backend/manage.py makemigrations --check --dry-run
python backend/manage.py test restaurant
cd frontend
npm run build
```

The 20 tests cover authentication, privilege escalation prevention, protected endpoints, cart isolation, invalid quantities, unavailable food, checkout replay, server prices, historical price preservation, table conflicts/release, rollback, order privacy, status transitions, payment permissions, cancelled sales, manager CRUD validation, account disabling and image upload.

## Roles and business rules

A Django user with `is_staff=True` is a restaurant manager; new registrations are always customers. The Django admin can grant manager status to a user. Managers use `/manage` for all operational screens; Django admin exposes menu records only, so order changes follow the REST workflow.

A customer orders from their persisted cart; the server ignores submitted price/total fields. Checkout requires a UUID `checkout_key`. Retrying the same key returns the original order, even if the cart has been emptied. Food availability is checked again at checkout. Table selection is optional (pickup); a table must be available and becomes occupied. It becomes available when its order completes or is cancelled. Active tables cannot be manually edited.

All orders begin with pending payment. Only a manager records a simulated payment. Completion requires payment. Paid orders cannot be cancelled because this project does not implement refunds. A cancelled order cannot be paid, restored or counted as a sale. The frontend refreshes order status every 30 seconds and provides manual refresh.

SQLite serializes writes; checkout returns a retry message on write contention. This is a coursework demo, not a production payment/POS system. Load/concurrency testing and production deployment hardening remain outside the verified scope.

## API reference

Send `Authorization: Token YOUR_TOKEN` for protected endpoints. Tokens come from register/login and must never be committed.

| Methods | Endpoint | Access / purpose |
|---|---|---|
| POST | `/api/register/` | Public; customer account |
| POST | `/api/login/` | Public; returns token/user |
| POST | `/api/logout/` | Authenticated; revokes token |
| GET, PATCH | `/api/profile/` | Own profile |
| GET | `/api/categories/`, `/api/categories/:id/` | Public categories |
| POST, PUT, PATCH, DELETE | `/api/categories/[:id/]` | Manager CRUD |
| GET | `/api/foods/`, `/api/foods/:id/` | Available foods publicly; manager sees all |
| POST, PUT, PATCH, DELETE | `/api/foods/[:id/]` | Manager; multipart upload supported |
| GET | `/api/tables/`, `/api/tables/:id/` | Authenticated |
| POST, PUT, PATCH, DELETE | `/api/tables/[:id/]` | Manager CRUD |
| GET, POST, DELETE | `/api/cart/` | Customer; POST sets a food's quantity |
| DELETE | `/api/cart/:id/` | Remove own cart item |
| GET, POST | `/api/orders/` | Own orders/place order; manager GET all |
| GET | `/api/orders/:id/`, `/api/orders/:id/bill/` | Owner or manager |
| PATCH | `/api/orders/:id/status/` | Manager state transition |
| GET, PATCH | `/api/customers/[:id/]` | Manager list/edit/disable; no password exposure |
| GET | `/api/payments/`, `/api/payments/:id/` | Manager |
| POST | `/api/payments/:id/pay/` | Manager simulated payment |
| GET | `/api/dashboard/` | Manager totals/report |

Menu supports `?q=rice&category=1`. Money values are decimal strings. Typical cart body: `{"food":1,"quantity":2}`. Checkout body: `{"checkout_key":"UUID_FROM_CLIENT","payment_method":"cash","table":null,"notes":""}`. Status update body: `{"status":"confirmed"}`.

## Submission and demonstration

See `docs/DEMONSTRATION.md` for a five-minute recording outline and `docs/SUBMISSION.md` for the requirement map. Add genuine captures to `screenshots/` after running the app. Do not submit with only the placeholder checklist.

The public repository contains both `backend/` and `frontend/` at its root. Never upload `.env`, tokens, user databases, `node_modules`, virtual environments, or account credentials. A `source-history.bundle` is included in the release ZIP to preserve the local development history if using Git. Public source access was verified by cloning the GitHub repository without authentication.

## Project structure

```text
backend/config/                 Django settings and root URLs
backend/restaurant/             Models, serializers, API views, service, tests
backend/restaurant/migrations/  Tracked database migrations
frontend/src/                   React components, routing, API client and CSS
frontend/public/food/            Original SVG food illustrations
frontend/package-lock.json      Reproducible JavaScript dependency versions
docs/                           Requirements, demo outline, verification notes
screenshots/                    Genuine screenshots pending
```

## Configuration / hosting notes

Django reads `DJANGO_SECRET_KEY`, `DJANGO_DEBUG` and `DJANGO_ALLOWED_HOSTS` directly from the environment (no automatic `.env` loader). Local development generates an ephemeral secret when none is supplied. Set a stable random secret for hosted use. Deploying this full stack requires a Python-capable backend host, persistent database/media, HTTPS and a React static host or reverse proxy. Sites/Netlify static hosting alone cannot run the Django backend. This deliverable does not include a live deployment.
