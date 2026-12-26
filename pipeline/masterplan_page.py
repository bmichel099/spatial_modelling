"""The page of one site, for readers without statistics. Made from the figures of masterplan.py (result.json) and nothing else. It holds its own map and asks nothing
from the internet when it is opened. What it has to say, and when: docs/masterplan_tool.md, sections 4 to 9 and 12."""
from datetime import date
from html import escape as esc
from math import ceil, floor, log, log10

FLOORS, TALL, COVER, AREA, MODEL = "average floors", "tall floors", "coverage of usable land", "floor area per usable land", "height model"
DOCS = "https://github.com/bmichel099/spatial_modelling/blob/main/docs/"
HILLY = "Istanbul and São Paulo, the two hilliest cities by the median slope of their built places, point the other way."

# ---------------------------------------------------------------- numbers and small pieces

fl = lambda x: f"{x:.1f}" if x < 9.95 else f"{x:.0f}"
pct = lambda x: f"{100 * x:.0f}%"
SIZE = {"9 ha": "10 ha"}                                                                              # places of 9 ha in the tables, about 10 ha in words
SHOW = {FLOORS: fl, TALL: fl, COVER: pct, AREA: lambda x: f"{x:.2f}"}
CALLED = {FLOORS: "Average floors", COVER: "Ground covered by buildings", AREA: "Floor area per usable land", TALL: "The tallest tenth"}
big = lambda x: f"{round(x, 2 - floor(log10(x))):,.0f}"                                                 # three figures: 484,000
ha = lambda m2: f"{m2 / 1e4:.1f} ha" if m2 < 99500 else f"{m2 / 1e4:.0f} ha"
km = lambda x: "over 5 km" if x > 4.95 else f"{x:.1f} km"
change = lambda x: f"{round(100 * (x - 1)):+d}%".replace("+0%", "0%").replace("-", "−")
listed = lambda t: " and ".join([", ".join(t[:-1]), t[-1]] if len(t) > 1 else t)
link = lambda url, text: f'<a href="{url}" rel="noreferrer">{text}</a>'
name = lambda s: esc(s.title() if s.isupper() and len(s) > 5 else s)
notice = lambda kind, head, text: f'<li class="{kind}"><b>{head}</b> {text}</li>'
section = lambda head, *body: f"<section><h2>{head}</h2>{''.join(body)}</section>"


def table(head, rows, cls=""):
    """A table that turns into short blocks on a phone, each value with the name of its column."""
    cell = lambda i, v: f"<th scope=row>{v}</th>" if i == 0 else f'<td data-l="{head[i]}">{v}</td>'
    body = "".join(f'<tr class="{c}">{"".join(cell(i, v) for i, v in enumerate(row))}</tr>' for c, row in rows)
    return f'<table class="{cls}"><thead><tr>{"".join(f"<th scope=col>{h}</th>" for h in head)}</tr></thead><tbody>{body}</tbody></table>'


def axis(top):
    """The end of a scale from zero, and round numbers along it."""
    step = next(s for s in (.5, 1, 2, 5, 10, 20, 50, 100) if top / s <= 6)
    return top * 1.04, step, [step * i for i in range(ceil(top * 1.04 / step))]


# ---------------------------------------------------------------- the parts of the page

def works(r, k=FLOORS):
    return not r["check"][k]["signs"]


def stations(r):
    return "the new stations" if len(r["plan"]["stations"]) > 1 else "the new station"


def alerts(r):
    """What changes how the figures may be read. It comes before them."""
    out, city, f, c, main = [], esc(r["city"]), r["figures"][FLOORS], r["centres"], r["check"][FLOORS]
    if not works(r):
        out.append(notice("stop", f"The model does not work in {city}.", f"We tested it on {main['sites']:,} places there that it had not seen. On average floors it typically missed by {main[MODEL]:.0f}%, and the city average alone by "
                          f"{main['city average']:.0f}%. Its range held {main['inside']:.0f} in 100 places instead of 80. So the expected figure is worth little more than the city average, {fl(f['city'])} floors. "
                          f'Look at the <a href="#places">ten similar places</a> instead.'))
    measured = {"published": "the published centres", "entered": listed([esc(x) for x in c["entered"]])}[c["main"]]
    for q in c["beside"]:
        other, gap, flips = f"{'the historic centre' if q['name'] == 'historic' else listed([esc(x) for x in c['entered']]) + ' as well'}", q[FLOORS] / f["expected"], bool(q["check"][FLOORS]["signs"]) != bool(main["signs"])
        if abs(gap - 1) > .1 or flips:
            both = f" The model {'works' if works(r) else 'fails'} in {city} with the first and {'fails' if works(r) else 'works'} with the second." if flips else ""
            out.append(notice("stop", "Much hangs on the choice of centre.", f"Measured to {measured}, we expect {fl(f['expected'])} floors on average. Measured to {other}, it would be {fl(q[FLOORS])} ({change(gap)}).{both}"))
    if odd := [k for k, s in r["similar"]["score"].items() if s["score"] > s["limit"]]:
        out.append(notice("stop", "This site is unlike the places we know.", f"In the conditions that count for {listed([CALLED[k].lower() for k in odd])}, it is further from its nearest match in other cities than 95 in 100 places are. Treat {'these figures' if len(odd) > 1 else 'that figure'} as a guess."))
    return f'<ul class="notes">{"".join(out)}</ul>' if out else ""


