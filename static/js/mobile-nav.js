/* Mobile bottom bar: "مشاوره" scrolls to the consultation form on this page
   when it exists; otherwise the link opens the contact page form. */
(() => {
  "use strict";

  const links = document.querySelectorAll("[data-mobile-consult]");
  if (!links.length) return;

  const reduced = window.matchMedia("(prefers-reduced-motion: reduce)");

  links.forEach((link) => {
    link.addEventListener("click", (e) => {
      /* The form on products/projects/contact, or the consultation section on the home page */
      const target = document.getElementById("consult-form") || document.querySelector("#contact [data-consult-form]");
      if (!target) return; // no form here: follow the link to /contact/#consult-form

      e.preventDefault();
      target.scrollIntoView({ behavior: reduced.matches ? "auto" : "smooth", block: "start" });
      if (history.replaceState) history.replaceState(null, "", "#consult-form");
      /* Clear the highlight of the previous hash target, then mark the form */
      target.classList.remove("is-targeted");
      void target.offsetWidth;
      target.classList.add("is-targeted");
      window.setTimeout(() => target.classList.remove("is-targeted"), 1600);
    });
  });
})();
