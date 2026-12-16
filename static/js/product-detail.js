/* Product detail page: gallery (thumbs, arrows, keyboard), image lightbox,
   and the size picker that updates price, facts and specs. */
(() => {
  "use strict";

  /* ---------- Gallery + lightbox ---------- */
  const gallery = document.querySelector("[data-gallery]");
  if (gallery) {
    const main = gallery.querySelector("[data-gallery-main]");
    const thumbs = [...gallery.querySelectorAll("[data-gallery-thumb]")];
    const prev = gallery.querySelector("[data-gallery-prev]");
    const next = gallery.querySelector("[data-gallery-next]");
    const zoom = gallery.querySelector("[data-gallery-zoom]");
    const lightbox = document.querySelector("[data-lightbox]");
    let index = 0;

    const paint = (i, animate) => {
      if (!main || !thumbs.length) return;
      index = (i + thumbs.length) % thumbs.length;
      const btn = thumbs[index];
      thumbs.forEach((t) => {
        const on = t === btn;
        t.classList.toggle("is-active", on);
        if (on) t.setAttribute("aria-current", "true");
        else t.removeAttribute("aria-current");
      });
      const swap = () => {
        main.src = btn.dataset.src;
        if (btn.dataset.alt) main.alt = btn.dataset.alt;
        main.classList.remove("is-swapping");
      };
      if (!animate) {
        swap();
        return;
      }
      main.classList.add("is-swapping");
      const img = new Image();
      img.onload = swap;
      img.onerror = swap;
      img.src = btn.dataset.src;
    };

    thumbs.forEach((btn, i) => btn.addEventListener("click", () => paint(i, true)));
    if (prev) prev.addEventListener("click", () => paint(index - 1, true));
    if (next) next.addEventListener("click", () => paint(index + 1, true));

    /* Arrow keys move through the gallery while it has focus. */
    gallery.addEventListener("keydown", (e) => {
      if (thumbs.length < 2) return;
      if (e.key === "ArrowLeft") { e.preventDefault(); paint(index + 1, true); }
      if (e.key === "ArrowRight") { e.preventDefault(); paint(index - 1, true); }
    });

    /* Lightbox */
    if (lightbox && zoom && main && typeof lightbox.showModal === "function") {
      const big = lightbox.querySelector("img");
      zoom.addEventListener("click", () => {
        if (big) {
          big.src = main.src;
          big.alt = main.alt;
        }
        lightbox.showModal();
      });
      lightbox.addEventListener("click", (e) => {
        if (e.target === lightbox || e.target.closest("[data-lightbox-close]")) lightbox.close();
      });
    }
  }

  /* ---------- Size picker (like picking a phone color) ---------- */
  const form = document.querySelector("[data-buy-form]");
  const dataNode = document.getElementById("pdp-sizes-data");
  if (!form || !dataNode) return;

  let payload = { sizes: [], baseSpecs: [] };
  try {
    payload = JSON.parse(dataNode.textContent) || payload;
  } catch (error) {
    return;
  }
  const sizes = Array.isArray(payload.sizes) ? payload.sizes : [];
  const baseSpecs = Array.isArray(payload.baseSpecs) ? payload.baseSpecs : [];
  const inputs = [...form.querySelectorAll("[data-size-input]")];
  if (!inputs.length) return;

  const options = [...form.querySelectorAll("[data-size-option]")];
  const priceBox = form.querySelector("[data-price-box]");
  const priceLabel = form.querySelector("[data-price-label]");
  const priceValue = form.querySelector("[data-price]");
  const unitOut = form.querySelector("[data-unit]");
  const addRow = form.querySelector("[data-add-row]");
  const customPanel = form.querySelector("[data-custom-panel]");
  const noteBox = form.querySelector("[data-size-note]");
  const noteText = form.querySelector("[data-size-note-text]");
  const sizeFact = document.querySelector("[data-size-fact]");
  const specsEl = document.querySelector("[data-specs]");

  const CUSTOM_NOTE = "اندازه دلخواه شما پس از بررسی کارشناس ساخته می‌شود. برای اعلام اندازه با پشتیبان تماس بگیرید.";

  const renderSpecs = (size) => {
    if (!specsEl) return;
    const rows = [...((size && size.specs) || []), ...baseSpecs];
    specsEl.textContent = "";
    rows.forEach((row) => {
      const wrap = document.createElement("div");
      wrap.className = "pdp-specs__row";
      const dt = document.createElement("dt");
      dt.textContent = row.label || "";
      const dd = document.createElement("dd");
      dd.textContent = row.value || "";
      wrap.append(dt, dd);
      specsEl.appendChild(wrap);
    });
  };

  const updateUrl = (value) => {
    if (!window.history || !window.history.replaceState) return;
    const url = new URL(window.location.href);
    if (value === "custom") url.searchParams.set("size", "custom");
    else url.searchParams.set("size", value);
    url.hash = "";
    window.history.replaceState(null, "", url.toString());
  };

  const apply = (input, { writeUrl = false } = {}) => {
    if (!input) return;
    const isCustom = input.hasAttribute("data-custom");
    const size = isCustom ? null : sizes.find((item) => item.slug === input.value) || null;
    options.forEach((option) => {
      option.classList.toggle("is-selected", option.contains(input));
    });
    form.classList.toggle("is-custom", isCustom);

    if (isCustom) {
      if (priceBox) priceBox.hidden = true;
      if (addRow) addRow.hidden = true;
      if (customPanel) customPanel.hidden = false;
      if (noteText) noteText.textContent = CUSTOM_NOTE;
      if (noteBox) noteBox.hidden = false;
      if (sizeFact) sizeFact.textContent = "سایز شخصی";
      renderSpecs(null);
    } else if (size) {
      if (priceBox) priceBox.hidden = false;
      if (addRow) addRow.hidden = false;
      if (customPanel) customPanel.hidden = true;
      if (priceLabel) priceLabel.textContent = `قیمت ${size.title}`;
      if (priceValue) {
        priceValue.textContent = size.priceFa;
        priceValue.classList.remove("is-updated");
        void priceValue.offsetWidth;
        priceValue.classList.add("is-updated");
      }
      if (unitOut) unitOut.textContent = `هر ${size.unit}`;
      if (sizeFact) sizeFact.textContent = size.title;
      if (noteText) noteText.textContent = size.description || "";
      if (noteBox) noteBox.hidden = !(size.description || "").trim();
      renderSpecs(size);
    }
    if (writeUrl) updateUrl(input.value);
  };

  inputs.forEach((input) => {
    input.addEventListener("change", () => apply(input, { writeUrl: true }));
  });

  /* Keep the selected size when the page is restored from the back/forward cache. */
  window.addEventListener("pageshow", () => {
    const checked = inputs.find((input) => input.checked);
    if (checked) apply(checked);
  });

  const initial = inputs.find((input) => input.checked);
  if (initial) apply(initial);
})();
