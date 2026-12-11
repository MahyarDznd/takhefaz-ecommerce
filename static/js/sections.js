/* Home sections: product "get a quote" links, consultation form (AJAX), projects carousel. */
(() => {
  "use strict";

  /* ---------- Prefill the consultation product field from any [data-product] link ---------- */
  const productInput = document.getElementById("c-product");
  document.addEventListener("click", (e) => {
    const link = e.target.closest("a[data-product]");
    if (link && productInput) productInput.value = link.dataset.product;
  });

  /* ---------- Consultation form ---------- */
  const form = document.querySelector("[data-consult-form]");
  if (form) {
    const status = form.querySelector("[data-status]");
    const btn = form.querySelector("[data-submit]");
    const label = form.querySelector("[data-submit-label]");
    const idleText = label.textContent;
    const FA = "۰۱۲۳۴۵۶۷۸۹", AR = "٠١٢٣٤٥٦٧٨٩";
    const toLatin = (v) => v.replace(/[۰-۹]/g, (d) => FA.indexOf(d)).replace(/[٠-٩]/g, (d) => AR.indexOf(d));

    const setErr = (name, msg) => {
      const el = form.querySelector(`[data-err="${name}"]`);
      if (!el) return;
      el.textContent = msg || "";
      el.closest(".field").classList.toggle("has-error", !!msg);
    };
    const say = (msg, isError) => {
      status.hidden = !msg;
      status.textContent = msg || "";
      status.classList.toggle("is-error", !!isError);
    };

    const validate = () => {
      const v = Object.fromEntries(new FormData(form));
      const errs = {};
      if ((v.full_name || "").trim().length < 3) errs.full_name = "نام و نام خانوادگی را وارد کنید.";
      const ph = toLatin(v.phone || "").replace(/[\s\-()]/g, "").replace(/^\+98|^0098/, "0");
      if (!/^09\d{9}$/.test(ph) && !/^0\d{10}$/.test(ph)) errs.phone = "شماره تماس معتبر نیست (مثال: ۰۹۱۲۱۲۳۴۵۶۷).";
      if (!(v.product || "").trim()) errs.product = "نام محصول را وارد کنید.";
      if (!(v.city || "").trim()) errs.city = "شهر پروژه را وارد کنید.";
      return errs;
    };

    form.addEventListener("input", (e) => { if (e.target.name) setErr(e.target.name, ""); });

    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      say("");
      ["full_name", "phone", "product", "city"].forEach((n) => setErr(n, ""));
      const errs = validate();
      if (Object.keys(errs).length) {
        Object.entries(errs).forEach(([k, m]) => setErr(k, m));
        form.querySelector(".has-error input")?.focus();
        return;
      }
      btn.disabled = true; label.textContent = "در حال ارسال…";
      try {
        const res = await fetch(form.action, {
          method: "POST", body: new FormData(form),
          headers: { Accept: "application/json", "X-Requested-With": "XMLHttpRequest" },
        });
        const data = await res.json().catch(() => ({}));
        if (res.ok && data.ok) {
          form.reset();
          say("درخواست شما ثبت شد. به‌زودی با شما تماس می‌گیریم.");
        } else if (data.errors) {
          Object.entries(data.errors).forEach(([k, m]) => setErr(k, m));
          say("لطفاً موارد مشخص‌شده را اصلاح کنید.", true);
        } else {
          say("ثبت درخواست انجام نشد. لطفاً دوباره تلاش کنید یا تماس بگیرید.", true);
        }
      } catch {
        say("ارتباط با سرور برقرار نشد. اتصال اینترنت را بررسی کنید.", true);
      } finally {
        btn.disabled = false; label.textContent = idleText;
      }
    });
  }

  /* ---------- Category rotator: question + changing category name every 3s ---------- */
  (() => {
    const rot = document.querySelector("[data-rotator]");
    if (!rot) return;
    const items = [...rot.querySelectorAll(".rotator__item")];
    const blocks = Object.fromEntries([...document.querySelectorAll(".cat")].map((c) => [c.id.replace("cat-", ""), c]));
    const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    let i = 0, timer = 0, visible = true;
    const sync = () => Object.entries(blocks).forEach(([slug, el]) => el.classList.toggle("is-active", slug === items[i].dataset.slug));
    const tick = () => {
      const old = items[i];
      old.classList.remove("is-active"); old.classList.add("is-leaving");
      setTimeout(() => old.classList.remove("is-leaving"), 450);
      i = (i + 1) % items.length;
      items[i].classList.add("is-active");
      sync();
    };
    const stop = () => clearInterval(timer);
    const start = () => { stop(); if (!reduced && visible && !document.hidden && items.length > 1) timer = setInterval(tick, 3000); };
    document.addEventListener("visibilitychange", start);
    if ("IntersectionObserver" in window) {
      new IntersectionObserver((e) => { visible = e.some((x) => x.isIntersecting); visible ? start() : stop(); }, { threshold: 0.05 }).observe(rot);
    }
    start();
  })();

  /* ---------- Carousels (RTL): auto-advance, swipe/drag, arrows on the image edges, dots ---------- */
  const initCarousel = (root) => {
    const viewport = root.querySelector("[data-viewport]");
    const track = root.querySelector("[data-track]");
    const slides = [...track.children];
    const dotsBox = root.querySelector("[data-dots]");
    const prevBtn = root.querySelector("[data-prev]");
    const nextBtn = root.querySelector("[data-next]");

    const INTERVAL = parseInt(root.dataset.interval, 10) || 5000;
    const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    let index = 0, per = 1, timer = 0, hovering = false, visible = true;

    const perView = () => parseInt(getComputedStyle(root).getPropertyValue("--per"), 10) || 1;
    const maxIndex = () => Math.max(0, slides.length - per);
    const step = () => slides.length > 1 ? Math.abs(slides[1].getBoundingClientRect().left - slides[0].getBoundingClientRect().left) : viewport.clientWidth;

    const buildDots = () => {
      dotsBox.innerHTML = "";
      for (let i = 0; i <= maxIndex(); i++) {
        const b = document.createElement("button");
        b.type = "button"; b.setAttribute("role", "tab"); b.setAttribute("aria-label", `نمایش مورد ${i + 1}`);
        b.addEventListener("click", () => { go(i); start(); });
        dotsBox.appendChild(b);
      }
    };
    const paint = () => {
      [...dotsBox.children].forEach((d, i) => d.setAttribute("aria-selected", i === index ? "true" : "false"));
      slides.forEach((s, i) => s.setAttribute("aria-hidden", i >= index && i < index + per ? "false" : "true"));
    };
    /* RTL: the track starts at the right edge, so moving on means translating to the right (+X) */
    const place = (extra = 0) => { track.style.transform = `translate3d(${index * step() + extra}px,0,0)`; };
    const go = (i) => { index = Math.min(Math.max(i, 0), maxIndex()); place(); paint(); };
    const next = () => go(index >= maxIndex() ? 0 : index + 1);
    const prev = () => go(index <= 0 ? maxIndex() : index - 1);

    const stop = () => clearInterval(timer);
    const start = () => { stop(); if (!reduced && !hovering && visible && !document.hidden && maxIndex() > 0) timer = setInterval(next, INTERVAL); };

    const layout = () => { per = perView(); buildDots(); go(Math.min(index, maxIndex())); start(); };
    window.addEventListener("resize", () => { clearTimeout(layout.t); layout.t = setTimeout(layout, 120); });

    nextBtn?.addEventListener("click", () => { next(); start(); });
    prevBtn?.addEventListener("click", () => { prev(); start(); });

    root.addEventListener("mouseenter", () => { hovering = true; stop(); });
    root.addEventListener("mouseleave", () => { hovering = false; start(); });
    root.addEventListener("focusin", () => { hovering = true; stop(); });
    root.addEventListener("focusout", () => { hovering = false; start(); });
    root.addEventListener("keydown", (e) => {
      if (e.key === "ArrowLeft") { next(); start(); }   /* RTL: left = forward */
      if (e.key === "ArrowRight") { prev(); start(); }
    });
    document.addEventListener("visibilitychange", start);
    if ("IntersectionObserver" in window) {
      new IntersectionObserver((entries) => { visible = entries.some((en) => en.isIntersecting); visible ? start() : stop(); }, { threshold: 0.15 }).observe(root);
    }

    /* Drag / swipe */
    let startX = 0, dx = 0, dragging = false, pid = null;
    viewport.addEventListener("pointerdown", (e) => {
      if (e.pointerType === "mouse" && e.button !== 0) return;
      dragging = true; startX = e.clientX; dx = 0; pid = e.pointerId; stop();
    });
    viewport.addEventListener("pointermove", (e) => {
      if (!dragging || e.pointerId !== pid) return;
      dx = e.clientX - startX;
      if (Math.abs(dx) > 6 && !viewport.classList.contains("is-dragging")) {
        viewport.classList.add("is-dragging"); track.classList.add("is-dragging"); viewport.setPointerCapture(pid);
      }
      if (track.classList.contains("is-dragging")) place(dx);
    });
    const endDrag = (e) => {
      if (!dragging || (e && e.pointerId !== pid)) return;
      dragging = false;
      const wasDragging = track.classList.contains("is-dragging");
      viewport.classList.remove("is-dragging"); track.classList.remove("is-dragging");
      if (wasDragging && Math.abs(dx) > 50) { dx > 0 ? next() : prev(); } else { place(); }   /* drag right = reveal next (RTL) */
      start();
    };
    viewport.addEventListener("pointerup", endDrag);
    viewport.addEventListener("pointercancel", endDrag);

    layout();
  };

  document.querySelectorAll("[data-carousel]").forEach(initCarousel);
})();
