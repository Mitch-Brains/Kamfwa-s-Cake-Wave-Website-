import os
import re
import secrets
import sqlite3
from datetime import datetime, timezone
from functools import wraps
from pathlib import Path
from urllib.parse import quote

from flask import (Flask, abort, flash, g, jsonify, redirect, render_template,
                   request, send_from_directory, session, url_for)
from werkzeug.security import check_password_hash, generate_password_hash
from PIL import Image, UnidentifiedImageError
from dotenv import load_dotenv

BASE = Path(__file__).resolve().parent
load_dotenv(BASE / ".env")
app = Flask(__name__)
app.config.update(
    SECRET_KEY=os.environ.get("SECRET_KEY", "local-development-key-change-before-deploy"),
    DATABASE=os.environ.get("DATABASE_PATH", str(BASE / "instance" / "cakes.db")),
    UPLOAD_FOLDER=os.environ.get("UPLOAD_FOLDER", str(BASE / "uploads")),
    MAX_CONTENT_LENGTH=8 * 1024 * 1024,
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.environ.get("COOKIE_SECURE", "false").lower() == "true",
)
ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png", "webp"}


def connect_db():
    db = sqlite3.connect(app.config["DATABASE"])
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    return db


def slugify(value):
    value = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return value or secrets.token_hex(4)


def init_db():
    Path(app.config["DATABASE"]).parent.mkdir(parents=True, exist_ok=True)
    db = connect_db()
    db.executescript("""
        CREATE TABLE IF NOT EXISTS admins (id INTEGER PRIMARY KEY, username TEXT UNIQUE NOT NULL, password_hash TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS categories (id INTEGER PRIMARY KEY, name TEXT UNIQUE NOT NULL, slug TEXT UNIQUE NOT NULL);
        CREATE TABLE IF NOT EXISTS cakes (
          id INTEGER PRIMARY KEY, name TEXT NOT NULL, slug TEXT UNIQUE NOT NULL, description TEXT NOT NULL,
          price REAL NOT NULL, category_id INTEGER REFERENCES categories(id), featured INTEGER NOT NULL DEFAULT 0,
          visible INTEGER NOT NULL DEFAULT 1, image TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL, sort_order INTEGER NOT NULL DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL);
    """)
    if not db.execute("SELECT id FROM admins LIMIT 1").fetchone():
        username = os.environ.get("ADMIN_USERNAME", "admin")
        password = os.environ.get("ADMIN_PASSWORD", "ChangeMe123!")
        db.execute("INSERT INTO admins(username,password_hash) VALUES(?,?)", (username, generate_password_hash(password)))
    if not db.execute("SELECT id FROM categories LIMIT 1").fetchone():
        for name in ["Birthday", "Wedding", "Anniversary", "Graduation", "Baby Shower", "Children's Cakes", "Corporate", "Other"]:
            db.execute("INSERT INTO categories(name,slug) VALUES(?,?)", (name, slugify(name)))
    defaults = {
        "business_name": "Kamfwa's cake wave", "baker_name": "Kamfwa", "tagline": "Made with care, shared with joy.",
        "hero_heading": "A little sweetness for every celebration.",
        "hero_text": "Thoughtful, handcrafted cakes for the moments you want to remember.",
        "about_text": "Hello, I’m Kamfwa. I love turning your celebration ideas into beautiful, delicious cakes, made with care and a personal touch.",
        "whatsapp": "0777041165", "phone": "", "email": "", "address": "Lusaka, Zambia", "hours": "By arrangement",
        "instagram": "", "facebook": "", "policy_heading": "A little planning makes a sweeter day",
        "ordering_policy": "Please place your cake order at least 24 hours before your required collection or delivery time.",
        "inspiration_note": "The cakes shown are design inspirations. Your cake can be customised to suit your flavour, size, colours and decorations. Please confirm availability, date, final price and collection or delivery details with the baker.",
        "currency": "K", "about_heading": "A baker who cares about every detail",
        "hero_image": "", "about_image": "", "logo_image": "",
    }
    for key, value in defaults.items():
        db.execute("INSERT OR IGNORE INTO settings(key,value) VALUES(?,?)", (key, value))
    if not db.execute("SELECT id FROM cakes LIMIT 1").fetchone():
        samples = [
          ("Chocolate Drip Celebration", "Birthday", "Rich chocolate cake finished with glossy drip and a celebratory sprinkle of colour.", 450, 1),
          ("Blush Rose Cake", "Anniversary", "Soft blush buttercream with delicate piped roses for a romantic celebration.", 520, 1),
          ("Golden Wedding Elegance", "Wedding", "An elegant tiered design with warm gold details and fresh floral styling.", 1800, 1),
          ("Rainbow Party Cake", "Children's Cakes", "Bright rainbow layers and cheerful decorations for a day full of smiles.", 600, 0),
          ("Little Star Baby Shower", "Baby Shower", "Gentle pastel tones and sweet star details for welcoming someone special.", 550, 0),
          ("Graduation Gold", "Graduation", "A polished graduation design with a cap topper and golden accents.", 500, 0),
          ("Strawberry Dream", "Birthday", "A light, lovely celebration cake with strawberry-inspired details.", 480, 0),
          ("Classic White Tier", "Wedding", "Timeless white-on-white styling with fine texture and graceful tiers.", 1600, 0),
          ("Blue Ocean Birthday", "Children's Cakes", "A playful ocean-inspired design in blues, waves and tiny sea details.", 580, 0),
          ("Corporate Celebration", "Corporate", "A clean, custom-branded cake idea for team milestones and company events.", 650, 0),
          ("Lemon Garden Cake", "Other", "A fresh botanical look with soft greens and a sunny lemon finish.", 500, 0),
          ("Pretty in Pink", "Birthday", "Pink buttercream swirls and a personal message make this a lovely birthday centrepiece.", 470, 0),
        ]
        for name, cat, desc, price, featured in samples:
            category = db.execute("SELECT id FROM categories WHERE name=?", (cat,)).fetchone()
            db.execute("INSERT INTO cakes(name,slug,description,price,category_id,featured,visible,image,created_at) VALUES(?,?,?,?,?,?,1,?,?)",
                       (name, slugify(name), desc, price, category["id"], featured, "", datetime.now(timezone.utc).isoformat()))
    db.commit()
    db.close()


