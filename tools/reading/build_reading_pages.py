"""Build reading-list.html and resources.html for the tutorial site.

    python3 tools/reading/build_reading_pages.py                 # rebuild from the saved data
    python3 tools/reading/build_reading_pages.py --deck DECK.pptx  # re-read the References slides first

Inputs (all in tools/reading/ unless noted):
  deck_refs.json   reference entries of the deck's "References (n/N)" slides (written by --deck)
  curation.json    part and topic of every reference, and the citations on the Part 6 slides
  resources.json   the resource sheet
  assets/sports_video_papers_2017-2026.csv   the 409-paper survey (copy of paper_trends/papers.csv, 2017 on)
Run from anywhere; paths are relative to the website folder.
"""
import argparse, collections, csv, html, json, posixpath, re, sys, zipfile
from pathlib import Path

SITE = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
UPDATED = "12 December 2026"
CREDIT = re.compile(r"^(Video|Videos|Photo|Image)s?:")
E = lambda s: html.escape(s or "", quote=True)


# ── deck ────────────────────────────────────────────────────────────────────────────────────────────
def read_deck(path):
    """Reference entries of the References slides, and every bracketed citation on the other slides."""
    z = zipfile.ZipFile(path)
    pres = z.read("ppt/presentation.xml").decode()
    rels = z.read("ppt/_rels/presentation.xml.rels").decode()
    rid2t = {}
    for m in re.finditer(r"<Relationship ([^>]*)/>", rels):
        a = dict(re.findall(r'(\w+)="([^"]*)"', m.group(1)))
        rid2t[a["Id"]] = a["Target"]
    refs, cites = [], []
    for n, rid in enumerate(re.findall(r'<p:sldId [^>]*r:id="(rId\d+)"', pres), 1):
        xml = z.read(posixpath.normpath(posixpath.join("ppt", rid2t[rid]))).decode()
        paras = [[html.unescape(t) for t in re.findall(r"<a:t>([^<]*)</a:t>", p)]
                 for p in re.findall(r"<a:p>(.*?)</a:p>", xml, re.S)]
        first = next(("".join(p).strip() for p in paras if "".join(p).strip()), "")
        if first.startswith("References ("):
            for p in paras:
                if len(p) >= 2 and p[0].lstrip().startswith("["):
                    m = re.match(r"\s*\[(.*?)\]", p[0])
                    if not m:
                        continue
                    url = p[-1].strip() if p[-1].strip().startswith("http") else None
                    title = "".join(p[1:-1] if url else p[1:]).strip()
                    refs.append({"key": m.group(1).strip(), "title": title, "url": url, "ref_slide": n})
        else:
            text = " ¶ ".join("".join(p) for p in paras)
            for m in re.finditer(r"\[([^\[\]¶]{3,120})\]", text):
                cites.append({"slide": n, "key": re.sub(r"\s+", " ", m.group(1)).strip()})
    return refs, cites


def norm_key(k):
    """Compare citation keys loosely: 'Ren+, NIPS2015' == 'Ren+, NeurIPS2015', 'Kerbl+, TOG/SIGGRAPH2023' == 'Kerbl+, TOG2023'."""
    k = re.sub(r"[\s ,.]+", "", k).lower()
    return k.replace("neruips", "neurips").replace("nips", "neurips").replace("neurneurips", "neurips").replace("tog/siggraph", "tog")


# ── formatting ──────────────────────────────────────────────────────────────────────────────────────
def fmt_cite(key):
    """'Jiang+, ECCV2024' -> 'Jiang et al., ECCV 2024'."""
    key = key.replace("CVSports", "CVsports")
    if key.startswith("Data: "):
        key = key[6:]
    who, _, venue = key.partition(",")
    who = re.sub(r"\s*&\s*", " & ", who.replace("+", " et al.")).strip()
    venue = re.sub(r"([A-Za-z\)])(\d{4})\b", r"\1 \2", venue.strip())
    venue = re.sub(r",\s*(\d{4})\b", r" \1", venue)          # 'IJCV, 2008' -> 'IJCV 2008'; other commas stay
    return f"{who}, {venue}" if venue else who


SRC = [("arxiv.org", "arXiv"), ("doi.org", "DOI"), ("github.com", "GitHub"), ("openaccess.thecvf.com", "CVF"),
       ("huggingface.co", "Hugging Face"), ("link.springer.com", "Springer"), ("ojs.aaai.org", "AAAI"),
       ("nature.com", "Nature")]


