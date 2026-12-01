import io
import re
import tempfile
import unittest
from pathlib import Path

from PIL import Image

import app as site


class CakeSiteWorkflowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        site.app.config.update(
            TESTING=True,
            SECRET_KEY="test-key",
            DATABASE=str(Path(cls.temp.name) / "test.db"),
            UPLOAD_FOLDER=str(Path(cls.temp.name) / "uploads"),
        )
        site.init_db()

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def setUp(self):
        self.client = site.app.test_client()
        db = site.connect_db()
        db.execute("UPDATE settings SET value='0777041165' WHERE key='whatsapp'")
        db.execute("UPDATE settings SET value='Please place your cake order at least 24 hours before your required collection or delivery time.' WHERE key='ordering_policy'")
        db.commit()
        db.close()

    def token(self, path="/"):
        html = self.client.get(path).get_data(as_text=True)
        return re.search(r'name="csrf_token" value="([a-f0-9]+)"', html).group(1)

    def login(self):
        token = self.token("/admin")
        return self.client.post("/admin", data={"csrf_token": token, "username": "admin", "password": "ChangeMe123!"}, follow_redirects=True)

    def test_public_catalogue_detail_and_whatsapp_order_message(self):
        self.assertEqual(self.client.get("/").status_code, 200)
        self.assertEqual(self.client.get("/cakes").status_code, 200)
        cakes = self.client.get("/api/cakes").get_json()
        self.assertGreaterEqual(len(cakes), 12)
        cake = cakes[0]
        response = self.client.get(f"/cakes/{cake['slug']}")
        self.assertEqual(response.status_code, 200)
        html = response.get_data(as_text=True)
        self.assertIn("https://wa.me/260777041165?text=", html)
        self.assertIn(cake["name"].replace(" ", "%20"), html)
        self.assertIn("Displayed%20price", html)
        self.assertIn(cake["slug"], html)

    def test_admin_guard_add_edit_settings_and_hide_cake(self):
        self.assertEqual(self.client.get("/admin/dashboard").status_code, 302)
        self.login()
        token = self.token("/admin/cakes/new")
        categories = self.client.get("/api/categories").get_json()
        image = io.BytesIO()
        Image.new("RGB", (40, 40), "#d89082").save(image, "PNG")
        image.seek(0)
        response = self.client.post("/admin/cakes/new", data={
            "csrf_token": token, "name": "Workflow Test Cake", "description": "A cake added from the baker dashboard.",
            "price": "475", "category_id": str(categories[0]["id"]), "visible": "on", "featured": "on",
            "photo": (image, "cake.png"),
        }, content_type="multipart/form-data", follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Cake saved successfully", response.data)
        cake = self.client.get("/api/cakes/workflow-test-cake").get_json()
        self.assertEqual(cake["price"], 475)
        self.assertTrue(cake["featured"])
        self.assertTrue(cake["image"].endswith(".webp"))
        uploaded = self.client.get(f"/uploads/{cake['image']}")
        self.assertEqual(uploaded.status_code, 200)
        uploaded.close()

        token = self.token("/admin/settings")
        form = {key: value for key, value in site.app.test_client().get("/api/settings").get_json().items()}
        form.update({"csrf_token": token, "whatsapp": "260977654321", "ordering_policy": "Please order two days ahead."})
        logo = io.BytesIO()
        Image.new("RGB", (20, 20), "#b87a70").save(logo, "PNG")
        logo.seek(0)
        form["logo_image"] = (logo, "logo.png")
        self.assertEqual(self.client.post("/admin/settings", data=form, content_type="multipart/form-data", follow_redirects=True).status_code, 200)
        self.assertEqual(self.client.get("/api/settings").get_json()["whatsapp"], "260977654321")
        self.assertTrue(self.client.get("/api/settings").get_json()["logo_image"].endswith(".webp"))
        self.assertIn("Please order two days ahead", self.client.get("/cakes/workflow-test-cake").get_data(as_text=True))

        token = self.token("/admin/dashboard")
        self.client.post(f"/admin/cakes/{cake['id']}/hide", data={"csrf_token": token})
        self.assertEqual(self.client.get("/api/cakes/workflow-test-cake").status_code, 404)

    def test_admin_logout_and_seo_files(self):
        self.login()
        token = self.token("/admin/dashboard")
        self.client.post("/admin/logout", data={"csrf_token": token})
        self.assertEqual(self.client.get("/admin/settings").status_code, 302)
        self.assertEqual(self.client.get("/sitemap.xml").status_code, 200)
        self.assertEqual(self.client.get("/robots.txt").status_code, 200)


if __name__ == "__main__":
    unittest.main()