@app.before_request
def load_globals():
    g.db = connect_db()
    g.settings = {r["key"]: r["value"] for r in g.db.execute("SELECT key,value FROM settings")}


@app.teardown_request
def close_db(_error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


@app.context_processor
def globals_for_templates():
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_hex(24)
    return {"settings": getattr(g, "settings", {}), "csrf_token": session["csrf_token"], "year": datetime.now().year}


@app.get("/uploads/<path:filename>")
def uploaded_file(filename):
    return send_from_directory(app.config["UPLOAD_FOLDER"], filename)


def csrf_protect():
    if request.form.get("csrf_token") != session.get("csrf_token"):
        abort(400, "Please refresh the page and try again.")


def admin_required(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        if not session.get("admin_id"):
            return redirect(url_for("admin_login", next=request.path))
        return fn(*args, **kwargs)
    return wrapped


def all_cakes(visible_only=True):
    where = "WHERE cakes.visible=1" if visible_only else ""
    return g.db.execute(f"SELECT cakes.*,categories.name AS category FROM cakes LEFT JOIN categories ON categories.id=cakes.category_id {where} ORDER BY cakes.featured DESC,cakes.sort_order,cakes.id DESC").fetchall()


def wa_link(cake=None):
    number = normalize_whatsapp(g.settings.get("whatsapp", ""))
    if not number:
        return "https://wa.me/"
    if cake:
        page = url_for("cake_detail", slug=cake["slug"], _external=True)
        price = f'{g.settings.get("currency", "K")}{cake["price"]:,.0f}'
        message = f"Hello! I would like to enquire about the {cake['name']} cake inspiration.\n\nDisplayed price: {price}\n\nCake page: {page}\n\nI would like to discuss the design, customisation and availability."
    else:
        message = f"Hello! I’d like to ask about a cake from {g.settings.get('business_name','your cake studio')}."
    return f"https://wa.me/{number}?text={quote(message)}"


def save_image(photo):
    ext = photo.filename.rsplit(".", 1)[-1].lower() if "." in photo.filename else ""
    if ext not in ALLOWED_EXTENSIONS:
        raise ValueError("Choose a JPG, PNG or WebP photo.")
    Path(app.config["UPLOAD_FOLDER"]).mkdir(parents=True, exist_ok=True)
    filename = f"{secrets.token_hex(12)}.webp"
    picture = Image.open(photo.stream)
    picture.verify()
    photo.stream.seek(0)
    picture = Image.open(photo.stream).convert("RGB")
    picture.thumbnail((1800, 1800), Image.Resampling.LANCZOS)
    picture.save(Path(app.config["UPLOAD_FOLDER"]) / filename, "WEBP", quality=83, method=6)
    return filename


@app.template_filter("money")
def money(value):
    try:
        return f"{g.settings.get('currency', 'K')}{float(value):,.0f}"
    except (TypeError, ValueError):
        return value


@app.template_filter("wa_number")
def wa_number(value):
    return normalize_whatsapp(value)


def normalize_whatsapp(value):
    number = re.sub(r"\D", "", value or "")
    if len(number) == 10 and number.startswith("0"):
        return "260" + number[1:]
    return number


@app.route("/")
def home():
    cakes = g.db.execute("SELECT cakes.*,categories.name AS category FROM cakes LEFT JOIN categories ON categories.id=cakes.category_id WHERE cakes.visible=1 ORDER BY cakes.featured DESC,cakes.id DESC LIMIT 6").fetchall()
    return render_template("home.html", cakes=cakes, wa=wa_link())


@app.route("/cakes")
def catalogue():
    categories = g.db.execute("SELECT * FROM categories ORDER BY name").fetchall()
    return render_template("catalogue.html", cakes=all_cakes(), categories=categories, active=request.args.get("category", ""))


@app.route("/cakes/<slug>")
def cake_detail(slug):
    cake = g.db.execute("SELECT cakes.*,categories.name AS category FROM cakes LEFT JOIN categories ON categories.id=cakes.category_id WHERE cakes.slug=? AND cakes.visible=1", (slug,)).fetchone()
    if not cake:
        abort(404)
    return render_template("detail.html", cake=cake, wa=wa_link(cake))


@app.route("/admin", methods=["GET", "POST"])
def admin_login():
    if session.get("admin_id"):
        return redirect(url_for("admin_dashboard"))
    if request.method == "POST":
        csrf_protect()
        user = g.db.execute("SELECT * FROM admins WHERE username=?", (request.form.get("username", ""),)).fetchone()
        if user and check_password_hash(user["password_hash"], request.form.get("password", "")):
            session.clear()
            session["admin_id"] = user["id"]
            session["csrf_token"] = secrets.token_hex(24)
            return redirect(url_for("admin_dashboard"))
        flash("That username or password wasn’t recognised.", "error")
    return render_template("admin_login.html")


@app.post("/admin/logout")
@admin_required
def admin_logout():
    csrf_protect()
    session.clear()
    return redirect(url_for("admin_login"))


@app.route("/admin/dashboard")
@admin_required
def admin_dashboard():
    cakes = all_cakes(False)
    categories = g.db.execute("SELECT categories.name,COUNT(cakes.id) AS total FROM categories LEFT JOIN cakes ON cakes.category_id=categories.id GROUP BY categories.id ORDER BY categories.name").fetchall()
    return render_template("admin_dashboard.html", cakes=cakes, categories=categories, total=len(cakes))


@app.route("/admin/cakes/new", methods=["GET", "POST"])
@app.route("/admin/cakes/<int:cake_id>/edit", methods=["GET", "POST"])
@admin_required
def edit_cake(cake_id=None):
    cake = g.db.execute("SELECT * FROM cakes WHERE id=?", (cake_id,)).fetchone() if cake_id else None
    if cake_id and not cake:
        abort(404)
    categories = g.db.execute("SELECT * FROM categories ORDER BY name").fetchall()
    if request.method == "POST":
        csrf_protect()
        name = request.form.get("name", "").strip()
        description = request.form.get("description", "").strip()
        try:
            price = float(request.form.get("price", ""))
            category_id = int(request.form.get("category_id", ""))
        except ValueError:
            flash("Please enter a valid price and choose a category.", "error")
            return render_template("cake_form.html", cake=cake, categories=categories)
        if not name or not description or price < 0 or category_id not in [c["id"] for c in categories]:
            flash("Please complete the cake name, category, price and description.", "error")
            return render_template("cake_form.html", cake=cake, categories=categories)
        image = cake["image"] if cake else ""
        photo = request.files.get("photo")
        if photo and photo.filename:
            try:
                image = save_image(photo)
            except (UnidentifiedImageError, OSError, ValueError):
                flash("That photo couldn’t be opened. Please try a JPG, PNG or WebP image.", "error")
                return render_template("cake_form.html", cake=cake, categories=categories)
        slug_base = slugify(name)
        slug = slug_base
        suffix = 2
        while g.db.execute("SELECT id FROM cakes WHERE slug=? AND id!=?", (slug, cake_id or -1)).fetchone():
            slug = f"{slug_base}-{suffix}"
            suffix += 1
        values = (name, slug, description, price, category_id, int(bool(request.form.get("featured"))), int(bool(request.form.get("visible"))), image)
        if cake:
            g.db.execute("UPDATE cakes SET name=?,slug=?,description=?,price=?,category_id=?,featured=?,visible=?,image=? WHERE id=?", (*values, cake_id))
        else:
            g.db.execute("INSERT INTO cakes(name,slug,description,price,category_id,featured,visible,image,created_at) VALUES(?,?,?,?,?,?,?,?,?)", (*values, datetime.now(timezone.utc).isoformat()))
        g.db.commit()
        flash("Cake saved successfully.", "success")
        return redirect(url_for("admin_dashboard"))
    return render_template("cake_form.html", cake=cake, categories=categories)


@app.post("/admin/cakes/<int:cake_id>/hide")
@admin_required
def hide_cake(cake_id):
    csrf_protect()
    g.db.execute("UPDATE cakes SET visible=0 WHERE id=?", (cake_id,))
    g.db.commit()
    flash("Cake removed from the website.", "success")
    return redirect(url_for("admin_dashboard"))


@app.route("/admin/categories", methods=["GET", "POST"])
@admin_required
def admin_categories():
    if request.method == "POST":
        csrf_protect()
        name = request.form.get("name", "").strip()
        if name and len(name) <= 50:
            base = slugify(name)
            slug, suffix = base, 2
            while g.db.execute("SELECT id FROM categories WHERE slug=?", (slug,)).fetchone():
                slug = f"{base}-{suffix}"
                suffix += 1
            try:
                g.db.execute("INSERT INTO categories(name,slug) VALUES(?,?)", (name, slug))
                g.db.commit()
                flash("Occasion added successfully.", "success")
            except sqlite3.IntegrityError:
                flash("That occasion is already in your list.", "error")
        else:
            flash("Please enter an occasion name (50 characters or fewer).", "error")
    categories = g.db.execute("SELECT categories.*,COUNT(cakes.id) AS cake_count FROM categories LEFT JOIN cakes ON cakes.category_id=categories.id GROUP BY categories.id ORDER BY categories.name").fetchall()
    return render_template("categories.html", categories=categories)


@app.post("/admin/categories/<int:category_id>/delete")
@admin_required
def delete_category(category_id):
    csrf_protect()
    category = g.db.execute("SELECT * FROM categories WHERE id=?", (category_id,)).fetchone()
    if category:
        g.db.execute("UPDATE cakes SET category_id=NULL WHERE category_id=?", (category_id,))
        g.db.execute("DELETE FROM categories WHERE id=?", (category_id,))
        g.db.commit()
        flash("Occasion removed. Cakes in this group can be updated any time.", "success")
    return redirect(url_for("admin_categories"))


@app.route("/admin/settings", methods=["GET", "POST"])
@admin_required
def admin_settings():
    if request.method == "POST":
        csrf_protect()
        allowed = {"business_name", "baker_name", "tagline", "hero_heading", "hero_text", "about_heading", "about_text", "whatsapp", "phone", "email", "address", "hours", "instagram", "facebook", "policy_heading", "ordering_policy", "inspiration_note", "currency"}
        for key in allowed:
            g.db.execute("INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key, request.form.get(key, "").strip()))
        for key in ("hero_image", "about_image", "logo_image"):
            photo = request.files.get(key)
            if photo and photo.filename:
                try:
                    image_name = save_image(photo)
                except (UnidentifiedImageError, OSError, ValueError):
                    flash("One of the photos couldn’t be opened. Please use a JPG, PNG or WebP image.", "error")
                    return render_template("settings.html")
                g.db.execute("INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key, image_name))
        g.db.commit()
        g.settings = {r["key"]: r["value"] for r in g.db.execute("SELECT key,value FROM settings")}
        flash("Your business details have been saved.", "success")
    return render_template("settings.html")


@app.get("/api/cakes")
def api_cakes():
    return jsonify([dict(c) for c in all_cakes()])


@app.get("/api/cakes/<slug>")
def api_cake(slug):
    cake = g.db.execute("SELECT cakes.*,categories.name AS category FROM cakes LEFT JOIN categories ON categories.id=cakes.category_id WHERE cakes.slug=? AND cakes.visible=1", (slug,)).fetchone()
    return (jsonify(dict(cake)), 200) if cake else (jsonify({"error": "Not found"}), 404)


@app.get("/api/categories")
def api_categories():
    return jsonify([dict(c) for c in g.db.execute("SELECT * FROM categories ORDER BY name")])


@app.get("/api/settings")
def api_settings():
    public = {key: value for key, value in g.settings.items() if key not in {"admin_password"}}
    return jsonify(public)


@app.get("/robots.txt")
def robots():
    return "User-agent: *\nAllow: /\nDisallow: /admin\nDisallow: /api/admin\n", 200, {"Content-Type": "text/plain"}


@app.get("/sitemap.xml")
def sitemap():
    urls = [url_for("home", _external=True), url_for("catalogue", _external=True)] + [url_for("cake_detail", slug=c["slug"], _external=True) for c in all_cakes()]
    return render_template("sitemap.xml", urls=urls), 200, {"Content-Type": "application/xml"}


@app.errorhandler(404)
def not_found(_error):
    return render_template("404.html"), 404


init_db()

if __name__ == "__main__":
    app.run(debug=os.environ.get("FLASK_DEBUG", "false").lower() == "true")
