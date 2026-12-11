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
- Installed projects carousel: `PROJECTS` in `catalog.py` (sample data), logic in `js/sections.js` (5s = `INTERVAL`)
- Images in `static/img/products/` and `static/img/projects/` are placeholder crops of the hero image: replace with real photos.
- Palette: `--brass #f0b429` and `--navy #323695` in `css/base.css` (`--accent` = navy).

## Home sections (part 2)
- Achievements + perks: `STATS`, `PERKS` in `catalog.py` (sample numbers), counters in `js/home-extra.js`
- Catalog: `partials/catalog.html`; set `CATALOG_URL` (env) to the PDF to enable the download button
- Partners marquee: `PARTNERS` in `catalog.py` (set `logo` to a static path for real logos), pure CSS animation
- Blog: `BLOG_POSTS` in `catalog.py` (sample posts)
- Footer: `partials/footer.html` + `css/footer.css`; paste licence HTML via env `LICENSE_ENAMAD_HTML`, `LICENSE_SAMANDEHI_HTML`
