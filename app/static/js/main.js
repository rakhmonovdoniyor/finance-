document.addEventListener("DOMContentLoaded", () => {
  const root = document.documentElement;
  const storedTheme = localStorage.getItem("theme");
  const preferredTheme = window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
  root.dataset.theme = storedTheme || preferredTheme;

  document.querySelector("#theme-toggle")?.addEventListener("click", () => {
    root.dataset.theme = root.dataset.theme === "dark" ? "light" : "dark";
    localStorage.setItem("theme", root.dataset.theme);
  });

  document.querySelector(".nav-toggle")?.addEventListener("click", (event) => {
    const navigation = document.querySelector("#primary-nav");
    const open = navigation.classList.toggle("is-open");
    event.currentTarget.setAttribute("aria-expanded", String(open));
  });

  document.addEventListener("click", (event) => {
    const button = event.target.closest("[data-confirm]");
    if (button && !window.confirm(button.dataset.confirm)) {
      event.preventDefault();
    }
  });

  window.setTimeout(() => {
    document.querySelectorAll(".flash").forEach((flash) => flash.classList.add("flash-dismissed"));
  }, 4500);
});
