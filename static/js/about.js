/* About page: sticky background story that reveals one image per scroll step. */
(() => {
  "use strict";

  const header = document.querySelector("[data-header]");
  const section = document.querySelector("[data-story]");
  if (!section) return;

  const layers = [...section.querySelectorAll("[data-story-layer]")];
  const steps = [...section.querySelectorAll("[data-story-step]")];
  const bar = section.querySelector("[data-story-progress]");
  if (!layers.length) return;

  /* The header is sticky and changes height on small screens, so the story
     panel starts below it. Keep the offset in one CSS variable. */
  const syncHeader = () => {
    const h = header ? header.offsetHeight : 0;
    document.documentElement.style.setProperty("--hdr-h", `${h}px`);
  };

  let frame = 0;
  const paint = () => {
    frame = 0;
    const vh = window.innerHeight;
    const total = section.offsetHeight - vh;
    const top = section.getBoundingClientRect().top;
    const progress = total > 0 ? Math.min(1, Math.max(0, -top / total)) : 1;
    const index = Math.min(layers.length - 1, Math.max(0, Math.floor(progress * layers.length)));

    layers.forEach((layer, i) => layer.classList.toggle("is-active", i === index));
    steps.forEach((step, i) => step.classList.toggle("is-active", i === index));
    if (bar) bar.style.width = `${(progress * 100).toFixed(1)}%`;
  };

  const onScroll = () => {
    if (!frame) frame = requestAnimationFrame(paint);
  };

  const onResize = () => {
    syncHeader();
    onScroll();
  };

  syncHeader();
  paint();
  window.addEventListener("scroll", onScroll, { passive: true });
  window.addEventListener("resize", onResize, { passive: true });
  window.addEventListener("load", onResize);
})();
