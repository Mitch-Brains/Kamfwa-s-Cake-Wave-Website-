import json
import unittest
from pathlib import Path

import build_static


ROOT = Path(__file__).resolve().parents[1]


class StaticBuildTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        build_static.main()

    def test_public_pages_are_generated_without_admin(self):
        dist = ROOT / "dist"
        self.assertTrue((dist / "index.html").is_file())
        self.assertTrue((dist / "cakes/index.html").is_file())
        self.assertTrue((dist / "404.html").is_file())
        self.assertFalse((dist / "admin/index.html").exists())
        self.assertFalse(any("admin" in path.parts for path in dist.rglob("index.html")))

    def test_cake_data_generates_detail_pages_and_whatsapp_target(self):
        cakes = json.loads((ROOT / "data/cakes.json").read_text(encoding="utf-8"))
        visible = [cake for cake in cakes if cake.get("visible", True)]
        self.assertGreaterEqual(len(visible), 10)
        cake = next(c for c in visible if c["slug"] == "large-cake-2-layers-6-inches")
        page = ROOT / "dist" / "cakes" / cake["slug"] / "index.html"
        html = page.read_text(encoding="utf-8")
        self.assertIn(cake["name"], html)
        self.assertIn("https://wa.me/260777041165?text=", html)
        self.assertIn(cake["slug"], html)
        self.assertIn('data-cake-name="Large Cake · 2 Layers · 6 Inches"', html)

    def test_prices_match_the_owner_price_list(self):
        cakes = json.loads((ROOT / "data/cakes.json").read_text(encoding="utf-8"))
        prices = {cake["slug"]: cake["price"] for cake in cakes}
        self.assertEqual(prices["large-cake-2-layers-6-inches"], 500)
        self.assertEqual(prices["large-cake-3-layers-6-inches"], 600)
        self.assertEqual(prices["large-cake-4-layers-6-inches"], 750)
        self.assertEqual(prices["large-cake-2-layers-8-inches"], 650)
        self.assertEqual(prices["large-cake-3-layers-8-inches"], 1000)
        self.assertEqual(prices["bento-cake-1-layer-4-5-inches"], 250)
        self.assertEqual(prices["bento-cake-1-layer-5-inches-2-cupcakes"], 280)
        self.assertEqual(prices["bento-cake-5-cupcakes"], 400)
        self.assertEqual(prices["bento-cake-8-cupcakes"], 500)
        self.assertEqual(prices["cupcake-box-4"], 150)
        self.assertEqual(prices["cupcake-box-6"], 180)
        self.assertEqual(prices["cupcake-box-12"], 280)

    def test_catalogue_whatsapp_button_identifies_the_selected_cake(self):
        catalogue = (ROOT / "dist/cakes/index.html").read_text(encoding="utf-8")
        slug = "large-cake-2-layers-6-inches"
        self.assertIn('class="mini-order cake-whatsapp"', catalogue)
        self.assertIn(f'data-cake-slug="{slug}"', catalogue)
        self.assertIn("https://wa.me/260777041165?text=", catalogue)
        self.assertIn(f"Cake%20page%3A%20http%3A//127.0.0.1%3A8000/cakes/{slug}", catalogue)
        self.assertIn("window.location.origin", (ROOT / "static/js/site.js").read_text(encoding="utf-8"))

    def test_netlify_build_and_seo_artifacts(self):
        self.assertTrue((ROOT / "netlify.toml").is_file())
        self.assertIn("<urlset", (ROOT / "dist/sitemap.xml").read_text(encoding="utf-8"))
        self.assertIn("Allow: /", (ROOT / "dist/robots.txt").read_text(encoding="utf-8"))
        self.assertTrue((ROOT / "dist/static/css/site.css").is_file())
        self.assertTrue((ROOT / "dist/static/js/site.js").is_file())


if __name__ == "__main__":
    unittest.main()
