def _product(name, category, description, price_cents, unit_label="unidade",
             minimum_quantity=1, quantity_step=1, image_url="", featured=0):
    return {
        "name": name,
        "category": category,
        "description": description,
        "price_cents": price_cents,
        "unit_label": unit_label,
        "minimum_quantity": minimum_quantity,
        "quantity_step": quantity_step,
        "image_url": image_url,
        "featured": featured,
    }


_CAKE_NOTE = (
    "Preço por kg. Massa de baunilha ou chocolate; cobertura de chantilly ou "
    "chantininho. Pedido mínimo de 1,5 kg. Decoração e topo cobrados à parte."
)
_GANACHE_NOTE = (
    "Preço por kg. Recheio e cobertura de ganache. Pedido mínimo de 2 kg; "
    "topo e complementos cobrados à parte."
)
_PASTA_AMERICANA_NOTE = (
    "Preço por kg. Pedido mínimo de 2,5 kg. Personalização e decoração podem "
    "alterar o valor final."
)
_CAKE_IMAGE = "/static/img/catalogo/bolo-ganache.jpg"

PRODUTOS_PDF = []
for _flavor in (
    "Mousse de morango",
    "Mousse de limão",
    "Mousse de maracujá",
    "Doce de leite",
    "Mousse de ninho",
    "Prestígio",
    "Brigadeiro",
    "Brigadeiro de ninho",
):
    PRODUTOS_PDF.append(
        _product(
            f"Bolo personalizado — {_flavor}",
            "Bolos personalizados",
            f"{_CAKE_NOTE} Recheio: {_flavor}.",
            9000,
            "kg",
            1.5,
            0.1,
            _CAKE_IMAGE,
            int(_flavor == "Brigadeiro"),
        )
    )

for _flavor in (
    "Doce de leite com ameixa",
    "Creme belga",
    "Ganache",
    "Brigadeiro com morango",
    "Ninho com morango",
    "Abacaxi com creme",
    "Abacaxi com doce de leite",
    "Brigadeiro com mousse de morango",
    "Brigadeiro com mousse de maracujá",
    "Mousse de chocolate",
    "Floresta negra",
    "Floresta branca",
):
    PRODUTOS_PDF.append(
        _product(
            f"Bolo personalizado — {_flavor}",
            "Bolos personalizados",
            f"{_CAKE_NOTE} Recheio: {_flavor}.",
            9500,
            "kg",
            1.5,
            0.1,
            _CAKE_IMAGE,
        )
    )

for _flavor, _price in (
    ("Trufa ao leite", 10000),
    ("Trufa de maracujá", 10000),
    ("Trufa de morango", 10000),
    ("Ninho com Oreo", 10500),
    ("Nozes com doce de leite", 11500),
    ("Red velvet com cinco leites e geleia de morango", 11500),
    ("Ninho com Nutella", 13000),
    ("Pistache", 14000),
):
    PRODUTOS_PDF.append(
        _product(
            f"Bolo personalizado — {_flavor}",
            "Bolos personalizados",
            f"{_CAKE_NOTE} Recheio: {_flavor}.",
            _price,
            "kg",
            1.5,
            0.1,
            _CAKE_IMAGE,
        )
    )

PRODUTOS_PDF.extend(
    [
        _product(
            "Bolo com recheio e cobertura de ganache",
            "Bolos com ganache",
            _GANACHE_NOTE,
            14000,
            "kg",
            2,
            0.1,
            _CAKE_IMAGE,
            1,
        ),
        _product(
            "Mini bolo",
            "Mini bolos",
            "900 g, aproximadamente 8 fatias. Chantilly, acetato e decoração Flork.",
            9000,
            "unidade",
            1,
            1,
            "/static/img/catalogo/mini-bolo.jpg",
            1,
        ),
    ]
)

for _flavor in (
    "Brigadeiro",
    "Prestígio",
    "Brigadeiro de ninho",
    "Doce de leite",
    "Trufa ao leite",
    "Trufa de morango",
    "Trufa de maracujá",
    "Nozes",
):
    PRODUTOS_PDF.append(
        _product(
            f"Bolo pasta americana — {_flavor}",
            "Bolos com pasta americana",
            f"{_PASTA_AMERICANA_NOTE} Recheio: {_flavor}.",
            16500,
            "kg",
            2.5,
            0.1,
            "/static/img/catalogo/bolo-tematico.jpg",
        )
    )

