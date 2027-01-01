#!/usr/bin/env python3
"""Build the website from data/ into _site/. Standard library only.

  build_site.py [--out DIR] [--data DIR]
"""
import argparse
import html
import pathlib
import shutil
import urllib.parse

import graph

ROOT = pathlib.Path(__file__).resolve().parent
REPO = "https://github.com/NeanderthalMan/on-what-evidence"
BASIS = {"title": "Title only", "abstract": "Abstract only",
         "editor": "Journal's summary only", "full": "Full text"}
TAGLINE = "Who claimed what, and why they thought so."


def esc(x):
    return html.escape(str(x), quote=True)


def plural(n, one, many=None):
    return f"{n} {one if n == 1 else many or one + 's'}"


def person(name):
    parts = name.replace(".", " ").split()
    return (parts[-1].casefold(), parts[0][0].casefold()) if parts else None


def issue(template, title, **fields):
    q = urllib.parse.urlencode({"template": template, "title": title, **fields})
    return esc(f"{REPO}/issues/new?{q}")


class Site:
    def __init__(self, g):
        self.g = g
        self.sources = {s["id"]: s for s in g["sources"]}
        self.evidence = {e["id"]: e for e in g["evidence"]}
        self.props = {p["id"]: p for p in g["propositions"]}
        self.claims = {c["id"]: c for c in g["claims"]}
        # Same authors and year: 2026a, 2026b, as in a reference list.
        groups = {}
        for s in g["sources"]:
            groups.setdefault((s["authors"], s["year"]), []).append(s["id"])
        self.suffix = {sid: "abcdefgh"[i] if len(ids) > 1 else ""
                       for ids in groups.values() for i, sid in enumerate(ids)}

    def name(self, pid):
        return self.props[pid].get("name", self.props[pid]["text"])

    def home(self, claim):
        """The proposition page a claim is printed on."""
        target = claim["target"]
        if target in self.props:
            return target
        return self.evidence[target]["bears_on"][0]

    def cite(self, sid):
        s = self.sources[sid]
        return f"{esc(s['authors'])} {s['year']}{self.suffix[sid]}"

    def claim_link(self, cid, up=""):
        c = self.claims[cid]
        return f'<a href="{up}p/{self.home(c)}.html#{cid}">{self.cite(c["source"])}</a>'

    def shared(self, sid):
        """Other sources on the same subject with an author in common."""
        mine = {person(n): n for n in self.sources[sid].get("people", [])}
        homes = {self.home(c) for c in self.g["claims"] if c["source"] == sid}
        out = []
        for other, s in self.sources.items():
            theirs = {self.home(c) for c in self.g["claims"] if c["source"] == other}
            both = [mine[k] for k in mine if k in {person(n) for n in s.get("people", [])}]
            if other != sid and both and homes & theirs:
                out.append((other, both))
        return out

    def page(self, title, body, up="", here="", hero=""):
        nav = "".join(
            f'<a href="{up}{href}"{" aria-current=page" if href == here else ""}>{label}</a>'
            for href, label in (("index.html", "Topics"), ("sources.html", "Sources"),
                                ("method.html", "How it works"), ("help.html", "Take part")))
        return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{TAGLINE}">