def src_label(url):
    if not url:
        return ""
    host = url.split("/")[2]
    return next((lab for dom, lab in SRC if host.endswith(dom)), "PDF" if url.lower().endswith(".pdf") else "Page")


def words(s):
    return " " + re.sub(r"[^a-z0-9]+", " ", (s or "").lower()).strip() + " "


def ext(url):
    return ' target="_blank" rel="noopener"' if url.startswith("http") else ""


# ── reading list ────────────────────────────────────────────────────────────────────────────────────
def build_cited(refs, cur):
    """Return {part: {"topics": [(topic, [entry])], "other": [entry]}} and warnings."""
    rules, warn = cur["refs"], []

    def rule_for(r):
        for k, v in rules.items():
            key, _, words_ = k.partition(" | ")
            if key == r["key"] and (not words_ or words_ in r["title"]):
                return v
        return None

    parts = {p: {"topics": collections.OrderedDict((t, []) for t in cur["parts"][p]["topics"]), "other": []}
             for p in cur["parts"]}
    by_key, last_part = {}, "1"
    for r in refs:
        by_key.setdefault(norm_key(r["key"]), r)
        if CREDIT.match(r["key"]):
            continue
        v = rule_for(r)
        if v is None:
            warn.append(f"not in curation.json, put under Part {last_part}: [{r['key']}] {r['title'][:60]}")
            v = {"part": last_part, "topic": "More", "kind": "paper"}
        if v.get("skip"):
            continue
        p = str(v["part"])
        last_part = p
        e = {"cite": fmt_cite(r["key"]), "title": v.get("title") or r["title"], "label": "",
             "url": v["url"] if "url" in v else r["url"], "nolink": v.get("nolink")}   # curation may drop a dead link
        if v.get("kind") == "other":
            parts[p]["other"].append(e)
        else:
            parts[p]["topics"].setdefault(v.get("topic", ""), []).append(e)
    # Part 6: the sections of Toru Tamaki's talk first, then the backup-slide topic built above
    p6 = collections.OrderedDict()
    seen = set()
    for sec in cur["part6"]:
        items = []
        for it in sec["items"]:
            if "ref" in it:
                r = by_key.get(norm_key(it["ref"]))
                if r is None:
                    warn.append(f"Part 6 cites [{it['ref']}] but the References slides do not have it")
                    continue
                e = {"cite": fmt_cite(r["key"]), "title": r["title"], "url": r["url"], "label": it["label"]}
            else:
                e = {"cite": it["cite"], "title": it["title"], "url": it["url"], "label": it["label"]}
            ident = e["url"] or e["cite"]
            if ident in seen:
                continue
            seen.add(ident)
            items.append(e)
        p6[sec["section"]] = items
    for t, items in parts["6"]["topics"].items():
        p6[t] = [e for e in items if (e["url"] or e["cite"]) not in seen]
    parts["6"]["topics"] = p6
    return parts, warn


def entry_html(e):
    title = e["title"]
    lab = e.get("label") or ""
    show_lab = lab and words(lab) not in words(title)
    inner = (f"<b>{E(lab)}</b>" + (f": {E(title)}" if title else "")) if show_lab else E(title or lab)
    head = f'<a class="t" href="{E(e["url"])}"{ext(e["url"])}>{inner}</a>' if e["url"] else f'<span class="t">{inner}</span>'
    tag = (f'<span class="src">{src_label(e["url"])}</span>' if e["url"]
           else f'<span class="src none">{E(e.get("nolink") or "link to come")}</span>')
    return f'<li>{head}<span class="c">{E(e["cite"])}</span>{tag}</li>'


PART_SHORT = {"1": "Introduction", "2": "Perception", "3": "Events", "4": "Language", "5": "Tactics",
              "6": "General → Sports", "7": "Open challenges"}
PART_NOTE = {"6": "Grouped as in Toru Tamaki's talk (past, now, future), then the general methods in the backup slides."}


