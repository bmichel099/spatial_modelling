"""The page and the picture of the baseline: observed against expected floors for every city, with maps, the largest misses and the scores of every rule.
Made from the figures of baseline.py (data/out/baseline_*) and the list of misses that was read by hand (docs/baseline_misses.csv), and nothing else.
The page holds its own data and asks nothing from the internet when it is opened.

Run from pipeline/:  python3 checks/baseline_page.py         (one minute)          -> docs/baseline.html, docs/images/baseline_charts.png
"""
import json
import re
import sys
import unicodedata
from concurrent.futures import ProcessPoolExecutor
from html import escape as esc
from pathlib import Path

import h3
import numpy as np
import pandas as pd
from shapely.geometry import Polygon, box

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))                                          # pipeline/ comes first: checks/ has a masterplan.py too
import masterplan
from config import SETS

ROOT = Path(__file__).resolve().parents[2]
OUT, DOCS = ROOT / "data/out", ROOT / "docs"
SOURCE = "https://github.com/bmichel099/spatial_modelling/blob/claude/height-drivers/docs/"          # to be changed to main when the branch is merged
FLOORS, TALL, COVER, AREA = "average floors", "tall floors", "coverage of usable land", "floor area per usable land"
MODEL, INSIDE = "height model", "inside %, three groups, the wider"
EIGHT = ["amsterdam", "houston", "london", "new_york", "prague", "rome", "seoul", "singapore"]
CODE = {city: code for code, s in SETS.items() for city in s["cities"]}
M_LAT, M_LON = 110574, 111320                                                                        # metres per degree; enough for drawing a city

CALLED = {"city average": ("City average", "the same height everywhere"), "distance alone": ("Distance alone", "minutes to a main centre"), "next blocks": ("Next blocks", "copies what touches the site"),
          "surroundings": ("Surroundings", "copies what stands 0.6 to 1.4 km away"), "similar places": ("Similar places", "copies the 20 sites with the closest drivers"), MODEL: ("The model", "seven drivers, never the neighbours"),
          "model plus surroundings": ("The model plus surroundings", "both together"), "flexible method": ("A flexible method", "boosted trees on the seven drivers")}
SETS_SHOWN = [("eight cities with recorded floors", "Eight cities with recorded floors"), ("all sites", "All sites"), ("new neighbourhoods", "New neighbour&shy;hoods"), ("few built neighbours", "Few built neighbours*"),
              ("less than half built around", "Less than half built around"), ("should differ from their surroundings", "Should differ from their surroundings"), ("should stand above", "of these: should be taller"),
              ("should stand below", "of these: should be lower")]


# ---------------------------------------------------------------- the data of one city

def place(job):
    """Sites, water, main centres and misses of one city, in units of 10 m from its middle."""
    city, d, water, centres, misses, score = job
    ll = np.array([h3.cell_to_latlng(x) for x in d.hexagon])
    la, lo = (ll.min(0) + ll.max(0)) / 2
    flat = lambda lat, lon: (np.round((np.asarray(lon) - lo) * np.cos(np.radians(la)) * M_LON / 10).astype(int), np.round((np.asarray(lat) - la) * M_LAT / 10).astype(int))
    x, y = flat(*ll.T)
    mid = np.hypot(x, y).argmin()
    corner = np.array(h3.cell_to_boundary(d.hexagon.iloc[mid]))
    hx, hy = flat(*corner.T)
    code, crs = CODE[city], SETS[CODE[city]]["crs"]
    named = masterplan.names(code, "place")
    import geopandas as gpd
    at = gpd.GeoSeries.from_xy(ll[:, 1], ll[:, 0], crs=4326).to_crs(crs)
    near = np.array([np.hypot(named.x - a, named.y - b).argmin() for a, b in zip(at.x, at.y)])
    used, index = np.unique(named.name.to_numpy()[near].astype(str), return_inverse=True)
    frame, wet = box(x.min() - 150, y.min() - 150, x.max() + 150, y.max() + 150), []
    for rings in water:
        px, py = flat(*np.array(rings[0])[:, ::-1].T)
        shape = Polygon(zip(px, py), [np.column_stack(flat(*np.array(r)[:, ::-1].T)) for r in rings[1:]]).buffer(0)
        shape = shape.intersection(frame).simplify(12)
        for part in getattr(shape, "geoms", [shape]):
            if part.geom_type == "Polygon" and part.area > 3000:                                      # at least 30 ha
                wet.append([[int(v) for q in list(r.coords)[:-1] for v in q] for r in (part.exterior, *part.interiors)])
    cx, cy = flat(centres.lat, centres.lon)
    where = {h: i for i, h in enumerate(d.hexagon)}
    hundred = lambda v: np.round(100 * v).astype(int).tolist()
    return city, {"name": masterplan.label(code, city), "average": round(float(d[f"{FLOORS}, city average"].iloc[0]), 2), "error": round(score["typical error %"], 1), "r2": round(score["R2"], 2), "recorded": city in EIGHT,
                  "x": x.tolist(), "y": y.tolist(), "o": hundred(d[f"observed {FLOORS}"]), "e": hundred(d[f"{FLOORS}, {MODEL}"]), "n": index.tolist(), "names": used.tolist(),
                  "hex": [int(v) for q in zip(hx - x[mid], hy - y[mid]) for v in q], "water": wet, "centres": [int(v) for q in zip(cx, cy) for v in q],
                  "misses": [[where[r.hexagon], r.stands == "taller", r.rank, r.place, r.reason, r.there, r.recorded] for r in misses.itertuples()]}


