/* Navbar quick search: live suggestions from /api/v1/search/suggest/.
   Works for the desktop search box and the mobile drawer search box. */
(() => {
  "use strict";

  const forms = [...document.querySelectorAll("[data-search]")];
  if (!forms.length) return;

  const numberFa = new Intl.NumberFormat("fa-IR");
  const cache = new Map();

  const make = (tag, className, text) => {
    const el = document.createElement(tag);
    if (className) el.className = className;
    if (text != null) el.textContent = text;
    return el;
  };

  forms.forEach((form) => {
    const input = form.querySelector("[data-search-input]");
    const panel = form.querySelector("[data-search-suggest]");
    const url = form.dataset.suggestUrl;
    if (!input || !panel || !url) return;

    const inDrawer = form.classList.contains("search--drawer");
    const narrow = window.matchMedia("(max-width: 1199px)");
    let timer = 0;
    let controller = null;
    let activeIndex = -1;
    let items = [];

    /* Narrow screens: the panel is fixed to the viewport edges (see navbar.css),
       so place it right under the search box. */
    const place = () => {
      if (inDrawer || !narrow.matches) return;
      const rect = input.getBoundingClientRect();
      const top = Math.min(rect.bottom + 8, Math.max(8, window.innerHeight - 160));
      panel.style.top = `${top}px`;
    };

    const setOpen = (open) => {
      panel.hidden = !open;
      input.setAttribute("aria-expanded", String(open));
      if (open) place();
      else {
        activeIndex = -1;
        input.removeAttribute("aria-activedescendant");
      }
    };

    window.addEventListener("resize", () => { if (!panel.hidden) place(); });
    window.addEventListener("scroll", () => { if (!panel.hidden) place(); }, { passive: true });

    const setActive = (index) => {
      activeIndex = index;
      items.forEach((el, i) => {
        const on = i === index;
        el.classList.toggle("is-active", on);
        el.setAttribute("aria-selected", String(on));
      });
      const el = items[index];
      if (el) {
        input.setAttribute("aria-activedescendant", el.id);
        el.scrollIntoView({ block: "nearest" });
      } else {
        input.removeAttribute("aria-activedescendant");
      }
    };

    const showPanel = () => {
      panel.hidden = false;
      place();
    };

    const render = (data, query) => {
      panel.innerHTML = "";
      items = [];
      let counter = 0;

      const addOption = (el) => {
        el.id = `${panel.id}-opt-${counter++}`;
        el.setAttribute("role", "option");
        el.setAttribute("aria-selected", "false");
        el.tabIndex = -1;
        items.push(el);
        panel.appendChild(el);
      };

      const products = data.products || [];
      const categories = data.categories || [];

      if (!products.length && !categories.length) {
        panel.appendChild(make("p", "search-suggest__empty", `محصولی برای «${query}» پیدا نشد.`));
        setOpen(true);
        return;
      }

      if (products.length) {
        panel.appendChild(make("div", "search__suggest-head", "محصولات"));
        products.forEach((product) => {
          const link = make("a", "search-suggest__item");
          link.href = product.url || "#";

          const media = make("span", "search-suggest__media");
          if (product.image) {
            const img = document.createElement("img");
            img.src = product.image;
            img.alt = "";
            img.width = 42;
            img.height = 42;
            img.loading = "lazy";
            media.appendChild(img);
          }
          link.appendChild(media);

          const body = make("span", "search-suggest__item-body");
          body.appendChild(make("strong", "", product.title));
          const meta = [product.category_title, product.sub_title].filter(Boolean).join(" · ");
          if (meta) body.appendChild(make("small", "", meta));
          link.appendChild(body);

          if (product.price > 0) {
            link.appendChild(
              make("span", "search-suggest__item-price", `${numberFa.format(product.price)} تومان`)
            );
          }
          addOption(link);
        });
      }

      if (categories.length) {
        panel.appendChild(make("div", "search__suggest-head", "دسته‌بندی‌ها"));
        categories.forEach((category) => {
          const link = make("a", "search-suggest__cat");
          link.href = category.url || "#";

          const icon = document.createElementNS("http://www.w3.org/2000/svg", "svg");
          icon.setAttribute("class", "icon icon--sm");
          icon.setAttribute("aria-hidden", "true");
          const use = document.createElementNS("http://www.w3.org/2000/svg", "use");
          use.setAttribute("href", `#${category.icon || "i-layers"}`);
          icon.appendChild(use);
          link.appendChild(icon);

          link.appendChild(make("span", "", category.title));
          addOption(link);
        });
      }

      const all = make("a", "search-suggest__all", `مشاهده همه نتایج برای «${query}»`);
      all.href = `${form.action}?q=${encodeURIComponent(query)}#products`;
      panel.appendChild(all);
      setOpen(true);
    };

    const search = async (query) => {
      if (cache.has(query)) {
        render(cache.get(query), query);
        return;
      }

      panel.innerHTML = "";
      panel.appendChild(make("p", "search-suggest__state", "در حال جستجو…"));
      showPanel();

      if (controller) controller.abort();
      controller = new AbortController();

      try {
        const res = await fetch(`${url}?q=${encodeURIComponent(query)}`, {
          headers: { Accept: "application/json" },
          signal: controller.signal,
        });
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const data = await res.json();
        if (input.value.trim() !== query) return; /* a newer query replaced this one */

        cache.set(query, data);
        if (cache.size > 30) cache.delete(cache.keys().next().value);
        render(data, query);
      } catch (err) {
        if (err && err.name === "AbortError") return;
        if (input.value.trim() !== query) return;
        panel.innerHTML = "";
        panel.appendChild(make("p", "search-suggest__state", "جستجو در دسترس نیست. دوباره تلاش کنید."));
        showPanel();
      }
    };

    const schedule = () => {
      clearTimeout(timer);
      const query = input.value.trim();
      setActive(-1);

      if (!query) {
        if (controller) controller.abort();
        panel.innerHTML = "";
        setOpen(false);
        return;
      }
      timer = setTimeout(() => search(query), 180);
    };

    input.addEventListener("input", schedule);

    input.addEventListener("focus", () => {
      if (input.value.trim() && panel.childElementCount) setOpen(true);
    });

    input.addEventListener("keydown", (e) => {
      if (e.key === "Escape") {
        setOpen(false);
        return;
      }
      if (panel.hidden || !items.length) return;
      if (e.key === "ArrowDown") {
        e.preventDefault();
        setActive((activeIndex + 1) % items.length);
      } else if (e.key === "ArrowUp") {
        e.preventDefault();
        setActive(activeIndex <= 0 ? items.length - 1 : activeIndex - 1);
      } else if (e.key === "Enter" && activeIndex >= 0) {
        e.preventDefault();
        items[activeIndex].click();
      }
    });

    panel.addEventListener("mousemove", (e) => {
      const link = e.target.closest("[role='option']");
      if (!link) return;
      const index = items.indexOf(link);
      if (index !== -1 && index !== activeIndex) setActive(index);
    });

    form.addEventListener("submit", () => setOpen(false));

    document.addEventListener("pointerdown", (e) => {
      if (!form.contains(e.target)) setOpen(false);
    });
  });
})();
