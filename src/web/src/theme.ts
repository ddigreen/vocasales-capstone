export type Theme = "light" | "dark";
const key = "vocasales.theme";

export function initialTheme(): Theme {
  const saved = localStorage.getItem(key);
  if (saved === "dark" || saved === "light") return saved;
  return window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
}

export function applyTheme(theme: Theme, remember = false) {
  document.documentElement.dataset.theme = theme;
  if (remember) localStorage.setItem(key, theme);
}
