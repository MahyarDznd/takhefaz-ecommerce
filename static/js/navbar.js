/* Navbar behaviour: sticky shadow, mega menu, mobile drawer. No dependencies. */
(() => {
  "use strict";
  const header = document.querySelector("[data-header]");
  if (!header) return;

  /* ---- Scroll shadow ---- */
  const onScroll = () => header.classList.toggle("is-scrolled", window.scrollY > 8);
  onScroll();
  window.addEventListener("scroll", onScroll, { passive: true });

  /* ---- Mega menu ---- */
  const mega = header.querySelector("[data-mega]");
  if (mega) {
    const trigger = mega.querySelector("[data-mega-trigger]");
    const tabs = [...mega.querySelectorAll("[data-mega-tab]")];
    const panels = [...mega.querySelectorAll("[data-mega-panel]")];
    const hoverCapable = window.matchMedia("(hover: hover) and (pointer: fine)");
    let closeTimer = 0;

    const activate = (slug) => {
      tabs.forEach((t) => t.classList.toggle("is-active", t.dataset.megaTab === slug));
      panels.forEach((p) => p.classList.toggle("is-active", p.dataset.megaPanel === slug));
    };
    const open = () => {
      clearTimeout(closeTimer);
      mega.classList.add("is-open");
      trigger.setAttribute("aria-expanded", "true");
    };
    const close = ({ restoreFocus = false } = {}) => {
      clearTimeout(closeTimer);
      mega.classList.remove("is-open");
      trigger.setAttribute("aria-expanded", "false");
      if (restoreFocus) trigger.focus();
    };

    trigger.addEventListener("click", () => (mega.classList.contains("is-open") ? close() : open()));
    mega.addEventListener("mouseenter", () => hoverCapable.matches && open());
    mega.addEventListener("mouseleave", () => {
      if (!hoverCapable.matches) return;
      clearTimeout(closeTimer);
      closeTimer = setTimeout(close, 180);
    });
    tabs.forEach((t) => {
      t.addEventListener("mouseenter", () => activate(t.dataset.megaTab));
      t.addEventListener("focus", () => activate(t.dataset.megaTab));
    });
    mega.addEventListener("keydown", (e) => {
      if (e.key === "Escape") close({ restoreFocus: true });
    });
    mega.addEventListener("focusout", (e) => {
      if (e.relatedTarget && !mega.contains(e.relatedTarget)) close();
    });
    document.addEventListener("click", (e) => {
      if (!mega.contains(e.target)) close();
    });
    mega.querySelectorAll("a").forEach((a) => a.addEventListener("click", () => close()));
  }

  /* ---- Mobile drawer ---- */
  const drawer = document.getElementById("drawer");
  const overlay = header.querySelector(".drawer-overlay");
  const openBtn = header.querySelector("[data-drawer-open]");
  if (drawer && overlay && openBtn) {
    const root = document.documentElement;
    const setOpen = (state) => {
      drawer.classList.toggle("is-open", state);
      drawer.toggleAttribute("inert", !state);
      root.classList.toggle("is-locked", state);
      openBtn.setAttribute("aria-expanded", String(state));
      if (state) {
        overlay.hidden = false;
        requestAnimationFrame(() => overlay.classList.add("is-open"));
        drawer.querySelector("[data-drawer-close]")?.focus();
      } else {
        overlay.classList.remove("is-open");
        setTimeout(() => { if (!drawer.classList.contains("is-open")) overlay.hidden = true; }, 300);
        openBtn.focus({ preventScroll: true });
      }
    };
    openBtn.addEventListener("click", () => setOpen(true));
    header.querySelectorAll("[data-drawer-close]").forEach((el) => el.addEventListener("click", () => setOpen(false)));
    drawer.querySelectorAll("a").forEach((a) => a.addEventListener("click", () => setOpen(false)));
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && drawer.classList.contains("is-open")) setOpen(false);
    });
    window.matchMedia("(min-width: 1200px)").addEventListener("change", (e) => {
      if (e.matches && drawer.classList.contains("is-open")) setOpen(false);
    });
  }
})();