def scale(caption, rows, dashed, p):
    """Average floors on one scale from zero, one row each: colour, name, what it is, value, (low, high and, if there is one, the mark of the top tenth). dashed: a line through all
    rows. p: the proposal."""
    end, step, ticks = axis(max([p or 0, *(x for *_, v, b in rows for x in (v, *(b or ())) if x)]))
    at = lambda x: f"left:{100 * x / end:.2f}%"
    line = f'<i class="mean" style="{at(dashed)}"></i>' + (f'<i class="asked" style="{at(p)}"></i>' if p else "")

    def row(kind, head, sub, value, band):
        marks = f'<i class="band" style="{at(band[0])};width:{100 * (band[1] - band[0]) / end:.2f}%"></i>' if band else ""
        marks += f'<i class="tick" style="{at(band[2])}"></i>' if band and len(band) > 2 else ""
        marks += f'<i class="dot" style="{at(value)}"></i>' if value else ""
        text = (f"<b>{fl(value)}</b>" if value else "") + (f"<small>{fl(band[0])} – {fl(band[1])}</small>" if band else "")
        return f'<div class="row {kind}"><span class="name">{head}<small>{sub}</small></span><span class="track">{line}{marks}</span><span class="value">{text}</span></div>'
    numbers = "".join(f'<i style="{at(t)}">{t:g}</i>' for t in ticks)
    asked = f'<i class="flag{" east" if p > .8 * end else ""}" style="{at(p)}">Proposal {fl(p)}</i>' if p else ""
    return (f'<figure class="scale" style="--step:{100 * step / end:.3f}%"><figcaption>Average floors <small>{caption}</small></figcaption>'
            f'<div class="row axis top"><span></span><span class="track">{asked}</span><span></span></div>{"".join(row(*q) for q in rows)}<div class="row axis"><span></span><span class="track">{numbers}</span><span></span></div></figure>')


def overview(r):
    """Every estimate of average floors on one scale."""
    f, s, c, p, city = r["figures"][FLOORS], r["similar"], r["centres"], r["proposed"], esc(r["city"])
    held = "8 in 10 such places" if works(r) else f"held {r['check'][FLOORS]['inside']:.0f} in 100 here"
    rows = [("grey", f"{city} today", "the average building", f["city"], None), ("blue", "Expected here", "without a new station" if r["station"] else held, f["expected"], (f["low"], f["high"]))]
    if t := r["station"]:
        rows.append(("orange", f"With {stations(r)}", f"0 to {change(t['high'])}, {change(t['central'])} in the middle", f["expected"] * t["central"], (f["expected"], f["expected"] * t["high"])))
    for q in c["beside"]:
        rows.append(("ring", "With the historic centre" if q["name"] == "historic" else f"With {listed([esc(x) for x in c['entered']])}", "instead" if q["name"] == "historic" else "as a further centre", q[FLOORS], None))
    rows.append(("ring", "With access to jobs", "instead of minutes to a centre", r["jobs"][FLOORS], None))
    for n, k, what in ((s["number"], "floors", "similar places"), (s["recent number"], "recent", "built since 2000")):
        rows.append(("grey", f"{n} {what}", "middle half; mark: top tenth", None, (s[k]["low"], s[k]["high"], s[k]["top"])))
    return scale(f"Dot: best estimate. Bar: its range. Dashed line: {city} today.", rows, f["city"], p)


def site_map(r):
    """The site in its surroundings, as one drawing."""
    m = r["map"]
    W, H = m["width"], m["height"]
    path = lambda k, z="Z": " ".join("M" + "L".join(f"{x} {H - y:.0f}" for x, y in ring) + z for shape in m[k] for ring in shape)
    areas = "".join(f'<path class="{c}" d="{path(k)}"/>' for k, c in (("water", "water"), ("parks", "park"), ("site", "site"), ("new water", "water new"), ("new parks", "park new")) if m[k])
    lines = "".join(f'<path class="line {c}" d="{path(k, "")}"/>' for k, c in (("streets", "street"), ("roads", "road"), ("tracks", "rails"), ("new streets", "street new")) if m[k])
    st = sorted(m["stations"], key=lambda s: (not s["planned"], (s["x"] - W / 2) ** 2 + (s["y"] - H / 2) ** 2))
    circles = "".join(f'<circle class="{"new" if s["planned"] else ""}" cx="{s["x"]}" cy="{H - s["y"]:.0f}" r="{W / (75 if s["planned"] else 115):.0f}"><title>{esc(s["name"] or "Station")}</title></circle>' for s in reversed(st))
    labels, taken = "", []
    for s in st:
        x, y = s["x"] / W, 1 - s["y"] / H
        if s["name"] and len(taken) < 6 and all(abs(x - a) > .3 or abs(y - b) > .07 for a, b in taken):
            taken.append((x, y))
            labels += f'<span class="{"west" if x > .62 else ""}{" new" if s["planned"] else ""}" style="left:{100 * x:.1f}%;top:{100 * y:.1f}%">{name(s["name"])}</span>'
    bar = next(b for b in (2000, 1000, 500, 200, 100) if b < W / 3.5)
    key = [("site", "The site"), *((c, t) for k, c, t in (("water", "water", "Water"), ("parks", "park", "Parks"), ("tracks", "rails", "Railway")) if m[k]), *([("station", "Station")] if any(not s["planned"] for s in st) else []),
           *((c, t) for k, c, t in (("new streets", "street new", "New streets"), ("new water", "water new", "New water"), ("new parks", "park new", "New parks")) if m[k]), *([("station new", "New station")] if any(s["planned"] for s in st) else [])]
    return (f'<figure class="map"><div><svg viewBox="0 0 {W:.0f} {H:.0f}" role="img" aria-label="Map of the site and what lies around it">{areas.replace(chr(60) + "path class=" + chr(34) + "site", lines + chr(60) + "path class=" + chr(34) + "site", 1)}{circles}</svg>{labels}'
            f'<b class="ruler" style="width:{100 * bar / W:.1f}%">{f"{bar / 1000:g} km" if bar >= 1000 else f"{bar} m"}</b></div><figcaption>{"".join(f"<span><i class={chr(34)}{c}{chr(34)}></i>{t}</span>" for c, t in key)}<span>North is up</span></figcaption></figure>')


