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

## Local test with the old WordPress database (no MySQL needed)
```bash
git lfs pull                      # download the full takhefaz_new.sql dump
pip install -r requirements.txt
python manage.py load_legacy_dump  # builds all 154 wp_* tables in db.sqlite3 and imports the data
python manage.py runserver
```
This fills the local SQLite database with the old products, sizes, categories, articles and images.
The old admin table browser is at `/admin/legacy-database/`.
For the real MySQL/MariaDB database instead, set `DB_ENGINE=mysql` (see `.env.example`), import `takhefaz_new.sql` into `takhefaz_new` and run `python manage.py migrate`.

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
- Home page management: `/admin/` has a «مدیریت صفحه اصلی» hub (top of the admin home page) and the `HomePageSettings` singleton page. It picks the landing best sellers (`Product`), projects, published articles and manages client companies (`ClientCompany` inline, with logo upload). The admin model is wired in `apps/core/admin.py`; templates live in `templates/admin/` and styles in `static/admin/css/home-admin.css`.
- Landing selectors: `apps/core/homepage.py` (`landing_best_sellers`, `landing_projects`, `landing_articles`, `landing_companies`). They are connected to `HomeView` in `apps/core/views.py`; templates are `partials/bestsellers.html`, `partials/projects.html`, `partials/partners.html` and `partials/blog.html`.
- Best sellers: products selected in `HomePageSettings.best_sellers`, shown as product cards with image, price and a link to the product page.
- Consultation form: `partials/consult.html` -> POST `/consultation/` -> model `ConsultationRequest`, managed in `/admin/` under «درخواست‌های مشاوره» (status, internal note, contact/done actions).
  Store phone / social links: `CONTACT` in settings (env: CONTACT_PHONE, CONTACT_MOBILE, CONTACT_WHATSAPP, CONTACT_TELEGRAM, CONTACT_INSTAGRAM, CONTACT_HOURS)
- Installed projects: `Project` model in `apps/core/models.py`, managed in `/admin/` (core → پروژه‌ها). The landing carousel shows the projects selected in `HomePageSettings.projects` (`partials/projects.html`, logic in `js/sections.js`); `/projects/` shows all active projects (`templates/core/projects.html`, `static/css/projects.css`).
- Project images upload to `MEDIA_ROOT/projects/`; migration `0004_seed_projects` copies the six sample images from `static/img/projects/` into media.
- Companies and clients: `ClientCompany` in `apps/core/models.py`; logo uploads go to `MEDIA_ROOT/companies/`. Migration `0012_seed_homepage` seeds the settings selections and eight sample company names.
- Images in `static/img/products/` are placeholder crops of the hero image: replace with real photos.
- Projects page cards reuse the landing card style (`.bcard`) plus the «توضیحات پروژه» block (`.pjdesc`); on phones the grid stays two cards per row.
- Palette: `--brass #f0b429` and `--navy #323695` in `css/base.css` (`--accent` = navy).

## Blog
- URLs: `/blog/` (search `?q=`, category `?cat=`, tag `?tag=`, pages `?page=`, 9 articles per page) and `/blog/<slug>/` (cover, table of contents, FAQ, comments, related articles). `/sitemap.xml` includes published articles with their cover image.
- Models in `apps/core/models.py`: `BlogCategory`, `Tag`, `Article`, `Comment`, `ArticleFAQ`. Selectors and views live in `apps/core/blog.py`; the comment form is `BlogCommentForm` in `apps/core/forms.py`.
- Templates: `templates/core/blog.html`, `templates/core/blog_detail.html`, `templates/partials/blog-card.html` and the home section `templates/partials/blog.html`. Styles: `static/css/blog.css`; table of contents and copy-link script: `static/js/blog.js`. Colors come from the tokens in `static/css/base.css`.
- Admin: `/admin/` → هسته سایت → مقالات, دسته‌بندی مقالات, برچسب‌ها, دیدگاه‌ها. The article form has sections for content, inline FAQs, categories/tags, cover and card images, and SEO fields, plus publish/unpublish actions. New comments wait for approval; the comments list has approve/reject actions.
- Content editor: `static/admin/js/blog-editor.js` + `static/admin/css/blog-editor.css` turn the content textarea into an RTL rich text editor (H2/H3, lists, quote, link, image upload up to 5 MB, HTML source view). Uploaded images go to `MEDIA_ROOT/blog/content/` through `/admin/core/article/editor-upload/` (JPG, PNG or WebP).
- Migrations: `0009` creates the blog tables; `0010_seed_blog` adds four sample articles, categories, tags and FAQs with an editor user (`takhefaz_editor`, unusable password) and copies sample images from `static/img/` to `MEDIA_ROOT/article/photos/`. Article slugs allow Persian characters; the URL is `/blog/<slug>/`.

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