_CENTO_IMAGE = "/static/img/catalogo/doces-cento.jpg"
for _flavor, _price in (
    ("Brigadeiro", 12500),
    ("Beijinho", 12500),
    ("Brigadeiro de ninho", 13000),
    ("Bicho de pé", 13000),
    ("Cajuzinho", 13000),
    ("Casadinho", 13000),
):
    PRODUTOS_PDF.append(
        _product(
            f"Docinhos — {_flavor} (cento)",
            "Doces tradicionais — cento",
            "Doces na forminha nº 6, peso médio aproximado de 12 g cada. Preço por cento.",
            _price,
            "cento",
            1,
            1,
            _CENTO_IMAGE,
            int(_flavor == "Brigadeiro"),
        )
    )

_GOURMET_IMAGE = "/static/img/catalogo/doces-gourmet.jpg"
for _flavor, _price in (
    ("Brigadeiro com confeito belga", 280),
    ("Ninho com Nutella", 300),
    ("Surpresa de uva (massa de beijinho ou ninho)", 300),
    ("Brigadeiro de churros", 300),
    ("Beijinho de coco queimado", 300),
    ("Copinho de chocolate", 400),
    ("Olho de sogra", 350),
    ("Cajuzinho", 350),
    ("Brigadeiro de pistache", 400),
    ("Trufa", 450),
    ("Camafeu de nozes", 450),
    ("Bem-casado", 500),
):
    PRODUTOS_PDF.append(
        _product(
            f"Doce gourmet — {_flavor}",
            "Doces gourmet",
            "Forminha nº 5, peso médio aproximado de 25 g. Pedido mínimo total de 25 unidades.",
            _price,
            "unidade",
            1,
            1,
            _GOURMET_IMAGE,
            int(_flavor == "Brigadeiro com confeito belga"),
        )
    )

for _flavor, _price in (
    ("Mini cake donut", 700),
    ("Mini cake donut com confeito", 900),
    ("Trufa personalizada", 1100),
    ("Mini pão de mel", 1400),
    ("Cupcake com creme e topper de papel", 1400),
    ("Cupcake com pasta americana", 1800),
    ("Pirulito personalizado", 2200),
    ("Pão de mel no palito", 2200),
    ("Maçã de chocolate", 2200),
    ("Letreiro de chocolate", 2200),
    ("Pão de mel cenário", 2400),
    ("Pão de mel formato paleta", 2400),
):
    PRODUTOS_PDF.append(
        _product(
            _flavor,
            "Doces personalizados",
            "Pedido mínimo de 5 unidades por item. Doces modelados em 3D: consulte a confeitaria.",
            _price,
            "unidade",
            5,
            1,
            "/static/img/catalogo/doces-personalizados.jpg",
        )
    )


