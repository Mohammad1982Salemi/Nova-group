/* the page in one of five languages: its words come ready in PAGES and DRAW; what is shared is here */
// Iranian calendar -> Gregorian: a year's length is known from the leap years, 1401/01/01 is 21 March 2022
const LEAP = [1403, 1408, 1412];
function gregorian(s) {
  const [y, m, d] = s.split("/").map(Number); let n = (m <= 7 ? (m - 1) * 31 : 186 + (m - 7) * 30) + d - 1;
  for (let k = 1401; k < y; k++) n += LEAP.includes(k) ? 366 : 365;
  return new Date(Date.UTC(2022, 2, 21 + n));
}
function habits(lang) {
  if (lang === "fa") {
    const D = "۰۱۲۳۴۵۶۷۸۹", dig = (s) => String(s).replace(/[0-9]/g, (d) => D[d]);
    const fa = (s) => dig(String(s).replace(/,/g, "٬").replace(/\./g, "٫"));
    const MONTHS = ["فروردین", "اردیبهشت", "خرداد", "تیر", "مرداد", "شهریور", "مهر", "آبان", "آذر", "دی", "بهمن", "اسفند"];
    return { fa, rtl: true, dir: "rtl", font: "Vazirmatn, Tahoma, sans-serif", num: numberWith(fa), pct: (s) => s + "٪", down: (v) => fa(v) + "٪−",
      date: dig, year: dig, from: (s) => dig(s.slice(0, 4)), month: (y, m) => MONTHS[m - 1] + " " + dig(String(y).slice(2)) };
  }
  const [thou, dec] = { en: [",", "."], fr: ["\u202f", ","], de: [".", ","], tr: [".", ","] }[lang];
  const fa = (s) => String(s).replace(/[,.]/g, (c) => c === "," ? thou : dec);
  const pct = { en: (s) => s + "%", fr: (s) => s + "\u202f%", de: (s) => s + "\u00a0%", tr: (s) => /^[+−]/.test(s) ? s[0] + "%" + s.slice(1) : "%" + s }[lang];
  const loc = { en: "en-GB", fr: "fr-FR", de: "de-DE", tr: "tr-TR" }[lang], f = (o) => { const x = new Intl.DateTimeFormat(loc, Object.assign({ timeZone: "UTC" }, o)); return (d) => x.format(d); };
  const day = f({ day: "numeric", month: "long", year: "numeric" }), mon = f({ month: "short" });
  return { fa, rtl: false, dir: "ltr", font: "Inter, 'Segoe UI', Arial, sans-serif", num: numberWith(fa), pct, down: (v) => pct("−" + fa(v)),
    date: (s) => day(gregorian(s)), from: (s) => day(gregorian(s)),
    year: (y) => { const g = +y + 621; return g + "/" + String(g + 1).slice(2); },            // 1405 runs from March 2026 to March 2027
    month: (y, m) => { const a = gregorian(y + "/" + m + "/01"), b = gregorian(y + "/" + m + "/29"); return mon(a) + "/" + mon(b) + " " + String(b.getUTCFullYear()).slice(2); } };
}
function numberWith(fa) {
  return (v, dec = 0) => (v < 0 ? "−" : "") + fa(Math.abs(v).toLocaleString("en-US", { minimumFractionDigits: dec, maximumFractionDigits: dec }));
}
function inWords(o, words) {      // the few names inside the figures
  return typeof o === "string" ? (words[o] ?? o) : Array.isArray(o) ? (typeof o[0] === "number" ? o : o.map((x) => inWords(x, words)))
    : o && typeof o === "object" ? Object.fromEntries(Object.entries(o).map(([k, v]) => [k, inWords(v, words)])) : o;
}
const bar = document.getElementById("langbar"), page = document.getElementById("page");
let drawn = null, showLang = null;
function show(lang) {
  const at = [...page.querySelectorAll("section[id]")].filter((s) => s.getBoundingClientRect().top < 120).pop(), off = at ? at.getBoundingClientRect().top : 0, y = scrollY;
  if (drawn) drawn.stop();
  document.documentElement.lang = lang; document.title = TITLES[lang]; page.lang = lang; page.dir = lang === "fa" ? "rtl" : "ltr";
  page.innerHTML = PAGES[lang];
  page.querySelector(".cover .wrap").prepend(bar);
  drawn = DRAW[lang](inWords(DATA, NAMES[lang] || {}), habits(lang));
  showLang(lang);
  const same = at && document.getElementById(at.id);
  scrollTo({ top: same ? scrollY + same.getBoundingClientRect().top - off : y, behavior: "instant" });
  drawn.go();
}
showLang = rlMenu((lang) => { try { localStorage.setItem("tm_report_lang", lang); } catch (e) { } show(lang); });
show(rlStart());
if (location.hash) { const t = document.getElementById(location.hash.slice(1)); if (t) t.scrollIntoView(); }
(document.fonts && document.fonts.ready ? document.fonts.ready : Promise.resolve()).then(() => drawn.go());
try { matchMedia("(prefers-color-scheme: dark)").addEventListener("change", () => drawn.go()); } catch (e) { }
new MutationObserver(() => drawn.go()).observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });
