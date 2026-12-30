"""The two Tehran Stock Exchange reports in five languages (used by make_reports.py).

These reports are written in Persian: a page, and a script that draws the figures into it once. Each language gets
its own copy of the page's words and of the drawing code, made here from the Persian by swapping the words for the ones
in tools/report_i18n/tsetmc.json; the figures and the chart library are shared. Numbers, percentages and dates
follow each language's own habit (tse_runtime.js): the Iranian calendar in Persian, the Gregorian one elsewhere.

Names of securities, the weight of each and its daily trades are not published: they are dropped here.
"""
import base64
import json
import re

LANGS = ("en", "fr", "de", "tr")
FA = re.compile("[\u0600-\u06ff]")


def once(text, old, new, what, count=1):
    if text.count(old) != count:
        raise SystemExit(f"{what}: expected {count}, found {text.count(old)}. The report's shape has changed; nothing was written.")
    return text.replace(old, new)


def inner(code, end):
    """The ${ ... } that closes at end (the index of its brace): where it starts."""
    depth = 0
    for i in range(end, -1, -1):
        if code[i] == "}":
            depth += 1
        elif code[i] == "{":
            depth -= 1
            if depth == 0:
                return i - 1
    raise SystemExit("a percentage in the report's script could not be read; nothing was written.")


def neutral(code, hold):
    """The drawing code with every number, percentage and date going through the runtime (R)."""
    a, b = code.index("const FD = "), code.index("return (v < 0 ? \"−\" : \"\") + fa(s); }") + len("return (v < 0 ? \"−\" : \"\") + fa(s); }")
    code = code[:a] + "const fa = R.fa, num = R.num;" + code[b:]
    if hold:      # the panel that lists the securities by name
        x = code.index('    ${m.names ? `<div class="panel" id="hold_')
        y = code.index('</table></div></div>` : ""}', x) + len('</table></div></div>` : ""}')
        code = code[:x] + code[y:]
        x = code.index("const MONTHS = [")
        y = code.index("/* charts */", x)
        code = code[:x] + code[y:]
    else:
        x = code.index("const MONTHS = [")
        code = code[:x] + code[code.index("];", x) + 2:]
        code = once(code, 'MONTHS[q.m - 1] + " " + fa(String(q.y).slice(2))', "R.month(q.y, q.m)", "the months")
    for old in ('.replace(/,/g, "٬")', '.replace(".", "٫")'):
        code = code.replace(old, "")
    # dates and years
    code = re.sub(r"fa\((\w+(?:\.\w+)?\[it\[0\]\.dataIndex\])\)", r"R.date(\1)", code)
    code = re.sub(r"fa\((m\.span\[[01]\])\)", r"R.date(\1)", code)
    code = re.sub(r"fa\(M\[0\]\.span\[0\]\.slice\(0, 4\)\)", "R.from(M[0].span[0])", code)
    code = re.sub(r"fa\(M\[0\]\.span\[1\](?:\.replace\([^)]*\))?\)", "R.date(M[0].span[1])", code)
    code = re.sub(r"fa\((dates\[i\]\.slice\(0, 4\)|q\.y|y\.y|y)\)", r"R.year(\1)", code)
    code = re.sub(r"\n\{ const made = .*?\n", "\n", code)
    # percentages: the sign's place belongs to the language
    code = code.replace('fa(Math.abs(v)) + "٪−"', "R.down(Math.abs(v))")
    code = code.replace('num(0.1, 1) + "٪"', "R.pct(num(0.1, 1))").replace('nb(Math.abs(v), 1) + "٪"', "R.pct(nb(Math.abs(v), 1))")
    code = code.replace('fa(v) + "٪"', "R.pct(fa(v))").replace('fa(v.toLocaleString("en-US")) + "٪"', 'R.pct(fa(v.toLocaleString("en-US")))')
    while (i := code.find("}٪")) >= 0:
        s = inner(code, i)
        lead = "−" if code[s - 1] == "−" else '${q.bench > 0 ? "+" : ""}' if code[:s].endswith('${q.bench > 0 ? "+" : ""}') else ""
        body = code[s + 2:i]
        arg = f'"−" + {body}' if lead == "−" else f'(q.bench > 0 ? "+" : "") + {body}' if lead else body
        code = code[:s - len(lead)] + "${R.pct(" + arg + ")}" + code[i + 2:]
    code = code.replace("rtl: true", "rtl: R.rtl").replace('textDirection: "rtl"', "textDirection: R.dir")
    # where the first year is only a few points long its label would run into the next one's (the longer labels outside Persian)
    code, n = re.subn(r"(function yearTicks\(dates\) \{.*?return function \(v, i\) \{)", lambda m: m[1] + " if (i === 0 && !R.rtl && dates.findIndex(d => d.slice(0, 4) !== dates[0].slice(0, 4)) < dates.length * .1) return \"\";", code, flags=re.S)
    if n != 1:
        raise SystemExit("the years under the charts were not found where expected; nothing was written.")
    # what watches the page is set up once, outside
    x = code.index("(document.fonts && document.fonts.ready")
    code = once(code[:x], "'Vazirmatn, Tahoma, sans-serif'", "R.font", "the charts' font")
    code += "return { go, stop: () => charts.splice(0).forEach(c => c.destroy()) };\n"
    return code


