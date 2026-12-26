"""The page and the pictures of the spatial height model: six tests, coefficients with their ranges, one site before and after, 34 finished projects.
Every figure comes from the outputs of ../model_spatial.py and spatial_model.py; none is typed by hand. The page asks nothing from the internet when it is opened.

Run from pipeline/:  python3 checks/spatial_page.py        (seconds)       -> docs/spatial_model.html, and with node and Playwright docs/images/spatial_*.png
"""
import re
import subprocess
import sys
from html import escape as esc
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from model import SET_OF

ROOT = Path(__file__).resolve().parents[2]
OUT, DOCS = ROOT / "data/out", ROOT / "docs"
SOURCE = "https://github.com/bmichel099/spatial_modelling/blob/claude/height-drivers/docs/"          # to be changed to main when the branch is merged
FLOORS, TALL, ALL, EIGHT = "average floors", "tall floors", "all cities", "the eight cities with mostly recorded floors"
TOWNS = {"new_york": "New York", "kuala_lumpur": "Kuala Lumpur", "sao_paulo": "São Paulo", "den_haag": "The Hague"}
CHANGES = {"rail station": ("Rail station", "at 400 m, reaches 40 others"), "minutes to main centre": ("20 min to the largest centre", "instead of 30"), "park": ("Park", "at 400 m instead of 2 km"), "tram stop": ("Tram stop", "at 400 m"),
           "water": ("Water", "at 400 m instead of 2 km"), "street junctions": ("50% more street junctions", ""), "slope": ("Slope", "10% instead of 2%")}
KM = {"0 km away": "in the middle of it", "1 km away": "1 km away", "2 km away": "2 km away"}
SITE = {"as it is": "As it is", "new station": "With a new station", "new centre": "With a new centre", "both": "With both"}

one, two = lambda v: f"{v:.1f}", lambda v: f"{v:.2f}".replace("-", "−")
sign = lambda v: f"{v:+.0f}".replace("-", "−") if round(v) else "0"
read = lambda part, outcome: pd.read_csv(OUT / f"spatial_{part}_{outcome.split()[0]}.csv")
town = lambda k: TOWNS.get(k, k.title())


class Axis:
    """A scale in equal ratios. Positions are % of the width, so that every chart fits every screen."""
    def __init__(self, low, high, ticks, say=str):
        self.low, self.high, self.ticks, self.say = low, high, ticks, say

    def at(self, v):
        return 100 * np.log(np.clip(v, self.low, self.high) / self.low) / np.log(self.high / self.low)

    def bar(self, a, z, kind):
        return f'<i class="{kind}" style="left:{self.at(a):.2f}%;width:{self.at(z) - self.at(a):.2f}%"></i>'

    def dot(self, v, kind):
        return f'<i class="{kind}" style="left:{self.at(v):.2f}%"></i>'

    def lines(self, zero=None):
        return "".join(f'<i class="g{" zero" if v == zero else ""}" style="left:{self.at(v):.2f}%"></i>' for v in self.ticks)

    def top(self):
        return '<div class="row axis"><span></span><div class="t">' + "".join(f'<b style="left:{self.at(v):.2f}%">{self.say(v)}</b>' for v in self.ticks) + "</div><span></span></div>"


def row(name, small, marks, end, tip=""):
    return f'<div class="row"{f" data-tip={chr(34)}{esc(tip)}{chr(34)}" if tip else ""}><span class="n">{name}{f" <small>{small}</small>" if small else ""}</span><div class="t">{marks}</div><span class="e">{end}</span></div>'


# ---------------------------------------------------------------- the charts

def projects():
    x = Axis(1, 32, [1, 2, 4, 8, 16, 32])
    p = read("projects", FLOORS)
    p = p.assign(ratio=p.observed / p.middle).sort_values("ratio", ascending=False)
    rows = "".join(row(esc(r["project"]), town(r.city), x.lines() + x.bar(r["lowest tenth"], r["top tenth"], "r") + x.dot(r.middle, "m") + x.dot(r.observed, "o"), f"{one(r.ratio)}×",
                       f"{r['project']}, {town(r.city)}, {r.hectares:.0f} ha|{one(r.observed)} floors observed|{one(r.middle)} expected ({one(r['lowest tenth'])} to {one(r['top tenth'])})|{one(r['around it'])} in the 900 m around it") for _, r in p.iterrows())
    return x.top() + rows


