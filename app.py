import os
import re
import secrets
import sqlite3
import unicodedata
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from functools import wraps
from pathlib import Path
from urllib.parse import quote, urlparse

from flask import (
    Flask,
    abort,
    current_app,
    flash,
    g,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from flask_wtf.csrf import CSRFProtect
from werkzeug.security import check_password_hash

from dados_iniciais import seed_initial_data


BASE_DIR = Path(__file__).resolve().parent
OCCASIONS = ("Aniversário", "Casamento", "Comemoração", "Outro")
ORDER_STATUSES = (
    ("nova", "Nova"),
    ("confirmada", "Confirmada"),
    ("em_preparo", "Em preparo"),
    ("concluida", "Concluída"),
    ("cancelada", "Cancelada"),
)
CATEGORIES_WITHOUT_DIMENSIONS = (
    "Sobremesas na Travessa",
    "Sobremesa na Taça",
    "Guirlanda de Brownie",
    "Mimos e Presentes Individuais",
)
csrf = CSRFProtect()


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY") or secrets.token_hex(32),
        DATABASE=os.environ.get("DATABASE_PATH", str(BASE_DIR / "confeitaria.sqlite3")),
        WHATSAPP_NUMBER=os.environ.get("WHATSAPP_NUMBER") or "5511991881498",
        ADMIN_PASSWORD_HASH=os.environ.get("ADMIN_PASSWORD_HASH", ""),
        DAILY_CAPACITY=int(os.environ.get("DAILY_CAPACITY", "3")),
        DEPOSIT_PERCENTAGE=50,
        CATEGORY_MINIMUMS={"Doces gourmet": Decimal("25")},
        COOKIE_SECURE=os.environ.get("COOKIE_SECURE", "0") == "1",
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        WTF_CSRF_ENABLED=True,
    )
    if test_config:
        app.config.update(test_config)
    if app.config["DAILY_CAPACITY"] < 1:
        raise ValueError("DAILY_CAPACITY deve ser pelo menos 1.")

    app.config["SESSION_COOKIE_SECURE"] = app.config["COOKIE_SECURE"]
    csrf.init_app(app)
    initialize_database(app.config["DATABASE"])

    @app.template_filter("brl")
    def format_brl(cents):
        value = Decimal(cents or 0) / Decimal(100)
        return "R$ {:,.2f}".format(value).replace(",", "X").replace(".", ",").replace("X", ".")

    @app.template_filter("quantity")
    def format_quantity(value):
        return format(Decimal(str(value)).normalize(), "f").replace(".", ",")

    @app.template_filter("unit_name")
    def format_unit_name(unit, quantity=1):
        labels = {
            "kg": ("kg", "kg"),
            "cento": ("cento", "centos"),
            "unidade": ("unidade", "unidades"),
            "kit": ("kit", "kits"),
        }
        singular, plural = labels.get(unit, (unit, f"{unit}s"))
        return singular if Decimal(str(quantity)) == 1 else plural

    @app.template_filter("price_unit")
    def format_price_unit(unit):
        return {"kg": "/ kg", "cento": "/ cento", "unidade": "/ unidade", "kit": "/ kit"}.get(
            unit, f"/ {unit}"
        )

    @app.context_processor
    def inject_business_settings():
        number = re.sub(r"[^0-9]", "", app.config["WHATSAPP_NUMBER"])
        if number.startswith("55") and len(number) == 13:
            local = number[2:]
            display_number = f"({local[:2]}) {local[2:7]}-{local[7:]}"
        else:
            display_number = number
        return {
            "whatsapp_url": f"https://wa.me/{number}" if number else None,
            "whatsapp_display": display_number,
            "today_plus_three": (date.today() + timedelta(days=3)).isoformat(),
        }

    @app.teardown_appcontext
    def close_database(_error=None):
        db = g.pop("db", None)
        if db is not None:
            db.close()

    def login_required(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if not session.get("admin_authenticated"):
                return redirect(url_for("admin_login", next=request.path))
            return view(*args, **kwargs)

        return wrapped

    def catalog_rows(table):
        if table not in ("products", "kits"):
            raise ValueError("Tabela de catálogo inválida.")
        ordering = "category COLLATE NOCASE, name COLLATE NOCASE" if table == "products" else "name COLLATE NOCASE"
        return get_db().execute(
            f"SELECT * FROM {table} WHERE active = 1 ORDER BY {ordering}"
        ).fetchall()

    def record_daily_metric(metric):
        db = get_db()
        columns = {
            "page_views": (1, 0),
            "capacity_rejections": (0, 1),
        }
        if metric not in columns:
            raise ValueError("Métrica inválida.")
        page_views, capacity_rejections = columns[metric]
        db.execute(
            "INSERT INTO daily_metrics (metric_date, page_views, capacity_rejections) "
            "VALUES (?, ?, ?) ON CONFLICT(metric_date) DO UPDATE SET "
            "page_views = daily_metrics.page_views + excluded.page_views, "
            "capacity_rejections = daily_metrics.capacity_rejections + excluded.capacity_rejections",
            (date.today().isoformat(), page_views, capacity_rejections),
        )
        db.commit()

    def find_available_date(db, requested_day, capacity_default, excluded_day=None):
        for offset in range(1, 31):
            candidate = requested_day + timedelta(days=offset)
            if candidate.isoformat() == excluded_day:
                continue
            row = db.execute(
                "SELECT capacity, blocked FROM agenda WHERE event_date = ?",
                (candidate.isoformat(),),
            ).fetchone()
            if row and row["blocked"]:
                continue
            capacity = row["capacity"] if row else capacity_default
            booked = db.execute(
                "SELECT COUNT(*) FROM orders WHERE event_date = ? "
                "AND status != 'cancelada'",
                (candidate.isoformat(),),
            ).fetchone()[0]
            if booked < capacity:
                return candidate
        return None

    @app.get("/")
    def home():
        db = get_db()
        record_daily_metric("page_views")
        products = catalog_rows("products")
        products_by_category = {}
        for product in products:
            products_by_category.setdefault(product["category"] or "Outros", []).append(product)
        category_sections = [
            {
                "name": category,
                "slug": unicodedata.normalize("NFKD", category)
                .encode("ascii", "ignore")
                .decode("ascii")
                .lower()
                .replace(" ", "-"),
            }
            for category in products_by_category
        ]
        return render_template(
            "index.html",
            products_by_category=products_by_category,
            category_sections=category_sections,
            categories_without_dimensions=CATEGORIES_WITHOUT_DIMENSIONS,
            featured_products=db.execute(
                "SELECT * FROM products WHERE active = 1 AND featured = 1 "
                "ORDER BY id LIMIT 6"
            ).fetchall(),
            kits=catalog_rows("kits"),
            hero_image=os.environ.get(
                "HERO_IMAGE_URL", "/static/img/catalogo/doces-capa.jpg"
            ),
            blocked_dates=db.execute(
                "SELECT event_date FROM agenda WHERE blocked = 1 AND event_date >= ? "
                "ORDER BY event_date",
                (date.today().isoformat(),),
            ).fetchall(),
        )

    @app.route("/encomenda", methods=["GET", "POST"])
    def encomenda():
        products = catalog_rows("products")
        kits = catalog_rows("kits")
        product_groups = {}
        for product in products:
            product_groups.setdefault(product["category"] or "Outros", []).append(product)
        if request.method == "GET":
            return render_template(
                "encomenda.html",
                products=products,
                product_groups=product_groups,
                kits=kits,
                occasions=OCCASIONS,
                form={},
                category_minimums=app.config["CATEGORY_MINIMUMS"],
                categories_without_dimensions=CATEGORIES_WITHOUT_DIMENSIONS,
            )

        form = request.form
        name = form.get("name", "").strip()
        phone = re.sub(r"[^0-9]", "", form.get("whatsapp", ""))
        raw_date = form.get("event_date", "")
        occasion = form.get("occasion", "")
        theme = form.get("theme", "").strip()
        observations = form.get("observations", "").strip()

        errors = []
        if not name or len(name) > 120:
            errors.append("Informe seu nome (até 120 caracteres).")
        if not 10 <= len(phone) <= 13:
            errors.append("Informe um WhatsApp válido com DDD.")
        if occasion not in OCCASIONS:
            errors.append("Selecione uma ocasião válida.")
        if len(theme) > 160 or len(observations) > 1500:
            errors.append("O tema ou as observações excedem o limite permitido.")
        try:
            event_date = date.fromisoformat(raw_date)
        except ValueError:
            event_date = None
            errors.append("Informe uma data válida para o evento.")
        if event_date and event_date < date.today() + timedelta(days=3):
            errors.append("Para preparar seu pedido, precisamos de pelo menos 3 dias.")

        selected_items = []
        for kind, entries in (("product", products), ("kit", kits)):
            allowed = {str(item["id"]): item for item in entries}
            for key, raw_quantity in form.items():
                prefix = f"{kind}_"
                if not key.startswith(prefix) or not raw_quantity:
                    continue
                item_id = key[len(prefix):]
                if item_id not in allowed:
                    errors.append("Um dos itens selecionados não está disponível.")
                    continue
                item = allowed[item_id]
                try:
                    quantity = Decimal(raw_quantity.replace(",", "."))
                except InvalidOperation:
                    quantity = Decimal(0)
                minimum = Decimal(str(item["minimum_quantity"]))
                step = Decimal(str(item["quantity_step"]))
                if (
                    not quantity.is_finite()
                    or quantity < minimum
                    or quantity > Decimal("1000")
                    or step <= 0
                    or (quantity - minimum) % step != 0
                ):
                    errors.append(
                        f"{item['name']}: pedido mínimo de "
                        f"{format_quantity(minimum)} {format_unit_name(item['unit_label'], minimum)}."
                    )
                    continue
                selected_items.append(
                    {
                        "kind": kind,
                        "id": item["id"],
                        "name": item["name"],
                        "category": item["category"] if kind == "product" else "",
                        "unit_price_cents": item["price_cents"],
                        "quantity": quantity,
                        "unit_label": item["unit_label"],
                        "line_total_cents": int(
                            (Decimal(item["price_cents"]) * quantity).quantize(
                                Decimal("1"), rounding=ROUND_HALF_UP
                            )
                        ),
                    }
                )
        if not selected_items:
            errors.append("Escolha ao menos um produto ou kit.")
        for category, minimum_quantity in app.config["CATEGORY_MINIMUMS"].items():
            category_quantity = sum(
                (
                    item["quantity"]
                    for item in selected_items
                    if item["category"] == category
                ),
                Decimal(0),
            )
            if 0 < category_quantity < minimum_quantity:
                errors.append(
                    f"Doces gourmet: o pedido mínimo é de "
                    f"{format_quantity(minimum_quantity)} unidades no total."
                )

        if errors:
            for error in dict.fromkeys(errors):
                flash(error, "danger")
            return render_template(
                "encomenda.html",
                products=products,
                product_groups=product_groups,
                kits=kits,
                occasions=OCCASIONS,
                form=form,
                category_minimums=app.config["CATEGORY_MINIMUMS"],
                categories_without_dimensions=CATEGORIES_WITHOUT_DIMENSIONS,
            ), 400

        total_cents = sum(item["line_total_cents"] for item in selected_items)
        deposit_cents = int(
            (
                Decimal(total_cents)
                * Decimal(app.config["DEPOSIT_PERCENTAGE"])
                / Decimal(100)
            ).quantize(
                Decimal("1"), rounding=ROUND_HALF_UP
            )
        )
        db = get_db()
        try:
            db.execute("BEGIN IMMEDIATE")
            day_row = db.execute(
                "SELECT capacity, blocked FROM agenda WHERE event_date = ?",
                (event_date.isoformat(),),
            ).fetchone()
            if day_row and day_row["blocked"]:
                db.rollback()
                record_daily_metric("capacity_rejections")
                alternative = find_available_date(
                    db, event_date, app.config["DAILY_CAPACITY"], event_date.isoformat()
                )
                flash(
                    "Essa data está bloqueada. "
                    + (
                        f"Que tal {alternative.strftime('%d/%m/%Y')}?"
                        if alternative
                        else "No momento não encontramos outra data livre nos próximos 30 dias."
                    ),
                    "warning",
                )
                return render_template(
                    "encomenda.html",
                    products=products,
                    product_groups=product_groups,
                    kits=kits,
                    occasions=OCCASIONS,
                    form=form,
                    suggested_date=alternative.isoformat() if alternative else None,
                    category_minimums=app.config["CATEGORY_MINIMUMS"],
                    categories_without_dimensions=CATEGORIES_WITHOUT_DIMENSIONS,
                ), 409

            capacity = day_row["capacity"] if day_row else app.config["DAILY_CAPACITY"]
            booked = db.execute(
                "SELECT COUNT(*) FROM orders WHERE event_date = ? AND status != 'cancelada'",
                (event_date.isoformat(),),
            ).fetchone()[0]
            if booked >= capacity:
                db.rollback()
                record_daily_metric("capacity_rejections")
                alternative = find_available_date(
                    db, event_date, app.config["DAILY_CAPACITY"], event_date.isoformat()
                )
                flash(
                    "Essa data já atingiu a capacidade de encomendas. "
                    + (
                        f"Temos disponibilidade em {alternative.strftime('%d/%m/%Y')}."
                        if alternative
                        else "No momento não encontramos outra data livre nos próximos 30 dias."
                    ),
                    "warning",
                )
                return render_template(
                    "encomenda.html",
                    products=products,
                    product_groups=product_groups,
                    kits=kits,
                    occasions=OCCASIONS,
                    form=form,
                    suggested_date=alternative.isoformat() if alternative else None,
                    category_minimums=app.config["CATEGORY_MINIMUMS"],
                    categories_without_dimensions=CATEGORIES_WITHOUT_DIMENSIONS,
                ), 409

            cursor = db.execute(
                "INSERT INTO orders "
                "(customer_name, whatsapp, event_date, occasion, theme, observations, "
                "estimated_total_cents, deposit_suggested_cents, status) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'nova')",
                (
                    name,
                    phone,
                    event_date.isoformat(),
                    occasion,
                    theme,
                    observations,
                    total_cents,
                    deposit_cents,
                ),
            )
            order_id = cursor.lastrowid
            db.executemany(
                "INSERT INTO order_items "
                "(order_id, item_type, item_id, item_name, unit_price_cents, quantity, unit_label) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                [
                    (
                        order_id,
                        item["kind"],
                        item["id"],
                        item["name"],
                        item["unit_price_cents"],
                        float(item["quantity"]),
                        item["unit_label"],
                    )
                    for item in selected_items
                ],
            )
            db.commit()
        except sqlite3.Error:
            db.rollback()
            raise

        lines = [
            f"Olá! Fiz uma solicitação de encomenda no site da Bolo Brigadeiro & Cia.",
            f"Pedido #{order_id} - {name}",
            f"Evento: {occasion} em {event_date.strftime('%d/%m/%Y')}",
        ]
        if theme:
            lines.append(f"Tema: {theme}")
        lines.extend(
            f"{format_quantity(item['quantity'])} "
            f"{format_unit_name(item['unit_label'], item['quantity'])} "
            f"{item['name']} - R$ {item['line_total_cents'] / 100:.2f}"
            for item in selected_items
        )
        lines.extend(
            [
                f"Estimativa: R$ {total_cents / 100:.2f}",
                f"Sinal sugerido ({app.config['DEPOSIT_PERCENTAGE']}%): "
                f"R$ {deposit_cents / 100:.2f}",
                f"Meu WhatsApp: {phone}",
            ]
        )
        if observations:
            lines.append(f"Observações: {observations}")
        whatsapp_number = re.sub(r"[^0-9]", "", app.config["WHATSAPP_NUMBER"])
        whatsapp_order_url = (
            f"https://wa.me/{whatsapp_number}?text={quote(chr(10).join(lines))}"
            if whatsapp_number
            else None
        )
        return render_template(
            "encomenda_sucesso.html",
            order_id=order_id,
            total_cents=total_cents,
            deposit_cents=deposit_cents,
            whatsapp_order_url=whatsapp_order_url,
            deposit_percentage=app.config["DEPOSIT_PERCENTAGE"],
        ), 201

    @app.route("/admin/login", methods=["GET", "POST"])
    def admin_login():
        if session.get("admin_authenticated"):
            return redirect(url_for("admin_dashboard"))
        if request.method == "POST":
            password_hash = app.config["ADMIN_PASSWORD_HASH"]
            password = request.form.get("password", "")
            if password_hash and check_password_hash(password_hash, password):
                session.clear()
                session["admin_authenticated"] = True
                return redirect(url_for("admin_dashboard"))
            flash(
                "Configure ADMIN_PASSWORD_HASH antes do primeiro acesso."
                if not password_hash
                else "Senha incorreta.",
                "danger",
            )
        return render_template("admin_login.html")

    @app.post("/admin/logout")
    @login_required
    def admin_logout():
        session.clear()
        return redirect(url_for("home"))

    @app.get("/admin")
    @login_required
    def admin_dashboard():
        db = get_db()
        monday = date.today() - timedelta(days=date.today().weekday())
        sunday = monday + timedelta(days=6)
        metrics = db.execute(
            "SELECT COALESCE(SUM(page_views), 0) AS page_views, "
            "COALESCE(SUM(capacity_rejections), 0) AS capacity_rejections "
            "FROM daily_metrics WHERE metric_date >= ?",
            ((date.today() - timedelta(days=29)).isoformat(),),
        ).fetchone()
        recent_orders = db.execute(
            "SELECT COUNT(*) FROM orders WHERE created_at >= datetime('now', '-30 days')"
        ).fetchone()[0]
        closed_orders = db.execute(
            "SELECT COUNT(*) FROM orders WHERE created_at >= datetime('now', '-30 days') "
            "AND status IN ('confirmada', 'em_preparo', 'concluida')"
        ).fetchone()[0]
        orders = db.execute(
            "SELECT * FROM orders ORDER BY event_date, created_at DESC"
        ).fetchall()
        order_items = {}
        for order in orders:
            order_items[order["id"]] = db.execute(
                "SELECT * FROM order_items WHERE order_id = ? ORDER BY id",
                (order["id"],),
            ).fetchall()
        week_orders = db.execute(
            "SELECT * FROM orders WHERE event_date BETWEEN ? AND ? "
            "AND status != 'cancelada' ORDER BY event_date, id",
            (monday.isoformat(), sunday.isoformat()),
        ).fetchall()
        agenda = db.execute(
            "SELECT * FROM agenda WHERE event_date >= ? ORDER BY event_date LIMIT 30",
            (date.today().isoformat(),),
        ).fetchall()
        return render_template(
            "admin.html",
            orders=orders,
            order_items=order_items,
            week_orders=week_orders,
            week_start=monday,
            week_end=sunday,
            agenda=agenda,
            products=db.execute("SELECT * FROM products ORDER BY name").fetchall(),
            kits=db.execute("SELECT * FROM kits ORDER BY name").fetchall(),
            statuses=ORDER_STATUSES,
            default_capacity=app.config["DAILY_CAPACITY"],
            metrics=metrics,
            recent_orders=recent_orders,
            closed_orders=closed_orders,
        )

    @app.post("/admin/pedidos/<int:order_id>")
    @login_required
    def update_order(order_id):
        db = get_db()
        status = request.form.get("status", "")
        if status not in {value for value, _label in ORDER_STATUSES}:
            abort(400, "Status inválido.")
        cursor = db.execute(
            "UPDATE orders SET status = ?, deposit_paid = ? WHERE id = ?",
            (status, int(request.form.get("deposit_paid") == "on"), order_id),
        )
        if cursor.rowcount == 0:
            abort(404)
        db.commit()
        flash("Pedido atualizado.", "success")
        return redirect(url_for("admin_dashboard"))

    @app.post("/admin/catalogo")
    @login_required
    def create_catalog_item():
        kind = request.form.get("kind", "")
        if kind not in ("product", "kit"):
            abort(400, "Tipo de item inválido.")
        name = request.form.get("name", "").strip()
        description = request.form.get("description", "").strip()
        category = request.form.get("category", "").strip()
        raw_price = request.form.get("price", "").strip().replace(",", ".")
        image_url = request.form.get("image_url", "").strip()
        if not name or len(name) > 120 or len(description) > 500 or len(category) > 80:
            flash("Informe um nome e uma descrição válida.", "danger")
            return redirect(url_for("admin_dashboard"))
        try:
            price = Decimal(raw_price).quantize(Decimal("0.01"))
            price_cents = int((price * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
        except InvalidOperation:
            price_cents = 0
        if price_cents <= 0:
            flash("Informe um preço maior que zero.", "danger")
            return redirect(url_for("admin_dashboard"))
        if image_url:
            parsed = urlparse(image_url)
            if not (parsed.scheme in ("https", "http") and parsed.netloc) and not image_url.startswith("/static/"):
                flash("A foto precisa usar uma URL http(s) ou um caminho /static/.", "danger")
                return redirect(url_for("admin_dashboard"))

        table = "products" if kind == "product" else "kits"
        db = get_db()
        if kind == "product":
            db.execute(
                "INSERT INTO products "
                "(name, category, description, price_cents, image_url) "
                "VALUES (?, ?, ?, ?, ?)",
                (name, category, description, price_cents, image_url),
            )
        else:
            db.execute(
                "INSERT INTO kits (name, description, price_cents, image_url) "
                "VALUES (?, ?, ?, ?)",
                (name, description, price_cents, image_url),
            )
        db.commit()
        flash("Item adicionado ao catálogo.", "success")
        return redirect(url_for("admin_dashboard"))

    @app.post("/admin/catalogo/<kind>/<int:item_id>/toggle")
    @login_required
    def toggle_catalog_item(kind, item_id):
        if kind not in ("products", "kits"):
            abort(404)
        db = get_db()
        cursor = db.execute(
            f"UPDATE {kind} SET active = 1 - active WHERE id = ?", (item_id,)
        )
        if cursor.rowcount == 0:
            abort(404)
        db.commit()
        flash("Disponibilidade do item atualizada.", "success")
        return redirect(url_for("admin_dashboard"))

    @app.post("/admin/catalogo/<kind>/<int:item_id>")
    @login_required
    def update_catalog_item(kind, item_id):
        if kind not in ("products", "kits"):
            abort(404)
        raw_price = request.form.get("price", "").strip().replace(",", ".")
        try:
            price = Decimal(raw_price).quantize(Decimal("0.01"))
            price_cents = int((price * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
        except InvalidOperation:
            price_cents = 0
        if price_cents <= 0:
            flash("Informe um preço maior que zero.", "danger")
            return redirect(url_for("admin_dashboard"))
        db = get_db()
        cursor = db.execute(
            f"UPDATE {kind} SET price_cents = ? WHERE id = ?", (price_cents, item_id)
        )
        if cursor.rowcount == 0:
            abort(404)
        db.commit()
        flash("Preço atualizado.", "success")
        return redirect(url_for("admin_dashboard"))

    @app.post("/admin/agenda")
    @login_required
    def update_agenda():
        try:
            event_date = date.fromisoformat(request.form.get("event_date", ""))
            capacity = int(request.form.get("capacity", ""))
        except ValueError:
            flash("Informe uma data e uma capacidade válidas.", "danger")
            return redirect(url_for("admin_dashboard"))
        note = request.form.get("note", "").strip()
        if event_date < date.today() or not 1 <= capacity <= 100 or len(note) > 160:
            flash("Use uma data futura, capacidade entre 1 e 100 e nota de até 160 caracteres.", "danger")
            return redirect(url_for("admin_dashboard"))
        db = get_db()
        db.execute(
            "INSERT INTO agenda (event_date, capacity, blocked, note) VALUES (?, ?, ?, ?) "
            "ON CONFLICT(event_date) DO UPDATE SET capacity = excluded.capacity, "
            "blocked = excluded.blocked, note = excluded.note",
            (
                event_date.isoformat(),
                capacity,
                int(request.form.get("blocked") == "on"),
                note,
            ),
        )
        db.commit()
        flash("Agenda atualizada.", "success")
        return redirect(url_for("admin_dashboard"))

    return app


def get_db():
    if "db" not in g:
        db_path = Path(current_app.config["DATABASE"])
        db_path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(db_path, timeout=15)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA busy_timeout = 15000")
        g.db = connection
    return g.db


def initialize_database(database_path):
    path = Path(database_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path)
    try:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                category TEXT NOT NULL DEFAULT '',
                description TEXT NOT NULL DEFAULT '',
                price_cents INTEGER NOT NULL CHECK (price_cents > 0),
                image_url TEXT NOT NULL DEFAULT '',
                active INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1)),
                unit_label TEXT NOT NULL DEFAULT 'unidade',
                minimum_quantity REAL NOT NULL DEFAULT 1,
                quantity_step REAL NOT NULL DEFAULT 1,
                featured INTEGER NOT NULL DEFAULT 0 CHECK (featured IN (0, 1))
            );
            CREATE TABLE IF NOT EXISTS kits (
                id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT '',
                price_cents INTEGER NOT NULL CHECK (price_cents > 0),
                image_url TEXT NOT NULL DEFAULT '',
                active INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1)),
                unit_label TEXT NOT NULL DEFAULT 'kit',
                minimum_quantity REAL NOT NULL DEFAULT 1,
                quantity_step REAL NOT NULL DEFAULT 1,
                featured INTEGER NOT NULL DEFAULT 0 CHECK (featured IN (0, 1))
            );
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY,
                customer_name TEXT NOT NULL,
                whatsapp TEXT NOT NULL,
                event_date TEXT NOT NULL,
                occasion TEXT NOT NULL,
                theme TEXT NOT NULL DEFAULT '',
                observations TEXT NOT NULL DEFAULT '',
                estimated_total_cents INTEGER NOT NULL,
                deposit_suggested_cents INTEGER NOT NULL,
                deposit_paid INTEGER NOT NULL DEFAULT 0 CHECK (deposit_paid IN (0, 1)),
                status TEXT NOT NULL DEFAULT 'nova'
                    CHECK (status IN ('nova', 'confirmada', 'em_preparo', 'concluida', 'cancelada')),
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS order_items (
                id INTEGER PRIMARY KEY,
                order_id INTEGER NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
                item_type TEXT NOT NULL CHECK (item_type IN ('product', 'kit')),
                item_id INTEGER NOT NULL,
                item_name TEXT NOT NULL,
                unit_price_cents INTEGER NOT NULL,
                quantity REAL NOT NULL CHECK (quantity > 0),
                unit_label TEXT NOT NULL DEFAULT 'unidade'
            );
            CREATE TABLE IF NOT EXISTS agenda (
                event_date TEXT PRIMARY KEY,
                capacity INTEGER NOT NULL CHECK (capacity BETWEEN 1 AND 100),
                blocked INTEGER NOT NULL DEFAULT 0 CHECK (blocked IN (0, 1)),
                note TEXT NOT NULL DEFAULT ''
            );
            CREATE TABLE IF NOT EXISTS daily_metrics (
                metric_date TEXT PRIMARY KEY,
                page_views INTEGER NOT NULL DEFAULT 0,
                capacity_rejections INTEGER NOT NULL DEFAULT 0
            );
            CREATE INDEX IF NOT EXISTS idx_orders_event_date ON orders(event_date);
            """
        )
        migrations = {
            "products": {
                "category": "TEXT NOT NULL DEFAULT ''",
                "unit_label": "TEXT NOT NULL DEFAULT 'unidade'",
                "minimum_quantity": "REAL NOT NULL DEFAULT 1",
                "quantity_step": "REAL NOT NULL DEFAULT 1",
                "featured": "INTEGER NOT NULL DEFAULT 0",
            },
            "kits": {
                "unit_label": "TEXT NOT NULL DEFAULT 'kit'",
                "minimum_quantity": "REAL NOT NULL DEFAULT 1",
                "quantity_step": "REAL NOT NULL DEFAULT 1",
                "featured": "INTEGER NOT NULL DEFAULT 0",
            },
            "order_items": {"unit_label": "TEXT NOT NULL DEFAULT 'unidade'"},
        }
        for table, columns in migrations.items():
            existing_columns = {
                column[1]
                for column in connection.execute(f"PRAGMA table_info({table})").fetchall()
            }
            for column, definition in columns.items():
                if column not in existing_columns:
                    connection.execute(
                        f"ALTER TABLE {table} ADD COLUMN {column} {definition}"
                    )
        seed_initial_data(connection)
        connection.commit()
    finally:
        connection.close()


app = create_app()
