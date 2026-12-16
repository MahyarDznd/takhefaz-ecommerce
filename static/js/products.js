/* Products page: show the sub-categories of the category under the pointer,
   and keep the filter panel a sidebar on desktop / folded panel on mobile. */
(() => {
  "use strict";

  const root = document.querySelector("[data-pcats]");
  if (root) {
    const bar = root.querySelector(".pcats__bar");
    const groups = [...root.querySelectorAll("[data-psubs]")];
    const hint = root.querySelector("[data-psubs-hint]");
    const activeChip = root.querySelector(".pcat.is-active");
    const activeSlug = (activeChip && activeChip.dataset.pcat) || "";
    let shown = (groups.find((g) => !g.hidden) || {}).dataset?.psubs || "";

    const show = (slug) => {
      if (slug === shown) return;
      shown = slug;
      groups.forEach((group) => {
        const on = group.dataset.psubs === slug;
        if (!on) {
          group.hidden = true;
          group.classList.remove("is-in");
          return;
        }
        group.hidden = false;
        group.classList.remove("is-in");
        void group.offsetWidth; /* restart the staggered rise */
        group.classList.add("is-in");
      });
      if (hint) hint.hidden = !!slug;
    };

    root.querySelectorAll(".pcat").forEach((chip) => {
      const slug = chip.dataset.pcat || "";
      chip.addEventListener("mouseenter", () => show(slug));
      chip.addEventListener("focus", () => show(slug));
    });

    bar.addEventListener("mouseleave", () => show(activeSlug));
  }

  /* The filter panel: open on desktop, folded on small screens. */
  const filter = document.querySelector("[data-pfilter]");
  if (filter) {
    const wide = window.matchMedia("(min-width: 1024px)");
    const sync = () => { filter.open = wide.matches; };
    if (!wide.matches) sync();
    wide.addEventListener("change", sync);
    filter.querySelector("summary")?.addEventListener("click", (e) => {
      if (wide.matches) e.preventDefault();
    });
  }

  /* The sort select submits the form as soon as a new order is chosen. */
  document.querySelectorAll("[data-sort-form]").forEach((form) => {
    const select = form.querySelector("[data-sort-select]");
    if (select) select.addEventListener("change", () => form.submit());
  });
})();