def split_html(html):
    """(kind, text): the words between tags, and the rest."""
    return re.split(r"(<[^>]*>)", html)


def split_code(code):
    """Literals of a script cut at tags, quotes, ${...} and line ends: only pieces with Persian in them matter."""
    return re.split(r"(\$\{|<[^<>\n`]*>|[\"'`{}\n])", code)


def swap(parts, words, missing):
    out = []
    for p in parts:
        if FA.search(p):
            if p.startswith("<"):       # an attribute (aria-label)
                p = re.sub(r'(aria-label=")([^"]*)(")', lambda m: m[1] + look(m[2], words, missing) + m[3], p)
            else:
                core = p.strip()
                new = look(core, words, missing)
                p = p.replace(core, new) if new else ""
        out.append(p)
    return "".join(out)


def look(core, words, missing):
    if core not in words:
        missing.setdefault(core, None)
        return core
    return words[core]


def clean(data):
    for m in data["models"]:
        m.pop("names", None)
        m.pop("_from1402", None)
    return data


def parts_of(text, hold):
    i = text.index("const DATA = ")
    data, n = json.JSONDecoder().raw_decode(text[i + 13:])
    body_a = text.index('<div class="page" dir="rtl" lang="fa">')
    body_b = text.index('<script src="https://cdn.jsdelivr.net')
    code = text[i + 13 + n:text.rindex("</script>")].lstrip(";").strip("\n")
    # spellings that lost their half-space on the way in, and the group's name as the site writes it
    for old, new in (("نووا", "نوا"), ("انبوهسازی", "انبوه‌سازی"), ("سرمایهگذاری", "سرمایه‌گذاری"), ("خردهفروشی", "خرده‌فروشی"), ("ماشینآلات", "ماشین‌آلات")):
        text = text.replace(old, new) if old == "نووا" else text
        data = json.loads(json.dumps(data, ensure_ascii=False).replace(old, new))
    body_a, body_b = text.index('<div class="page" dir="rtl" lang="fa">'), text.index('<script src="https://cdn.jsdelivr.net')
    i = text.index("const DATA = ")
    n = json.JSONDecoder().raw_decode(text[i + 13:])[1]
    code = text[i + 13 + n:text.rindex("</script>")].lstrip(";").strip("\n")
    head = text[:body_a]
    title = re.search(r"<title>(.*?)</title>", head)[1]
    page = text[body_a + len('<div class="page" dir="rtl" lang="fa">'):body_b].rstrip()
    page = page[:page.rindex("</div>")]
    return head, title, page, neutral(code, hold), clean(data)


def names_in(data, found):
    if isinstance(data, dict):
        for v in data.values():
            names_in(v, found)
    elif isinstance(data, list):
        for v in data:
            names_in(v, found)
    elif isinstance(data, str) and FA.search(data):
        found.setdefault(data, None)


CSS = """
/* the page reads in either direction; the language menu sits on the cover */
.page[dir=ltr]{direction:ltr;font-family:Inter,"Segoe UI",Arial,sans-serif;--display:Inter,"Segoe UI",Arial,sans-serif;--body:Inter,"Segoe UI",Arial,sans-serif;line-height:1.65}
.page[dir=ltr] *{text-align-last:auto}
.page[dir=ltr] :is(.ab-step p,.ab-edge p,.ab-call div,.ab-q2,.goal span,.row2 p,.panel p,.psub,.intro,.lead,.fund .mixkey,.foot p,.risk p,.mt p,.s p,.headline){text-align:start}
.page[dir=ltr] :is(.ynote,.ykh,.ykg .yc,.yc){direction:ltr}
.page[dir=ltr] .hold th{text-align:left}
.page[dir=ltr] .crow .bar i{transform-origin:left}
.page[dir=ltr] .cover h1{font-size:clamp(34px,5.4vw,64px);letter-spacing:-.02em;text-wrap:balance}
.page[dir=ltr] :is(.s h2,.big,.kpi .v,.bill .v){letter-spacing:-.015em}
.cover .wrap{position:relative}
#langbar{position:absolute;top:var(--bar-top,18px);right:max(16px,env(safe-area-inset-right,0px));margin:0}
#langbar .lp{--lp-bg:#131b2f;--lp-up:#1d2844;--lp-line:#33415f;--lp-ink:#eef2fb;--lp-dim:#a8b3cf;--lp-hi:#86a3ff;line-height:1.3}
.page[dir=rtl] #langbar{right:auto;left:max(16px,env(safe-area-inset-left,0px))}
.page[dir=rtl] .lp-menu{right:auto;left:0}
.page[dir=ltr] .ab-step + .ab-step::before{transform:rotate(135deg)}
@media print{#langbar{display:none}}
"""


