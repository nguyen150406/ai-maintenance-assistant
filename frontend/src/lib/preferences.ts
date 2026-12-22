// Looks the user chose on this device: colour scheme and sidebar width. Stored in localStorage, set as
// attributes on <html>; the inline script in layout.tsx applies them before the first paint.
export type Theme = "system" | "light" | "dark";

const root = () => document.documentElement;
function store(key: string, value: string | null) {
  try {
    if (value === null) localStorage.removeItem(key);
    else localStorage.setItem(key, value);
  } catch {
    // storage blocked: the choice lasts until the page is reloaded
  }
}

export const getTheme = (): Theme => (root().dataset.theme as Theme) ?? "system";
export function setTheme(t: Theme) {
  if (t === "system") delete root().dataset.theme;
  else root().dataset.theme = t;
  store("ama-theme", t === "system" ? null : t);
}

export const isCollapsed = () => root().dataset.sidebar === "collapsed";
export function setCollapsed(c: boolean) {
  if (c) root().dataset.sidebar = "collapsed";
  else delete root().dataset.sidebar;
  store("ama-sidebar", c ? "collapsed" : null);
}

export const BOOT = `try{var d=document.documentElement.dataset,t=localStorage.getItem("ama-theme");if(t)d.theme=t;if(localStorage.getItem("ama-sidebar"))d.sidebar="collapsed"}catch(e){}`;
