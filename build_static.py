"""Build the customer-facing site as static files for Netlify."""

import json
import os
import re
import shutil
from datetime import datetime
from pathlib import Path
from urllib.parse import quote

from jinja2 import Environment, FileSystemLoader, select_autoescape


ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
TEMPLATES = ROOT / "templates"
DIST = ROOT / "dist"
SITE_URL = (os.environ.get("SITE_URL") or os.environ.get("URL") or "http://127.0.0.1:8000").rstrip("/")


def read_json(filename):
    return json.loads((DATA / filename).read_text(encoding="utf-8"))


def normalize_whatsapp(value):
    number = re.sub(r"\D", "", value or "")
    if len(number) == 10 and number.startswith("0"):
        return "260" + number[1:]
    return number


def url_for(endpoint, **values):
    external = values.pop("_external", False)
    if endpoint == "home":
        path = "/"
    elif endpoint == "catalogue":
        path = "/cakes"
    elif endpoint == "cake_detail":
        path = f"/cakes/{values['slug']}"
    elif endpoint == "uploaded_file":
        path = f"/uploads/{quote(values['filename'])}"
    elif endpoint == "static":
        path = f"/static/{quote(values['filename'])}"
    else:
        raise ValueError(f"Unknown public page: {endpoint}")
    return SITE_URL + path if external else path


def money(value, settings):
    try:
        return f"{settings.get('currency', 'K')}{float(value):,.0f}"
    except (TypeError, ValueError):
        return value


def whatsapp_link(settings, cake=None):
    number = normalize_whatsapp(settings.get("whatsapp"))
    if not number:
        return "https://wa.me/"
    if cake:
        page = SITE_URL + url_for("cake_detail", slug=cake["slug"])
        message = (
            f"Hello! I would like to enquire about the {cake['name']} cake inspiration.\n\n"
            f"Displayed price: {money(cake['price'], settings)}\n\nCake page: {page}\n\n"
            "I would like to discuss the design, customisation and availability."
        )
    else:
        message = f"Hello! I’d like to ask about a cake from {settings.get('business_name', 'the cake studio')}."
    return f"https://wa.me/{number}?text={quote(message)}"


def render_template(env, name, settings, **context):
    template = env.get_template(name)
    return template.render(
        settings=settings,
        csrf_token="",
        year=datetime.now().year,
        url_for=url_for,
        get_flashed_messages=lambda **_kwargs: [],
        **context,
    )


def write_page(relative_path, content):
    target = DIST / relative_path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")


def main():
    if os.environ.get("CONTEXT") == "production" and SITE_URL.startswith("http://127.0.0.1"):
        raise RuntimeError("Set SITE_URL in Netlify environment variables to your deployed site URL.")

    settings = read_json("settings.json")
    categories = read_json("categories.json")
    cakes = read_json("cakes.json")
    for index, cake in enumerate(cakes, start=1):
        cake["id"] = index
        cake["category"] = cake.get("category", "Other")
    visible_cakes = [cake for cake in cakes if cake.get("visible", True)]
    for cake in visible_cakes:
        cake["whatsapp_url"] = whatsapp_link(settings, cake)

    env = Environment(
        loader=FileSystemLoader(TEMPLATES),
        autoescape=select_autoescape(["html", "xml"]),
    )
    env.filters["money"] = lambda value: money(value, settings)
    env.filters["wa_number"] = normalize_whatsapp

    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir(parents=True)

    write_page("index.html", render_template(
        env, "home.html", settings,
        cakes=[cake for cake in visible_cakes if cake.get("featured")][:6],
        wa=whatsapp_link(settings),
    ))
    write_page("cakes/index.html", render_template(
        env, "catalogue.html", settings,
        cakes=visible_cakes,
        categories=categories,
        active="",
    ))

    for cake in visible_cakes:
        write_page(
            f"cakes/{cake['slug']}/index.html",
            render_template(env, "detail.html", settings, cake=cake, wa=whatsapp_link(settings, cake)),
        )

    write_page("404.html", render_template(env, "404.html", settings))
    urls = [SITE_URL + "/", SITE_URL + "/cakes"] + [
        SITE_URL + f"/cakes/{cake['slug']}" for cake in visible_cakes
    ]
    write_page("sitemap.xml", render_template(env, "sitemap.xml", settings, urls=urls))
    write_page("robots.txt", "User-agent: *\nAllow: /\nDisallow: /admin\nDisallow: /api/admin\n")

    shutil.copytree(ROOT / "static", DIST / "static")
    image_dir = DATA / "images"
    if image_dir.exists():
        shutil.copytree(image_dir, DIST / "uploads", dirs_exist_ok=True)
    print(f"Built {1 + 1 + len(visible_cakes)} public pages for {SITE_URL} in {DIST}")


if __name__ == "__main__":
    main()
