// Applies the saved light/dark choice before the page paints (external file because the CSP blocks inline scripts).
(function () {
  try {
    var t = localStorage.getItem("jab-theme") || "system";
    var dark = t === "dark" || (t === "system" && window.matchMedia("(prefers-color-scheme: dark)").matches);
    if (dark) document.documentElement.classList.add("dark");
  } catch (e) {}
})();
