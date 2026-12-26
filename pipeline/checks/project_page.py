"""The page and the pictures of finished projects in the spatial height model: four tests, the list, the coefficients, where the gap comes from, one site.
Every figure comes from the outputs of project_model.py and project_gap.py; none is typed by hand. The look, the scales and the rows are those of spatial_page.py.

Run from pipeline/:  python3 checks/project_page.py        (seconds)       -> docs/planned_projects.html, and with node and Playwright docs/images/planned_*.png
"""
import re
import subprocess
from html import escape as esc
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd

from spatial_page import DOCS, FLOORS, OUT, PICTURES, SOURCE, Axis, one, row, sign, town, two, verdict
from spatial_page import SITE as CHANGES
from model_spatial import CHANGE

HERE = Path(__file__).resolve().parent
RINGS = {1: "Inner ring", 2: "Middle ring", 3: "Outer ring"}
RECORDS = {"nyc": "New York City", "hou": "Houston", "nl": "Four Dutch cities"}
EFFECTS = {"a project": ("A project", "20 min from the main centre, no station"), "a project, minutes": ("20 min to the centre", "instead of 30"), "a project, rail station": ("Rail station", "at 400 m, reaches 40 others"),
           "minutes, for a project": ("20 min to the centre", "instead of 30"), "rail station, for a project": ("Rail station", "at 400 m, reaches 40 others"),
           "rail station": ("Rail station", "at 400 m, reaches 40 others"), "minutes to main centre": ("20 min to the largest centre", "instead of 30"), "park": ("Park", "at 400 m instead of 2 km"), "tram stop": ("Tram stop", "at 400 m"),
           "water": ("Water", "at 400 m instead of 2 km"), "slope": ("Slope", "10% instead of 2%"), "street junctions": ("50% more street junctions", "")}
KM = {"a main centre, 0 km away": "in the middle of it", "a main centre, 1 km away": "1 km away", "a main centre, 2 km away": "2 km away"}
MIDDLE, INSIDE, RING = (40, 60), (70, 90), (.8, 1.25)                                                 # the limits of docs/planned_projects.md, section 5

r = pd.read_csv(HERE / "project_results.csv")
drawn, known = (r[r.list == k].reset_index(drop=True) for k in ("drawn", "known"))
listed = gpd.read_file(HERE / "planned_projects.geojson")
drawn = drawn.assign(**{k: listed[k] for k in ("used for", "planned by", "built", "sources")}) if (listed["project"] == drawn["project"]).all() else None
versions = pd.read_csv(OUT / "project_tests.csv", index_col=0)
coefficients = pd.read_csv(HERE / "project_coefficients.csv").set_index("term")
average = lambda v: np.exp(np.log(v).mean())
span = lambda d: f"{one(d['middle'])} <small>{one(d['lowest tenth'])} to {one(d['top tenth'])}</small>"
in_english = lambda d: d["in English"] if d["in English"] == d["project"] else f"{d['in English']} ({d['project']})"


# ---------------------------------------------------------------- the four tests

def passes(v):
    return MIDDLE[0] <= v["below the middle, %"] <= MIDDLE[1], INSIDE[0] <= v["inside the range, %"] <= INSIDE[1], all(RING[0] <= v[f"ring {k}"] <= RING[1] for k in RINGS), v["typical miss, %"] < v["typical miss of the simple rule, %"]


