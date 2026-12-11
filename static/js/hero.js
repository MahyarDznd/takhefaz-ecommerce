/* Hero: highlights one pin at a time (every 2s). Hover/focus pins the highlight to that product. */
(() => {
  "use strict";
  const pins = [...document.querySelectorAll("[data-pin]")];
  const visual = document.querySelector("[data-hero-visual]");
  if (!pins.length) return;

  const INTERVAL = 2200;
  const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  let index = 0, timer = 0, hovering = false, visible = true;

  const show = (next) => {
    index = next;
    pins.forEach((p, i) => p.classList.toggle("is-active", i === index));
  };
  const stop = () => clearInterval(timer);
  const start = () => {
    stop();
    if (!reduced && !hovering && visible && !document.hidden) timer = setInterval(() => show((index + 1) % pins.length), INTERVAL);
  };

  pins.forEach((p, i) => {
    const on = () => { hovering = true; stop(); show(i); };
    const off = () => { hovering = false; start(); };
    p.addEventListener("mouseenter", on);
    p.addEventListener("mouseleave", off);
    p.addEventListener("focus", on);
    p.addEventListener("blur", off);
  });

  document.addEventListener("visibilitychange", start);
  if ("IntersectionObserver" in window && visual) {
    new IntersectionObserver((entries) => {
      visible = entries.some((e) => e.isIntersecting);
      visible ? start() : stop();
    }, { threshold: 0.05 }).observe(visual);
  }

  show(0);
  start();
})();