## Shop and account API (v1)
- Everything is JSON under `/api/v1/`. Catalog endpoints (categories, products, suggest) are public. Login uses DRF token auth: send `Authorization: Token <token>` (the token comes from `/api/v1/auth/verify/`).
- Auth (`apps/accounts/api.py`): `POST /api/v1/auth/register/` (`phone`, optional `full_name`) creates a pending account and sends an OTP; `POST /api/v1/auth/login/` (`phone`) sends a login OTP to an active account; `POST /api/v1/auth/otp/resend/` (`phone`, `purpose`: `login`/`register`) sends a new code (429 with `retry_after` during the wait); `POST /api/v1/auth/verify/` (`phone`, `code`, optional `purpose`) activates the account if needed and returns `token` and `user`; `GET`/`PATCH /api/v1/auth/me/` reads/updates `full_name` and `email`; `POST /api/v1/auth/logout/` revokes the token. In DEBUG the response also includes `debug_code`, like the verify page.
- OTP delivery stays in `send_otp_sms()` in `apps/accounts/utils.py` (prints the code now). Connect the real SMS panel there later. Settings: `OTP_TTL_SECONDS`, `OTP_RESEND_SECONDS`, `OTP_MAX_ATTEMPTS`. The web and API share `apps/accounts/services.py`.
- Addresses (login required): `GET`/`POST /api/v1/addresses/`, `GET`/`PATCH`/`PUT`/`DELETE /api/v1/addresses/<id>/`. Fields: `title`, `full_name`, `phone`, `province`, `city`, `address`, `postal_code`, `is_default`. The first address becomes the default; setting `is_default` unsets the others.
- Cart (`apps/core/api_shop.py`, model `Cart` in `apps/core/models.py`): create a cart with `POST /api/v1/cart/` (returns `cart_token`); then send the token as `X-Cart-Token: <cart_token>` (or `cart_token` in the body/query) or use a login token. `GET /api/v1/cart/` shows the cart, `DELETE /api/v1/cart/` clears it. `POST /api/v1/cart/items/` with `slug`, optional `size`, `qty`, `note` adds a line and returns `item_key`; `PATCH /api/v1/cart/items/<key>/` changes `qty` (0 removes the line, max 20) or `note`; `DELETE /api/v1/cart/items/<key>/` removes the line. Lines are keyed by `slug:size-slug`. When a signed-in user sends a guest cart token, the guest cart is merged into the account cart. The website session cart is separate.
- Checkout: `GET /api/v1/checkout/?shipping=freight|pickup` returns the cart, `shipping_methods` with `cost`, `totals`, `provinces` and the account's saved `addresses`. `POST /api/v1/checkout/` accepts the recipient/address fields plus `shipping` (or `address_id` for a saved address, and `save_address: true` with optional `address_title` to store a new one), creates the order and a pending payment, clears the cart and returns `order`, `payment` and — for guests — `access_token`.
- Orders and payments: `GET /api/v1/orders/` lists the account's orders (by user or phone); `GET /api/v1/orders/<code>/` shows one order (owner, staff, or guest with `X-Order-Token: <access_token>` / `order_token`); `POST /api/v1/orders/<code>/pay/` makes a new payment attempt; `GET /api/v1/payments/<code>/` shows a payment; `POST /api/v1/payments/<code>/start/` opens the gateway and returns `payment_url`; `GET`/`POST /api/v1/payments/<code>/callback/` is the gateway return URL and verifies the payment on the server. Settlement is shared with the website in `apps/core/orders.py` and is idempotent.
- Gateways stay in `apps/core/payments.py`. With `PAYMENT_GATEWAY=test`, `start` returns the site test page and the callback accepts `result=success|cancel|fail` for app testing. To take real payments set `PAYMENT_GATEWAY=zarinpal`, `ZARINPAL_MERCHANT_ID` and optionally `ZARINPAL_SANDBOX=1`; the Zarinpal callback URL of API payments is `/api/v1/payments/<code>/callback/`. Do not use the test gateway in production.
- Tickets (login required): `GET /api/v1/tickets/` lists the account's support tickets (paginated: `count`, `page`, `page_size`, `total_pages`, `next`, `previous`, `results`) with status, category, description and customer message count (internal notes excluded).
- Migrations: `accounts/0003_address`, `core/0008_order_access_token_cart`, plus `rest_framework.authtoken`.

