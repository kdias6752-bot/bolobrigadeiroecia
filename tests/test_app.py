import sqlite3
import tempfile
import unittest
from contextlib import closing
from datetime import date, timedelta
from pathlib import Path

from werkzeug.security import generate_password_hash

from app import create_app, initialize_database
from dados_iniciais import PRODUTOS_NATAL, PRODUTOS_PDF


class BakeryAppTests(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        database = Path(self.temporary_directory.name) / "test.sqlite3"
        self.app = create_app(
            {
                "TESTING": True,
                "WTF_CSRF_ENABLED": False,
                "SECRET_KEY": "test-secret",
                "DATABASE": str(database),
                "WHATSAPP_NUMBER": "5511999999999",
                "ADMIN_PASSWORD_HASH": generate_password_hash("test-password"),
                "DAILY_CAPACITY": 3,
            }
        )
        self.client = self.app.test_client()
        self._login()
        response = self.client.post(
            "/admin/catalogo",
            data={
                "kind": "product",
                "name": "Bolo de teste",
                "description": "Recheio de brigadeiro",
                "price": "80,00",
                "image_url": "",
            },
        )
        self.assertEqual(response.status_code, 302)
        with closing(sqlite3.connect(self.app.config["DATABASE"])) as connection:
            self.product_id = connection.execute(
                "SELECT id FROM products WHERE name = 'Bolo de teste'"
            ).fetchone()[0]

    def tearDown(self):
        self.temporary_directory.cleanup()

    def _login(self):
        response = self.client.post(
            "/admin/login", data={"password": "test-password"}
        )
        self.assertEqual(response.status_code, 302)

    def _place_order(self, event_date):
        return self.client.post(
            "/encomenda",
            data={
                "name": "Cliente de teste",
                "whatsapp": "(11) 99999-1234",
                "event_date": event_date.isoformat(),
                "occasion": "Aniversário",
                "theme": "Flores",
                f"product_{self.product_id}": "1",
            },
        )

    def test_home_displays_catalog_from_database(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Bolo de teste", response.data)
        self.assertIn(b"R$ 80,00", response.data)
        with closing(sqlite3.connect(self.app.config["DATABASE"])) as connection:
            page_views = connection.execute(
                "SELECT page_views FROM daily_metrics WHERE metric_date = ?",
                (date.today().isoformat(),),
            ).fetchone()[0]
        self.assertEqual(page_views, 1)

    def test_order_is_saved_with_estimate_and_whatsapp_link(self):
        response = self._place_order(date.today() + timedelta(days=3))
        self.assertEqual(response.status_code, 201)
        self.assertIn(b"R$ 80,00", response.data)
        self.assertIn(b"R$ 40,00", response.data)
        self.assertIn(b"https://wa.me/5511999999999?text=", response.data)

        with closing(sqlite3.connect(self.app.config["DATABASE"])) as connection:
            order = connection.execute(
                "SELECT status, estimated_total_cents, deposit_suggested_cents "
                "FROM orders"
            ).fetchone()
            item = connection.execute(
                "SELECT item_name, unit_price_cents, quantity FROM order_items"
            ).fetchone()
        self.assertEqual(order, ("nova", 8000, 4000))
        self.assertEqual(item, ("Bolo de teste", 8000, 1))

    def test_capacity_blocks_fourth_order_and_suggests_another_date(self):
        requested_day = date.today() + timedelta(days=3)
        for _ in range(3):
            self.assertEqual(self._place_order(requested_day).status_code, 201)

        response = self._place_order(requested_day)
        self.assertEqual(response.status_code, 409)
        self.assertIn(b"atingiu a capacidade", response.data)
        self.assertIn(
            (requested_day + timedelta(days=1)).isoformat().encode(), response.data
        )
        with closing(sqlite3.connect(self.app.config["DATABASE"])) as connection:
            count = connection.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
            rejections = connection.execute(
                "SELECT capacity_rejections FROM daily_metrics WHERE metric_date = ?",
                (date.today().isoformat(),),
            ).fetchone()[0]
        self.assertEqual(count, 3)
        self.assertEqual(rejections, 1)

    def test_blocked_date_is_rejected(self):
        requested_day = date.today() + timedelta(days=3)
        response = self.client.post(
            "/admin/agenda",
            data={
                "event_date": requested_day.isoformat(),
                "capacity": "3",
                "blocked": "on",
                "note": "Folga",
            },
        )
        self.assertEqual(response.status_code, 302)
        response = self._place_order(requested_day)
        self.assertEqual(response.status_code, 409)
        self.assertIn(b"data est", response.data)

    def test_orders_require_three_days_notice(self):
        response = self._place_order(date.today() + timedelta(days=2))
        self.assertEqual(response.status_code, 400)
        self.assertIn(b"pelo menos 3 dias", response.data)

    def test_owner_can_update_price_and_order_status(self):
        item = self.client.post(
            f"/admin/catalogo/products/{self.product_id}",
            data={"price": "95.50"},
        )
        self.assertEqual(item.status_code, 302)
        order = self._place_order(date.today() + timedelta(days=3))
        self.assertEqual(order.status_code, 201)
        update = self.client.post(
            "/admin/pedidos/1",
            data={"status": "confirmada", "deposit_paid": "on"},
        )
        self.assertEqual(update.status_code, 302)

        with closing(sqlite3.connect(self.app.config["DATABASE"])) as connection:
            product_price = connection.execute(
                "SELECT price_cents FROM products WHERE id = ?",
                (self.product_id,),
            ).fetchone()[0]
            order_state = connection.execute(
                "SELECT status, deposit_paid FROM orders WHERE id = 1"
            ).fetchone()
        self.assertEqual(product_price, 9550)
        self.assertEqual(order_state, ("confirmada", 1))
        page = self.client.get("/")
        self.assertIn(b"R$ 95,50", page.data)

    def test_admin_requires_login(self):
        self.client.post("/admin/logout")
        response = self.client.get("/admin")
        self.assertEqual(response.status_code, 302)
        self.assertIn("/admin/login", response.headers["Location"])

    def test_owner_dashboard_renders_metrics_and_management_sections(self):
        response = self.client.get("/admin")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"VISUALIZA\xc3\x87\xc3\x95ES DA P\xc3\x81GINA", response.data)
        self.assertIn(b"Agenda e capacidade", response.data)
        self.assertIn(b"Novo produto", response.data)

    def test_post_requires_csrf_token(self):
        self.app.config["WTF_CSRF_ENABLED"] = True
        response = self.app.test_client().post(
            "/admin/login", data={"password": "test-password"}
        )
        self.assertEqual(response.status_code, 400)

    def test_natal_catalog_is_imported_once_without_photos(self):
        with closing(sqlite3.connect(self.app.config["DATABASE"])) as connection:
            categories = tuple(sorted({product[1] for product in PRODUTOS_NATAL}))
            placeholders = ",".join("?" for _ in categories)
            count = connection.execute(
                f"SELECT COUNT(*) FROM products WHERE category IN ({placeholders})",
                categories,
            ).fetchone()[0]
            product = connection.execute(
                "SELECT price_cents, image_url FROM products "
                "WHERE name = ? AND category = ?",
                ("Panetone trufado de pistache", "Panetones Trufados"),
            ).fetchone()
        self.assertEqual(count, len(PRODUTOS_NATAL))
        self.assertEqual(product, (15000, ""))

        with closing(sqlite3.connect(self.app.config["DATABASE"])) as connection:
            connection.execute(
                "UPDATE products SET price_cents = 7777 WHERE name = ? AND category = ?",
                ("Panetone trufado de pistache", "Panetones Trufados"),
            )
            connection.commit()

        initialize_database(self.app.config["DATABASE"])
        with closing(sqlite3.connect(self.app.config["DATABASE"])) as connection:
            count_after_repeat = connection.execute(
                f"SELECT COUNT(*) FROM products WHERE category IN ({placeholders})",
                categories,
            ).fetchone()[0]
            preserved_price = connection.execute(
                "SELECT price_cents FROM products WHERE name = ? AND category = ?",
                ("Panetone trufado de pistache", "Panetones Trufados"),
            ).fetchone()[0]
        self.assertEqual(count_after_repeat, len(PRODUTOS_NATAL))
        self.assertEqual(preserved_price, 7777)

    def test_natal_products_are_grouped_and_orderable(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        for name, category, _description, _price in PRODUTOS_NATAL:
            self.assertIn(name.encode(), response.data)
            self.assertIn(category.encode(), response.data)
        self.assertIn(b"Peso/tamanho n\xc3\xa3o informado", response.data)

        order_page = self.client.get("/encomenda")
        self.assertEqual(order_page.status_code, 200)
        self.assertIn(b"Panetone trufado de pistache", order_page.data)
        self.assertIn(b'name="product_', order_page.data)

    def test_pdf_catalog_has_real_images_and_unit_pricing(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"/static/img/catalogo/bolo-ganache.jpg", response.data)
        self.assertIn(b"/ kg", response.data)
        with closing(sqlite3.connect(self.app.config["DATABASE"])) as connection:
            count = connection.execute(
                "SELECT COUNT(*) FROM products WHERE category = 'Bolos personalizados'"
            ).fetchone()[0]
            menu_product = connection.execute(
                "SELECT price_cents, unit_label, minimum_quantity, quantity_step "
                "FROM products WHERE name = ?",
                ("Bolo personalizado — Brigadeiro",),
            ).fetchone()
            kit = connection.execute(
                "SELECT price_cents, image_url FROM kits WHERE name = 'Kit Festa Básico'"
            ).fetchone()
        expected_cakes = sum(
            product["category"] == "Bolos personalizados"
            for product in PRODUTOS_PDF
        )
        self.assertEqual(count, expected_cakes)
        self.assertEqual(menu_product, (9000, "kg", 1.5, 0.1))
        image_response = self.client.get("/static/img/catalogo/bolo-ganache.jpg")
        self.assertEqual(image_response.status_code, 200)
        image_response.close()
        self.assertEqual(
            kit,
            (42000, "/static/img/catalogo/kit-festa-basico.jpg"),
        )

    def test_kg_product_uses_decimal_quantity_and_fifty_percent_deposit(self):
        with closing(sqlite3.connect(self.app.config["DATABASE"])) as connection:
            product_id = connection.execute(
                "SELECT id FROM products WHERE name = ?",
                ("Bolo personalizado — Brigadeiro",),
            ).fetchone()[0]
        data = {
            "name": "Cliente de teste",
            "whatsapp": "(11) 99999-1234",
            "event_date": (date.today() + timedelta(days=3)).isoformat(),
            "occasion": "Aniversário",
            f"product_{product_id}": "1.4",
        }
        response = self.client.post("/encomenda", data=data)
        self.assertEqual(response.status_code, 400)
        self.assertIn(b"pedido m\xc3\xadnimo de 1,5 kg", response.data)

        data[f"product_{product_id}"] = "1.5"
        response = self.client.post("/encomenda", data=data)
        self.assertEqual(response.status_code, 201)
        self.assertIn(b"R$ 135,00", response.data)
        self.assertIn(b"50%", response.data)
        self.assertIn(b"R$ 67,50", response.data)
        with closing(sqlite3.connect(self.app.config["DATABASE"])) as connection:
            order_item = connection.execute(
                "SELECT quantity, unit_label FROM order_items"
            ).fetchone()
        self.assertEqual(order_item, (1.5, "kg"))

    def test_gourmet_minimum_is_applied_to_category_total(self):
        with closing(sqlite3.connect(self.app.config["DATABASE"])) as connection:
            product_id = connection.execute(
                "SELECT id FROM products WHERE category = 'Doces gourmet' LIMIT 1"
            ).fetchone()[0]
        data = {
            "name": "Cliente de teste",
            "whatsapp": "(11) 99999-1234",
            "event_date": (date.today() + timedelta(days=3)).isoformat(),
            "occasion": "Aniversário",
            f"product_{product_id}": "1",
        }
        response = self.client.post("/encomenda", data=data)
        self.assertEqual(response.status_code, 400)
        self.assertIn(b"m\xc3\xadnimo total de 25", response.data)

        data[f"product_{product_id}"] = "25"
        response = self.client.post("/encomenda", data=data)
        self.assertEqual(response.status_code, 201)

    def test_legacy_products_table_is_migrated_without_data_loss(self):
        legacy_database = Path(self.temporary_directory.name) / "legacy.sqlite3"
        with closing(sqlite3.connect(legacy_database)) as connection:
            connection.execute(
                "CREATE TABLE products (id INTEGER PRIMARY KEY, name TEXT NOT NULL, "
                "description TEXT NOT NULL DEFAULT '', price_cents INTEGER NOT NULL, "
                "image_url TEXT NOT NULL DEFAULT '', active INTEGER NOT NULL DEFAULT 1)"
            )
            connection.execute(
                "INSERT INTO products (name, price_cents) VALUES ('Produto antigo', 5000)"
            )
            connection.commit()

        initialize_database(legacy_database)
        with closing(sqlite3.connect(legacy_database)) as connection:
            columns = {
                row[1] for row in connection.execute("PRAGMA table_info(products)")
            }
            existing = connection.execute(
                "SELECT name, price_cents, category FROM products WHERE name = 'Produto antigo'"
            ).fetchone()
        self.assertIn("category", columns)
        self.assertEqual(existing, ("Produto antigo", 5000, ""))


if __name__ == "__main__":
    unittest.main()