PRODUTOS_NATAL = (
    ("Panetone trufado ao leite tradicional", "Panetones Trufados", "Peso aproximado: 1kg.", 9500),
    ("Panetone trufado de maracujá", "Panetones Trufados", "Peso aproximado: 1kg.", 9500),
    ("Panetone trufado sensação (tradicional com morango)", "Panetones Trufados", "Peso aproximado: 1kg.", 9500),
    ("Panetone trufado de ninho", "Panetones Trufados", "Peso aproximado: 1kg.", 9500),
    ("Panetone trufado de chocolate branco", "Panetones Trufados", "Peso aproximado: 1kg.", 10500),
    ("Panetone trufado de ninho com nozes", "Panetones Trufados", "Peso aproximado: 1kg.", 11500),
    ("Panetone trufado tradicional com nozes", "Panetones Trufados", "Peso aproximado: 1kg.", 11500),
    ("Panetone trufado com Nutella", "Panetones Trufados", "Peso aproximado: 1kg.", 13500),
    ("Panetone trufado de pistache", "Panetones Trufados", "Peso aproximado: 1kg.", 15000),
    ("Mini panetone trufado ao leite tradicional", "Mini Panetones Trufados", "Peso aproximado: 300g.", 3500),
    ("Mini panetone trufado de maracujá", "Mini Panetones Trufados", "Peso aproximado: 300g.", 3500),
    ("Mini panetone trufado sensação (tradicional com morango)", "Mini Panetones Trufados", "Peso aproximado: 300g.", 3500),
    ("Mini panetone trufado de ninho", "Mini Panetones Trufados", "Peso aproximado: 300g.", 3500),
    ("Mini panetone trufado de chocolate branco", "Mini Panetones Trufados", "Peso aproximado: 300g.", 4200),
    ("Mini panetone trufado de ninho com nozes", "Mini Panetones Trufados", "Peso aproximado: 300g.", 4500),
    ("Mini panetone trufado tradicional com nozes", "Mini Panetones Trufados", "Peso aproximado: 300g.", 4500),
    ("Mini panetone trufado com Nutella", "Mini Panetones Trufados", "Peso aproximado: 300g.", 5000),
    ("Mini panetone trufado de pistache", "Mini Panetones Trufados", "Peso aproximado: 300g.", 5500),
    ("Pudim de leite condensado", "Sobremesas na Travessa", "", 7500),
    ("Banoffe", "Sobremesas na Travessa", "", 12000),
    ("Surpresa de uva", "Sobremesas na Travessa", "", 12000),
    ("Pavê de biscoito champanhe (creme de ninho com morangos)", "Sobremesas na Travessa", "", 13000),
    ("Pavê de biscoito champanhe (creme e ganache com raspas de chocolate)", "Sobremesas na Travessa", "", 13000),
    ("Torta de limão", "Sobremesas na Travessa", "", 13500),
    ("Ninho com morango e suspiro", "Sobremesas na Travessa", "", 13500),
    ("Brownie, brigadeiro e morango", "Sobremesas na Travessa", "", 16000),
    ("Sobremesa na taça red velvet", "Sobremesa na Taça", "", 16000),
    ("Sobremesa na taça de nozes", "Sobremesa na Taça", "", 16000),
    ("Panetone na taça", "Sobremesa na Taça", "", 16000),
    ("Guirlanda de brownie", "Guirlanda de Brownie", "", 18000),
    ("Bolo confeitado com topo natalino (consultar sabores)", "Bolo Confeitado", "Peso aproximado: 1.5kg.", 15000),
    ("Mini donuts", "Mimos e Presentes Individuais", "", 900),
    ("Trufa", "Mimos e Presentes Individuais", "", 900),
    ("Mini pão de mel", "Mimos e Presentes Individuais", "", 1300),
    ("Cupcake", "Mimos e Presentes Individuais", "", 1800),
    ("Pirulito", "Mimos e Presentes Individuais", "", 2200),
    ("Pão de mel no palito", "Mimos e Presentes Individuais", "", 2400),
    ("Caixa com 2 pães de mel", "Mimos e Presentes Individuais", "", 4500),
)

KITS_INICIAIS = (
    (
        "Kit Festa Básico",
        "1,5 kg de bolo com topo, 5 pães de mel no palito, 5 pirulitos e 5 cupcakes.",
        42000,
        "/static/img/catalogo/kit-festa-basico.jpg",
    ),
    (
        "Kit Festa Completo",
        "3 kg de bolo com topo, 5 pães de mel no palito, 5 pirulitos, 5 cupcakes, "
        "10 mini pães de mel e 10 mini cake donuts.",
        72000,
        "/static/img/catalogo/kit-festa-completo.jpg",
    ),
)


def seed_initial_data(connection):
    """Insert confirmed menu items without replacing existing catalog entries."""
    for product in PRODUTOS_PDF:
        exists = connection.execute(
            "SELECT 1 FROM products WHERE name = ? AND category = ? LIMIT 1",
            (product["name"], product["category"]),
        ).fetchone()
        if not exists:
            connection.execute(
                "INSERT INTO products "
                "(name, category, description, price_cents, image_url, unit_label, "
                "minimum_quantity, quantity_step, featured) "
                "VALUES (:name, :category, :description, :price_cents, :image_url, "
                ":unit_label, :minimum_quantity, :quantity_step, :featured)",
                product,
            )
        else:
            connection.execute(
                "UPDATE products SET image_url = CASE WHEN image_url = '' "
                "THEN :image_url ELSE image_url END, unit_label = :unit_label, "
                "minimum_quantity = :minimum_quantity, quantity_step = :quantity_step, "
                "featured = CASE WHEN :featured = 1 THEN 1 ELSE featured END "
                "WHERE name = :name AND category = :category",
                product,
            )

    for name, category, description, price_cents in PRODUTOS_NATAL:
        exists = connection.execute(
            "SELECT 1 FROM products WHERE name = ? AND category = ? LIMIT 1",
            (name, category),
        ).fetchone()
        if not exists:
            connection.execute(
                "INSERT INTO products "
                "(name, category, description, price_cents, image_url) "
                "VALUES (?, ?, ?, ?, '')",
                (name, category, description, price_cents),
            )

    for kit in KITS_INICIAIS:
        exists = connection.execute(
            "SELECT 1 FROM kits WHERE name = ? LIMIT 1", (kit[0],)
        ).fetchone()
        if not exists:
            connection.execute(
                "INSERT INTO kits "
                "(name, description, price_cents, image_url, unit_label, featured) "
                "VALUES (?, ?, ?, ?, 'kit', 1)",
                kit,
            )