def reading_page(parts, cur, survey):
    n_cited = len({(e["url"] or e["cite"] + e["title"]) for p in parts.values() for items in p["topics"].values() for e in items})
    blocks = []
    for p, info in cur["parts"].items():
        topics = [(t, items) for t, items in parts[p]["topics"].items() if items]
        n = sum(len(items) for _, items in topics)
        tb = []
        for t, items in topics:
            h = f"<h4>{E(t)}</h4>" if t else ""
            tb.append(f'<div class="topic">{h}<ol class="refs">' + "".join(entry_html(e) for e in items) + "</ol></div>")
        other = parts[p]["other"]
        also = ""
        if other:
            also = (f'<details class="also"><summary>Also cited: rules, industry, news, models and data ({len(other)})</summary>'
                    '<ul class="refs">' + "".join(entry_html(e) for e in other) + "</ul></details>")
        note = f'<p class="part-note">{E(PART_NOTE[p])}</p>' if p in PART_NOTE else ""
        survey_note = ""
        if p == "1":
            survey_note = ('<p class="part-note">Part 1 also draws on the <a href="#survey">survey of 409 sports-video papers</a> '
                           'below.</p>')
        blocks.append(f'''
<article class="part" id="part-{p}">
  <div class="part-head"><span class="pnum">Part {p}</span><h3>{E(info["title"])}</h3><span class="pcount">{n} papers</span></div>
  {note}{survey_note}
  <div class="topics{' one' if len(topics) == 1 else ''}">{"".join(tb)}</div>
  {also}
</article>''')
    chips = "".join(f'<a class="chip" href="#part-{p}"><b>{p}</b> {E(PART_SHORT[p])}</a>' for p in cur["parts"])
    body = f'''
<header class="page-head">
  <div class="kicker">ACCV 2026 Tutorial &middot; Materials</div>
  <h1>Reading List</h1>
  <p class="lead">The papers cited in the tutorial, part by part, and the survey of sports-video papers behind the
  trend slides of Part&nbsp;1.</p>
  <div class="stats"><span><b>{n_cited}</b> papers cited</span><span><b>7</b> parts</span><span><b>{len(survey)}</b> papers in the survey</span></div>
  <div class="head-links">
    <a class="pill primary" href="#cited">Cited in the tutorial &darr;</a>
    <a class="pill" href="#survey">Survey, 2017&ndash;2026 &darr;</a>
    <a class="pill" href="resources.html">Resource sheet &rarr;</a>
  </div>
</header>

<section id="cited">
  <h2>Cited in the tutorial</h2>
  <p class="intro">Grouped by the part of the tutorial that cites each paper, then by topic; within a topic, in the order the
  slides use them. A paper cited in more than one part appears under each. Taken from the slide deck on {UPDATED}.</p>
  <nav class="chips" aria-label="Parts">{chips}</nav>
  {"".join(blocks)}
</section>
{survey_html(survey)}'''
    return page("Reading List", "reading-list.html",
                "Papers cited in the ACCV 2026 tutorial on sports video understanding, by part and topic, and a survey of 409 sports-video papers (2017-2026).",
                body, script=SURVEY_JS)


# ── survey ──────────────────────────────────────────────────────────────────────────────────────────
STAGES = [("perception", "Perception"), ("events", "Events"), ("language", "Language"), ("tactics", "Tactics"), ("other", "Other")]
GROUPS = [("Main", "Main conferences"), ("CVsports", "CVsports"), ("MMSports", "MMSports"), ("CV4WS", "CV4WS")]


def load_survey(path):
    rows = [r for r in csv.DictReader(open(path, encoding="utf-8")) if int(r["year"]) >= 2017]
    order = {g: i for i, (g, _) in enumerate(GROUPS)}
    rows.sort(key=lambda r: (-int(r["year"]), order.get(r["group"], 9), r["venue"], r["title"].lower()))
    return rows