def top(r):
    f, city, s, p, t = r["figures"][FLOORS], esc(r["city"]), r["similar"]["floors"], r["proposed"], r["station"]
    land, new = r["site"], listed([k for k in ("water", "parks") if r["plan"][k]] or ["nothing"])
    gone = [f"{ha(m2)} {w}" for m2, w in ((land["water"], "water"), (land["parks"], "parks"), (land["steep"], "steeper than 15%"), (land["usable"] - land["usable planned"], f"new {new}")) if m2 > 500]
    if works(r):
        lead = (f'<p class="hero"><b>{fl(f["expected"])}</b> floors on average</p><p class="claim">is what buildings usually have where the conditions are like those of this site. In 8 of 10 such places it is between <b>{fl(f["low"])}</b> and '
                f'<b>{fl(f["high"])}</b>. The average building in {city} has {fl(f["city"])}.</p>')
    else:
        lead = (f'<p class="hero two"><span><b>{fl(f["city"])}</b> floors: the average building in {city}</span><span><b>{fl(f["expected"])}</b> floors: what the model expects here</span></p>'
                f'<p class="claim">The second figure is no better a guess than the first. Its range, {fl(f["low"])} to {fl(f["high"])}, held only {r["check"][FLOORS]["inside"]:.0f} in 100 places of {city} in our test.</p>')
    lead += '<p class="claim">This page shows what is usual, and <a href="#projects">planned projects often stand well above it</a>.</p>'
    if t:
        lead += (f'<p class="claim plan"><b>With {stations(r)}:</b> {fl(f["expected"])} to {fl(f["expected"] * t["high"])} floors, {fl(f["expected"] * t["central"])} in the middle (0 to {change(t["high"])}). '
                 f'Our tests do not settle whether stations make buildings taller, or are put where tall buildings were coming anyway.</p>')
    if p:
        lead += f'<p class="claim plan"><b>The proposal has {fl(p)} floors on average.</b> {READING[(p > s["high"]) + (p > s["top"])][0]} <a href="#places">Similar places</a> show why.</p>'
    made = date.fromisoformat(r["made"])
    return (f'<header><h1>{esc(r["title"])}</h1>{f"<p>{esc(r[chr(97) + chr(98) + chr(111) + chr(117) + chr(116)])}</p>" if r["about"] else ""}<p class="soft">{city} · {ha(land["area"])}, of which {ha(land["usable planned"])} can be built on'
            f'{f" (not counted: {listed(gone)})" if gone else ""} · {made.day} {made:%B %Y}</p></header>{alerts(r)}<div class="lead"><div>{lead}</div>{site_map(r)}</div>{overview(r)}')


READING = [("The conditions commonly go with this height.", "Nothing more about the conditions"),
           ("Some similar places reach it.", "What those places have, and how the plan provides it"),
           ("The conditions alone do not explain it.", "Another reason, such as a new centre, scarce land or a landmark role")]


def figures(r):
    f, city, t, usable = r["figures"], esc(r["city"]), r["station"], r["site"]["usable planned"]
    head = ["", "Expected here", "Range", *([f"With {stations(r)}"] if t else []), f"{city} today"]
    means = {FLOORS: "floor area divided by the ground that buildings cover", COVER: "share of the usable land", AREA: "average floors × ground covered. Streets count as land, so a floor area ratio per plot would be higher", TALL: "floors that the tallest tenth of the floor area reaches"}
    rows = []
    for k in (FLOORS, COVER, AREA):
        x, show = f[k], SHOW[k]
        with_it = f"{show(x['expected'])} to {show(x['expected'] * t['high'])}<small>{show(x['expected'] * t['central'])} in the middle</small>" if t and k != COVER else "no change"
        rows.append(("", [f"{CALLED[k]}<small>{means[k]}</small>" + ("" if works(r, k) else f'<small class="weak">Does not work in {city}: <a href="#trust">see the test</a></small>'), f"<b>{show(x['expected'])}</b>", f"{show(x['low'])} to {show(x['high'])}",
                          *([with_it] if t else []), show(x["city"])]))
    x = f[AREA]
    rows.append(("", [f"Total floor area<small>on {ha(usable)} of usable land</small>", f"<b>{big(x['expected'] * usable)}&nbsp;m²</b>", f"{big(x['low'] * usable)} to {big(x['high'] * usable)}&nbsp;m²",
                      *([f"{big(x['expected'] * usable)} to {big(x['expected'] * t['high'] * usable)}&nbsp;m²"] if t else []), "–"]))
    if x := f.get(TALL):
        rows.append(("", [f"{CALLED[TALL]}<small>{means[TALL]}</small>", f"<b>{fl(x['expected'])}</b>", f"{fl(x['low'])} to {fl(x['high'])}", *(["no credit agreed"] if t else []), fl(x["city"])]))
        after = "Read tall floors only together with their range."
    else:
        after = f"<b>Tall floors cannot be used in {city}</b>, because our check failed there ({'; '.join(r['check'][TALL]['signs'])}). Look at the <a href='#places'>ten similar places</a> instead."
    return section("The figures", table(head, rows), f'<p class="soft">{after} The ranges come from places of about {SIZE.get(r["places of"], r["places of"])} in the {r["third"]} third of their city by expected height, like this site. In cities that the model had not seen, they held 8 in 10 such places; '
                                         f'in {city}, {r["check"][FLOORS]["inside"]:.0f} in 100 on average floors.</p>')