def places():
    d = pd.read_parquet(OUT / "baseline_sites.parquet")
    z = pd.read_csv(OUT / "baseline_cities.csv")
    z = z[(z.outcome == FLOORS) & (z.sites_chosen == "all sites") & (z.rule == MODEL)].set_index("city")
    m = pd.read_csv(DOCS / "baseline_misses.csv").rename(columns={"recorded floors, %": "recorded", "likely reason": "reason", "what is there": "there"})
    c = pd.read_csv(ROOT / "pipeline/main_centres.csv")
    water = json.load(open(ROOT / "web/data/context.json"))["water"]
    jobs = []
    for city, t in d.groupby("city"):
        ll = np.array([h3.cell_to_latlng(x) for x in t.hexagon])
        (a0, o0), (a1, o1) = ll.min(0) - .02, ll.max(0) + .02
        near = [w for w in water if (q := np.array(w[0])).size and q[:, 0].max() > o0 and q[:, 0].min() < o1 and q[:, 1].max() > a0 and q[:, 1].min() < a1]
        jobs.append((city, t.reset_index(drop=True), near, c[(c.lies_in == city) & c.used], m[m.city == city], z.loc[city]))
    with ProcessPoolExecutor(4) as pool:
        out = dict(pool.map(place, jobs))
    plain = lambda s: unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()             # São Paulo before Seoul
    return dict(sorted(out.items(), key=lambda q: plain(q[1]["name"])))


# ---------------------------------------------------------------- the tables

one = lambda v: f"{v:.1f}"
two = lambda v: f"{v:.2f}".replace("-", "−")
cell = lambda v, best=False: f'<td class="{"best" if best else ""}">{v}</td>'


def baseline(outcome=FLOORS):
    s = pd.read_csv(OUT / "baseline_scores.csv")
    s = s[(s.outcome == outcome)].pivot(index="rule", columns="sites_chosen", values="typical error %")
    n = pd.read_csv(OUT / "baseline_scores.csv").query("outcome == @outcome").groupby("sites_chosen").sites.max()
    keys = [k for k, _ in SETS_SHOWN]
    head = "".join(f'<th scope="col"{" class=beside" if i in (4, 6, 7) else ""}>{name}<small>{n[k]:,} sites</small></th>' for i, (k, name) in enumerate(SETS_SHOWN))
    body = ""
    for rule, (name, what) in CALLED.items():
        best = lambda k: round(s.loc[rule, k], 1) == round(s.loc[list(CALLED), k].min(), 1)
        body += f'<tr class="{"ours" if rule == MODEL else ""}"><th scope="row" class="name">{name}<small>{what}</small></th>' + "".join(cell(one(s.loc[rule, k]), best(k)) for k in keys) + "</tr>"
    return f'<table class="rules"><thead><tr><th scope="col" class="name">Typical error, %</th>{head}</tr></thead><tbody>{body}</tbody></table>'


