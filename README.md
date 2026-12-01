# Kamfwa's cake wave

A mobile-first cake inspiration catalogue with a baker-friendly admin area and WhatsApp enquiries. The sample catalogue is seeded automatically on the first run; the illustrated cakes are original local demo artwork, not photographs of products for sale.

## Run locally

1. Install Python 3.10 or newer.
2. Create and activate a virtual environment, then install the packages:

   ```sh
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

3. Copy `.env.example` to `.env`. Set a private `SECRET_KEY`, `ADMIN_USERNAME`, and `ADMIN_PASSWORD` before using the admin area. The initial development defaults are `admin` / `ChangeMe123!` when environment values are absent.
4. Start the site:

   ```sh
   python app.py
   ```

5. Visit `http://127.0.0.1:5000`. Sign in at `/admin` with the credentials configured in `.env`.

The first launch creates `instance/cakes.db`, eight cake occasions, the starter settings, and twelve sample inspirations. Uploaded photos are resized and converted to WebP in `uploads/`.

## Baker’s corner

- `/admin`: sign in to the private dashboard.
- Add or edit a cake, upload a photo, set its price and occasion, and choose whether it is visible or featured.
- Hide cakes to archive them; hidden entries remain editable and can be shown again.
- `/admin/categories`: add occasions. An occasion can be removed after its cakes are moved to another group.
- `/admin/settings`: update the business and baker details, WhatsApp number, contact details, homepage copy, currency, and order policies.
- Sign out using the button in the dashboard.

The starter admin credentials are only for local setup. Change them in `.env` before deployment and use a long random `SECRET_KEY`. Because the app reads the admin account on first database initialization, changing `ADMIN_PASSWORD` after the first run does not change an existing account; reset the password hash in the database or contact your deployer if you need to recover access.

## Customer ordering

The catalogue lives at `/cakes`; each public cake has a readable `/cakes/<name>` URL. The WhatsApp message includes the inspiration name, displayed price, absolute cake page URL, and a request to discuss customisation and availability. Set the WhatsApp number in Business details using a local Zambian number such as `0777041165` or its international form, such as `260777041165`. Local numbers are converted automatically for WhatsApp links.

Displayed cakes are inspirations. Customers confirm flavour, size, date, availability, final price, and collection/delivery details with the baker. The 24-hour advance-order reminder is displayed prominently. The site does not take payments.

## Database and deployment

The runnable application uses a relational SQLite database by default so a small bakery can get started without provisioning a database server. The schema is in `database/schema.sql`; `app.py` initializes it automatically. For a production host, use a persistent disk for `instance/` and `uploads/`, configure environment variables, serve the app behind a WSGI server such as Gunicorn and an HTTPS reverse proxy, set `COOKIE_SECURE=true`, and back up both the database and image folder. Example command after installing Gunicorn: `gunicorn app:app`.

SQLite is a deliberate first-deployment choice here; the Python data layer currently uses SQLite-specific SQL and does not yet accept a MySQL connection URL. A MySQL deployment requires adapting that layer and applying a MySQL migration before changing database infrastructure. Never point this app at a transient filesystem if cake photos and edits must persist across restarts.

## Public routes and basic SEO

- `/`, `/cakes`, `/cakes/<slug>`
- `/api/cakes`, `/api/cakes/<slug>`, `/api/categories`, `/api/settings`
- `/sitemap.xml`, `/robots.txt`

Admin mutations are protected by a hashed-password session, authentication checks, CSRF tokens, parameterized database queries, upload size/format checks, and image decoding/re-encoding. The app has no customer account or online-payment flow.
