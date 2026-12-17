/* Blog content editor for the Django admin.
   Turns every textarea[data-rich-editor] into a small RTL rich text box
   with headings, lists, quote, link and image upload. The textarea stays
   the source of truth and is synced on input and on form submit. */
(function () {
  "use strict";

  function getCookie(name) {
    var match = document.cookie.match(new RegExp("(^|;\\s*)" + name + "=([^;]*)"));
    return match ? decodeURIComponent(match[2]) : "";
  }

  function csrfToken(form) {
    var input = form ? form.querySelector('input[name="csrfmiddlewaretoken"]') : null;
    return (input && input.value) || getCookie("csrftoken");
  }

  function buildToolbar(editor, hooks) {
    var bar = document.createElement("div");
    bar.className = "bre__bar";
    bar.setAttribute("role", "toolbar");
    bar.setAttribute("aria-label", "ابزار ویرایش متن");

    var buttons = [
      { cmd: "formatBlock", value: "h2", label: "H2", title: "تیتر اصلی (H2) — در فهرست مطالب می‌آید" },
      { cmd: "formatBlock", value: "h3", label: "H3", title: "تیتر فرعی (H3)" },
      { cmd: "formatBlock", value: "p", label: "پاراگراف", title: "متن معمولی" },
      { sep: true },
      { cmd: "bold", label: "B", title: "پُررنگ", className: "bre__btn--bold" },
      { cmd: "italic", label: "I", title: "کج", className: "bre__btn--italic" },
      { sep: true },
      { cmd: "insertUnorderedList", label: "فهرست •", title: "فهرست نقطه‌ای" },
      { cmd: "insertOrderedList", label: "۱. فهرست", title: "فهرست شماره‌دار" },
      { cmd: "formatBlock", value: "blockquote", label: "نقل‌قول", title: "متن نقل‌قول" },
      { sep: true },
      { action: "link", label: "لینک", title: "افزودن لینک" },
      { action: "image", label: "تصویر", title: "آپلود و درج تصویر" },
      { sep: true },
      { cmd: "removeFormat", label: "حذف قالب", title: "حذف قالب‌بندی از متن انتخاب‌شده" },
      { action: "source", label: "</> HTML", title: "نمایش و ویرایش کد HTML" }
    ];

    buttons.forEach(function (item) {
      if (item.sep) {
        var sep = document.createElement("span");
        sep.className = "bre__sep";
        sep.setAttribute("aria-hidden", "true");
        bar.appendChild(sep);
        return;
      }
      var btn = document.createElement("button");
      btn.type = "button";
      btn.className = "bre__btn" + (item.className ? " " + item.className : "");
      btn.textContent = item.label;
      btn.title = item.title;
      btn.setAttribute("aria-label", item.title);
      btn.addEventListener("mousedown", function (event) {
        event.preventDefault(); // keep the selection in the editor
      });
      btn.addEventListener("click", function () {
        if (item.action) hooks[item.action]();
        else editor.focus(), document.execCommand(item.cmd, false, item.value || null);
        hooks.sync();
      });
      bar.appendChild(btn);
    });

    var status = document.createElement("span");
    status.className = "bre__status";
    status.setAttribute("role", "status");
    status.setAttribute("aria-live", "polite");
    bar.appendChild(status);

    return { bar: bar, status: status };
  }

  function enhance(textarea) {
    if (textarea.dataset.breReady === "1") return;
    textarea.dataset.breReady = "1";

    var form = textarea.closest("form");
    var wrap = document.createElement("div");
    wrap.className = "bre";

    var editor = document.createElement("div");
    editor.className = "bre__area";
    editor.contentEditable = "true";
    editor.setAttribute("role", "textbox");
    editor.setAttribute("aria-multiline", "true");
    editor.setAttribute("aria-label", "متن مقاله");
    editor.dir = "rtl";
    editor.innerHTML = textarea.value || "<p><br></p>";

    textarea.classList.add("bre__raw");
    textarea.setAttribute("aria-hidden", "true");
    textarea.tabIndex = -1;
    textarea.parentNode.insertBefore(wrap, textarea);
    wrap.appendChild(textarea);

    var sourceMode = false;
    var toolbar = buildToolbar(editor, {
      sync: sync,
      link: function () {
        restoreSelection();
        var url = window.prompt("نشانی لینک را وارد کنید (مثلاً https://example.com):", "https://");
        if (!url || url === "https://") return;
        editor.focus();
        if (!document.execCommand("createLink", false, url)) {
          insertHtml('<a href="' + escapeAttr(url) + '">' + escapeHtml(url) + "</a>");
        }
        var anchors = editor.querySelectorAll("a");
        var last = anchors[anchors.length - 1];
        if (last) {
          last.setAttribute("target", "_blank");
          last.setAttribute("rel", "noopener");
        }
      },
      image: function () { pickImage(); },
      source: toggleSource
    });
    wrap.insertBefore(toolbar.bar, textarea);
    wrap.appendChild(editor);

    var savedRange = null;
    function saveSelection() {
      var selection = window.getSelection();
      if (selection && selection.rangeCount && editor.contains(selection.anchorNode)) {
        savedRange = selection.getRangeAt(0).cloneRange();
      }
    }
    function restoreSelection() {
      if (!savedRange) return;
      var selection = window.getSelection();
      selection.removeAllRanges();
      selection.addRange(savedRange);
    }
    function escapeHtml(text) {
      return String(text).replace(/[&<>"']/g, function (ch) {
        return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[ch];
      });
    }
    function escapeAttr(text) {
      return escapeHtml(text).replace(/\n/g, " ");
    }
    function insertHtml(html) {
      editor.focus();
      if (document.queryCommandSupported && document.queryCommandSupported("insertHTML")) {
        document.execCommand("insertHTML", false, html);
      } else {
        editor.insertAdjacentHTML("beforeend", html);
      }
    }
    function sync() {
      if (sourceMode) return;
      var html = editor.innerHTML.trim();
      if (html === "<br>" || html === "<p><br></p>") html = "";
      textarea.value = html;
    }
    function setStatus(message, tone) {
      toolbar.status.textContent = message || "";
      toolbar.status.className = "bre__status" + (tone ? " bre__status--" + tone : "");
    }
    function toggleSource() {
      sourceMode = !sourceMode;
      if (sourceMode) {
        textarea.value = editor.innerHTML === "<p><br></p>" ? "" : editor.innerHTML;
        editor.hidden = true;
        textarea.classList.remove("bre__raw");
        textarea.classList.add("bre__source");
        textarea.removeAttribute("aria-hidden");
        textarea.tabIndex = 0;
        textarea.focus();
      } else {
        editor.innerHTML = textarea.value || "<p><br></p>";
        textarea.classList.remove("bre__source");
        textarea.classList.add("bre__raw");
        textarea.setAttribute("aria-hidden", "true");
        textarea.tabIndex = -1;
        editor.hidden = false;
        editor.focus();
      }
      wrap.classList.toggle("bre--source", sourceMode);
    }
    function setBusy(flag) {
      editor.contentEditable = flag ? "false" : "true";
      wrap.classList.toggle("bre--busy", flag);
    }
    function pickImage() {
      var input = document.createElement("input");
      input.type = "file";
      input.accept = "image/jpeg,image/png,image/webp";
      input.addEventListener("change", function () {
        var file = input.files && input.files[0];
        if (!file) return;
        var uploadUrl = textarea.getAttribute("data-upload-url");
        if (!uploadUrl) {
          setStatus("نشانی آپلود تصویر پیدا نشد.", "error");
          return;
        }
        if (file.size > 5 * 1024 * 1024) {
          setStatus("حجم تصویر بیشتر از ۵ مگابایت است.", "error");
          return;
        }
        saveSelection();
        setBusy(true);
        setStatus("در حال آپلود تصویر…");
        var data = new FormData();
        data.append("image", file);
        data.append("csrfmiddlewaretoken", csrfToken(form));
        fetch(uploadUrl, {
          method: "POST",
          body: data,
          credentials: "same-origin",
          headers: { "X-CSRFToken": csrfToken(form) }
        })
          .then(function (response) {
            return response.json().catch(function () { return { ok: false, error: "پاسخ سرور نامعتبر بود." }; });
          })
          .then(function (result) {
            if (!result.ok) throw new Error(result.error || "آپلود تصویر ناموفق بود.");
            restoreSelection();
            insertHtml('<figure><img src="' + escapeAttr(result.url) + '" alt=""></figure><p><br></p>');
            sync();
            setStatus("تصویر درج شد.", "ok");
          })
          .catch(function (error) {
            setStatus(error.message || "آپلود تصویر ناموفق بود.", "error");
          })
          .then(function () {
            setBusy(false);
            window.setTimeout(function () { if (toolbar.status.textContent === "تصویر درج شد.") setStatus(""); }, 2500);
          });
      });
      input.click();
    }

    editor.addEventListener("input", function () {
      sync();
      saveSelection();
    });
    editor.addEventListener("keyup", saveSelection);
    editor.addEventListener("mouseup", saveSelection);
    editor.addEventListener("blur", saveSelection);

    /* Paste as plain text so external styles do not break the article. */
    editor.addEventListener("paste", function (event) {
      var text = (event.clipboardData || window.clipboardData).getData("text/plain");
      if (!text) return;
      event.preventDefault();
      var paragraphs = text.split(/\n{2,}/).map(function (block) {
        return "<p>" + escapeHtml(block).replace(/\n/g, "<br>") + "</p>";
      }).join("");
      insertHtml(paragraphs || escapeHtml(text));
      sync();
    });

    /* Keep the textarea in sync when the form is submitted. */
    if (form) {
      form.addEventListener("submit", function () {
        if (!sourceMode) sync();
      });
    }
    window.addEventListener("beforeunload", sync);

    /* Seed status helper for debugging in the console. */
    textarea._blogEditorSync = sync;
  }

  function init() {
    document.querySelectorAll("textarea[data-rich-editor]").forEach(enhance);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