def effects(outcome, places):
    x = Axis(.62, 2.62, [.75, 1, 1.5, 2.5], lambda v: f"{sign(100 * (v - 1))}%" if v != 1 else "0")
    c = pd.read_csv(ROOT / "pipeline/spatial_coefficients.csv").query("outcome == @outcome and places == @places").set_index(["term", "where"])
    out = x.top()
    for key, name, small in [((k, "both together"), *v) for k, v in CHANGES.items()] + [(("main centres", w), "Main centre", v) for w, v in KM.items()]:
        r = c.loc[key]
        out += row(name, small, x.lines(1) + x.bar(1 + r.low / 100, 1 + r.high / 100, "r") + x.dot(1 + r.effect / 100, "m"), f"{sign(r.effect)}%",
                   f"{name} {small}|{sign(r.effect)}%, range {sign(r.low)} to {sign(r.high)}%|{r.agree:.0f} of {r.city_groups:.0f} city groups point this way")
    return out


def site(outcome):
    x = Axis(1, 32, [1, 2, 4, 8, 16, 32])
    e = pd.read_csv(OUT / "spatial_example.csv").query("outcome == @outcome").set_index(["change", "u kept"])
    return x.top() + "".join(row(name, "", x.lines() + x.bar(r["lowest tenth"], r["top tenth"], "r") + x.dot(r.middle, "m") + (x.dot(r["observed today"], "o") if k == "as it is" else ""), one(r.middle),
                                 f"{name}|{one(r.middle)} floors ({one(r['lowest tenth'])} to {one(r['top tenth'])})" + (f"|{one(r['observed today'])} observed" if k == "as it is" else "")) for k, name in SITE.items() for r in [e.loc[(k, 0.)]])


def around():
    a = pd.read_csv(OUT / "spatial_example_around.csv", header=[0, 1], index_col=0)[FLOORS].astype(float)
    most = a[["new station", "new centre"]].max().max()
    return "".join(f'<div class="far"><span class="n">{k[0].upper() + k[1:]}</span><div>' + "".join(f'<div class="b {kind}"><i style="width:{max(100 * a.loc[k, w] / most, .4):.1f}%"></i><span>{sign(a.loc[k, w])}%</span></div>' for w, kind in (("new station", "s"), ("new centre", "c"))) + "</div></div>" for k in a.index)


# ---------------------------------------------------------------- the tables

def verdict(ok):
    return f'<span class="v {"yes" if ok else "no"}">{"✓ Passes" if ok else "✕ Fails"}</span>'


def today(outcome):
    return pd.read_csv(OUT / f"spatial_today_{outcome.split()[0]}.csv", index_col=0)[outcome]


def limits(v):
    """The limits as they stand in the output, such as (np.float64(34.8), np.float64(65.2))."""
    a, z = re.findall(r"\d+\.?\d*", v.replace("float64", ""))
    return f"{float(a):.0f}–{float(z):.0f}"


