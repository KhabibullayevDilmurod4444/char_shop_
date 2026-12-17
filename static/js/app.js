document.addEventListener("DOMContentLoaded", () => {
  const themeToggle = document.getElementById("theme-toggle");
  const savedTheme = localStorage.getItem("drivex-theme");
  if (savedTheme === "light") document.documentElement.setAttribute("data-theme", "light");
  const refreshThemeButton = () => {
    if (!themeToggle) return;
    const light = document.documentElement.getAttribute("data-theme") === "light";
    const icon = themeToggle.querySelector(".theme-icon");
    const label = themeToggle.querySelector(".theme-label");
    if (icon) icon.textContent = light ? "☾" : "☼";
    if (label) label.textContent = light ? "KUN" : "TUN";
    themeToggle.setAttribute("aria-pressed", String(light));
  };
  refreshThemeButton();
  themeToggle?.addEventListener("click", () => {
    const light = document.documentElement.getAttribute("data-theme") !== "light";
    if (light) document.documentElement.setAttribute("data-theme", "light");
    else document.documentElement.removeAttribute("data-theme");
    localStorage.setItem("drivex-theme", light ? "light" : "dark");
    refreshThemeButton();
  });

  document.querySelectorAll(".flash").forEach((el) => {
    window.setTimeout(() => {
      el.style.transition = "opacity .35s ease";
      el.style.opacity = "0";
      window.setTimeout(() => el.remove(), 400);
    }, 5500);
  });
});
