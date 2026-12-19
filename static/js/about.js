/* About page: highlights the table-of-contents link of the section being read,
   and removes images that fail to load so no empty frame is left behind. */
(() => {
  "use strict";

  const links = [...document.querySelectorAll("[data-toc-link]")];
  const sections = [...document.querySelectorAll("[data-section]")];

  if (links.length && sections.length && "IntersectionObserver" in window) {
    const byId = new Map(links.map((a) => [a.getAttribute("href").slice(1), a]));
    const setActive = (id) => links.forEach((a) => {
      const on = a === byId.get(id);
      a.classList.toggle("is-active", on);
      on ? a.setAttribute("aria-current", "true") : a.removeAttribute("aria-current");
    });
    const observer = new IntersectionObserver((entries) => {
      const visible = entries.filter((e) => e.isIntersecting).sort((a, b) => a.boundingClientRect.top - b.boundingClientRect.top);
      if (visible.length) setActive(visible[0].target.id);
    }, { rootMargin: "-18% 0px -62% 0px", threshold: 0 });
    sections.forEach((s) => observer.observe(s));
    setActive(sections[0].id);
  }

  document.querySelectorAll(".agallery__fig img").forEach((img) => {
    const drop = () => {
      const fig = img.closest(".agallery__fig");
      const gallery = img.closest(".agallery");
      if (fig) fig.remove();
      if (gallery && !gallery.querySelector(".agallery__fig")) gallery.remove();
    };
    if (img.complete && img.naturalWidth === 0) drop();
    else img.addEventListener("error", drop, { once: true });
  });
})();
