"""Session cart: add, update, remove and totals.

The cart keeps one line per product and size. A line only stores the product
slug, the size slug, the quantity and a note. Title, price and picture are read
from the catalog when the cart is rendered, so an edit in the admin is reflected
right away and a line whose product or size disappeared is handled safely.
"""

from .products import default_size, get_product, get_size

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


def line_key(slug: str, size_slug: str = "") -> str:
    slug = (slug or "").strip().lower()
    size_slug = (size_slug or "").strip().lower()
    return f"{slug}:{size_slug}" if size_slug else slug


def split_key(key: str) -> tuple[str, str]:
    key = (key or "").strip().lower()
    if ":" in key:
        slug, size_slug = key.split(":", 1)
        return slug.strip(), size_slug.strip()
    return key, ""


def _raw(session):
    raw = session.get(CART_SESSION_KEY)
    return raw if isinstance(raw, dict) else {}


def _save(session, data):
    session[CART_SESSION_KEY] = data
    session.modified = True


def _resolve_key(data, key):
    """Find the stored line key. Exact key first, then a unique product match."""
    key = (key or "").strip().lower()
    if key in data:
        return key
    if not key or ":" in key:
        return None
    matches = [k for k in data if k.split(":", 1)[0] == key]
    return matches[0] if len(matches) == 1 else None


def add_item(session, slug, qty=1, note="", size_slug="") -> bool:
    """Add a product (and size) to the cart or raise its quantity. False for unknown slugs."""
    product = get_product(slug)
    if product is None:
        return False
    chosen = None
    if product["sizes"]:
        chosen = get_size(product, size_slug) or default_size(product)
        if chosen is None:
            return False
    chosen_slug = chosen["slug"] if chosen else ""
    key = line_key(product["slug"], chosen_slug)

    data = _raw(session)
    entry = data.get(key)
    if not isinstance(entry, dict):
        entry = {"qty": 0, "note": ""}
    current = _to_int(entry.get("qty"), 0) or 0
    entry["qty"] = _clean_qty(current + _clean_qty(qty, 1))
    if note:
        entry["note"] = (note or "").strip()[:MAX_NOTE]
    data[key] = entry
    _save(session, data)
    return True


def update_item(session, key, qty=None, note=None, remove=False):
    """Change one line. Returns a small dict, or None when the line is not in the cart."""
    data = _raw(session)
    resolved = _resolve_key(data, key)
    if resolved is None:
        return None

    if remove:
        data.pop(resolved, None)
        _save(session, data)
        return {"key": resolved, "removed": True}

    entry = data[resolved] if isinstance(data[resolved], dict) else {"qty": 1, "note": ""}
    if qty is not None:
        value = _to_int(qty)
        if value is None:
            value = _to_int(entry.get("qty"), 1)
        if value < 1:
            data.pop(resolved, None)
            _save(session, data)
            return {"key": resolved, "removed": True}
        entry["qty"] = min(MAX_QTY, value)
    else:
        entry["qty"] = _clean_qty(entry.get("qty"), 1)
    if note is not None:
        entry["note"] = (note or "").strip()[:MAX_NOTE]
    data[resolved] = entry
    _save(session, data)
    return {"key": resolved, "removed": False, "qty": entry["qty"]}


def remove_item(session, key):
    data = _raw(session)
    resolved = _resolve_key(data, key)
    if resolved is not None:
        data.pop(resolved, None)
        _save(session, data)


def clear(session):
    if CART_SESSION_KEY in session:
        del session[CART_SESSION_KEY]
        session.modified = True


class DbCartStore:
    """Adapter that lets the functions above work on a ``Cart`` database row.

    It has the same small interface as a Django session (get, in, item set/del,
    modified). Call ``save()`` after a change to write the row back.
    """

    def __init__(self, cart):
        self.cart = cart
        self.modified = False

    def get(self, key, default=None):
        data = self.cart.data if isinstance(self.cart.data, dict) else {}
        return data.get(key, default)

    def __contains__(self, key):
        data = self.cart.data if isinstance(self.cart.data, dict) else {}
        return key in data

    def __setitem__(self, key, value):
        data = dict(self.cart.data) if isinstance(self.cart.data, dict) else {}
        data[key] = value
        self.cart.data = data
        self.modified = True

    def __delitem__(self, key):
        data = dict(self.cart.data) if isinstance(self.cart.data, dict) else {}
        data.pop(key, None)
        self.cart.data = data
        self.modified = True

    def save(self):
        if self.modified:
            self.cart.save(update_fields=["data", "updated_at"])
            self.modified = False


def merge_sessions(target, source):
    """Move every line of one cart into another (quantities add up)."""
    incoming = _raw(source)
    if not incoming:
        clear(source)
        return
    data = dict(_raw(target))
    for key, entry in incoming.items():
        if not isinstance(entry, dict):
            continue
        qty = _clean_qty(entry.get("qty"), 1)
        note = (entry.get("note") or "")[:MAX_NOTE]
        current = data.get(key)
        if isinstance(current, dict):
            current_qty = _to_int(current.get("qty"), 0) or 0
            data[key] = {"qty": _clean_qty(current_qty + qty, 1), "note": current.get("note") or note}
        else:
            data[key] = {"qty": _clean_qty(qty, 1), "note": note}
    _save(target, data)
    clear(source)


def summary(session):
    """Cart lines resolved with the catalog, plus count, line count and subtotal."""
    data = _raw(session)
    items = []
    subtotal = 0
    count = 0
    for stored_key, entry in data.items():
        if not isinstance(entry, dict):
            continue
        slug, size_slug = split_key(stored_key)
        product = get_product(slug)
        if product is None:
            continue
        size = None
        if product["sizes"]:
            size = get_size(product, size_slug) or default_size(product)
            if size is None:
                continue
        key = line_key(product["slug"], size["slug"] if size else "")
        qty = _clean_qty(entry.get("qty"), 1)
        unit_price = int(size["price"] if size else (product.get("price") or 0))
        unit = (size["unit"] if size else product["unit"]) or "عدد"
        line_total = unit_price * qty
        subtotal += line_total
        count += qty
        items.append(
            {
                "key": key,
                "slug": product["slug"],
                "product": product,
                "title": product["title"],
                "image": product["image"],
                "category_title": product["category_title"],
                "style": product["style"],
                "size_slug": size["slug"] if size else "",
                "size_title": size["title"] if size else "",
                "unit": unit,
                "unit_price": unit_price,
                "qty": qty,
                "note": (entry.get("note") or "")[:MAX_NOTE],
                "line_total": line_total,
            }
        )
    return {"items": items, "count": count, "lines": len(items), "subtotal": subtotal}
