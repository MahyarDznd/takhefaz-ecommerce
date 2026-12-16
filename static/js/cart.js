/* Shop flow: quantity stepper on the product page, live cart updates,
   checkout shipping total and receipt printing. No dependencies. */
(() => {
  "use strict";

  const FA = "۰۱۲۳۴۵۶۷۸۹";
  const faDigits = (value) => String(value).replace(/\d/g, (d) => FA[+d]);
  const enDigits = (value) => String(value)
    .replace(/[۰-۹]/g, (d) => String(FA.indexOf(d)))
    .replace(/[٠-٩]/g, (d) => String("٠١٢٣٤٥٦٧٨٩".indexOf(d)));

  const tomanFmt = (number) => {
    const n = Math.max(0, Math.round(Number(number) || 0));
    const grouped = String(n).replace(/\B(?=(\d{3})+(?!\d))/g, "٬");
    return faDigits(grouped) + " تومان";
  };

  const clampQty = (value) => {
    const n = parseInt(enDigits(value).replace(/[^\d]/g, ""), 10);
    if (!Number.isFinite(n) || n < 1) return 1;
    return Math.min(20, n);
  };

  /* ---------- Product page: quantity stepper ---------- */
  const buyQty = document.querySelector("[data-buy-qty]");
  if (buyQty) {
    const input = buyQty.querySelector("input[name='qty']");
    if (input) {
      buyQty.addEventListener("click", (e) => {
        const btn = e.target.closest("[data-qty-step]");
        if (!btn) return;
        const step = parseInt(btn.dataset.qtyStep, 10) || 0;
        const current = clampQty(input.value);
        input.value = faDigits(clampQty(current + step));
      });
      input.addEventListener("change", () => {
        input.value = faDigits(clampQty(input.value));
      });
    }
  }

  /* ---------- Cart page: live updates ---------- */
  const cartPage = document.querySelector("[data-cart-page]");
  if (cartPage) {
    const toast = cartPage.querySelector("[data-cart-toast]");
    let toastTimer = 0;

    const showToast = (message) => {
      if (!toast) return;
      toast.textContent = message;
      toast.hidden = false;
      window.clearTimeout(toastTimer);
      toastTimer = window.setTimeout(() => { toast.hidden = true; }, 3200);
    };

    const setBadge = (count) => {
      document.querySelectorAll("[data-cart-badge]").forEach((badge) => {
        badge.textContent = faDigits(count);
        badge.hidden = !count;
      });
    };

    const applySummary = (data) => {
      if (typeof data.count === "number") {
        cartPage.querySelectorAll("[data-cart-count]").forEach((el) => {
          el.textContent = faDigits(data.count);
        });
        setBadge(data.count);
      }
      if (typeof data.lines === "number") {
        const label = cartPage.querySelector("[data-cart-lines-label]");
        if (label) label.textContent = `${faDigits(data.lines)} قلم`;
      }
      if (data.subtotal_fa) {
        cartPage.querySelectorAll("[data-cart-subtotal], [data-cart-total]").forEach((el) => {
          el.textContent = data.subtotal_fa;
        });
      }
    };

    const rowFor = (slug) => cartPage.querySelector(`[data-cart-row="${slug}"]`);

    const send = async (form, extra = {}) => {
      if (!form) return null;
      const body = new FormData(form);
      Object.entries(extra).forEach(([key, value]) => body.set(key, value));
      /* Read the attribute: a field named "action" shadows form.action in the DOM. */
      const url = form.getAttribute("action") || window.location.href;
      try {
        const response = await fetch(url, {
          method: "POST",
          body,
          headers: { Accept: "application/json" },
          credentials: "same-origin",
        });
        const data = await response.json().catch(() => null);
        if (!response.ok || !data || !data.ok) {
          showToast((data && data.error) || "انجام نشد؛ صفحه را تازه کنید و دوباره تلاش کنید.");
          return null;
        }
        return data;
      } catch (error) {
        showToast("ارتباط برقرار نشد. اتصال خود را بررسی کنید.");
        return null;
      }
    };

    const afterUpdate = (data, slug) => {
      if (!data) return;
      if (data.removed) {
        if (!data.count) {
          window.location.reload();
          return;
        }
        const row = rowFor(slug);
        if (row) row.remove();
        applySummary(data);
        showToast("محصول از سبد خرید حذف شد.");
        return;
      }
      const row = rowFor(slug);
      if (row && data.item) {
        row.dataset.qty = data.item.qty;
        const qtyInput = row.querySelector("input[name='qty']");
        if (qtyInput && document.activeElement !== qtyInput) qtyInput.value = faDigits(data.item.qty);
        const noteInput = row.querySelector("input[name='note']");
        if (noteInput && document.activeElement !== noteInput) noteInput.value = data.item.note || "";
        const total = row.querySelector(".cart-item__total");
        if (total) total.textContent = data.item.line_total_fa;
      }
      applySummary(data);
    };

    const updateLine = async (row, form, extra) => {
      if (!row || !form) return;
      const slug = row.dataset.cartRow;
      row.classList.add("is-busy");
      const data = await send(form, extra);
      row.classList.remove("is-busy");
      afterUpdate(data, slug);
    };

    /* + / - buttons submit the line form; run them over fetch instead */
    cartPage.addEventListener("click", (e) => {
      const button = e.target.closest("button[name='action']");
      if (!button || !["inc", "dec"].includes(button.value)) return;
      const form = button.form;
      if (!form || !form.matches("[data-cart-form]")) return;
      e.preventDefault();
      const slug = form.querySelector("input[name='slug']")?.value;
      const row = rowFor(slug);
      updateLine(row, form, { action: button.value });
    });

    /* Quantity input: set on change */
    cartPage.addEventListener("change", (e) => {
      const input = e.target.closest("input[name='qty']");
      if (!input) return;
      const form = input.form;
      if (!form || !form.matches("[data-cart-form]")) return;
      const slug = form.querySelector("input[name='slug']")?.value;
      const row = rowFor(slug);
      const next = clampQty(input.value);
      input.value = faDigits(next);
      if (row && Number(row.dataset.qty) === next) return;
      updateLine(row, form, { action: "set", qty: String(next) });
    });

    /* Note input: save on change */
    cartPage.addEventListener("change", (e) => {
      const input = e.target.closest("input[name='note']");
      if (!input || input.closest("[data-checkout-form]")) return;
      const form = input.form;
      if (!form || !form.matches("[data-cart-form]")) return;
      const slug = form.querySelector("input[name='slug']")?.value;
      const row = rowFor(slug);
      updateLine(row, form, { action: "note", note: input.value });
    });

    /* Form submits: line save (Enter / noscript), remove, clear */
    cartPage.addEventListener("submit", async (e) => {
      const form = e.target;
      if (form.matches("[data-cart-form]")) {
        e.preventDefault();
        const slug = form.querySelector("input[name='slug']")?.value;
        updateLine(rowFor(slug), form, { action: "save" });
        return;
      }
      if (form.matches("[data-cart-remove]")) {
        e.preventDefault();
        const slug = form.querySelector("input[name='slug']")?.value;
        const row = rowFor(slug);
        if (row) row.classList.add("is-busy");
        const data = await send(form);
        if (!data) {
          if (row) row.classList.remove("is-busy");
          return;
        }
        if (!data.count) {
          window.location.reload();
          return;
        }
        if (row) row.remove();
        applySummary(data);
        showToast("محصول از سبد خرید حذف شد.");
        return;
      }
      if (form.matches("[data-cart-clear]")) {
        e.preventDefault();
        const message = form.dataset.confirm || "";
        if (message && !window.confirm(message)) return;
        const data = await send(form);
        if (data) window.location.reload();
      }
    });
  }

  /* ---------- Checkout: shipping method updates the total ---------- */
  const checkoutForm = document.querySelector("[data-checkout-form]");
  if (checkoutForm) {
    const shipOut = checkoutForm.querySelector("[data-checkout-ship]");
    const totalOut = checkoutForm.querySelector("[data-checkout-total]");
    const subtotal = parseInt(totalOut?.dataset.subtotal || "0", 10) || 0;

    const sync = () => {
      const checked = checkoutForm.querySelector("[data-ship-input]:checked");
      if (!checked) return;
      checkoutForm.querySelectorAll("[data-ship-option]").forEach((option) => {
        option.classList.toggle("is-selected", option.contains(checked));
      });
      const cost = parseInt(checked.dataset.cost || "0", 10) || 0;
      if (shipOut) shipOut.textContent = checked.dataset.costFa || "";
      if (totalOut) totalOut.textContent = tomanFmt(subtotal + cost);
    };

    checkoutForm.addEventListener("change", (e) => {
      if (e.target.matches("[data-ship-input]")) sync();
    });

    /* Clear a server error message as soon as the field is edited */
    const clearFieldError = (target) => {
      const field = target.closest(".sfield");
      if (!field || !field.classList.contains("is-invalid")) return;
      field.classList.remove("is-invalid");
      const error = field.querySelector(".sfield__err");
      if (error) error.remove();
    };
    checkoutForm.addEventListener("input", (e) => clearFieldError(e.target));
    checkoutForm.addEventListener("change", (e) => clearFieldError(e.target));
  }

  /* ---------- Receipt: print ---------- */
  document.querySelectorAll("[data-print]").forEach((button) => {
    button.addEventListener("click", () => window.print());
  });
})();