<link rel="stylesheet" href="{up}style.css"></head><body>
<header><nav aria-label="Main"><a class="brand" href="{up}index.html">On What Evidence</a>{nav}</nav></header>
{hero}<main>{body}</main>
<footer><p>An open, unfinished project. Entries were drafted by an AI model, and each one says whether a person has checked it. Read the source before relying on one. <a href="{REPO}">Data and code</a></p></footer>
</body></html>
"""

    def published(self, topic):
        """For a topic without ages: each claim at its year of publication."""
        def pos(year):
            return 100 * (year - topic["oldest"]) / (topic["youngest"] - topic["oldest"])

        rows = ""
        for p in self.members(topic):
            claims = sorted((c for c in self.g["claims"] if c["target"] == p["id"]),
                            key=lambda c: self.sources[c["source"]]["year"])
            marks, seen = "", {}
            for c in claims:
                year = self.sources[c["source"]]["year"]
                nth = seen[year, c["stance"]] = seen.get((year, c["stance"]), -1) + 1
                hollow = " hollow" if c.get("evidence_needed") else ""
                marks += (f'<i class="dot {c["stance"]}{hollow}" style="left:calc({pos(year):.1f}% + {nth * 15 + 6}px)" '
                          f'title="{self.cite(c["source"])} {c["stance"]}"></i>')
            n = {s: sum(c["stance"] == s for c in claims) for s in graph.STANCES}
            rows += (f'<li><a href="p/{p["id"]}.html">{esc(self.name(p["id"]))}</a>'
                     f'<span>{plural(n["supports"], "claim")} for, {n["disputes"]} against</span>'
                     f'<div class="track">{marks}</div></li>')
        ticks = "".join(f'<span style="left:{pos(y):.1f}%">{y}</span>' for y in topic["ticks"])
        mark = topic["marker"]
        return (f'<div class="time" style="--mark:{pos(mark["year"]):.1f}%"><ol>{rows}</ol>'
                f'<div class="axis">{ticks}<strong class="start" style="left:{pos(mark["year"]):.1f}%">{esc(mark["name"])}, {mark["year"]}</strong></div></div>'
                '<p class="key"><i class="dot supports"></i>claim for, by year published '
                '<i class="dot disputes"></i>claim against '
                '<i class="dot hollow supports"></i><i class="dot hollow disputes"></i>known only from a summary</p>')

    def timeline(self, topic):
        if topic.get("scale") == "published":
            return self.published(topic)

        def pos(years):
            return 100 * (topic["oldest"] - years) / (topic["oldest"] - topic["youngest"])

        def bar(age, cls, label):
            left, width = pos(age["from"]), pos(age["to"]) - pos(age["from"])
            return f'<i class="{cls}" style="left:{left:.1f}%;width:max({width:.1f}%,10px)" title="{esc(label)}"></i>'

        def years(age):
            a, b = age["from"], age["to"]
            return f"about {a:,}" if a == b else f"{a:,}–{b:,}"

        rows = ""
        aged = [p for p in self.members(topic) if p.get("age")]
        for p in sorted(aged, key=lambda p: -p["age"]["from"]):
            solid = graph.lines(self.g, p["id"], "supports")
            marks = bar(p["age"], "claimed" if solid else "claimed hollow", years(p["age"]))
            note = f"{years(p['age'])} years ago"
            if p["age"].get("note"):
                note += f" ({esc(p['age']['note'])})"
            if p.get("rival_age"):
                marks += bar(p["rival_age"], "rival", years(p["rival_age"]))
                note += f"; <b>disputed: {years(p['rival_age'])}</b>"
            rows += (f'<li><a href="p/{p["id"]}.html">{esc(self.name(p["id"]))}</a>'
                     f'<span>{note}</span><div class="track">{marks}</div></li>')
        ticks = "".join(f'<span style="left:{pos(y):.1f}%">{y:,}</span>'
                        for y in topic["ticks"])
        mark = topic["marker"]
        return (f'<div class="time" style="--mark:{pos(mark["year"]):.1f}%"><ol>{rows}</ol>'
                f'<div class="axis">{ticks}<strong style="left:{pos(mark["year"]):.1f}%">{esc(mark["name"])}, {mark["year"]:,}</strong></div></div>'
                '<p class="key"><i class="claimed"></i>claimed age, evidence entered '
                '<i class="claimed hollow"></i>claimed age, summary only '
                '<i class="rival"></i>rival age</p>')

    def side(self, pid, stance, up=""):
        found = graph.lines(self.g, pid, stance)
        aims = graph.targets(self.g, pid, stance)
        waiting = sorted({(self.sources[c["source"]]["year"], self.claim_link(c["id"], up))
                          for c in graph.pending(self.g)
                          if c["target"] in aims and c["stance"] == stance})
        also = ("<p>Also argued, but not counted because we have only the summary: "
                + ", ".join(link for _, link in waiting) + ".</p>") if waiting else ""
        if not found:
            return also or "<p>None entered yet.</p>"
        out = ""
        for ids in found.values():
            e = self.evidence[ids[0]]
            home = e["bears_on"][0]
            title = esc(self.name(home)) if home != pid else esc(e["site"])
            if home != pid:
                title = f'<a href="{up}p/{home}.html">{title}</a>'
            hit = {c["source"] for i in ids for c in graph.disputes(self.g, i)}
            if home != pid:
                hit |= {c["source"] for c in self.g["claims"]
                        if c["target"] == home and c["stance"] == "disputes"}
            tail = f" <strong>Disputed</strong> by {', '.join(sorted(map(self.cite, hit)))}." if hit else ""
            out += f"<li><b>{title}</b> {plural(len(ids), 'piece')} of evidence.{tail}</li>"
        return f"<ul class=lines>{out}</ul>{also}"

    def question(self, q, up=""):
        links = ", ".join(self.claim_link(c, up) for c in q["claims"])
        ask = issue("discuss.yml", q["title"], about=q["id"])
        return (f'<article id="{q["id"]}"><h3>{esc(q["title"])}</h3><p>{esc(q["text"])}</p>'
                f'<p class="meta">See {links}. <a href="{ask}">Answer this</a></p></article>')

    def members(self, topic):
        return [p for p in self.g["propositions"] if p["topic"] == topic["id"]]

    def index(self):
        """The home page: every topic, with its timeline."""
        cards = ""
        for t in self.g["topics"]:
            ids = {p["id"] for p in self.members(t)}
            claims = sum(self.home(c) in ids for c in self.g["claims"])
            asks = sum(q["about"] in ids for q in self.g["questions"])
            cards += (f'<div class="topic"><h2><a href="{t["id"]}.html">{esc(t["title"])}</a></h2>'
                      f'<p>{plural(claims, "claim")}, {plural(asks, "open question")}</p>{self.timeline(t)}</div>')
        hero = f"""<section class="hero"><div><h1>Who claimed what, and why did they think so?</h1>