def survey_html(rows):
    by_year = collections.OrderedDict()
    for r in rows:
        by_year.setdefault(r["year"], []).append(r)
    stage_name = dict(STAGES)
    years = []
    for y, items in by_year.items():
        lis = []
        for r in items:
            kinds = [k.strip() for k in r["kinds"].split(";") if k.strip()]
            meta = [E(r["venue"]), stage_name.get(r["stage"], r["stage"].title())]
            if r["sports"]:
                meta.append(E(", ".join(s for s in r["sports"].split(";") if s)))
            meta += [E(k.replace("dataset / benchmark", "dataset or benchmark")) for k in kinds]
            ds = "1" if any("dataset" in k for k in kinds) else "0"
            lis.append(f'<li data-g="{E(r["group"])}" data-s="{E(r["stage"])}" data-d="{ds}">'
                       f'<a href="{E(r["url"])}" target="_blank" rel="noopener">{E(r["title"])}</a>'
                       f'<span class="m">{" &middot; ".join(meta)}</span></li>')
        years.append(f'<div class="year" data-y="{y}"><h3>{y} <span class="n">{len(items)}</span></h3>'
                     f'<ol class="survey">{"".join(lis)}</ol></div>')
    groups = "".join(f'<option value="{g}">{E(n)}</option>' for g, n in GROUPS)
    stages = "".join(f'<option value="{s}">{n}</option>' for s, n in STAGES)
    yopts = "".join(f'<option value="{y}">{y}</option>' for y in by_year)
    return f'''
<section id="survey">
  <h2>Survey: sports video papers, 2017&ndash;2026</h2>
  <p class="intro">Every paper of the CVsports (CVPR) and MMSports (ACM MM) workshops and the CV4WS (WACV) workshop, and the sports
  papers of CVPR, ICCV, ECCV, WACV and ACCV, from 2017 to 2026 (2026 as of 1 November): {len(rows)} papers. Each paper is labeled from
  its title with the most downstream stage of the tutorial it reaches (perception, events, language, tactics), its sport and whether
  it releases a dataset or benchmark. Collected from CVF Open Access, ECVA, Crossref and Semantic Scholar; main-conference counts are
  a lower bound.</p>
  <div class="filters" role="search">
    <input type="search" id="f-q" placeholder="Search titles" aria-label="Search titles">
    <select id="f-g" aria-label="Venue"><option value="">All venues</option>{groups}</select>
    <select id="f-s" aria-label="Stage"><option value="">All stages</option>{stages}</select>
    <select id="f-y" aria-label="Year"><option value="">All years</option>{yopts}</select>
    <label class="chk"><input type="checkbox" id="f-d"> Datasets and benchmarks only</label>
    <span class="count" id="f-n" aria-live="polite">{len(rows)} papers</span>
    <a class="dl" href="assets/sports_video_papers_2017-2026.csv" download>Download CSV</a>
  </div>
  <div class="years">{"".join(years)}</div>
</section>'''


SURVEY_JS = r"""
(function () {
  var q = document.getElementById('f-q'), g = document.getElementById('f-g'), s = document.getElementById('f-s'),
      y = document.getElementById('f-y'), d = document.getElementById('f-d'), n = document.getElementById('f-n');
  if (!q) return;
  var items = Array.prototype.slice.call(document.querySelectorAll('ol.survey li'));
  items.forEach(function (li) { li._t = li.textContent.toLowerCase(); });
  function run() {
    var words = q.value.toLowerCase().split(/\s+/).filter(Boolean), total = 0;
    document.querySelectorAll('#survey .year').forEach(function (box) {
      var shown = 0, yearOk = !y.value || box.getAttribute('data-y') === y.value;
      box.querySelectorAll('li').forEach(function (li) {
        var ok = yearOk && (!g.value || li.getAttribute('data-g') === g.value)
              && (!s.value || li.getAttribute('data-s') === s.value)
              && (!d.checked || li.getAttribute('data-d') === '1')
              && words.every(function (w) { return li._t.indexOf(w) >= 0; });
        li.hidden = !ok; if (ok) shown++;
      });
      box.hidden = shown === 0;
      box.querySelector('.n').textContent = shown;
      total += shown;
    });
    n.textContent = total + (total === 1 ? ' paper' : ' papers');
  }
  [q, g, s, y, d].forEach(function (el) { el.addEventListener('input', run); el.addEventListener('change', run); });
})();
"""


# ── resource sheet ──────────────────────────────────────────────────────────────────────────────────
def resources_page(res):
    chips, secs, n_total = [], [], 0
    for sec in res["sections"]:
        n = sum(len(g["items"]) for g in sec["groups"])
        n_total += n
        chips.append(f'<a class="chip" href="#{sec["id"]}">{E(sec["title"])} <b>{n}</b></a>')
        gs = []
        for grp in sec["groups"]:
            h = f'<h3>{E(grp["title"])}</h3>' if grp["title"] else ""
            if grp.get("compact"):
                rows = "".join(
                    f'<li><span class="nm">{E(it["name"])}</span><span class="what">{E(it["sport"])}</span>'
                    f'<span class="lks">{" ".join(link_html(l) for l in it["links"])}</span></li>' for it in grp["items"])
                gs.append(f'{h}<ul class="compact">{rows}</ul>')
            else:
                cards = "".join(
                    f'<div class="rc"><div class="rc-head"><strong>{E(it["name"])}</strong>'
                    f'<span class="sport">{E(it["sport"])}</span></div>'
                    + (f'<p>{E(it["desc"])}</p>' if it["desc"] else "")
                    + f'<div class="rc-links">{" ".join(link_html(l) for l in it["links"])}</div></div>'
                    for it in grp["items"])
                gs.append(f'{h}<div class="rc-grid">{cards}</div>')
        intro = f'<p class="intro">{E(sec["intro"])}</p>' if sec["intro"] else ""
        secs.append(f'<section id="{sec["id"]}"><h2>{E(sec["title"])}</h2>{intro}{"".join(gs)}</section>')
    body = f'''
<header class="page-head">
  <div class="kicker">ACCV 2026 Tutorial &middot; Materials</div>
  <h1>Resource Sheet</h1>
  <p class="lead">Datasets, benchmarks, code and simulators for sports video understanding, as used in the tutorial.
  Every link was checked on {UPDATED}.</p>
  <div class="stats"><span><b>{n_total}</b> resources</span></div>
  <nav class="chips light" aria-label="Sections">{"".join(chips)}</nav>
  <div class="head-links">
    <a class="pill" href="reading-list.html">&larr; Reading list</a>
  </div>
</header>
{"".join(secs)}'''
    return page("Resource Sheet", "resources.html",
                "Datasets, benchmarks, code and simulators for sports video understanding, from the ACCV 2026 tutorial.", body)


