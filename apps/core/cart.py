"""Session cart: add, update, remove and totals.

The cart only keeps the product slug, quantity and note per line. Product data
(title, price, picture) is read from the catalog when the cart is rendered, so a
price change is reflected right away and an unknown slug is dropped safely.
"""

from .products import get_product

CART_SESSION_KEY = "cart"
MAX_QTY = 20
MAX_NOTE = 200

_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")


def _to_int(value, default=None):
    if isinstance(value, str):
        value = value.translate(_DIGITS).strip()
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _clean_qty(value, default=1):
    number = _to_int(value, default)
    if number is None:
        number = default
    return max(1, min(MAX_QTY, number))


def _raw(session):
    raw = session.get(CART_SESSION_KEY)
    return raw if isinstance(raw, dict) else {}


def _save(session, data):
    session[CART_SESSION_KEY] = data
    session.modified = True


def add_item(session, slug, qty=1, note="") -> bool:
    """Add a product to the cart (or raise its quantity). False for unknown slugs."""
    product = get_product(slug)
    if product is None:
        return False
    data = _raw(session)
    entry = data.get(product["slug"])
    if not isinstance(entry, dict):
        entry = {"qty": 0, "note": ""}
    current = _to_int(entry.get("qty"), 0) or 0
    entry["qty"] = _clean_qty(current + _clean_qty(qty, 1))
    if note:
        entry["note"] = (note or "").strip()[:MAX_NOTE]
    data[product["slug"]] = entry
    _save(session, data)
    return True


def update_item(session, slug, qty=None, note=None, remove=False):
    """Change one line. Returns a small dict, or None when the line is not in the cart."""
    product = get_product(slug)
    data = _raw(session)
    if product is None or product["slug"] not in data:
        return None
    slug = product["slug"]

    if remove:
        data.pop(slug, None)
        _save(session, data)
        return {"slug": slug, "removed": True}

    entry = data[slug] if isinstance(data[slug], dict) else {"qty": 1, "note": ""}
    if qty is not None:
        value = _to_int(qty)
        if value is None:
            value = _to_int(entry.get("qty"), 1)
        if value < 1:
            data.pop(slug, None)
            _save(session, data)
            return {"slug": slug, "removed": True}
        entry["qty"] = min(MAX_QTY, value)
    else:
        entry["qty"] = _clean_qty(entry.get("qty"), 1)
    if note is not None:
        entry["note"] = (note or "").strip()[:MAX_NOTE]
    data[slug] = entry
    _save(session, data)
    return {"slug": slug, "removed": False, "qty": entry["qty"]}


def remove_item(session, slug):
    product = get_product(slug)
    data = _raw(session)
    key = product["slug"] if product else (slug or "").strip().lower()
    if key in data:
        data.pop(key, None)
        _save(session, data)


def clear(session):
    if CART_SESSION_KEY in session:
        del session[CART_SESSION_KEY]
        session.modified = True


def summary(session):
    """Cart lines resolved with the catalog, plus count, line count and subtotal."""
    data = _raw(session)
    items = []
    subtotal = 0
    count = 0
    for slug, entry in data.items():
        product = get_product(slug)
        if product is None or not isinstance(entry, dict):
            continue
        qty = _clean_qty(entry.get("qty"), 1)
        unit_price = int(product.get("price") or 0)
        line_total = unit_price * qty
        subtotal += line_total
        count += qty
        items.append(
            {
                "slug": product["slug"],
                "product": product,
                "title": product["title"],
                "image": product["image"],
                "category_title": product["category_title"],
                "style": product["style"],
                "unit": product["unit"],
                "unit_price": unit_price,
                "qty": qty,
                "note": (entry.get("note") or "")[:MAX_NOTE],
                "line_total": line_total,
            }
        )
    return {"items": items, "count": count, "lines": len(items), "subtotal": subtotal}
