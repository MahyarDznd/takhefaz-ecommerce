/* Product detail page: gallery (thumbs, arrows, keyboard) and image lightbox. */
(() => {
  "use strict";

  const gallery = document.querySelector("[data-gallery]");
  if (!gallery) return;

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
})();