def link_html(l):
    label, url = l
    cls = "lk gh" if "github.com" in url else "lk"
    return f'<a class="{cls}" href="{E(url)}"{ext(url)}>{E(label)}</a>'


# ── page shell ──────────────────────────────────────────────────────────────────────────────────────
def page(title, fname, desc, body, script=""):
    nav = [("index.html", "Home"), ("index.html#slides", "Slides"), ("index.html#schedule", "Schedule"),
           ("reading-list.html", "Reading list"), ("resources.html", "Resources")]
    links = "".join(f'<a href="{h}"' + (' aria-current="page"' if h == fname else "") + f">{t}</a>" for h, t in nav)
    js = f"<script>{script}</script>" if script else ""
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{E(title)} &mdash; ACCV 2026 Tutorial: From Perception to Reasoning</title>
  <meta name="description" content="{E(desc)}" />
  <link rel="icon" href="data:image/svg+xml,<svg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 100 100%22><text y=%22.9em%22 font-size=%2290%22>🏸</text></svg>">
  <link rel="stylesheet" href="assets/materials.css">
</head>
<body>
<!-- Generated by tools/reading/build_reading_pages.py; edit the data in tools/reading/, then rebuild. -->
<nav class="top">{links}</nav>
{body}
<footer>
  ACCV 2026 Tutorial &middot; From Perception to Reasoning: Learning Video Understanding Through Sports<br>
  December 15, 2026 &middot; Osaka International Convention Center &middot; <a href="index.html">Tutorial page</a><br>
  <span style="opacity:0.75">Compiled by the organizers from the tutorial slides; updated {UPDATED}.</span>
</footer>
{js}
</body>
</html>
'''


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--deck", help="slide deck (.pptx) to re-read the References slides from")
    a = ap.parse_args()
    if a.deck:
        refs, cites = read_deck(a.deck)
        json.dump({"deck": Path(a.deck).name, "refs": refs, "cites": cites},
                  open(HERE / "deck_refs.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"read {len(refs)} references and {len(cites)} citations from {Path(a.deck).name}")
    deck = json.load(open(HERE / "deck_refs.json", encoding="utf-8"))
    cur = json.load(open(HERE / "curation.json", encoding="utf-8"))
    res = json.load(open(HERE / "resources.json", encoding="utf-8"))
    survey = load_survey(SITE / "assets" / "sports_video_papers_2017-2026.csv")

    parts, warn = build_cited(deck["refs"], cur)
    # citations on the slides that neither the References slides nor the Part 6 list cover
    known = {norm_key(r["key"]) for r in deck["refs"]}
    known |= {norm_key(it["ref"]) for s in cur["part6"] for it in s["items"] if "ref" in it}
    p6 = {norm_key(it["key"]) for s in cur["part6"] for it in s["items"] if "key" in it}
    loose = sorted({c["key"] for c in deck["cites"]
                    if not CREDIT.match(c["key"]) and not c["key"].startswith("Data:")
                    and norm_key(c["key"]) not in known and norm_key(c["key"]) not in p6
                    and "paper trends" not in c["key"] and not re.search(r"\bv\b|from the", c["key"])})
    for k in loose:
        warn.append(f"cited on a slide but listed nowhere: [{k}]")
    (SITE / "reading-list.html").write_text(reading_page(parts, cur, survey), encoding="utf-8")
    (SITE / "resources.html").write_text(resources_page(res), encoding="utf-8")
    n = sum(len(v) for p in parts.values() for v in p["topics"].values())
    print(f"reading-list.html: {n} entries in 7 parts, {len(survey)} survey papers | resources.html written")
    for w in warn:
        print("  warning:", w)


if __name__ == "__main__":
    main()
