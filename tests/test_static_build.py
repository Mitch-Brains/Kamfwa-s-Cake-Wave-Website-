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
        cake = next(c for c in visible if c["slug"] == "chocolate-drip-celebration")
        page = ROOT / "dist" / "cakes" / cake["slug"] / "index.html"
        html = page.read_text(encoding="utf-8")
        self.assertIn(cake["name"], html)
        self.assertIn("https://wa.me/260777041165?text=", html)
        self.assertIn(cake["slug"], html)
        self.assertIn('data-cake-name="Chocolate Drip Celebration"', html)

    def test_netlify_build_and_seo_artifacts(self):
        self.assertTrue((ROOT / "netlify.toml").is_file())
        self.assertIn("<urlset", (ROOT / "dist/sitemap.xml").read_text(encoding="utf-8"))
        self.assertIn("Allow: /", (ROOT / "dist/robots.txt").read_text(encoding="utf-8"))
        self.assertTrue((ROOT / "dist/static/css/site.css").is_file())
        self.assertTrue((ROOT / "dist/static/js/site.js").is_file())


if __name__ == "__main__":
    unittest.main()