<p>Settled stories often rest on a few sites, a few experiments and a few papers. This site traces each claim to its source, so anyone can see what holds it up and challenge it.</p></div>{cards}</section>"""
        body = f"""<section><h2>What you can do here</h2><div class="cards">
<article><h3>Follow a claim</h3><p>Every entry has a quote and a source, plus the evidence behind it where we have the full paper. <a href="method.html">How it works</a></p></article>
<article><h3>Challenge one</h3><p>If a reading is wrong or a later paper changes the picture, say so and bring a source. <a href="help.html">Take part</a></p></article>
<article><h3>Suggest a topic</h3><p>Good topics have published evidence on more than one side. <a href="{issue('topic.yml', 'Topic: ')}">Suggest the next</a></p></article></div></section>"""
        return self.page("On What Evidence", body, here="index.html", hero=hero)

    def topic(self, t):
        main = t["main"]
        n_for = len(graph.lines(self.g, main, "supports"))
        n_against = len(graph.lines(self.g, main, "disputes"))
        ids = {p["id"] for p in self.members(t)}
        mine = [c for c in self.g["claims"] if self.home(c) in ids]
        todo = [c for c in graph.pending(self.g) if c in mine]
        asks = [q for q in self.g["questions"] if q["about"] in ids]
        hero = f"""<section class="hero"><div><h1>{esc(t["title"])}</h1>
<p>{esc(t["text"])}</p></div>
{self.timeline(t)}</section>"""
        others = "" if t.get("scale") == "published" else "".join(f'<li><a href="p/{p["id"]}.html">{esc(self.name(p["id"]))}</a></li>'
                         for p in self.members(t) if not p.get("age") and p["id"] != main)
        body = f"""<section><h2>Where the evidence stands</h2>
<p>This counts independent lines of evidence entered so far, not how strong they are. Results from one site, or from one team’s experiments, count once.</p>
<div class="two"><div class="for"><h3><span>{n_for}</span> for: {esc(self.name(main))}</h3>{self.side(main, "supports")}</div>
<div class="against"><h3><span>{n_against}</span> against</h3>{self.side(main, "disputes")}</div></div>
<p><a href="p/{main}.html">See every claim on this question</a></p></section>
<section><h2>Open questions</h2><p>Weak points found while entering the papers. Specialists may already have answers to some of them.</p>
<div class="cards">{"".join(map(self.question, asks))}</div></section>
<section><h2>What is missing</h2>
<p>{plural(len(todo), "claim")} of {len(mine)} come only from a summary, because nobody has entered the full paper yet. They are shown but not counted. If you have read one of the papers, <a href="help.html">you can fill in the evidence</a>.</p>
{f"<p>Other claims in the graph:</p><ul>{others}</ul>" if others else ""}</section>"""
        return self.page(f"{t['name']} – On What Evidence", body, hero=hero)

    def claim(self, c, up):
        s = self.sources[c["source"]]
        aim = ""
        if c["target"] in self.evidence:
            aim = f'<p class="meta">Aimed at one piece of evidence: {esc(self.evidence[c["target"]]["description"])}</p>'
        elif c["target"] != self.current:
            aim = f'<p class="meta">About <a href="{c["target"]}.html">{esc(self.name(c["target"]))}</a></p>'
        uses = "".join(f"<li>{esc(self.evidence[e]['description'])}</li>" for e in c.get("using", []))
        uses = f"<details><summary>Evidence used ({len(c['using'])})</summary><ul>{uses}</ul></details>" if uses else ""
        need = f'<p class="need"><b>Still needed:</b> {esc(c["evidence_needed"])}.</p>' if c.get("evidence_needed") else ""
        check = f"Checked by {esc(c['checked_by'])}" if c.get("checked_by") else "Not yet checked by a person"
        act = issue("challenge.yml", f"Challenge: {c['id']}", claim=c["id"])
        fill = f' <a href="{issue("evidence.yml", "Evidence: " + c["id"], claim=c["id"])}">Fill in evidence</a>' if need else ""
        verb = "Supports" if c["stance"] == "supports" else "Disputes"
        return f"""<article class="claim {c['stance']}" id="{c['id']}"><p class="who"><a href="{up}sources.html#{s['id']}">{self.cite(s['id'])}</a> {"argue" if "&" in s["authors"] or "et al" in s["authors"] or "," in s["authors"] else "argues"}:</p><h3>{esc(c['text'])}</h3>
