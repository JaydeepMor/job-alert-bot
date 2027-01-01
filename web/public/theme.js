// Runs before the page paints (an external file, because the Content Security Policy blocks inline scripts).
(function () {
  // Refuse to be shown inside another site's frame (clickjacking protection; GitHub Pages can't send
  // the X-Frame-Options header).
  if (window.top !== window.self) {
    document.documentElement.style.display = "none";
    try {
      window.top.location.href = window.self.location.href;
    } catch (e) {}
    return;
  }
  // Apply the saved light/dark choice.
  try {
    var t = localStorage.getItem("jab-theme") || "system";
    var dark = t === "dark" || (t === "system" && window.matchMedia("(prefers-color-scheme: dark)").matches);
    if (dark) document.documentElement.classList.add("dark");
  } catch (e) {}
})();
