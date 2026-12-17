/* Blog detail: table of contents (smooth scroll + active link) and copy link. */
(function () {
  "use strict";

  var reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  /* ---------- Table of contents ---------- */
  var toc = document.querySelector(".bd-toc");
  if (toc) {
    var links = Array.prototype.slice.call(toc.querySelectorAll('a[href^="#"]'));
    var targets = [];

    links.forEach(function (link) {
      var id = link.getAttribute("href").slice(1);
      var target = document.getElementById(id);
      if (!target) return;
      targets.push({ link: link, target: target });

      link.addEventListener("click", function (event) {
        event.preventDefault();
        var headerOffset = window.innerWidth < 640 ? 74 : 92;
        var top = target.getBoundingClientRect().top + window.scrollY - headerOffset;
        window.scrollTo({ top: Math.max(top, 0), behavior: reduceMotion ? "auto" : "smooth" });
        if (history.replaceState) history.replaceState(null, "", "#" + id);
        setActive(link);
      });
    });

    function setActive(activeLink) {
      links.forEach(function (link) {
        var current = link === activeLink;
        link.classList.toggle("is-active", current);
        if (current) link.setAttribute("aria-current", "location");
        else link.removeAttribute("aria-current");
      });
    }

    if (targets.length) {
      var ticking = false;
      var update = function () {
        ticking = false;
        var offset = window.innerWidth < 640 ? 96 : 118;
        var current = targets[0];
        for (var i = 0; i < targets.length; i++) {
          if (targets[i].target.getBoundingClientRect().top <= offset) current = targets[i];
          else break;
        }
        setActive(current.link);
      };
      var onScroll = function () {
        if (ticking) return;
        ticking = true;
        window.requestAnimationFrame(update);
      };
      window.addEventListener("scroll", onScroll, { passive: true });
      window.addEventListener("resize", onScroll);
      update();
    }
  }

  /* ---------- Copy article link ---------- */
  document.querySelectorAll("[data-copy-url]").forEach(function (button) {
    var label = button.querySelector("[data-copy-label]");
    var original = label ? label.textContent : "";
    var timer = null;

    function done(ok) {
      button.classList.toggle("is-copied", ok);
      if (label) label.textContent = ok ? "کپی شد!" : "کپی نشد";
      window.clearTimeout(timer);
      timer = window.setTimeout(function () {
        button.classList.remove("is-copied");
        if (label) label.textContent = original;
      }, 2200);
    }

    function fallbackCopy(text) {
      try {
        var area = document.createElement("textarea");
        area.value = text;
        area.setAttribute("readonly", "");
        area.style.position = "fixed";
        area.style.opacity = "0";
        document.body.appendChild(area);
        area.select();
        var ok = document.execCommand("copy");
        document.body.removeChild(area);
        done(ok);
      } catch (error) {
        done(false);
      }
    }

    button.addEventListener("click", function () {
      var url = button.getAttribute("data-copy-url") || window.location.href;
      if (navigator.clipboard && window.isSecureContext) {
        navigator.clipboard.writeText(url).then(
          function () { done(true); },
          function () { fallbackCopy(url); }
        );
      } else {
        fallbackCopy(url);
      }
    });
  });
})();