def tests():
    """The verdicts, worked out again from the saved figures and the limits of docs/spatial_model.md."""
    cells = {}
    drawn = pd.read_csv(OUT / "spatial_made_up_centres.csv").query("not apart")
    for o in (FLOORS, TALL):
        t = read("tests", o)
        t = t[t["u kept"] == 0].set_index("sites")
        p, m = read("projects", o), drawn[drawn.outcome == o]
        share = lambda k: (t.verdict[k] == "PASSES", f"{t['below the middle'][k]:.0f}% below the middle ({limits(t['middle, limits'][k])}), {t['below the top tenth'][k]:.0f}% below the top tenth ({limits(t['top, limits'][k])})")
        large, inside, miss, copy = int((m.effect >= m.real).sum()), int(p.inside.sum()), p["miss, middle"].median(), p["miss, around it"].median()
        e = today(o)
        a, b, left = e["today, all sites"], e["today, the eight cities"], e["Moran's I"]
        cells[o] = [(a <= 11.5 and b <= 13.9, f"Typical error {one(a)}%, in the eight cities {one(b)}%") if o == FLOORS else (None, f"No limit was set: {one(a)}% and {one(b)}%"),
                    (abs(left) <= .05, f"{two(left if abs(left) >= .005 else 0)} on average"), share("places that hold a main centre"), share("new neighbourhoods"), share("well-connected stations in low surroundings"),
                    (large <= 10, f"{large} of {len(m)}"), (inside / len(p) >= 2 / 3 and miss < copy, f"{inside} of {len(p)} inside the range. The middle misses by {miss:.0f}%, copying by {copy:.0f}%")]
    n = t.n
    ask = [("1", "Today", "Places as they are: as good as copying the surroundings?", "At most 11.5%, in the eight cities 13.9%"),
           ("2", "What is left over", "Do neighbours still have something in common? (Moran’s I)", "Between −0.05 and 0.05"),
           ("3", "Real centres", f"{n['places that hold a main centre']} places with a main centre, predicted as if new", "40–60% below the middle, 85–95% below the top tenth, or the limits of chance (in brackets)"),
           ("4", "New neighbourhoods", f"{n['new neighbourhoods']:,} places, predicted as if new", "The same"),
           ("4", "Stations in low surroundings", f"{n['well-connected stations in low surroundings']} places, predicted as if new. A right model fails here too, as we wrote beforehand", "The same"),
           ("5", "Made-up centres", "How many of 200 made-up sets of centres have an effect as large as the real one?", "At most 10"),
           ("6", "Finished projects", f"{len(p)} projects, predicted as if new", "Two thirds inside the range, and closer than copying the 900 m around them")]
    cell = lambda o, i: (lambda v: f'<td data-head="{o[0].upper() + o[1:]}">{verdict(v[0]) if v[0] is not None else ""}<span>{v[1]}</span></td>')(cells[o][i])
    return "".join(f'<tr><th scope="row" class="name">{k}. {name}<small>{q}</small></th><td data-head="Asked for"><span>{limit}</span></td>{cell(FLOORS, i)}{cell(TALL, i)}</tr>' for i, (k, name, q, limit) in enumerate(ask))


def parts():
    c = pd.read_csv(ROOT / "pipeline/spatial_coefficients.csv")
    q = c.set_index(["outcome", "places", "term", "where"]).sort_index()
    f = lambda *k: (lambda r: f"<td>{sign(r.effect)}% <small>{sign(r.low)} to {sign(r.high)}</small></td>")(q.loc[k])
    rows = "".join(f'<tr><th scope="row" class="name">{n}<small>{s}</small></th>' + "".join(f(FLOORS, ALL, k, w) for w in ("the place itself", "its neighbours", "both together")) + f(FLOORS, EIGHT, k, "both together") + f(TALL, EIGHT, k, "both together") + f(TALL, ALL, k, "both together") + "</tr>"
                   for k, (n, s) in CHANGES.items())
    rows += "".join(f'<tr><th scope="row" class="name">Main centre<small>{v}</small></th><td>–</td><td>–</td>' + "".join(f(o, p, "main centres", w) for o, p in ((FLOORS, ALL), (FLOORS, EIGHT), (TALL, EIGHT), (TALL, ALL))) + "</tr>" for w, v in KM.items())
    return rows


def project_table():
    p = read("projects", FLOORS)
    p = p.assign(ratio=p.observed / p.middle).sort_values("ratio", ascending=False)
    t, what = read("projects", TALL).set_index("project"), gpd.read_file(ROOT / "pipeline/checks/finished_projects.geojson").set_index("project")["planned for"]
    span = lambda r: f"{one(r.middle)} <small>{one(r['lowest tenth'])} to {one(r['top tenth'])}</small>"
    return "".join(f'<tr><th scope="row" class="name">{esc(r["project"])}<small>{town(r.city)}, {r.hectares:.0f} ha, {what[r["project"]]}{", disappointed" if r.disappointed else ""}</small></th><td>{one(r.observed)}</td><td>{span(r)}</td><td>{one(r["around it"])}</td>'
                   f'<td>{one(t.observed[r["project"]])}</td><td>{span(t.loc[r["project"]])}</td></tr>' for _, r in p.iterrows())


def site_table():
    e = pd.read_csv(OUT / "spatial_example.csv").set_index(["outcome", "change", "u kept"])
    f = lambda *k: (lambda r: f"<td>{one(r.middle)} <small>{one(r['lowest tenth'])} to {one(r['top tenth'])}</small></td>")(e.loc[k])
    return "".join(f'<tr><th scope="row" class="name">{n}</th>' + "".join(f(o, k, u) for o in (FLOORS, TALL) for u in (0., .5, 1.)) + "</tr>" for k, n in SITE.items())