<blockquote>{esc(c['quote'])}</blockquote>
<p class="meta"><b>{verb}</b> · {BASIS[c['basis']]}{", " + esc(c['locator']) if c['basis'] == "full" else ""} · {check}</p>
{aim}{uses}{need}<p class="act"><a href="{act}">Challenge this</a>{fill}</p></article>"""

    def proposition(self, p):
        self.current, up = p["id"], "../"
        aims = graph.targets(self.g, p["id"], "supports")
        near = [c for c in self.g["claims"]
                if c["target"] in aims
                or c["target"] in self.evidence
                and aims & set(self.evidence[c["target"]].get("bears_on", []))]
        near.sort(key=lambda c: self.sources[c["source"]]["year"])
        direct = [c for c in near if c["target"] == p["id"] or c["target"] in self.evidence
                  and p["id"] in self.evidence[c["target"]]["bears_on"]]
        rest = [q for q in self.g["propositions"] if p["id"] in q.get("implies", [])]
        sites = "".join(f'<li><a href="{q["id"]}.html">{esc(self.name(q["id"]))}</a>: {plural(sum(c["target"] == q["id"] for c in near), "claim")}</li>' for q in rest)
        sites = f"<section><h2>Sites that bear on this</h2><ul>{sites}</ul></section>" if sites else ""
        qs = "".join(self.question(q, up) for q in self.g["questions"] if q["about"] == p["id"])
        qs = f'<section><h2>Open questions</h2><div class="cards">{qs}</div></section>' if qs else ""
        team = ""
        seen = set()
        for c in direct:
            for other, people in self.shared(c["source"]):
                pair = tuple(sorted((c["source"], other)))
                if pair not in seen and other in {d["source"] for d in direct}:
                    seen.add(pair)
                    team += f"<li>{self.cite(pair[0])} and {self.cite(pair[1])}: {esc(', '.join(people))}</li>"
        team = f"<section><h2>Papers that share authors</h2><p>A shared author does not make a result wrong, but the two papers are not fully separate checks.</p><ul>{team}</ul></section>" if team else ""
        body = f"""<section><p class="meta"><a href="{up}{p['topic']}.html">{esc(next(t["name"] for t in self.g["topics"] if t["id"] == p["topic"]))}</a></p><h1>{esc(self.name(p['id']))}</h1><p class="lead">{esc(p['text'])}</p>
<div class="two"><div class="for"><h2>Evidence for</h2>{self.side(p['id'], 'supports', up)}</div>
<div class="against"><h2>Evidence against</h2>{self.side(p['id'], 'disputes', up)}</div></div></section>
{qs}<section><h2>Claims, oldest first</h2>{''.join(self.claim(c, up) for c in direct)}</section>{sites}{team}"""
        return self.page(f"{self.name(p['id'])} – On What Evidence", body, up)

    def source_page(self):
        rows = ""
        for s in sorted(self.g["sources"], key=lambda s: s["year"]):
            url = s.get("url") or "https://doi.org/" + s["doi"]
            mine = [c for c in self.g["claims"] if c["source"] == s["id"]]
            state = BASIS[mine[0]["basis"]] if mine else "No summary found"
            links = ", ".join(f'<a href="p/{self.home(c)}.html#{c["id"]}">{esc(self.name(self.home(c)))}</a>' for c in mine) or "none yet"
            rows += (f'<li id="{s["id"]}"><a href="{esc(url)}">{esc(s["title"])}</a>'
                     f'<p class="meta">{self.cite(s["id"])} · {esc(s["journal"])} · {state} · Claims on: {links}</p></li>')
        body = f"""<section><h1>Sources</h1><p class="lead">{len(self.g['sources'])} publications, oldest first. Where we have not read the full paper, usually because of a paywall, its claim comes from the summary.</p>
<ul class="sources">{rows}</ul></section>"""
        return self.page("Sources – On What Evidence", body, here="sources.html")

    def method(self):
        body = f"""<section><h1>How it works</h1>