def keep_in_mind(r):
    """What to check or to add, beside figures that can be used as they are."""
    out, city, s, few, f = [], esc(r["city"]), r["site"], r["average streets"], r["figures"]
    if s["outside"] > .05:
        out.append(notice("look", "Part of the site was not measured.", f"{pct(s['outside'])} of it lies outside our study area of {city}. The figures rest on the rest."))
    if r["new neighbourhood"]:
        out.append(notice("look", "The expected floors may be low.", "Most of this land was unbuilt in 2000. In our tests such sites had 11% more floors than expected (range −3 to +27%). The ranges held only 72 in 100 of them on ground covered and 74 in 100 on floor area, instead of 80. Nothing is adjusted."))
    if few:
        out.append(notice("look", "There are few streets today.", f"The site has less than half the street junctions of an average built place in {city}. With average streets, buildings would cover {pct(few[COVER])} of the usable land "
                          f"instead of {pct(f[COVER]['expected'])}, and the floor area would be {big(few[AREA] * s['usable planned'])} m² instead of {big(f[AREA]['expected'] * s['usable planned'])} m². Average floors stay as they are."))
    if a := r["airport"]:
        left = f"A common limit there is 45 m above the airport, about {a['left']:.0f} m above the ground at the highest part of this site. Many buildings near runways exceed it, but check" if a["left"] else "Check"
        out.append(notice("look", "Check the airport's limits.", f"A runway of {esc(a['name'] or 'an airport')} is {a['km']:.1f} km away. {left} the airport's own limits before settling any height."))
    if s["steep"] > 500 or s["steep in"]:
        out.append(notice("look", "Steep land.", "Land steeper than 15% counts as usable here, because the site file says so." if s["steep in"] else f"{ha(s['steep'])} steeper than 15% is not counted as usable."))
    limit = r["planning limit"]
    out.append(notice("look", "Planning limit:", f"{esc(limit['text'])} <small>Source: {esc(limit['source'])}</small>" if limit else "none entered. Planning rules are not part of the model, so check them before using any height."))
    return section("Before you use these figures", f'<ul class="notes">{"".join(out)}</ul>')


def plan(r):
    """What was entered, and what it is credited with."""
    p, f, t, c, s = r["plan"], r["figures"], r["station"], r["conditions"], r["site"]
    rows = []
    if new := p["stations"]:
        where = lambda q: f"{esc(q['name'])}: {'on the site' if q['km'] < .05 else km(q['km']) + ' away'}, reaches {q['reach']:.0f} others within 30 minutes"
        rows.append(("", ["New stations" * (len(new) > 1) or "New station", f"0 to {change(t['high'])}, {change(t['central'])} in the middle", "nothing", "–"]))
        rows[-1][1][0] += "".join(f"<small>{where(q)}</small>" for q in new)
    if p["streets"]:
        rows.append(("", [f"New streets<small>junctions within 800 m on foot: {c['junctions planned']:.0f} instead of {c['junctions'][0]:.0f}</small>", "nothing", f"{pct(f[COVER]['today'])} → {pct(f[COVER]['expected'])}<small>{change(f[COVER]['expected'] / f[COVER]['today'])}</small>", "–"]))
    if p["water"] or p["parks"]:
        rows.append(("", [f"New {listed([k for k in ('water', 'parks') if p[k]])}" + (f"<small>{ha(p['small'])} in small pieces (water up to 10 ha, parks up to 5 ha) stay part of the land, as everywhere else</small>" if p["small"] else ""), "nothing", "nothing", f"{ha(s['usable'])} → {ha(s['usable planned'])}"]))
    if not rows:
        return section("What a plan could add", f"<p>No plan was entered, so the figures show the site as it is today. A new station would be credited with 0 to {change(1 + r['station credit']['high'])} on average floors, and new streets with more ground covered. "
                       "New water and parks only take usable land away. A shorter trip to a centre or a tram stop earns nothing.</p>")
    more = ""
    if t:
        more = (f"<p>The full credit of {change(1 + r['station credit']['high'])} belongs to a station within 400 m on foot that reaches 40 others. A site gets less where parts of it are further away or a station exists already. <b>We cannot tell whether a station makes buildings taller, or whether stations "
                f"are put where taller buildings were coming anyway:</b> {link(DOCS + 'two_new_cities.md', 'our test of what came first')} does not settle it. So count on the result without {stations(r)}, and read the credit as a possibility.</p>")
    return section("What the plan is credited with", table(["In the plan", "Average floors", "Ground covered", "Usable land"], rows), more)


def why(r):
    """From the average building of the city to the site, line by line."""
    c, city, f, centres = r["conditions"], esc(r["city"]), r["figures"], r["centres"]
    to = listed([esc(x) for x in (centres["entered"] if centres["main"] == "entered" else dict.fromkeys(centres["published"]))])
    station = [f"{km(a)}, reaches {n:.0f} others" for a, n in zip(c["station km"], c["station reach"])]
    trams = [km(x) for x in c["tram km"]] if c["tram km"] else ["no trams"] * 2
    read = [("Minutes by car to a main centre", to, [f"{x:.0f} min" for x in c["minutes"]]), ("Rail or metro station", "distance, and stations within 30 minutes", station), ("Tram stop", "", trams),
            ("Street junctions", "within 800 m on foot", [f"{c['junctions planned']:.0f} (plan)" if r["plan"]["streets"] else f"{c['junctions'][0]:.0f}", f"{c['junctions'][1]:.0f}"]), ("Water", "above 10 ha", [km(x) for x in c["water km"]]),
            ("Park", "above 5 ha", [km(x) for x in c["park km"]]), ("Slope*", "", [f"{x:.1f}%" for x in c["slope"]]), ("The area around", "the same conditions beyond the site", ["–", "–"])]
    widest = max(abs(log(q["floors"])) for q in r["contributions"])
    bar = lambda x: f'<span class="push"><i style="{"left" if x >= 1 else "right"}:50%;width:{50 * abs(log(x)) / widest:.1f}%"></i></span>{change(x)}'
    rows = [("", [f"{head}<small>{sub}</small>", here, there, bar(q["floors"]), change(q["coverage"])]) for (head, sub, (here, there)), q in zip(read, r["contributions"])]
    total = [f[k]["expected"] / f[k]["city"] for k in (FLOORS, COVER)]
    rows.append(("sum", ["All lines multiplied", "", "", f'<span class="push none"></span>{change(total[0])}', change(total[1])]))
    return section("Why this figure", f"<p>We start from the average building in {city}, {fl(f[FLOORS]['city'])} floors, and multiply by one line after the other. The result is {fl(f[FLOORS]['expected'])}. The heights around the site play no part.</p>",
                   table(["Condition", "Here", f"Average building in {city}", "Average floors", "Ground covered"], rows, "lines"),
                   f'<p class="soft">Closeness to a centre describes where tall buildings stand. It is not an effect, so a road that shortens the trip earns a plan nothing. On floors, only the rail station passes our tests; trams are borderline, and streets, water, parks and slope show nothing clear. '
                   f"On ground covered, streets pass; stations, trams, water and slope are borderline, and parks show nothing clear. *Slope: {HILLY}</p>")


