/* Support page: smart request form, category cards, ticket tracking, chat. */
(() => {
  "use strict";

  const form = document.querySelector("[data-support-form]");

  /* ---------- Show only the fields the chosen request type needs ---------- */
  /* hide | optional | required, per request type */
  const rule = {
    pre_sale: { order: "hide", product: "required" },
    order: { order: "required", product: "required" },
    technical: { order: "optional", product: "required" },
    after_sales: { order: "optional", product: "required" },
    other: { order: "hide", product: "hide" },
  };

  if (form) {
    const select = form.querySelector("[data-category]");
    const presaleNote = form.querySelector("[data-presale-note]");
    const status = form.querySelector("[data-status]");
    const btn = form.querySelector("[data-submit]");
    const label = form.querySelector("[data-submit-label]");
    const idleText = label ? label.textContent : "";
    const FA = "۰۱۲۳۴۵۶۷۸۹";
    const AR = "٠١٢٣٤٥٦٧٨٩";
    const toLatin = (v) => v.replace(/[۰-۹]/g, (d) => FA.indexOf(d)).replace(/[٠-٩]/g, (d) => AR.indexOf(d));
    const maxMb = parseInt(form.dataset.maxMb, 10) || 5;

    const errorNode = (name) => {
      if (name === "form") {
        let el = form.querySelector('[data-err="form"]');
        if (!el) {
          el = document.createElement("p");
          el.className = "field__err sform__form-error";
          el.dataset.err = "form";
          el.setAttribute("role", "alert");
          form.prepend(el);
        }
        return el;
      }
      const field = form.querySelector(`[name="${name}"]`)?.closest(".field");
      if (!field) return null;
      let el = field.querySelector(".field__err");
      if (!el) {
        el = document.createElement("p");
        el.className = "field__err";
        el.dataset.err = name;
        el.setAttribute("role", "alert");
        field.appendChild(el);
      }
      return el;
    };
    const setErr = (name, msg) => {
      const el = errorNode(name);
      if (!el) return;
      el.textContent = msg || "";
      (el.closest(".field") || form).classList.toggle("has-error", !!msg);
    };
    const say = (msg, isError) => {
      if (!status) return;
      status.hidden = !msg;
      status.textContent = msg || "";
      status.classList.toggle("is-error", !!isError);
    };

    const fieldByName = (name) => form.querySelector(`[name="${name}"]`);
    const fieldBox = (name) => fieldByName(name)?.closest(".field");

    const sync = () => {
      const type = select?.value || "";
      const need = rule[type] || { order: "hide", product: "hide" };
      ["order", "product"].forEach((key) => {
        const box = form.querySelector(`[data-field="${key}"]`);
        if (!box) return;
        const mode = need[key] || "hide";
        const required = mode === "required";
        box.hidden = mode === "hide";
        const input = box.querySelector("input, select");
        if (input) {
          input.required = required;
          input.setAttribute("aria-required", required ? "true" : "false");
          if (mode === "hide") {
            input.value = "";
            box.classList.remove("has-error");
            box.querySelectorAll(".field__err").forEach((p) => (p.textContent = ""));
          }
        }
        const tag = box.querySelector("label small");
        if (tag && key === "order") tag.textContent = required ? "(الزامی)" : "(اختیاری)";
      });
      if (presaleNote) presaleNote.hidden = type !== "pre_sale";
    };

    select?.addEventListener("change", () => {
      setErr("category", "");
      sync();
    });
    sync();

    /* Category cards above the form pre-select the type */
    document.querySelectorAll("[data-type]").forEach((card) => {
      card.addEventListener("click", () => {
        if (!select) return;
        select.value = card.dataset.type;
        select.dispatchEvent(new Event("change"));
        const name = fieldByName("full_name");
        window.setTimeout(() => name?.focus({ preventScroll: true }), 420);
      });
    });

    /* Server-rendered errors: highlight the field that holds an error */
    form.querySelectorAll(".field__err").forEach((p) => {
      if (p.textContent.trim()) p.closest(".field")?.classList.add("has-error");
    });

    /* File picker: show name and check size before sending */
    const file = form.querySelector("[data-file]");
    const fileName = form.querySelector("[data-file-name]");
    file?.addEventListener("change", () => {
      const picked = file.files && file.files[0];
      setErr("attachment", "");
      if (!picked) {
        if (fileName) fileName.textContent = "فایل را انتخاب کنید";
        return;
      }
      if (picked.size > maxMb * 1024 * 1024) {
        setErr("attachment", `حجم فایل باید کمتر از ${maxMb} مگابایت باشد.`);
        file.value = "";
        if (fileName) fileName.textContent = "فایل را انتخاب کنید";
        return;
      }
      if (fileName) fileName.textContent = `${picked.name} — ${(picked.size / 1024 / 1024).toFixed(1)} مگابایت`;
    });

    form.querySelectorAll("input, select, textarea").forEach((input) => {
      input.addEventListener("input", () => {
        const box = input.closest(".field");
        if (box) {
          box.classList.remove("has-error");
          box.querySelectorAll(".field__err").forEach((p) => (p.textContent = ""));
        }
      });
    });

    const validate = () => {
      const errors = {};
      const data = Object.fromEntries(new FormData(form));
      if (!data.category) errors.category = "نوع درخواست را انتخاب کنید.";
      if ((data.full_name || "").trim().length < 3) errors.full_name = "نام و نام خانوادگی را وارد کنید.";
      const phone = toLatin(data.phone || "").replace(/[\s\-()]/g, "").replace(/^\+98|^0098/, "0");
      if (!/^09\d{9}$/.test(phone)) errors.phone = "شماره موبایل معتبر نیست (مثال: ۰۹۱۲۱۲۳۴۵۶۷).";
      if (!(data.description || "").trim() || (data.description || "").trim().length < 10) {
        errors.description = "توضیحات درخواست را کامل‌تر بنویسید.";
      }
      const need = rule[data.category] || {};
      if (need.order === "required" && !(data.order_number || "").trim()) errors.order_number = "شماره سفارش را وارد کنید.";
      if (need.product === "required" && !(data.product || "").trim()) errors.product = "محصول مرتبط را انتخاب کنید.";
      return errors;
    };

    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      say("");
      form.querySelectorAll(".field__err").forEach((p) => (p.textContent = ""));
      form.querySelectorAll(".field.has-error").forEach((f) => f.classList.remove("has-error"));

      const errors = validate();
      if (Object.keys(errors).length) {
        Object.entries(errors).forEach(([key, msg]) => setErr(key, msg));
        const first = form.querySelector(".field.has-error input, .field.has-error select, .field.has-error textarea");
        if (first) {
          first.focus({ preventScroll: true });
          first.scrollIntoView({ behavior: "smooth", block: "center" });
        }
        return;
      }

      btn.disabled = true;
      if (label) label.textContent = "در حال ثبت…";
      try {
        const res = await fetch(form.action, {
          method: "POST",
          body: new FormData(form),
          headers: { Accept: "application/json", "X-Requested-With": "XMLHttpRequest" },
        });
        const data = await res.json().catch(() => ({}));
        if (res.ok && data.ok) {
          if (data.url) {
            window.location.href = data.url;
            return;
          }
          form.reset();
          say("درخواست شما ثبت شد.");
        } else if (data.errors) {
          Object.entries(data.errors).forEach(([key, msg]) => setErr(key === "__all__" ? "form" : key, msg));
          say("لطفاً موارد مشخص‌شده را اصلاح کنید.", true);
        } else {
          say("ثبت درخواست انجام نشد. دوباره تلاش کنید یا تلفنی تماس بگیرید.", true);
        }
      } catch {
        say("ارتباط با سرور برقرار نشد. اتصال اینترنت را بررسی کنید.", true);
      } finally {
        btn.disabled = false;
        if (label) label.textContent = idleText;
      }
    });
  }

  /* ---------- Keep the newest chat message in view ---------- */
  const chat = document.querySelector("[data-chat]");
  if (chat) chat.scrollTop = chat.scrollHeight;

  /* ---------- One open FAQ item per group ---------- */
  document.querySelectorAll(".faqgroup").forEach((group) => {
    const items = [...group.querySelectorAll("details[data-faq]")];
    items.forEach((item) => {
      item.addEventListener("toggle", () => {
        if (!item.open) return;
        items.forEach((other) => {
          if (other !== item) other.open = false;
        });
      });
    });
  });

  /* ---------- Back to the form when the server reported an error ---------- */
  if (document.querySelector("[data-form-errors]")) {
    document.getElementById("new-ticket")?.scrollIntoView({ behavior: "smooth", block: "start" });
  }
})();
