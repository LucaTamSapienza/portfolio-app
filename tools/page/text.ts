// The text version of the site, made from the same words as the game while the page is built.
// It is plain HTML, so it is there before, after and without any script, and search engines read it too.
import type { Plugin } from "vite";
import { CONTACTS, DAY, GOODBYE, OPENING, WORK } from "../../src/words.ts";

const SITE = "https://portfolio-app.luca-tam04.workers.dev/";
const CREDITS = "https://github.com/LucaTamSapienza/portfolio-app/blob/main/CREDITS.md";
const plain = (s: string) => s.replace(/[&<>"]/g, (c) => `&#${c.charCodeAt(0)};`);
const link = (url: string, text: string) =>
  `<a href="${plain(url)}"${url.startsWith("http") ? ' rel="noopener" target="_blank"' : ""}>${plain(text)}</a>`;
const rich = (s: string) =>
  s
    .split(/(\[[^\]]+\]\([^)]+\))/)
    .map((t) => {
      const m = /^\[([^\]]+)\]\(([^)]+)\)$/.exec(t);
      return m ? link(m[2], m[1]) : plain(t);
    })
    .join("");
const contacts = (cls: string) =>
  `<ul class="${cls}">${CONTACTS.map((c) => `<li>${link(c.url, cls === "short" ? c.label : c.text)}</li>`).join("")}</ul>`;

export function textVersion() {
  const stops = DAY.map((d, i) => {
    const works =
      i === DAY.length - 1
        ? `<dl id="work">${WORK.map((w) => `<div><dt>${link(w.url, w.name)}</dt><dd>${plain(w.line)}</dd></div>`).join("")}</dl>`
        : "";
    return `<section class="${d.hour.toLowerCase()}"><h2>${plain(d.hour)} <small>${plain(d.place)}</small></h2><div>${d.lines.map((l) => `<p>${rich(l)}</p>`).join("")}${works}</div></section>`;
  });
  return `<header><h1>Luca Tam</h1><p>AI Engineer, Rome</p>${contacts("short")}<p class="sorry">Your browser can't draw the ride, but it can read.</p><p class="opening">${plain(OPENING)}</p></header>
${stops.join("\n")}
<footer><p>${plain(GOODBYE)}</p>${contacts("long")}<p class="small"><a class="ride" href="#">Ride it instead</a> ${link(CREDITS, "Credits, for what isn't mine")}</p></footer>`;
}

/** The same person, for machines that read pages. */
const person = () =>
  `<script type="application/ld+json">${JSON.stringify({ "@context": "https://schema.org", "@type": "Person", name: "Luca Tam", jobTitle: "AI Engineer", worksFor: { "@type": "Organization", name: "Martes AI" }, alumniOf: { "@type": "CollegeOrUniversity", name: "Sapienza University of Rome" }, homeLocation: { "@type": "City", name: "Rome" }, url: SITE, sameAs: CONTACTS.filter((c) => c.url.startsWith("http")).map((c) => c.url) })}</script>`;

export const text = (): Plugin => ({
  name: "text-version",
  transformIndexHtml: (html) =>
    html.replace("<!-- the same day, in words -->", textVersion).replace("<!-- the same person, for machines -->", person),
});