def sizes():
    q = pd.read_csv(OUT / "baseline_sizes.csv")
    rows = ""
    for outcome in (FLOORS, TALL, COVER, AREA):
        for size, name in (("9 ha", "10 ha"), ("70 ha", "70 ha"), ("5 km2", "5 km²")):
            t = q[(q.outcome == outcome) & (q["size"] == size)].set_index("rule")
            if len(t):
                m = t.loc[MODEL]
                rows += f'<tr><th scope="row" class="name">{outcome[0].upper() + outcome[1:]}<small>places of {name}</small></th><td>{int(m.sites):,}</td>' + "".join(f"<td>{one(t.loc[r, 'typical error %'])}</td>" for r in ("city average", "distance alone", MODEL)) \
                    + f"<td>{two(m.R2)}</td><td>{m[INSIDE]:.0f}</td></tr>"
    return ('<table><thead><tr><th scope="col" class="name">What, and for which size</th><th scope="col">Places</th><th scope="col">City average, error %</th><th scope="col">Distance alone, error %</th><th scope="col">The model, error %</th>'
            f'<th scope="col">R² of the model</th><th scope="col">Inside the 80% range, %</th></tr></thead><tbody>{rows}</tbody></table>')


def by_city(data):
    z = pd.read_csv(OUT / "baseline_cities.csv")
    z = z[(z.outcome == FLOORS) & (z.sites_chosen == "all sites")]
    e = z.pivot(index="city", columns="rule", values="typical error %")
    m = z[z.rule == MODEL].set_index("city")
    show = ["city average", "distance alone", "next blocks", "surroundings", MODEL, "model plus surroundings"]
    rows = "".join(f'<tr><th scope="row" class="name">{esc(d["name"])}{"<small>recorded floors</small>" if d["recorded"] else ""}</th><td>{int(m.sites[c]):,}</td>' + "".join(f"<td>{one(e.loc[c, r])}</td>" for r in show) + f"<td>{two(m.R2[c])}</td></tr>"
                   for c, d in data.items())
    return ('<table><thead><tr><th scope="col" class="name">Average floors, typical error %</th><th scope="col">Sites</th>' + "".join(f'<th scope="col">{CALLED[r][0]}</th>' for r in show) + f'<th scope="col">R² of the model</th></tr></thead><tbody>{rows}</tbody></table>')


def data_errors(data):
    t = pd.read_csv(OUT / "baseline_errors.csv").set_index("city")
    name = lambda c: "Average" if c == "average" else esc(data[c]["name"])
    rows = "".join(f'<tr class="{"ours" if c == "average" else ""}"><th scope="row" class="name">{name(c)}</th><td>{r.sites:,.0f}</td><td>{one(r["estimates against recorded, %"])}</td><td>{one(r["model against recorded, %"])}</td><td>{one(r["model against estimates, %"])}</td>'
                   f'<td>{r["share, %"]:.0f}</td></tr>' for c, r in t.iterrows())
    return ('<table><thead><tr><th scope="col" class="name">Sites with at least half of the buildings recorded</th><th scope="col">Sites</th><th scope="col">Estimated floors against recorded floors, error %</th><th scope="col">The model against recorded floors, error %</th>'
            f'<th scope="col">The model against estimated floors, error %</th><th scope="col">Misses that data errors could explain at most, %</th></tr></thead><tbody>{rows}</tbody></table>')


def reasons():
    m = pd.read_csv(DOCS / "baseline_misses.csv")
    t = m.groupby(["likely reason", "stands"]).size().unstack(fill_value=0)
    t = t.assign(all=t.sum(axis=1)).sort_values("all", ascending=False)
    rows = "".join(f'<tr><th scope="row" class="name">{k[0].upper() + k[1:]}</th><td>{r.taller or "–"}</td><td>{r.lower or "–"}</td></tr>' for k, r in t.iterrows())
    return f'<table><thead><tr><th scope="col" class="name">Likely reason</th><th scope="col">Taller than expected</th><th scope="col">Lower than expected</th></tr></thead><tbody>{rows}</tbody></table>'


def said():
    """The figures in the sentences of the page, so that no number is typed by hand: {{outcome|set of sites|rule}} is a typical error, the others have a name."""
    s = pd.read_csv(OUT / "baseline_scores.csv")
    d = pd.read_parquet(OUT / "baseline_sites.parquet")
    e, o = (d[k] / d[f"{FLOORS}, city average"] for k in (f"{FLOORS}, {MODEL}", f"observed {FLOORS}"))
    fit = s[(s.outcome == FLOORS) & (s.sites_chosen == "all sites")].set_index("rule").R2
    a = pd.read_csv(OUT / "baseline_errors.csv").set_index("city").loc["average"]
    share = lambda v: {.25: "about a quarter", .75: "about three quarters"}[round(4 * v) / 4]
    return {**{f"{r.outcome}|{r.sites_chosen}|{r.rule}": one(r["typical error %"]) for _, r in s.iterrows()}, "e05": one(e.quantile(.05)), "e95": one(e.quantile(.95)), "o05": one(o.quantile(.05)), "o95": one(o.quantile(.95)),
            "r2": two(fit[MODEL]), "r2_next": two(fit["next blocks"]), "share": share(fit[MODEL]), "share_next": share(fit["next blocks"]), "est": one(a["estimates against recorded, %"]), "rec_model": one(a["model against recorded, %"]),
            "est_model": one(a["model against estimates, %"])}