def tests():
    v = versions.loc["all drawn"]
    lower, inside = int((drawn.observed < drawn.middle).sum()), int(drawn.inside.sum())
    found = [("The middle", "Are as many projects lower than the middle as taller?", "40 to 60% are lower", f"{v['below the middle, %']:.1f}% are lower ({lower} of {len(drawn)})"),
             ("The range", "Do most lie between the lowest and the top tenth?", "70 to 90% do", f"{v['inside the range, %']:.0f}% do ({inside} of {len(drawn)})"),
             ("The rings", "Is it right close to the centre and far from it?", "Observed ÷ middle between 0.8 and 1.25 in each ring", "Inner {}, middle {}, outer {}".format(*(two(v[f"ring {k}"]) for k in RINGS))),
             ("A simple rule", "Is it closer than the floors of the 900 m around, times one factor?", "A lower typical miss", f"{v['typical miss, %']:.0f}%, the simple rule {v['typical miss of the simple rule, %']:.0f}%")]
    return "".join(f'<tr><th scope="row" class="name">{k}. {n}<small>{q}</small></th><td data-head="Asked for"><span>{ask}</span></td><td data-head="Found">{verdict(ok)}<span>{f}</span></td></tr>' for k, ((n, q, ask, f), ok) in enumerate(zip(found, passes(v)), 1))


def beside():
    say = {"all drawn": "All 101, the version that decides", "the same weight for every project": "The same weight for every project in the fit", "with half of today's u": "With half of today’s local component", "with all of today's u": "With all of today’s local component", "average of the city groups": "Every city group counts the same",
           "on rebuilt land": "Projects on rebuilt land", "on new land": "Projects on new land", "in between": "In between", "at least half recorded": "At least half of the floors recorded", "none among the largest misses": "Without two known large misses", "the 34 known projects": "The 34 well-known projects"}
    out = ""
    for k, name in say.items():
        v = versions.loc[k]
        fails = [str(i) for i, ok in enumerate(passes(v), 1) if not ok]
        rings = ", ".join(f"{v[f'ring {i}']:.3f}" if 1.245 <= v[f"ring {i}"] < 1.255 else two(v[f"ring {i}"]) for i in RINGS)
        out += f'<tr class="{"ours" if k == "all drawn" else ""}"><th scope="row" class="name">{name}<small>{v.projects:.0f} {"city groups" if "groups" in k else "projects"}</small></th><td>{v["below the middle, %"]:.1f}</td><td>{v["inside the range, %"]:.0f}</td><td>{rings}</td><td>{v["typical miss, %"]:.1f}</td><td>{v["typical miss of the simple rule, %"]:.1f}</td><td>{" and ".join(filter(None, [", ".join(fails[:-1]), *fails[-1:]])) or "none"}</td></tr>'
    return out


# ---------------------------------------------------------------- the list

def rings():
    x, out = Axis(.8, 30, [1, 3, 10, 30]), ""
    for k, name in RINGS.items():
        d = drawn[drawn.ring == k].sort_values("observed / middle", ascending=False)
        rows = "".join(row(esc(p["in English"]), town(p.city), x.lines() + x.bar(p["lowest tenth"], p["top tenth"], "r") + x.dot(p.middle, "m") + x.dot(p.observed, "o"), one(p["observed / middle"]) + "×",
                           f"{in_english(p)}, {town(p.city)}, {p.hectares:.0f} ha|{p['used for']}|{one(p.observed)} floors observed|{one(p.middle)} expected ({one(p['lowest tenth'])} to {one(p['top tenth'])})|{one(p.around)} in the 900 m around it") for _, p in d.iterrows())
        out += f'<div><h3>{name}</h3><p class="note">{len(d)} projects, {two(versions.loc["all drawn", f"ring {k}"])} times the middle on average</p>{x.top()}{rows}</div>'
    return out


def whole_list():
    links = lambda s: " ".join(f'<a href="{esc(u)}" target="_blank" rel="noopener">{i}</a>' for i, u in enumerate(s.split(), 1))
    return "".join(f'<tr><th scope="row" class="name">{esc(in_english(p))}<small>{town(p.city)}, ring {k}, {p.hectares:.0f} ha, {esc(p["used for"])}</small></th><td class="l">{esc(p["planned by"])}</td><td class="l">{esc(p["built"])}</td><td>{one(p.observed)}</td><td>{span(p)}</td><td>{one(p.around)}</td><td>{p["recorded, %"]:.0f}</td><td class="l">{links(p["sources"])}</td></tr>'
                   for (_, k), d in drawn.groupby(["city", "ring"]) for _, p in d.iterrows())


