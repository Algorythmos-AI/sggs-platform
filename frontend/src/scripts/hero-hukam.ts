// hero-hukam.ts — fills the home page's Hukamnama card (components/HukamnamaHeroCard.astro) from
// this site's /hukamnama-card.json (webapp/hukamnama_card.py). Same origin only: the page's CSP
// allows no other. Every value is set with textContent; the verse arrives whole, already proven on
// the server against the published range hash, and is never shortened here. Any failure (no
// network, a timeout, 503, an unexpected shape) leaves the static card exactly as it was.

type Card = {
  status: "today" | "latest" | "none";
  date?: string;
  date_label?: string;
  citation?: string;
  opening_gurmukhi?: string;
  url?: string;
};

const TIMEOUT_MS = 3000;
const DAY_URL = /^\/[a-z]{2}\/hukamnama\/\d{4}-\d{2}-\d{2}$/;

function valid(c: unknown): c is Required<Card> {
  if (!c || typeof c !== "object") return false;
  const x = c as Record<string, unknown>;
  return (x.status === "today" || x.status === "latest")
    && typeof x.date_label === "string" && x.date_label.length > 0 && x.date_label.length < 80
    && typeof x.citation === "string" && x.citation.length < 120
    && typeof x.opening_gurmukhi === "string" && x.opening_gurmukhi.length > 0 && x.opening_gurmukhi.length < 600
    && typeof x.url === "string" && DAY_URL.test(x.url);
}

export async function initHeroHukam(): Promise<void> {
  const card = document.querySelector<HTMLElement>("[data-hk-card]");
  if (!card || card.dataset.filled) return;
  card.dataset.filled = "pending";
  const lang = card.dataset.lang || "en";
  const ctl = new AbortController();
  const timer = window.setTimeout(() => ctl.abort(), TIMEOUT_MS);
  try {
    const res = await fetch(`/hukamnama-card.json?lang=${encodeURIComponent(lang)}`,
      { signal: ctl.signal, credentials: "omit", headers: { Accept: "application/json" } });
    // An unread body keeps the request open (the page never goes network-idle): drop it.
    if (!res.ok) { ctl.abort(); return; }
    const c: unknown = await res.json();
    if (!valid(c) || !card.isConnected) return;
    const meta = card.querySelector<HTMLElement>("[data-hk-meta]");
    const line = card.querySelector<HTMLElement>("[data-hk-line]");
    const title = card.querySelector<HTMLElement>(".hkh-title a");
    if (!meta || !line || !title) return;
    // Before the morning's publication the card shows the latest day, named as such and under its
    // own date: never "today" for a day that is not today.
    if (c.status === "latest" && card.dataset.latest) title.textContent = card.dataset.latest;
    meta.textContent = `${c.date_label} · ${c.citation}`;
    line.textContent = c.opening_gurmukhi;
    line.hidden = false;
    card.querySelectorAll<HTMLAnchorElement>("[data-hk-link]").forEach((a) => { a.href = c.url; });
    card.dataset.filled = c.status;
  } catch {
    /* the static card stays */
  } finally {
    window.clearTimeout(timer);
    if (card.dataset.filled === "pending") card.dataset.filled = "static";
  }
}