# ---------------------------------------------------------------- the picture for the write-up

def picture(data):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9})
    fig, axes = plt.subplots(5, 5, figsize=(14, 15.8), dpi=110)
    ink, soft, dot = "#101418", "#5b6470", "#1b64be"
    a = np.concatenate([np.array(d["e"]) / 100 / d["average"] for d in data.values()]), np.concatenate([np.array(d["o"]) / 100 / d["average"] for d in data.values()])
    z = pd.read_csv(OUT / "baseline_scores.csv").query("outcome == @FLOORS and sites_chosen == 'all sites' and rule == @MODEL").iloc[0]
    first = ("All cities", *a, z["typical error %"], z["R2"], [.25, .5, 1, 2, 4, 8], ["¼", "½", "1", "2", "4", "8×"], (.18, 11), .05)
    rest = [(d["name"], np.array(d["e"]) / 100, np.array(d["o"]) / 100, d["error"], d["r2"], [1, 2, 4, 8, 16, 32], ["1", "2", "4", "8", "16", "32"], (.9, 36), .28) for d in data.values()]
    for i, (ax, (name, x, y, err, fit, ticks, words, span, alpha)) in enumerate(zip(axes.flat, [first, *rest])):
        ax.plot(span, span, color=ink, lw=.9, zorder=3)
        ax.scatter(x, y, s=4, color=dot, alpha=alpha, lw=0, zorder=2, rasterized=True)
        ax.set(xscale="log", yscale="log", xlim=span, ylim=span, aspect="equal")
        for axis in (ax.xaxis, ax.yaxis):
            axis.set_major_locator(matplotlib.ticker.FixedLocator(ticks)), axis.set_major_formatter(matplotlib.ticker.FixedFormatter(words)), axis.set_minor_locator(matplotlib.ticker.NullLocator())
        ax.grid(color="#e3e6ea", lw=.6), ax.tick_params(length=0, colors=soft, labelsize=8)
        for s in ax.spines.values():
            s.set_visible(False)
        ax.set_title(name, loc="left", fontsize=11, fontweight="bold", color=ink, pad=17)
        ax.text(0, 1.025, f"error {err:.1f}%   R² {two(fit)}", transform=ax.transAxes, fontsize=8.5, color=soft, va="bottom")
        if i == 0:
            ax.set_xlabel("expected ÷ city average", fontsize=8.5, color=soft), ax.set_ylabel("observed ÷ city average", fontsize=8.5, color=soft)
        if i in (5, 10, 15, 20):
            ax.set_ylabel("observed floors", fontsize=8.5, color=soft)
        if i >= 20:
            ax.set_xlabel("expected floors", fontsize=8.5, color=soft)
    fig.suptitle("Observed against expected average floors on sites of about 70 ha, every city predicted without its own data", x=.012, y=.993, ha="left", fontsize=14, fontweight="bold", color=ink)
    fig.text(.012, .967, "One dot is one site. On the line, observed and expected are equal. Above it, buildings are taller than the model expects.", fontsize=10, color=soft)
    fig.tight_layout(rect=(0, 0, 1, .962), h_pad=2.2, w_pad=1.2)
    (DOCS / "images").mkdir(exist_ok=True)
    fig.savefig(DOCS / "images/baseline_charts.png", facecolor="white")


if __name__ == "__main__":
    data = places()
    fill = {**said(), "BASELINE": baseline(), "SIZES": sizes(), "CITIES": by_city(data), "ERRORS": data_errors(data), "REASONS": reasons(), "SOURCE": SOURCE,
            "DATA": json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")}
    page = re.sub(r"\{\{(.+?)\}\}", lambda q: fill[q[1]], Path(__file__).with_name("baseline_page.html").read_text())
    (DOCS / "baseline.html").write_text(page)
    picture(data)
    print(f"docs/baseline.html {len(page.encode()) / 1e6:.2f} MB;", sum(len(d['x']) for d in data.values()), "sites;", sum(len(d["water"]) for d in data.values()), "pieces of water")