def famous():
    return "".join(f'<tr><th scope="row" class="name">{esc(p["project"])}<small>{town(p.city)}, ring {p.ring}, {p.hectares:.0f} ha</small></th><td>{one(p.observed)}</td><td>{span(p)}</td><td>{one(p["observed / middle"])}</td><td>{one(p.around)}</td></tr>' for _, p in known.sort_values("observed / middle", ascending=False).iterrows())


# ---------------------------------------------------------------- the coefficients

def effects(keys):
    x = Axis(.5, 2.8, [.5, .75, 1, 1.5, 2.5], lambda v: f"{sign(100 * (v - 1))}%" if v != 1 else "0")
    out = x.top()
    for name, small, c in [(*EFFECTS[k], coefficients.loc[k]) for k in keys if k in EFFECTS] + [("Main centre", v, coefficients.loc["main centres"].set_index("change").loc[k]) for k, v in KM.items() if "main centres" in keys]:
        out += row(name, small, x.lines(1) + x.bar(1 + c.low / 100, 1 + c.high / 100, "r") + x.dot(1 + c.effect / 100, "m"), f"{sign(c.effect)}%", f"{name} {small}|{sign(c.effect)}%, range {sign(c.low)} to {sign(c.high)}%" + (f"|task 7e: {sign(c['task 7e, effect'])}%" if np.isfinite(c["task 7e, effect"]) else ""))
    return out


def coefficient_table():
    c, say = pd.read_csv(HERE / "project_coefficients.csv"), {"a project": "A project", "a project, minutes": "A project, beyond the usual", "a project, rail station": "A project, beyond the usual", "minutes, for a project": "A project, in all", "rail station, for a project": "A project, in all"}
    cell = lambda v, a, z, f=lambda v: f"{sign(v)}%": "<td>–</td>" if not np.isfinite(v) else f"<td>{f(v)} <small>{f(a).rstrip('%')} to {f(z).rstrip('%')}</small></td>"
    names = {"l": "How alike neighbours are beyond their drivers (λ)", "k": "Km over which the effect of a centre falls to 37% (κ)", "ratio": "Spread in places with a main centre ÷ elsewhere", "ratio, projects": "Spread of projects ÷ elsewhere", "sigma": "Spread elsewhere (σ)"}
    out = ""
    for _, k in c.iterrows():
        if np.isfinite(k.effect) and "10 km" not in k.change:
            change = k.change.split(": beyond")[0]
            out += f'<tr><th scope="row" class="name">{say.get(k.term, "Any place")}<small>{change}</small></th>{cell(k.effect, k.low, k.high)}{cell(k["task 7e, effect"], k["task 7e, low"], k["task 7e, high"])}</tr>'
        elif k.term in names:
            out += f'<tr><th scope="row" class="name">{names[k.term]}</th>{cell(k.coefficient, k.low, k.high, two)}{cell(k["task 7e, coefficient"], k["task 7e, low"], k["task 7e, high"], two)}</tr>'
    return out


# ---------------------------------------------------------------- where the gap comes from

def recent():
    d = pd.read_csv(OUT / "project_gap_sites.csv")
    d["more"] = 100 * (d["recent / all"] - 1)
    return "".join(f'<div><h3>{name}</h3>' + "".join(f'<div class="far"><span class="n">{RINGS[v.ring]}</span><div><div class="b s" data-tip="{name}, {RINGS[v.ring].lower()}|{two(v["recent / all"])} times all buildings on the same sites|{v.sites:.0f} sites"><i style="width:{100 * v.more / d.more.max():.1f}%"></i><span>{sign(v.more)}%</span></div></div></div>'
                                                         for _, v in d[d.set == k].iterrows()) + "</div>" for k, name in RECORDS.items())


