/* Home (part 2): slow count-up for achievements, smooth back-to-top. */
(() => {
  "use strict";
  const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const fmt = new Intl.NumberFormat("fa-IR");

  /* ---- Counters: wait until the section is really on screen, then count up slowly ---- */
  const counters = [...document.querySelectorAll("[data-count]")];
  const host = document.querySelector("[data-stats]");
  if (counters.length && host && !reduced && "IntersectionObserver" in window) {
    const DURATION = 3200;
    const ease = (t) => 1 - Math.pow(1 - t, 3); // easeOutCubic
    counters.forEach((el) => (el.textContent = fmt.format(0)));

    const run = () => {
      const t0 = performance.now();
      const frame = (now) => {
        const p = Math.min((now - t0) / DURATION, 1);
        counters.forEach((el) => (el.textContent = fmt.format(Math.round(Number(el.dataset.count) * ease(p)))));
        if (p < 1) requestAnimationFrame(frame);
      };
      requestAnimationFrame(frame);
    };
    const io = new IntersectionObserver((entries) => {
      if (entries.some((e) => e.isIntersecting)) { io.disconnect(); setTimeout(run, 250); }
    }, { threshold: 0.45 });
    io.observe(host);
  } else {
    counters.forEach((el) => (el.textContent = fmt.format(Number(el.dataset.count))));
  }

  /* ---- Back to top ---- */
  document.querySelectorAll("[data-to-top]").forEach((a) =>
    a.addEventListener("click", (e) => {
      e.preventDefault();
      window.scrollTo({ top: 0, behavior: reduced ? "auto" : "smooth" });
    })
  );
})();