def checks():
    k = pd.read_csv(OUT / "spatial_checks_average.csv", index_col=0)
    say = {"the model": "The model", "without the spatial error": "Without the spatial error", "with the heights of the neighbours": "With the heights of the neighbours", "neighbours up to two hexagons away": "Neighbours up to two hexagons away",
           "up to three, the closer the more": "Up to three away, the closer the more", "centres count by their size": "Centres count by their size", "with distance to a smaller centre": "With distance to a smaller centre", "method of moments": "Another way to estimate (moments)"}
    cell = lambda v, f=one: f"<td>{f(v) if np.isfinite(v) else '–'}</td>"
    pct = lambda v: f"{sign(v)}%"
    return "".join(f'<tr class="{"ours" if i == "the model" else ""}"><th scope="row" class="name">{n}</th>{cell(k.loc[i, "today %"])}{cell(k.loc[i, "as if new %"])}{cell(k.loc[i, "rail station"], pct)}{cell(k.loc[i, "minutes to main centre"], pct)}{cell(k.loc[i, "main centres"], pct)}</tr>' for i, n in say.items())


def said():
    """The figures in the sentences of the page."""
    p, z, t = read("projects", FLOORS), read("cities", FLOORS).set_index("city"), read("tests", FLOORS)
    gap, count = np.log(p.observed / p.middle), lambda rows: (str(int(rows.sum())), str(int(p.inside[rows].sum())))
    large, sad, known = count(p.hectares >= 70), count(p.disappointed.astype(bool)), count(p.recorded >= .5)
    new = t[(t.sites == "new neighbourhoods") & (t["u kept"] == 0)].iloc[0]["observed / middle"]
    return {"today": one(today(FLOORS)["today, all sites"]), "inside": str(int(p.inside.sum())), "of": str(len(p)), "above": str(int((p.observed > p["top tenth"]).sum())), "ratio": one(np.exp(gap.mean())), "new": f"{100 * (new - 1):.0f}",
            "copy closer": str(int((p["miss, around it"] < p["miss, middle"]).sum())), "copying": one(z["copying the surroundings"].groupby(z.index.map(SET_OF)).mean().mean()), "higher than the middle": str(int((p.observed > p.middle).sum())), "lowest": one(np.exp(gap.min())), "highest": one(np.exp(gap.max())), "needed": str(int(np.ceil(2 * len(p) / 3))), "large": large[0], "large inside": large[1], "disappointed": sad[0], "disappointed inside": sad[1], "recorded": known[0], "recorded inside": known[1]}


PICTURES = """const { chromium } = require('playwright');
(async () => { const b = await chromium.launch(), p = await b.newPage({ viewport: { width: 1040, height: 900 }, deviceScaleFactor: 2, colorScheme: 'light' });
await p.goto('file://' + process.argv[1]);
for (const id of ['projects', 'effects', 'example']) await p.locator('#' + id).screenshot({ path: `${process.argv[2]}/spatial_${id}.png` });
await b.close(); })();"""

if __name__ == "__main__":
    fill = {**said(), "PROJECTS": projects(), "EFFECTS": effects(FLOORS, ALL), "EFFECTS_TALL": effects(TALL, EIGHT), "SITE": site(FLOORS), "SITE_TALL": site(TALL), "AROUND": around(), "TESTS": tests(), "PARTS": parts(), "PROJECT_TABLE": project_table(),
            "SITE_TABLE": site_table(), "CHECKS": checks(), "SOURCE": SOURCE}
    page = re.sub(r"\{\{(.+?)\}\}", lambda q: fill[q[1]], Path(__file__).with_name("spatial_page.html").read_text())
    (DOCS / "spatial_model.html").write_text(page)
    try:
        subprocess.run(["node", "-e", PICTURES, str(DOCS / "spatial_model.html"), str(DOCS / "images")], check=True, capture_output=True, text=True, timeout=100)
        print("docs/images/spatial_projects.png, spatial_effects.png, spatial_example.png")
    except (OSError, subprocess.SubprocessError) as e:
        print("no pictures: they need node and Playwright", str(getattr(e, "stderr", e))[:300])
    print(f"docs/spatial_model.html {len(page.encode()) / 1e3:.0f} kB")