def given():
    d, told, check = pd.read_csv(OUT / "project_gap_pluto.csv"), {"within 6 km": "1.8", "beyond 16 km": "1.2"}, {"within 6 km": "1.45", "6 to 16 km": "1.45", "beyond 16 km": "1.24"}      # the check was made by somebody else
    return "".join(f'<tr><th scope="row" class="name">{v.km[0].upper() + v.km[1:]}<small>{v.sites:.0f} sites</small></th><td>{told.get(v.km, "–")}</td><td><strong>{two(v["recent / all"])}</strong></td><td>{check[v.km]}</td><td>{two(v["recent / all, recorded floors"])}</td></tr>' for _, v in d.iterrows())


# ---------------------------------------------------------------- one site

now, before = pd.read_csv(OUT / "project_example.csv").set_index(["change", "u kept"]), pd.read_csv(OUT / "spatial_example.csv")
before = before[before.outcome == FLOORS].set_index(["change", "u kept"])


def site(e):
    x = Axis(1.25, 16, [2, 4, 8, 16])
    return x.top() + "".join(row(name, "", x.lines() + x.bar(v["lowest tenth"], v["top tenth"], "r") + x.dot(v.middle, "m"), one(v.middle), f"{name}|{one(v.middle)} floors ({one(v['lowest tenth'])} to {one(v['top tenth'])})") for k, name in CHANGES.items() for v in [e.loc[(k, 0.)]])


def site_table():
    return "".join(f'<tr><th scope="row" class="name">{name}</th>' + "".join(f"<td>{span(now.loc[(k, u)])}</td>" for u in (0., .5, 1.)) + f"<td>{span(before.loc[(k, 0.)])}</td></tr>" for k, name in CHANGES.items())


def around():
    a = pd.read_csv(OUT / "project_example_around.csv", index_col=0)
    return "".join(f'<tr><th scope="row" class="name">{k[0].upper() + k[1:]}</th>' + "".join(f"<td>{sign(v)}%</td>" for v in a.loc[k]) + "</tr>" for k in a.index)


# ---------------------------------------------------------------- the figures in the sentences

def said():
    v, ratio, g = versions.loc["all drawn"], drawn["observed / middle"], pd.read_csv(HERE / "project_gap.csv").query("list == 'drawn'")
    over, usual, near = ratio > 1, lambda d: average(d.observed / d["an ordinary place"]), g["project / recent around"]
    half = 2.06 * np.log(near).std() / np.sqrt(len(near))
    at, change = lambda k: now.loc[(k, 0.), "middle"], lambda e, k: sign(100 * (e.loc[(k, 0.), "middle"] / e.loc[("as it is", 0.), "middle"] - 1))
    same = drawn.merge(g[["project", "city"]], on=["project", "city"], how="left", indicator=True)["_merge"].eq("both").to_numpy()
    towers, ground = drawn.city.isin(["seoul", "istanbul"]), pd.read_csv(OUT / "project_gap_ground.csv").query("which == 'within 6 km'").set_index("built").share
    return {"ground new": f"{100 * ground['since 2010']:.0f}%", "ground old": f"{100 * ground['before']:.0f}%", "of": len(drawn), "ratio": two(v["observed / middle"]), "ratio short": one(v["observed / middle"]), "known ratio": two(average(known["observed / middle"])), "known short": one(average(known["observed / middle"])), "lowest": one(ratio.min()), "highest": one(ratio.max()), "close": int(ratio.between(.8, 1.25).sum()),
            "inside": int(drawn.inside.sum()), "above": int((over & ~drawn.inside).sum()), "below": int((~over & ~drawn.inside).sum()), "towers above": int((towers & over & ~drawn.inside).sum()), "half more": int((ratio > 1.5).sum()), "usual": two(usual(drawn)), "usual known": two(usual(known)), "taller": int((drawn.observed > drawn["an ordinary place"]).sum()),
            **{f"usual {k}": two(usual(drawn[drawn.ring == k])) for k in RINGS}, "with u": two(versions.loc["with all of today's u", "observed / middle"]), "recent": two(average(near)), "recent low": two(average(near) * np.exp(-half)), "recent high": two(average(near) * np.exp(half)), "records": len(g), "recent taller": int((near > 1).sum()),
            "records in the equation": two(average(ratio[same])), "others in the equation": two(average(ratio[~same])), "others": int((~same).sum()), "rebuilt": two(versions.loc["on rebuilt land", "observed / middle"]), "new": two(versions.loc["on new land", "observed / middle"]), "outer": two(v["ring 3"]),
            "over": f"{(drawn['top tenth'] / drawn['lowest tenth']).median():.0f}", "observed today": one(now["observed today"].iloc[0]), "simple there": one(now["simple rule"].iloc[0]), "areas": f"{len(pd.read_csv(HERE / 'planned_projects_log.csv')):,}", "well connected": int((drawn["rail station"] >= CHANGE["rail station"][1]).sum()), "station": change(now, "new station"), "centre": change(now, "new centre"), "both": change(now, "both"), "station before": change(before, "new station"), "centre before": change(before, "new centre"), "both before": change(before, "both"),
            "site": one(at("as it is")), "simple": two(average(drawn.observed / drawn.around)), "closer": int((np.abs(drawn.middle / drawn.observed - 1) < np.abs(drawn["simple rule"] / drawn.observed - 1)).sum()), "miss": f"{v['typical miss, %']:.0f}", "miss simple": f"{v['typical miss of the simple rule, %']:.0f}"}


