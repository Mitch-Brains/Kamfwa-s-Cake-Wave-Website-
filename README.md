# Kamfwa's cake wave

A static cake inspiration catalogue for Netlify. The live site has no admin login, server, database, or upload form. Cake listings and business details are kept in simple JSON files, so the owner can send a price list and photos and you can update the files and redeploy.

## What gets published

Netlify publishes only the generated `dist/` folder. It contains the homepage, catalogue, one readable page per visible cake, images, sitemap, and not-found page. The build uses Python and Jinja templates to create these files; no server or backend runs on the deployed site. Each catalogue card can open WhatsApp directly with that cake's name, price, and page link in the message.

## Update the catalogue from a price list

Edit these files:

- `data/cakes.json`: cake names, slugs, descriptions, categories, prices, featured/visible flags, and photo filenames.
- `data/categories.json`: the occasion filters shown on the catalogue.
- `data/settings.json`: business name, WhatsApp number, homepage copy, contact details, order policy, and currency.
- `data/images/`: add the cake photo files named in `cakes.json`.

The WhatsApp number can be written as a local Zambian number such as `0777041165` or international form `260777041165`. The site converts a local number to the international format needed by WhatsApp.

Cake prices are ZMW and use the currency symbol set in `settings.json`. Cake `slug` values should be unique and URL friendly (for example `birthday-chocolate-drip`). The `category` value must match a category name exactly. Set `visible` to `false` to omit a cake from the public site. Set `featured` to `true` to promote it on the homepage.

For a photo, copy the image into `data/images/` and set its filename in the cake's `image` field, for example:

```json
{
  "name": "Large Cake · 2 Layers · 6 Inches",
  "slug": "large-cake-2-layers-6-inches",
  "category": "Large Cakes",
  "description": "6-inch cake with 2 layers. Choose the design and flavour with the baker.",
  "price": 500,
  "featured": true,
  "visible": true,
  "image": "chocolate-drip.webp"
}
```

If `image` is blank, the site displays an original illustrated demo cake instead.

## Build and preview locally

```sh
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python build_static.py
```

The finished site is in `dist/`. To preview it locally, run `python3 -m http.server 8000 --directory dist` and visit `http://127.0.0.1:8000`.

## Deploy to Netlify

1. Push this repository to GitHub.
2. In Netlify, create a new site by importing that Git repository.
3. Netlify reads `netlify.toml`: the build command is `python3 build_static.py`, and the publish folder is `dist`.
4. Set the `SITE_URL` build environment variable to the deployed site’s primary URL (for example, `https://your-site.netlify.app`) if Netlify has not already provided its `URL` variable.
5. Deploy. Later, update the JSON and photos from the owner’s price list and push the changes; Netlify rebuilds the public pages.

The site does not collect customer accounts or payments. Customers browse inspirations, then use WhatsApp to confirm flavour, size, date, availability, final price, and collection or delivery. The 24-hour advance-order notice is editable in `data/settings.json`.

## Tests

Run the static build checks with `python -m unittest discover -s tests -v`. They verify generated catalogue and cake pages, WhatsApp links, Netlify output, and SEO files.