<p class="lead">Every entry says who claimed what, in which publication, in their own words.</p>
<h2>Independent lines</h2><p>Ten papers on one excavation count as one line of evidence, and so do several experiments by one team. If a layer is discredited, the dates that depend on it go too.</p>
<h2>Summary-only claims</h2><p>An abstract tells you what the authors concluded, not whether it holds up. Those claims are shown but never counted.</p>
<h2>No scores</h2><p>The site does not rate papers or people, and it does not pick a winner. Disputed evidence still counts as a line, with the challenge shown beside it.</p>
<h2>What to be careful about</h2><ul>
<li>Entries were drafted by an AI model from the papers. Scripts checked most quotes against the source text, but nobody has yet checked that the readings are fair.</li>
<li>The papers were chosen by someone who knew how the debate went, so the list may lean one way. It is also all in English.</li>
<li>Much of the cold fusion research is in a journal run by people who work in that field. Its papers are entered like any others, and the source list shows where each one appeared.</li>
<li>Some evidence is known only through a later paper that describes it. Those entries say so.</li>
<li>Ages are calendar years unless marked as radiocarbon years (14C).</li></ul>
<h2>Use the data</h2><p>Download the files: {', '.join(f'<a href="data/{k}.json">{k}</a>' for k in (*graph.KINDS, 'questions', 'topics'))}. They are free to reuse with credit under <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>; quotations stay under their publishers' copyright. The <a href="{REPO}/blob/main/docs/data-format.md">format</a> and <a href="{REPO}/blob/main/docs/selection-rules.md">selection rules</a> are in the repository.</p></section>"""
        return self.page("How it works – On What Evidence", body, here="method.html")

    def help(self):
        need = "".join(f'<li>{self.claim_link(c["id"])}: {esc(c["evidence_needed"])}</li>' for c in graph.pending(self.g))
        body = f"""<section><h1>Take part</h1>
<p class="lead">You need a free GitHub account. Each link opens a short form, and everything you post there is public.</p>
<div class="cards">
<article><h3>Challenge a claim</h3><p>A quote is wrong, a reading is unfair, or a later paper changes the picture.</p><p><a href="{issue('challenge.yml', 'Challenge: ')}">Open the form</a></p></article>
<article><h3>Fill in evidence</h3><p>You have read a paper we know only from its summary.</p><p><a href="{issue('evidence.yml', 'Evidence: ')}">Open the form</a></p></article>
<article><h3>Suggest a source</h3><p>Especially Clovis site reports, work in Spanish or Portuguese, and failed repeats of cold fusion tests.</p><p><a href="{issue('source.yml', 'Source: ')}">Open the form</a></p></article>
<article><h3>Suggest a topic</h3><p>Another dispute with published evidence on more than one side.</p><p><a href="{issue('topic.yml', 'Topic: ')}">Open the form</a></p></article>
<article><h3>Ask or answer a question</h3><p>Anything about the evidence that does not fit the other forms.</p><p><a href="{issue('discuss.yml', 'Question: ')}">Open the form</a></p></article></div>
<h2>Ground rules</h2><ul><li>Bring a source: a publication, a page and a short quote.</li><li>Argue about the evidence, not the people.</li>
<li>Alternative theories are welcome and face the same tests. A gap in one account is not evidence for another.</li>
<li>Do not post whole papers, or the exact location of a protected site.</li></ul>
<h2>Papers we need someone to read</h2><ul>{need}</ul></section>"""
        return self.page("Take part – On What Evidence", body, here="help.html")


def build(data, out):
    g = graph.load(data)
    errors = graph.check(g)
    if errors:
        raise SystemExit("\n".join(errors))
    site, out = Site(g), pathlib.Path(out)
    (out / "p").mkdir(parents=True, exist_ok=True)
    pages = {"index.html": site.index(), "sources.html": site.source_page(),
             "method.html": site.method(), "help.html": site.help()}
    pages.update({f"{t['id']}.html": site.topic(t) for t in g["topics"]})
    pages.update({f"p/{p['id']}.html": site.proposition(p) for p in g["propositions"]})
    for name, text in pages.items():
        (out / name).write_text(text, encoding="utf-8")
    shutil.copy(ROOT / "site" / "style.css", out / "style.css")
    shutil.copytree(data, out / "data", dirs_exist_ok=True)
    return sorted(pages)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--out", default=ROOT / "_site")
    p.add_argument("--data", default=ROOT / "data")
    a = p.parse_args()
    print(f"built {len(build(a.data, a.out))} pages in {a.out}")
