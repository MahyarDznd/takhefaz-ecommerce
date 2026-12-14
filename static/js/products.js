/* Products page: move the highlight behind the active category chip. */
(() => {
  "use strict";

  const track = document.querySelector("[data-pstrip]");
  if (!track) return;

  const ink = track.querySelector("[data-pstrip-ink]");
  const active = track.querySelector(".pstrip__chip.is-active");
  if (!ink || !active) return;

  const place = () => {
    ink.style.left = active.offsetLeft + "px";
    ink.style.width = active.offsetWidth + "px";
    if (!ink.classList.contains("is-ready")) {
      requestAnimationFrame(() => ink.classList.add("is-ready"));
    }
  };

  place();
  window.addEventListener("resize", () => {
    clearTimeout(place.timer);
    place.timer = setTimeout(place, 100);
  });
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(place);

  /* Bring the selected chip into view on narrow screens. */
  active.scrollIntoView({ block: "nearest", inline: "center" });

  /* The filter sidebar is an open panel on desktop and a folded panel on small screens. */
  const filter = document.querySelector("[data-pfilter]");
  if (filter) {
    const wide = window.matchMedia("(min-width: 1024px)");
    const sync = () => { filter.open = wide.matches; };
    if (!wide.matches) sync();
    wide.addEventListener("change", sync);
    /* On desktop the filter is a plain sidebar, so the summary must not fold it. */
    filter.querySelector("summary")?.addEventListener("click", (e) => {
      if (wide.matches) e.preventDefault();
    });
  }
})();