def projects(r):
    """What finished projects reached against the buildings around them. A record, apart from the expected floors."""
    q, city, area, head = r["benchmark"], esc(r["city"]), r["site"]["area"], '<span id="projects">What finished projects reached</span>'
    if "floors" not in q:
        return section(head, f"<p>Buildings cover only {100 * q['covered']:.1f}% of the land within 900 m of this site. That is too little to hold a project against, so there is no benchmark here.</p>")
    around, drawn, known, both, own = q["floors"], q["drawn"], q["known"], q["all drawn"], q["own city"]
    third, lines = {1: "inner", 2: "middle", 3: "outer"}[q["ring"]], ("low", "middle", "high")
    kinds = [("project", drawn, f"{drawn['projects']} planned projects", f"{third} third of their city, like this site"), ("known", known, f"{known['projects']} well-known projects", "what such projects reached, not what is usual")]
    rows = [("grey", "Around this site today", "buildings within 900 m", around, None), *((kind, name_, sub, around * k["middle"], (around * k["low"], around * k["high"])) for kind, k, name_, sub in kinds)]
    cells = [("", [f"{name_}<small>{sub}</small>", *(f"<b>{fl(around * k[x])}</b><small>{k[x]:.2f} times the floors around</small>" for x in lines)]) for _, k, name_, sub in kinds]
    size = "" if 1e5 <= area <= 4e6 else f"The projects cover 10 to 400 ha and this site {ha(area)}, so take more care. "

    def of_the_city():
        """Where the projects drawn in the city itself stand."""
        if not own:
            return f"No project was drawn in {city}."
        n, at = int(own["projects"]), {x: int(own[x]) for x in ("inside", "below", "above") if own[x]}
        if len(at) == 1:
            stand = {"inside": "lie{} inside {} bar", "below": "stand{} below {} bar", "above": "stand{} above {} bar"}[[*at][0]]
            return f"<b>{f'All {n} projects' if n > 1 else 'The one project'} drawn in {city} {stand.format(*(('', 'their') if n > 1 else ('s', 'its')))}.</b>"
        first, *rest = [f"{k} {x}" for x, k in at.items()]
        return f"<b>Of the {n} projects drawn in {city}, {listed([first.replace(' ', ' lies ' if first[:2] == '1 ' else ' lie ', 1), *rest])}.</b>"
    return section(head, "<p><b>This is a record of what was built, not a forecast.</b> It stands apart from the expected floors and changes nothing in them. It does not show what a new station or a new centre would add.</p>",
                   f"<p>The buildings within 900 m of this site have <b>{fl(around)}</b> floors on average. We measured {link(DOCS + 'planned_projects.md', str(both['projects']) + ' finished projects')} in {both['cities']} cities "
                   f"in the same way. They were drawn by a rule that does not look at height. {drawn['projects']} of them lie in the {third} third of their city by minutes to its largest main centre, as this site does. Below, the {fl(around)} floors are multiplied by what these {drawn['projects']} reached.</p>",
                   scale("Dot: the average project. Bar: from one in ten below to one in ten above. Dashed line: around this site today.", rows, around, r["proposed"]), table(["", "One in ten below", "Average", "One in ten above"], cells),
                   f"<p>The {known['projects']} well-known projects were listed because people know them. So their line shows what such projects reached, not what is usual.</p>",
                   f"<p><b>Does it hold?</b> We made such a bar for every drawn project, with the figures from the other cities only. Of these {drawn['projects']}, {drawn['inside']} lie inside their bar, and of all {both['projects']}, {both['inside']}. 8 in 10 would be right. {of_the_city()}</p>",
                   f'<p class="soft">{size}Of the floor area around this site, {pct(q["recorded"])} has recorded floors. The rest is estimated.</p>')


