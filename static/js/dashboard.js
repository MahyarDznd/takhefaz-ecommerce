/* Dashboard: mobile sidebar toggle + close on backdrop, Escape or link click */
(function () {
  var root = document.documentElement;
  var open = document.querySelector("[data-dash-open]");
  var backdrop = document.querySelector(".dash-backdrop");
  var side = document.getElementById("dash-side");
  if (!open || !side) return;

  function setOpen(state) {
    root.classList.toggle("dash-open", state);
    open.setAttribute("aria-expanded", state ? "true" : "false");
    side.inert = !state;
    if (backdrop) backdrop.hidden = !state;
    document.body.style.overflow = state ? "hidden" : "";
  }

  open.addEventListener("click", function () {
    setOpen(true);
    var first = side.querySelector(".dash-nav__link");
    if (first) first.focus();
  });

  if (backdrop) backdrop.addEventListener("click", function () { setOpen(false); });

  side.addEventListener("click", function (event) {
    if (event.target.closest("a")) setOpen(false);
  });

  document.addEventListener("keydown", function (event) {
    if (event.key === "Escape") setOpen(false);
  });

  var mq = window.matchMedia("(min-width: 1081px)");
  mq.addEventListener("change", function (event) {
    if (event.matches) {
      root.classList.remove("dash-open");
      side.inert = false;
      if (backdrop) backdrop.hidden = true;
      document.body.style.overflow = "";
    }
  });
})();