if __name__ == "__main__":
    look = (HERE / "spatial_page.html").read_text()
    head, tail = look.split("<main>")[0], "</main>" + look.split("</main>")[1]
    head = re.sub(r"<title>.*?</title>", "<title>Finished projects in the height model</title>", head)
    head = re.sub(r'(<meta name="claude:search" content=").*?(">)', r"\1A research page on 101 finished masterplan projects in 24 cities, drawn by a rule, against a spatial model of building height. The reader sees four tests, all projects in three rings with observed and expected floors, the coefficients with their ranges, and one site in Cairo. White page, blue dots on grey bars, yellow mark.\2", head)
    body = (HERE / "project_page.html").read_text()
    style, body = body.split("</style>")
    fill = {**said(), "TESTS": tests(), "BESIDE": beside(), "RINGS": rings(), "LIST": whole_list(), "KNOWN": famous(), "OWN": effects(["a project", "a project, minutes", "a project, rail station"]), "IN_ALL": effects(["minutes, for a project", "rail station, for a project"]),
            "ANY": effects(["rail station", "minutes to main centre", "park", "tram stop", "water", "slope", "street junctions", "main centres"]), "COEFFICIENTS": coefficient_table(), "RECENT": recent(), "GIVEN": given(), "SITE_NOW": site(now), "SITE_BEFORE": site(before), "SITE_TABLE": site_table(), "AROUND": around(), "SOURCE": SOURCE}
    page = head.replace("</style>", style.replace("<style>", "") + "</style>") + "<main>" + re.sub(r"\{\{(.+?)\}\}", lambda q: str(fill[q[1]]), body) + tail
    (DOCS / "planned_projects.html").write_text(page)
    try:
        pictures = PICTURES.replace("spatial_${id}", "planned_${id}")
        subprocess.run(["node", "-e", pictures, str(DOCS / "planned_projects.html"), str(DOCS / "images")], check=True, capture_output=True, text=True, timeout=100)
        print("docs/images/planned_projects.png, planned_effects.png, planned_example.png")
    except (OSError, subprocess.SubprocessError) as e:
        print("no pictures: they need node and Playwright", str(getattr(e, "stderr", e))[:300])
    print(f"docs/planned_projects.html {len(page.encode()) / 1e3:.0f} kB")