def similar(r):
    """The hundred most similar places as dots, how to read a proposed height against them, and ten of them by name."""
    s, city, p, f = r["similar"], esc(r["city"]), r["proposed"], r["figures"][FLOORS]
    end, step, ticks = axis(max(*s["each"], p or 0, f["expected"]))
    n = 60
    w = 1000 / n
    piles = {}
    for x in s["each"]:
        piles.setdefault(int(x / end * n), []).append(x)
    H = max(len(v) for v in piles.values()) * w + 14
    dots = "".join(f'<circle cx="{(k + .5) * w:.1f}" cy="{H - (i + .5) * w:.1f}" r="{w * .42:.1f}"><title>{fl(x)} floors</title></circle>' for k, v in piles.items() for i, x in enumerate(v))
    at, q = lambda x: 1000 * x / end, s["floors"]
    zones = f'<rect class="z0" width="{at(q["high"]):.1f}" height="{H:.0f}"/><rect class="z1" x="{at(q["high"]):.1f}" width="{at(q["top"]) - at(q["high"]):.1f}" height="{H:.0f}"/>'
    marks = "".join(f'<line class="{c}" x1="{at(x):.1f}" x2="{at(x):.1f}" y2="{H:.0f}"/>' for c, x in (("asked", p), ("expected", f["expected"])) if x)
    numbers = "".join(f'<i style="left:{100 * t / end:.2f}%">{t:g}</i>' for t in ticks)
    zone = [f"Up to {fl(q['high'])} floors", f"{fl(q['high'])} to {fl(q['top'])} floors", f"Above {fl(q['top'])} floors"]
    rows = [("here" if p and (p > q["high"]) + (p > q["top"]) == i else "", [f'<i class="zone z{i}"></i>{zone[i]}' + (f"<small>the proposal, {fl(p)}</small>" if p and (p > q["high"]) + (p > q["top"]) == i else ""), *READING[i]]) for i in range(3)]
    key = f'<span><i class="line-key expected"></i>Expected here, {fl(f["expected"])}</span>' + (f'<span><i class="line-key asked"></i>The proposal, {fl(p)}</span>' if p else "")
    one = lambda e: [link(f"https://www.openstreetmap.org/#map=15/{e['lat']:.4f}/{e['lon']:.4f}", name(e["name"])) + f"<small>{esc(e['city'])}</small>", f"{fl(e['floors'])}<small>{'recorded' if e['recorded'] else 'estimated'}</small>",
                     change(e["relative"]), fl(e["tall"]), "yes" if e["recent"] else "no"]
    return (section("How to read a proposed height", f"<p>Each dot is one of the {s['number']} places in other cities whose conditions are most like those of this site. They lie in {s['cities']} cities. Their heights are scaled to {city}: a place with twice the average of its own city is shown at twice the average of {city}.</p>",
                    f'<figure class="dots"><svg viewBox="0 0 1000 {H:.0f}" role="img" aria-label="Average floors of the {s["number"]} most similar places">{zones}{dots}{marks}</svg><div class="track">{numbers}</div><figcaption><span>Average floors</span>{key}</figcaption></figure>',
                    table(["The proposal has", "What it means", "What the team should show"], rows),
                    f"<p>Of these places, {({0: 'none', 1: 'one'}).get(s['recent among'], s['recent among'])} {'was' if s['recent among'] == 1 else 'were'} built mostly since 2000. Among the {s['recent number']} most similar places that were, the middle half has {fl(s['recent']['low'])} to {fl(s['recent']['high'])} floors, and the top tenth starts at {fl(s['recent']['top'])}.</p>",
                    f"<p>{'<b>In ' + city + ' this reading is weak,</b> as the model does not work there. ' if not works(r) else ''}We tried the two marks on the {s['marks held']['places']:,} places of {city} itself: {100 * s['marks held']['high']:.0f} in 100 lie below the first one "
                    f"(75 would be right) and {100 * s['marks held']['top']:.0f} in 100 below the second (90 would be right).</p>")
            + section('<span id="places">Ten similar places to look at</span>', table(["Place", "Average floors", "Compared with its city", "Tallest tenth", "Built mostly since 2000"], [("", one(e)) for e in s["examples"]], "short"),
                      f'<p class="soft">The nearest matches with a name, at most two per city. Each is an area of about {SIZE.get(r["places of"], r["places of"])} around the point on the map, with its own floors, not scaled. Cities differ in height, so read "Compared with its city" first. Recorded: at least half of its floor area comes from floors or heights on the open map. The names open OpenStreetMap.</p>'))


def trust(r):
    city, c = esc(r["city"]), r["check"]
    rows = [("", [CALLED[k], *(f"{c[k][m]:.0f}%" for m in (MODEL, "distance alone", "city average")), f"{c[k]['inside']:.0f}&nbsp;in&nbsp;100", "Works" if works(r, k) else f"<strong>Does not work:</strong> {'; '.join(c[k]['signs'])}"]) for k in (FLOORS, COVER, AREA, TALL)]
    alone = "On average floors the first two are alike: here the distance to a centre does most of the work, and the other conditions add little." if works(r) and c[FLOORS][MODEL] > .95 * c[FLOORS]["distance alone"] else ""
    return section(f'<span id="trust">How far to trust this in {city}</span>', f"<p>We hid {city} from the model and let it guess {c[FLOORS]['sites']:,} places of about 70 ha there. The table shows by how much a typical guess missed: half of the guesses were closer, half were further off. Beside it stand two simpler guesses.</p>",
                   table(["", "This model", "Distance to a centre alone", "City average everywhere", "Its range held", "Verdict"], rows), f"<p>{alone}</p>" if alone else "")


def limits(r):
    return section("What this page cannot tell you", "<ul>" + "".join(f"<li>{x}</li>" for x in (
        "<b>It describes, it does not promise.</b> It says what goes with a set of conditions. It is not a permission, a limit or a forecast of demand.",
        "<b>Planning rules are inside the figures.</b> Where rules are strict, the model shows what was allowed, not what could be built.",
        "<b>Towers are often missing or too low in the open data,</b> so expect the tallest places to come out too low.",
        "<b>It works for areas, not plots.</b> How the floors are shared between towers and lower buildings stays a design decision.",
        "<b>A new centre is a judgement.</b> The model gives no credit for it, nor for a tram stop or a shorter trip to a centre. Argue it with real examples.",
        "<b>It looks at one city at a time.</b> It cannot say whether the city as a whole could be taller, or whether growth here comes from elsewhere in the city.")) + "</ul>") + (
        f'<footer><p>Rules, tests and sources of the method: {link(DOCS + "masterplan_tool.md", "The masterplan tool")} and {link(DOCS + "height_model.md", "The height model")}.</p><p>Buildings, streets, stations, water, parks and names: Overture Maps Foundation, © OpenStreetMap contributors. '
        "Floors that no map records are estimated. Built-up land and heights: GHSL (European Commission, Joint Research Centre) and Chen et al. 2025. Business centres: Ahlfeldt, Albers and Behrens, Prime Locations. Terrain: produced using Copernicus WorldDEM-30 © DLR e.V. 2010–2014 and "
        "© Airbus Defence and Space GmbH 2014–2018, provided under COPERNICUS by the European Union and ESA; all rights reserved.</p></footer>")


CSS = """
:root{color-scheme:light dark;--bg:light-dark(#fff,#191919);--ink:light-dark(#191919,#efefef);--soft:light-dark(#595959,#ababab);--line:light-dark(#e2e1de,#3b3b3b);--panel:light-dark(#f4f3f0,#242424);
--blue:light-dark(#257de0,#338ced);--band:light-dark(#b6d5f8,#17508f);--orange:light-dark(#e0601f,#f07a3c);--peach:light-dark(#f9cdb4,#7a3d1d);--grey:light-dark(#858585,#8f8f8f);--pale:light-dark(#d6d6d6,#4a4a4a);
--teal:light-dark(#00a383,#00a888);--mint:light-dark(#b3e8dc,#0c5247);--stop:light-dark(#c9302f,#ef6b6b);--look:light-dark(#fbb315,#fbb315);--water:light-dark(#cbe2f3,#1f3c50);--park:light-dark(#d9e9cf,#273d2a);--street:light-dark(#dddad4,#3a3a3a);--road:light-dark(#b8b3a9,#626262);--track:light-dark(#6f6b64,#a5a5a5)}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0;print-color-adjust:exact;-webkit-print-color-adjust:exact}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.5 "Schibsted Grotesk",system-ui,-apple-system,"Segoe UI",Roboto,Arial,sans-serif}
main{max-width:1160px;margin:auto;padding:clamp(20px,4vw,52px) max(16px,4vw)}
h1{font-size:clamp(30px,4.4vw,48px);line-height:1.06;letter-spacing:-.015em;margin:0 0 10px}h2{font-size:24px;line-height:1.2;margin:0 0 10px}
p{margin:0 0 12px;max-width:74ch}a{color:inherit;text-underline-offset:2px}small{display:block;font-size:13px;line-height:1.35;color:var(--soft);font-weight:400}.soft,footer{color:var(--soft);font-size:14px}
section{margin-top:52px}section ul{margin:0;padding-left:20px;max-width:78ch}section li{margin-bottom:6px}footer{margin-top:52px;border-top:1px solid var(--line);padding-top:16px}footer p{max-width:none}
.notes{list-style:none;padding:0!important;margin:18px 0 0;max-width:none!important;display:grid;gap:8px}.notes li{margin:0;padding:12px 16px 12px 46px;background:var(--panel);border-radius:6px;position:relative}
.notes li::before{content:"!";position:absolute;left:14px;top:13px;width:21px;height:21px;border-radius:50%;background:var(--look);color:#191919;font:700 14px/21px sans-serif;text-align:center}.notes .stop::before{background:var(--stop);color:light-dark(#fff,#191919)}.notes small{display:inline}
.lead{display:grid;grid-template-columns:minmax(0,5fr) minmax(0,6fr);gap:20px clamp(24px,4vw,56px);margin-top:28px}
.hero{font-size:24px;line-height:1.15;margin-bottom:8px}.hero b{font-size:clamp(64px,8vw,96px);line-height:.95;letter-spacing:-.03em}.two{display:grid;grid-template-columns:1fr 1fr;gap:20px;font-size:17px}.two b{display:block;font-size:clamp(48px,6vw,72px);margin-bottom:6px}
.claim{font-size:18px;line-height:1.45}.plan{border-left:3px solid var(--orange);padding-left:12px;font-size:16px}
figure{margin:0}.map div{position:relative;overflow:hidden;border-radius:6px;background:var(--panel)}.map svg{display:block;width:100%;height:auto}.map path{stroke:none}
path.water{fill:var(--water)}path.park{fill:var(--park)}path.line{fill:none;vector-effect:non-scaling-stroke;stroke-linejoin:round;stroke:var(--street);stroke-width:.8}path.road{stroke:var(--road);stroke-width:1.8}path.rails{stroke:var(--track);stroke-width:1.1}
path.site{fill:var(--blue);fill-opacity:.16;stroke:var(--blue);stroke-width:2.5;vector-effect:non-scaling-stroke}path.new{stroke:var(--orange);stroke-width:1.2;vector-effect:non-scaling-stroke}
.map circle{fill:var(--track);stroke:var(--bg);stroke-width:1.5;vector-effect:non-scaling-stroke}.map circle.new{fill:var(--orange)}
.map div span{position:absolute;transform:translate(9px,-50%);font-size:12.5px;line-height:1.1;white-space:nowrap;text-shadow:0 0 3px var(--bg),0 0 3px var(--bg),0 0 3px var(--bg)}.map div span.west{transform:translate(calc(-100% - 9px),-50%)}.map div span.new{font-weight:700}
.ruler{position:absolute;left:12px;bottom:10px;font:12px/1 inherit;font-size:12px;border:solid var(--ink);border-width:0 1.5px 1.5px;height:16px;text-align:center}
figcaption{font-size:14px;color:var(--soft);display:flex;flex-wrap:wrap;gap:4px 16px;margin-top:8px}figcaption span{white-space:nowrap}figcaption i{display:inline-block;width:14px;height:10px;margin-right:6px;border-radius:2px}
i.water{background:var(--water)}i.park{background:var(--park)}i.site{background:color-mix(in srgb,var(--blue) 16%,transparent);border:2px solid var(--blue)}i.rails{height:0;border-top:2px solid var(--track);vertical-align:middle}i.station{width:10px;border-radius:50%;background:var(--track)}i.station.new{background:var(--orange)}i.street.new{height:0;border-top:2px solid var(--orange);vertical-align:middle}i.water.new,i.park.new{border:1.5px solid var(--orange)}
.scale{margin-top:36px}.scale figcaption{display:block;color:var(--ink);font-size:18px;font-weight:700;margin:0 0 10px}
.row{display:grid;grid-template-columns:minmax(0,15rem) minmax(0,1fr) 6.4rem;gap:0 16px;align-items:center}.row .name{font-size:15px;line-height:1.25;padding:6px 0}.track{position:relative;display:block;min-height:46px;height:100%;background:repeating-linear-gradient(90deg,var(--line) 0 1px,transparent 1px var(--step))}
.track i{position:absolute}.band{top:50%;height:14px;margin-top:-7px;border-radius:4px;background:var(--band)}.dot{top:50%;width:14px;height:14px;margin:-7px 0 0 -7px;border-radius:50%;background:var(--blue);box-shadow:0 0 0 2px var(--bg)}.tick{top:50%;width:3px;height:20px;margin:-10px 0 0 -1px;background:var(--grey)}
.grey .dot{background:var(--grey)}.grey .band{background:var(--pale)}.orange .dot{background:var(--orange)}.orange .band{background:var(--peach)}.ring .dot{background:var(--bg);border:3px solid var(--blue)}.project .dot{background:var(--teal)}.project .band{background:var(--mint)}.known .dot{background:var(--bg);border:3px solid var(--teal)}.known .band{background:none;border:1.5px solid var(--teal)}.mean{inset-block:0;border-left:1.5px dashed var(--soft)}.asked{inset-block:0;border-left:2px solid var(--orange)}
.value b{font-size:18px}.axis .track,.dots .track{min-height:22px;height:22px;background:none;font-size:13px;color:var(--soft)}.axis.top .track{height:auto;min-height:0}.axis .track i,.dots .track i{font-style:normal;transform:translateX(-50%);top:3px}.axis .track .flag{position:relative;display:inline-block;white-space:nowrap;color:var(--ink);font-weight:700}.axis .track .east{transform:translateX(-100%)}
.dots svg{display:block;width:100%;height:auto;border-bottom:1px solid var(--grey)}.dots circle{fill:var(--blue)}.z0{fill:var(--panel);background:var(--panel)}.z1{fill:var(--line);background:var(--line)}.z2{background:var(--bg)}.dots line{stroke:var(--ink);stroke-width:2.5;vector-effect:non-scaling-stroke}.dots line.asked{stroke:var(--orange)}
.line-key{width:0!important;height:15px!important;border-left:2.5px solid var(--ink);border-radius:0!important;vertical-align:-3px}.line-key.asked{border-color:var(--orange)}.zone{display:inline-block;width:16px;height:16px;margin-right:8px;vertical-align:-3px;border:1px solid var(--grey);border-radius:2px}
table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums;margin:14px 0}th,td{text-align:left;vertical-align:top;padding:10px 14px 10px 0;border-bottom:1px solid var(--line)}thead th{font-size:13px;font-weight:400;color:var(--soft);vertical-align:bottom;border-color:var(--grey)}tbody th{font-weight:600}td b{font-size:18px}.weak{color:var(--stop)}
.here th,.here td{background:var(--panel)}.sum th,.sum td{font-weight:700;border-bottom:0}.lines td:nth-child(4){white-space:nowrap;width:210px}.push{display:inline-block;position:relative;width:120px;height:12px;margin-right:10px;vertical-align:-1px;background:linear-gradient(var(--grey),var(--grey)) 50% 0/1px 100% no-repeat}.push.none{background:none}.push i{position:absolute;inset-block:0;background:var(--blue);border-radius:2px}
@media(max-width:820px){.lead{grid-template-columns:1fr}}
@media(max-width:640px){.row{grid-template-columns:minmax(0,1fr) auto}.row .track{grid-column:1/-1;grid-row:2;min-height:30px}.row .value small{display:inline;margin-left:6px}.axis>span:not(.track){display:none}.axis .track{grid-row:1;min-height:20px}
table:not(.short){margin-top:6px}table:not(.short) thead{display:none}table:not(.short) tr{display:block;padding:12px 0;border-bottom:1px solid var(--line)}table:not(.short) :is(th,td){display:flow-root;border:0;padding:2px 0;width:auto}table:not(.short) td{padding-left:10.5em}
table:not(.short) td::before{content:attr(data-l);float:left;width:12em;margin-left:-12.9em;color:var(--soft);font-size:13px;line-height:1.7}table td:empty{display:none!important}.lines td:nth-child(4){width:auto}.lines .push{float:right;margin:6px 0 0}.push.none{display:none}.short{font-size:14px}.short :is(th,td){padding-right:8px}.short thead th{font-size:12px}}
@media print{:root{color-scheme:light!important}body{font-size:9.5pt;line-height:1.4}main{padding:0 6px;max-width:none}h1{font-size:26pt}h2{font-size:14pt}section{margin-top:20px}small,.soft,footer,figcaption,thead th,.axis .track,.dots .track{font-size:8pt}.claim,.plan{font-size:10.5pt}.hero b{font-size:44pt}.two b{font-size:32pt}td b,.value b{font-size:11pt}
tr,figure,.notes li,.lead{break-inside:avoid}h2{break-after:avoid}.lead{grid-template-columns:5fr 6fr;margin-top:16px}.scale{margin-top:16px}.track{min-height:32px}.row .name{padding:1px 0;font-size:9pt}th,td{padding:6px 10px 6px 0}}
"""


def page(r):
    return ("<!doctype html>\n<html lang=en><head><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>"
            f"<title>{esc(r['title'])} – expected height</title><style>{CSS}</style></head>\n<body><main>"
            + "\n".join([top(r), figures(r), keep_in_mind(r), plan(r), why(r), projects(r), similar(r), trust(r), limits(r)]) + "</main></body></html>\n")