## Cart, checkout and payments
- URLs: `/cart/` (items, quantity, note, remove), `/checkout/` (recipient, address, shipping), `/orders/<code>/` (receipt, status steps, payment history), `/payment/<code>/` (gateway page), `/payment/<code>/callback/` (gateway return).
- Code: `apps/core/cart.py` (session cart), `apps/core/shop.py` (shipping methods, provinces), `apps/core/payments.py` (gateways), `apps/core/models.py` (`Order`, `OrderItem`, `Payment`), views in `apps/core/views.py`, `templates/core/cart.html`, `checkout.html`, `order_detail.html`, `payment_test.html`, `templates/partials/shop-steps.html`, `static/css/shop.css`, `static/js/cart.js`.
- Products, sizes and prices come from the database models; the selectors are in `apps/core/products.py`. The final price is confirmed after the on-site measurement.
- Cart lines are keyed by product and size (`slug:size-slug`) and keep only the slugs, quantity and note in the session; title, price and picture are read from the catalog at render time. `OrderItem` stores the size title and price snapshots.
- Checkout creates an `Order` + `OrderItem` snapshots and a pending `Payment`, clears the cart and opens the gateway. A paid order moves to `paid`; admins move it to processing, shipped and delivered in `/admin/` (core → سفارش‌ها), where they can also set the tracking code.
- Payment gateway: the default is the built-in test gateway (`PAYMENT_GATEWAY=test`) so the full flow works locally. For Zarinpal set `PAYMENT_GATEWAY=zarinpal`, `ZARINPAL_MERCHANT_ID` and optionally `ZARINPAL_SANDBOX=1`.
- Guests can reopen their order from the same browser session; signed-in users also see it with the phone number they signed up with. Orders are listed in the user dashboard.
- `/cart/`, `/checkout/`, `/orders/` and `/payment/` are `noindex` and disallowed in `templates/robots.txt`.

## SEO: sitemap and robots
- `/sitemap.xml`: `apps/core/sitemaps.py` defines `StaticViewSitemap` (7 public pages with their priority and changefreq), `ProductSitemap` (active products of active categories, main picture and gallery images) and `ArticleSitemap` (published articles with cover image). `BaseSitemap` adds HTTPS URLs and `image_urls` support.
- The XML template `templates/sitemaps/sitemap.xml` renders `<lastmod>` (ISO 8601), `<changefreq>`, `<priority>` and Google image sitemap tags (`image:loc`, `image:title`, `image:caption`). Image URLs are made absolute with `SITE_URL`, so set `SITE_URL` to the production https origin.
- `/robots.txt`: `templates/robots.txt` (view `RobotsTxtView`) allows public pages, blocks admin, API, cart/checkout/payment, account pages, private support tickets, the consultation POST endpoint, product filter URLs (`/products/?...`) and search (`?q=`), and lists the sitemap using `SITE_URL`.

## SEO: structured data (JSON-LD)
- `apps/core/schema.py` builds JSON-LD for every public page; `apps/core/templatetags/schema_tags.py` (`json_ld`) serializes it safely.
- Every page gets `Organization` + `WebPage` (or a subtype such as `CollectionPage`, `SearchResultsPage`, `ContactPage`, `AboutPage`, `CheckoutPage`), with `name`, `url`, `description`, `inLanguage`, `isPartOf` and `about`.
- Home adds `WebSite` + `ItemList`; product pages add `Product` with one `Offer` per size (prices in IRR), `additionalProperty` and `BreadcrumbList`; articles add `Article`, `BreadcrumbList` and `FAQPage` when the article has FAQs; support adds `FAQPage`; listing pages add `ItemList` and `BreadcrumbList`.
- `FAQPage` is only emitted where the page shows the FAQ to users. `SITE_URL` must be the production https origin so all URLs and images are absolute.

## Home sections (part 2)
- Achievements + perks: `STATS`, `PERKS` in `catalog.py` (sample numbers), counters in `js/home-extra.js`
- Catalog: `partials/catalog.html`; set `CATALOG_URL` (env) to the PDF to enable the download button
- Partners marquee: `ClientCompany` model, managed in «مدیریت صفحه اصلی» or «شرکت‌ها و مشتریان» (name, logo upload, active, order), pure CSS animation
- Blog: `Article` model (see the Blog section above); home section `partials/blog.html`, articles selected in `HomePageSettings.articles` via `landing_articles()` in `apps/core/homepage.py`. The old static `BLOG_POSTS` list was removed.
- Footer: `partials/footer.html` + `css/footer.css`; paste licence HTML via env `LICENSE_ENAMAD_HTML`, `LICENSE_SAMANDEHI_HTML`
