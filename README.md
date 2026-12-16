# Takhefaz (تک‌حفاظ)

Django project — frontend with Django templates + HTML/CSS/JS, backend later with DRF.

## Run
```bash
python -m venv .venv
.venv\Scripts\activate          # Windows (Linux/macOS: source .venv/bin/activate)
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser   # to read consultation requests in /admin/
python manage.py runserver
```
Open http://127.0.0.1:8000

## Structure
```
config/        settings.py, urls.py, wsgi.py, asgi.py (standard, single settings file)
apps/core/     landing: views, urls, catalog.py (temporary data), context_processors.py
templates/     base.html, partials/ (navbar, hero, product_finder, icons), core/home.html
static/        css, js, img, fonts
```

## Where to edit
- Categories, sub-categories, icons, images: `apps/core/catalog.py`
- Hotspot positions on the hero image: `HERO_HOTSPOTS` in `apps/core/catalog.py` (x/y in %)
- Icons: `templates/partials/icons.html` (SVG sprite)
- Category images are placeholders cropped from the hero image: `static/img/categories/`

## Home page sections
- Hero: `partials/hero.html` + `css/hero.css`; pin label offsets (`side`, `gap`) in `HERO_HOTSPOTS`
- Categories + sub-products (stacked): `partials/categories.html`, data in `CATEGORIES` (`image` per sub)
- Best sellers: `BEST_SELLERS` in `catalog.py` (sample data)
- Consultation form: `partials/consult.html` -> POST `/consultation/` -> model `ConsultationRequest` (see /admin/)
  Store phone / social links: `CONTACT` in settings (env: CONTACT_PHONE, CONTACT_MOBILE, CONTACT_WHATSAPP, CONTACT_TELEGRAM, CONTACT_INSTAGRAM, CONTACT_HOURS)
- Installed projects: `Project` model in `apps/core/models.py`, managed in `/admin/` (core → پروژه‌ها). Shows on the landing carousel (`partials/projects.html`, logic in `js/sections.js`) and on `/projects/` (`templates/core/projects.html`, `static/css/projects.css`).
- Project images upload to `MEDIA_ROOT/projects/`; migration `0004_seed_projects` copies the six sample images from `static/img/projects/` into media.
- Images in `static/img/products/` are placeholder crops of the hero image: replace with real photos.
- Projects page cards reuse the landing card style (`.bcard`) plus the «توضیحات پروژه» block (`.pjdesc`); on phones the grid stays two cards per row.
- Palette: `--brass #f0b429` and `--navy #323695` in `css/base.css` (`--accent` = navy).

## Auth pages (login / register)
- URLs: `/login/` (password or one-time code), `/register/`, `/verify/`
- Code: `apps/accounts/` (OTP model, forms, views, admin), `templates/accounts/`, `static/css/auth.css`, `static/js/auth.js`
- OTP delivery: `send_otp_sms()` in `apps/accounts/utils.py`. It prints the code now; connect the SMS gateway there. In DEBUG the code also shows on the verify page.
- Settings: `OTP_TTL_SECONDS`, `OTP_RESEND_SECONDS`, `OTP_MAX_ATTEMPTS`
- For an https domain or tunnel that posts forms, add its origin to `CSRF_TRUSTED_ORIGINS`.
- Login errors name the cause: unknown number, unverified account, or wrong password. Each one links to the next step.

## Account dashboard
- URLs: `/dashboard/`, `/dashboard/profile/`, `/logout/` (POST)
- Code: `DashboardView` and `ProfileView` in `apps/accounts/views.py`, `templates/accounts/dash_base.html`, `dashboard.html`, `profile.html`, `static/css/dashboard.css`, `static/js/dashboard.js`
- Profile: `Profile` model (`full_name`, `email`) is created for every user by a signal. The header shows the name after login; without a name it shows the phone number.
- The dashboard shows the latest orders (`Order` model) and the order/ticket counts of the signed-in user.

## Products and sizes
- URLs: `/products/` (search with `?q=`, category and sub-category filters with `?cat=` and `?sub=`, sort with `?sort=`, pages with `?page=`), `/products/<slug>/` (detail; `?size=<size-slug>` selects a default size and `?size=custom` opens the custom-size panel).
- Data: `Category`, `Product`, `ProductSize` and `ProductImage` models in `apps/core/models.py`; selectors in `apps/core/products.py`; the initial catalog is seeded by migration `0007_seed_products` (11 products, 33 default sizes). Product pictures are copied to `MEDIA_ROOT/products/` so the admin can replace them.
- Admin: `/admin/` → هسته سایت → محصولات and دسته‌بندی محصولات. The product page has inline editors for default sizes (title, slug, price, unit, description, specs, default flag, active, badge, order) and gallery images. The category holds shared text: usage, features, description blocks, common specs and suitable uses. Multi-line fields use one item per line: specs as `label | value`, features as `icon | title | text`, description blocks as `title | text`.
- Detail page: default sizes are radio cards. Choosing one updates the price, unit, selected-size fact, size note and the specs table without a reload and updates `?size=`. The «سایز شخصی» card shows the custom-size panel with call and support-ticket buttons and hides the add-to-cart button. An unknown or inactive size falls back to the default size; `custom` cannot be added to the cart.
- Products page: search box in the header searches the catalog, the sort select (پیشنهاد ما، جدیدترین، ارزان‌ترین، گران‌ترین، نام) submits on change, and the list shows 9 products per page with pagination that keeps the search, category and sort. Empty results show a «حذف جستجو» link. The search box in the header shows live suggestions (products and categories) from the API while typing; arrow keys move, Enter opens the active item.
- The navbar mega menu, mobile drawer and consultation product list read categories and products from the database (`category_list()` and `product_options()` in `apps/core/products.py`), not from `catalog.py`.

## Catalog API (v1)
- Base URL: `/api/v1/` — read-only JSON, no login needed. Code: `apps/core/api.py`, `apps/core/serializers.py`, `apps/core/api_urls.py`. All selectors live in `apps/core/products.py` and are shared with the web pages.
- `GET /api/v1/categories/` — active categories with `count`, `url`, image and `subs` (sub-categories with `slug`, `title`, `icon`, `count`, `url`).
- `GET /api/v1/products/` — list with filters: `q` (search on title, style, summary, intro, sub-category and category text; Arabic ي/ك count as ی/ک), `cat` (category slug), `sub` (sub-category slug), `sort` (`default`, `newest`, `cheapest`, `expensive`, `name`), `page`, `page_size` (default 9, max 48). Response: `count`, `page`, `page_size`, `total_pages`, `next`, `previous`, `results` (product cards with `price` and `unit` of the default size). Invalid `sort`, `cat`, `sub` return 400 with `errors`.
- `GET /api/v1/products/<slug>/` — full product: `gallery`, `sizes` (each with `slug`, `title`, `price`, `unit`, `description`, `specs`, `badge`, `is_default`), `default_size`, `has_sizes`, `specs`, `features`, `description` blocks, `extra_paragraphs`, `suitable`, `intro`, `usage`, `design` and `related` (4 products). Unknown or inactive slug returns 404.
- `GET /api/v1/search/suggest/?q=...&limit=6` — navbar autocomplete: `query`, `products` (product cards, limit 1 to 10), `categories` (up to 4).
- Images and page links in responses are site-relative (`/media/...`, `/static/...`, `/products/?...`); join them with the API origin on the client.
- Files: `static/js/search.js` (suggestions, debounce, keyboard, cache), sort auto-submit in `static/js/products.js`, styles in `static/css/navbar.css` and `static/css/products.css`.

## Cart, checkout and payments
- URLs: `/cart/` (items, quantity, note, remove), `/checkout/` (recipient, address, shipping), `/orders/<code>/` (receipt, status steps, payment history), `/payment/<code>/` (gateway page), `/payment/<code>/callback/` (gateway return).
- Code: `apps/core/cart.py` (session cart), `apps/core/shop.py` (shipping methods, provinces), `apps/core/payments.py` (gateways), `apps/core/models.py` (`Order`, `OrderItem`, `Payment`), views in `apps/core/views.py`, `templates/core/cart.html`, `checkout.html`, `order_detail.html`, `payment_test.html`, `templates/partials/shop-steps.html`, `static/css/shop.css`, `static/js/cart.js`.
- Products, sizes and prices come from the database models; the selectors are in `apps/core/products.py`. The final price is confirmed after the on-site measurement.
- Cart lines are keyed by product and size (`slug:size-slug`) and keep only the slugs, quantity and note in the session; title, price and picture are read from the catalog at render time. `OrderItem` stores the size title and price snapshots.
- Checkout creates an `Order` + `OrderItem` snapshots and a pending `Payment`, clears the cart and opens the gateway. A paid order moves to `paid`; admins move it to processing, shipped and delivered in `/admin/` (core → سفارش‌ها), where they can also set the tracking code.
- Payment gateway: the default is the built-in test gateway (`PAYMENT_GATEWAY=test`) so the full flow works locally. For Zarinpal set `PAYMENT_GATEWAY=zarinpal`, `ZARINPAL_MERCHANT_ID` and optionally `ZARINPAL_SANDBOX=1`.
- Guests can reopen their order from the same browser session; signed-in users also see it with the phone number they signed up with. Orders are listed in the user dashboard.
- `/cart/`, `/checkout/`, `/orders/` and `/payment/` are `noindex` and disallowed in `templates/robots.txt`.

## Home sections (part 2)
- Achievements + perks: `STATS`, `PERKS` in `catalog.py` (sample numbers), counters in `js/home-extra.js`
- Catalog: `partials/catalog.html`; set `CATALOG_URL` (env) to the PDF to enable the download button
- Partners marquee: `PARTNERS` in `catalog.py` (set `logo` to a static path for real logos), pure CSS animation
- Blog: `BLOG_POSTS` in `catalog.py` (sample posts)
- Footer: `partials/footer.html` + `css/footer.css`; paste licence HTML via env `LICENSE_ENAMAD_HTML`, `LICENSE_SAMANDEHI_HTML`