def face(root, family, file, extra=""):
    b = base64.b64encode((root / "assets" / "fonts" / file).read_bytes()).decode("ascii")
    return f'@font-face{{font-family:"{family}";font-weight:100 900;font-display:swap;src:url(data:font/woff2;base64,{b}) format("woff2");{extra}}}\n'


EXT = "unicode-range:U+0100-02BA,U+02BD-02C5,U+02C7-02CC,U+02CE-02D7,U+02DD-02FF,U+0304,U+0308,U+0329,U+1D00-1DBF,U+1E00-1E9F,U+1EF2-1EFF,U+2020,U+20A0-20AB,U+20AD-20C0,U+2113,U+2C60-2C7F,U+A720-A7FF"
LATIN = "unicode-range:U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+0304,U+0308,U+0329,U+2000-206F,U+20AC,U+2122,U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD"
SUBTITLE = re.compile(r' ?<span class="en" dir="ltr">\([^)]*\)</span>')     # the English name after a Persian one


def report(text, css, menu, js, root):
    """One of the two reports, as the simulator wrote it, made into the five-language page the site serves."""
    parts = root / "tools" / "report_i18n"
    table = json.loads((parts / "tsetmc.json").read_text(encoding="utf-8"))
    hold = "names" in text and "hold_${m.code}" in text
    head, title, page, code, data = parts_of(text, hold)
    head = re.sub(r"<title>.*?</title>", "", head)
    head = re.sub(r'<link [^>]*fonts\.g[^>]*>\s*', "", head).strip()
    if "http" in re.sub(r"http://www\.w3\.org", "", head):
        raise SystemExit("the report's head still asks another server for something; nothing was written.")
    head = head.replace('font-family="Vazirmatn"', "")
    found = {}
    names_in(data, found)
    pages, draw, titles, names, missing = {"fa": page}, {"fa": code}, {"fa": title}, {}, {}
    for lang in LANGS:
        words = {k: v[lang] for k, v in table.items()}
        titles[lang] = look(title, words, missing)
        pages[lang] = swap(split_html(page), words, missing)
        draw[lang] = swap(split_code(SUBTITLE.sub("", code)), words, missing)
        names[lang] = {k: look(k, words, missing) for k in found}
        if not missing and (left := FA.search(pages[lang] + draw[lang] + titles[lang])):
            raise SystemExit(f"{lang}: Persian left in the page near {(pages[lang] + draw[lang])[left.start() - 60:left.start() + 60]!r}")
    if missing:
        raise SystemExit("not translated in tools/report_i18n/tsetmc.json:\n  " + "\n  ".join(missing))
    order = ("fa",) + LANGS
    fonts = face(root, "Vazirmatn", "vazirmatn-var.woff2") + face(root, "Inter", "inter-latin-ext-var.woff2", EXT) + face(root, "Inter", "inter-latin-var.woff2", LATIN)
    chart = (parts / "chart.umd.js").read_text(encoding="utf-8").replace("//# sourceMappingURL=chart.umd.js.map", "").strip()
    script = "\n".join([
        "const DATA = " + js(data) + ";",
        "const TITLES = " + js(titles) + ";", "const NAMES = " + js(names) + ";", "const PAGES = " + js(pages) + ";",
        "const DRAW = {\n" + ",\n".join(f"{lang}(DATA, R) {{\n{draw[lang]}}}" for lang in order) + "};",
        menu, (parts / "tse_runtime.js").read_text(encoding="utf-8")])
    return ("<!doctype html>\n<html lang=\"en\">\n<head>\n" + head + f"\n<title>{titles['en']}</title>\n<style>\n" + fonts + css + CSS + "</style>\n</head>\n<body>\n"
            + '<div id="langbar"></div>\n<div class="page" id="page"></div>\n<script>' + chart + "</script>\n<script>\n" + script + "</script>\n</body>\n</html>\n")
