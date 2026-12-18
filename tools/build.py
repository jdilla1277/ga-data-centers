#!/usr/bin/env python3
"""Build the standalone 'Data centers in Georgia' page.
Inputs: data/heyrecap.json (tools/fetch.py), data/places.json, data/ga_counties.json, page_meta.json,
        ../datacenter-datapack-2026-12/research/clips.json + clips/ (copied into ./clips).
Output: index.html."""
import collections, datetime, html, json, math, os, re, shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PACK = os.path.join(os.path.dirname(ROOT), "datacenter-datapack-2026-12")
H = "https://heyrecap.heyrecap.workers.dev"
E = lambda s: html.escape("" if s is None else str(s), quote=True)
slug = lambda s: re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
TODAY = datetime.date.today()

HR = json.load(open(f"{ROOT}/data/heyrecap.json"))
IT = HR["items"]
PL = json.load(open(f"{ROOT}/data/places.json"))
META = json.load(open(f"{ROOT}/page_meta.json"))
GEO = json.load(open(f"{ROOT}/data/ga_counties.json"))

def F(item, k): return (item.get("fieldmap") or {}).get(k) or ""
def href(path): return path if path.startswith("http") else H + path
def img(u): return u if not u or u.startswith("http") else H + u

def md_inline(s):
    s = E(s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", lambda m: f'<a href="{href(html.unescape(m[2]))}">{m[1]}</a>', s)
    return s

def md_list(summary, skip=None):
    """Render a HeyRecap bullet summary (with '  - ' nesting) as nested <ul>."""
    out, depth = [], 0
    for line in (summary or "").splitlines():
        m = re.match(r"^(\s*)- (.*)$", line)
        if not m: continue
        if skip and re.search(skip, m[2]): continue
        d = 1 + len(m[1]) // 2
        while depth < d: out.append("<ul>"); depth += 1
        while depth > d: out.append("</ul>"); depth -= 1
        out.append(f"<li>{md_inline(m[2])}</li>")
    out += ["</ul>"] * depth
    return "".join(out)

def plain(s): return re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", re.sub(r"\*\*", "", s or ""))

def pdate(s):
    for fmt in ("%b %d, %Y", "%B %d, %Y", "%b %d %Y"):
        try: return datetime.datetime.strptime(s.strip().replace("Sept", "Sep"), fmt).date()
        except Exception: pass
    m = re.search(r"([A-Z][a-z]{2})[a-z]*\.? (\d{1,2}), (\d{4})", s or "")
    if m:
        try: return datetime.datetime.strptime(f"{m[1]} {m[2]} {m[3]}", "%b %d %Y").date()
        except Exception: return None
    return None
def fmt(d): return d.strftime("%b %-d") + ("" if d.year == TODAY.year else f", {d.year}") if d else ""

STATUS = collections.OrderedDict([
    ("ban", ("Ban or referendum", "Outright ban in effect, or a ban on the ballot")),
    ("moratorium", ("Moratorium", "Pause on new data-center applications in effect")),
    ("ordinance", ("Rules adopted", "Data-center zoning rules adopted")),
    ("pending", ("Pending", "Rules or a pause proposed; nothing in effect")),
    ("none", ("No rules found", "No data-center pause or rules found")),
    ("other", ("Other activity", "On the record, but no zoning action tracked")),
])
def skey(s):
    s = (s or "").lower()
    for k in ("ban", "moratorium", "ordinance", "pending"):
        if s.startswith(k): return k
    return "none"
REG = {"metro": "Metro Atlanta", "northwest": "Northwest", "middle": "Middle Georgia", "east": "Augusta area & east",
       "coastal": "Coastal & southeast", "south": "South Georgia", "state": "Statewide"}
DCRE = re.compile(r"data.?center|moratori|nixon|camellia|technology|unified development|udc|z-26-18", re.I)
RESIDENT = re.compile(r"resident|public commenter|customer", re.I)

# ---------- clips ----------
clips_src = json.load(open(f"{PACK}/research/clips.json"))
os.makedirs(f"{ROOT}/clips", exist_ok=True)
clips = []
for c in clips_src:
    src = f"{PACK}/clips/{c['id']}"
    if not (os.path.exists(src + ".mp4") and os.path.exists(src + ".jpg")): continue
    for ext in (".mp4", ".jpg"):
        dst = f"{ROOT}/clips/{c['id']}{ext}"
        if not os.path.exists(dst) or os.path.getsize(dst) != os.path.getsize(src + ext): shutil.copy2(src + ext, dst)
    c = dict(c, dur=round(float(c["end"]) - float(c["start"])), pre=c["id"].split("-")[0])
    clips.append(c)

# people index (non-residents only get links)
PEOPLE = {s: v for s, v in IT.items() if v["type"] == "person"}
def is_resident(p): return bool(RESIDENT.search(F(p, "Role"))) or "public commenter" in (p.get("title") or "").lower()
def match_person(label):
    best = None
    for s, p in PEOPLE.items():
        if is_resident(p): continue
        names = [p["title"]] + (p.get("aliases") or [])
        for n in names:
            if n and n.lower() in label.lower():
                if best is None or len(n) > len(best[1]): best = (s, n)
    return best[0] if best else None
for c in clips:
    c["person"] = match_person(c["speaker_label"]) if c.get("verified_id") and c["role"] != "resident" and ";" not in c["speaker_label"] and "(motion)" not in c["speaker_label"] else None

ST = {"for": "For", "against": "Against", "mixed": "Mixed / vote"}
def cdate(c): return fmt(datetime.date.fromisoformat(c["date"]))
def cfull(c): return f'https://www.youtube.com/watch?v={c["video_id"]}&t={int(float(c["start"]))}s' if c.get("video_id") else ""

# ---------- jurisdictions ----------
places = []
for p in HR["places"]:
    org = p["org"]; meta = PL[org]; doc = IT[p["doc"]]
    places.append(dict(meta, org=org, doc=p["doc"], status=skey(F(doc, "Data-center status"))))
for org, meta in PL.items():
    if meta.get("other") and org in IT:
        places.append(dict(meta, org=org, doc=None, status="other"))
pre2place = {m["clip"]: m["name"] for m in PL.values() if m.get("clip")}

def related(org):
    """DC documents + meetings + people connected to an org (one hop, plus people of those docs/meetings)."""
    o = IT[org]; docs, meets, ppl = [], [], collections.OrderedDict()
    for c in o["connections"]:
        if c["type"] == "document" and c["slug"] in IT and DCRE.search(c["title"] or ""): docs.append(IT[c["slug"]])
        elif c["type"] == "meeting" and c["slug"] in IT: meets.append(IT[c["slug"]])
        elif c["type"] == "person" and c["slug"] in PEOPLE: ppl[c["slug"]] = c.get("note")
    dcm = [m for m in meets if any(x["type"] == "document" and DCRE.search(x["title"] or "") for x in m["connections"]) or DCRE.search(m["title"])]
    for d in docs + dcm:
        for c in d["connections"]:
            if c["type"] == "person" and c["slug"] in PEOPLE and c["slug"] not in ppl: ppl[c["slug"]] = c.get("note")
    return docs, dcm, ppl

all_people = collections.OrderedDict()
def person_li(s, place):
    p = PEOPLE[s]
    all_people.setdefault(s, place)
    ph = img(p.get("image_url"))
    face = f'<img src="{E(ph)}" alt="" loading="lazy" width="44" height="44">' if ph else f'<span class="ini">{E("".join(w[0] for w in p["title"].split()[:2]))}</span>'
    return (f'<li><a class="pp" href="{H}/{E(s)}">{face}<span><b>{E(p["title"])}</b><span class="t">{E(F(p, "Role"))}</span></span></a></li>')

def clip_fig(c):
    pl = f' <a class="hr" href="{H}/{E(c["person"])}">on HeyRecap ↗</a>' if c.get("person") else ""
    return (f'<figure class="clip" id="c-{E(c["id"])}"><video controls preload="none" playsinline poster="clips/{E(c["id"])}.jpg" src="clips/{E(c["id"])}.mp4"></video>'
            f'<figcaption><span class="pill {E(c["stance"])}">{E(ST.get(c["stance"], c["stance"]))}</span><span class="du">{c["dur"]} s</span>'
            f'<b>{E(c["speaker_label"])}</b>{pl}<span class="t">{E(c["meeting"])} · {E(cdate(c))}</span><q>{E(c["quote"])}</q>'
            + (f'<a class="s" href="{E(cfull(c))}">Full meeting at this point ↗</a>' if cfull(c) else "") + "</figcaption></figure>")

cards = []
for pl in places:
    org = IT[pl["org"]]; docs, meets, ppl = related(pl["org"])
    act = IT.get(pl["doc"]) if pl["doc"] else None
    sid = "j-" + slug(pl["name"])
    pl["sid"] = sid
    ends = F(act, "Ends") if act else ""
    nxt = F(act, "Next date") if act else ""
    pl["ends_short"] = ""
    if pl.get("ends"):  # curated in data/places.json from the HeyRecap Ends field: [iso date for sorting, label]
        pl["ends_d"] = datetime.date.fromisoformat(pl["ends"][0]); pl["ends_short"] = pl["ends"][1]
        if pl["ends_d"] < TODAY: pl["ends_short"] += " (passed)"
    # timeline: DC docs on this org with a Date field
    tl = []
    for d in sorted({x["slug"]: x for x in docs + ([act] if act else [])}.values(), key=lambda x: pdate(F(x, "Date")) or datetime.date(1900, 1, 1)):
        dd = pdate(F(d, "Date"))
        src = F(d, "Original Source")
        tl.append(f'<li{" class=cur" if act and d["slug"] == act["slug"] else ""}><span class="d">{E(fmt(dd) if dd else F(d, "Date"))}</span><div>'
                  f'<a href="{H}/{E(d["slug"])}"><b>{E(d["title"])}</b></a>'
                  + (f' <a class="s" href="{E(src)}">source</a>' if src.startswith("http") else "") + "</div></li>")
    people = [s for s in ppl if not is_resident(PEOPLE[s])]
    pcl = [c for c in clips if pre2place.get(c["pre"]) == pl["name"]]
    lab, _ = STATUS[pl["status"]]
    lead = pl.get("other") or plain(re.sub(r"^.*?\):\s*", "", next((l[2:] for l in (org.get("summary") or "").splitlines() if "Data-center rules (as of" in l), ""))).split(" [")[0] or (act and act["title"]) or ""
    lead = re.sub(r"\s*\[[^\]]*\]\([^)]*\)\.?$", "", lead)
    body = (f'<div class="cols"><div><h4>Where it stands</h4>'
            + (f'<dl class="kv"><dt>Status</dt><dd>{E(F(act, "Data-center status")[:1].upper() + F(act, "Data-center status")[1:])}</dd>'
               + (f'<dt>Ends</dt><dd>{E(ends)}</dd>' if ends else "") + (f'<dt>Next</dt><dd>{E(nxt)}</dd>' if nxt else "")
               + f'<dt>Latest action</dt><dd><a href="{H}/{E(act["slug"])}">{E(act["title"])}</a></dd></dl>'
               + md_list(act.get("summary")) if act else f'<p>{E(pl.get("other"))}</p>')
            + (f'<h4>Timeline</h4><ol class="tl">{"".join(tl)}</ol>' if len(tl) > 1 or (tl and not act) else "")
            + f'</div><div><h4>People on HeyRecap</h4>'
            + (f'<ul class="ppl">{"".join(person_li(s, pl["name"]) for s in people)}</ul>' if people else '<p class="none">No officials linked yet.</p>')
            + f'<p class="t"><a href="{H}/{E(pl["org"])}">{E(org["title"])} on HeyRecap ↗</a></p></div></div>'
            + (f'<h4>On tape</h4><div class="clips">{"".join(clip_fig(c) for c in pcl)}</div>' if pcl else ""))
    sortd = (pl.get("ends_d") or datetime.date(2100, 1, 1)).isoformat()
    cards.append(dict(st=pl["status"], html=
        f'<details class="jur st-{pl["status"]}" id="{sid}" data-name="{E(pl["name"].lower())}" data-county="{E(pl["county"].lower())}" data-region="{pl["region"]}" '
        f'data-st="{pl["status"]}" data-ends="{sortd}" data-video="{1 if pcl else 0}">'
        f'<summary><div class="h"><span class="pill s-{pl["status"]}">{E(lab)}</span><h3>{E(pl["name"])}</h3>'
        f'<span class="lv">{"City · " + E(pl["county"]) + " Co." if pl["level"] == "city" else "County"} · {E(REG[pl["region"]])}</span></div>'
        f'<p class="lead">{E(lead)}</p><div class="nums">'
        + (f'<span>{"vote" if pl["status"] == "ban" else "ends"} <b>{E(pl["ends_short"])}</b></span>' if pl["ends_short"] else "")
        + f'<span><b>{len(people)}</b> people</span><span><b>{len(pcl)}</b> clips</span></div></summary>'
        f'<div class="body">{body}<a class="perma" href="#{sid}">Link to {E(pl["name"])}</a></div></details>'))

# ---------- status board + map ----------
by = collections.defaultdict(list)
for pl in places: by[pl["status"]].append(pl)
for k in by: by[k].sort(key=lambda p: (p.get("ends_d") or datetime.date(2100, 1, 1), p["name"]))
board = "".join(
    f'<div class="col s-{k}"><h3><span class="dot s-{k}"></span>{E(STATUS[k][0])} <span>{len(by[k])}</span></h3><p class="t">{E(STATUS[k][1])}</p><ul>'
    + "".join(f'<li><a href="#{p["sid"]}">{E(p["name"])}</a>{(" <span>" + E(p["ends_short"]) + "</span>") if p["ends_short"] else ""}</li>' for p in by[k])
    + "</ul></div>" for k in STATUS if by[k])

LAT0 = 32.7; KX = math.cos(math.radians(LAT0))
allpts = [pt for rings in GEO.values() for r in rings for pt in r]
minx = min(x for x, _ in allpts) * KX; maxx = max(x for x, _ in allpts) * KX
miny = min(y for _, y in allpts); maxy = max(y for _, y in allpts)
W = 520; S = W / (maxx - minx); Hh = (maxy - miny) * S
def proj(x, y): return ((x * KX - minx) * S, (maxy - y) * S)
cstat = {}
for pl in places:
    if pl["level"] == "county": cstat[pl["county"]] = pl
paths = []
for name, rings in sorted(GEO.items()):
    d = "".join("M" + "L".join(f"{proj(x, y)[0]:.1f},{proj(x, y)[1]:.1f}" for x, y in r) + "Z" for r in rings)
    pl = cstat.get(name)
    if pl:
        paths.append(f'<a href="#{pl["sid"]}"><path class="c s-{pl["status"]}" d="{d}"><title>{E(pl["name"])}: {E(STATUS[pl["status"]][0])}{(" until " + pl["ends_short"]) if pl["ends_short"] else ""}</title></path></a>')
    else:
        paths.append(f'<path class="c" d="{d}"><title>{E(name)} County: not tracked here</title></path>')
dots = []
for pl in places:
    if pl["level"] == "city" and pl.get("ll"):
        x, y = proj(pl["ll"][1], pl["ll"][0])
        dots.append(f'<a href="#{pl["sid"]}"><circle class="city s-{pl["status"]}" cx="{x:.1f}" cy="{y:.1f}" r="6"><title>{E(pl["name"])} (city): {E(STATUS[pl["status"]][0])}{(" until " + pl["ends_short"]) if pl["ends_short"] else ""}</title></circle></a>')
gmap = (f'<svg class="map" viewBox="0 0 {W} {Hh:.0f}" role="img" aria-label="Map of Georgia counties shaded by data-center status; cities shown as dots">'
        + "".join(paths) + "".join(dots) + "</svg>")
legend = "".join(f'<span><i class="sw s-{k}"></i>{E(STATUS[k][0])}</span>' for k in STATUS if by[k]) + '<span><i class="sw"></i>Not tracked</span><span><i class="sw dotk"></i>City</span>'

# ---------- next dates (from the HeyRecap hub) ----------
hub = HR["hub"]["summary"]
sec = hub.split("**Next dates:**", 1)[1] if "**Next dates:**" in hub else ""
nd = []
for line in sec.splitlines():
    m = re.match(r"^\s+- (.+?):\s(.+)$", line)
    if not m: continue
    d = pdate(m[1])
    if d and d < TODAY: continue
    nd.append((m[1].replace(", 2027", "").replace(", 2026", ""), m[2]))
nxt_html = "".join(f'<li><b>{E(a)}</b><span>{md_inline(b)}</span></li>' for a, b in nd)

# ---------- statewide ----------
state_docs = [v for v in IT.values() if v["type"] == "docket"]
state_ppl = [s for s in PEOPLE if "public service commission" in F(PEOPLE[s], "Role").lower() or s in ("person/jennifer-whitfield", "person/newton-galloway", "person/bob-sherer")]
state_ppl = [s for s in state_ppl if not is_resident(PEOPLE[s])]
state_clips = [c for c in clips if c["pre"] == "psc"]
state_html = ("".join(f'<article class="dock"><h3><a href="{H}/{E(d["slug"])}">{E(d["title"])}</a></h3>{md_list(d.get("summary"))}</article>' for d in state_docs)
              + f'<h4>People on HeyRecap</h4><ul class="ppl wide">{"".join(person_li(s, "Statewide (PSC)") for s in state_ppl)}</ul>'
              + f'<h4>On tape</h4><div class="clips">{"".join(clip_fig(c) for c in state_clips)}</div>')

# ---------- people table ----------
prow = []
for s, place in all_people.items():
    p = PEOPLE[s]
    pc = [c for c in clips if c.get("person") == s]
    q = pc[0]["quote"] if pc else ""
    prow.append(f'<tr data-name="{E(p["title"])}" data-place="{E(place)}"><td><a href="{H}/{E(s)}"><b>{E(p["title"])}</b></a></td><td>{E(F(p, "Role"))}</td>'
                f'<td>{E(place)}</td><td>{("<a href=#c-" + E(pc[0]["id"]) + ">" + str(len(pc)) + " clip" + ("s" if len(pc) > 1 else "") + "</a>") if pc else ""}</td><td>{E(q[:220] + ("…" if len(q) > 220 else ""))}</td></tr>')

# ---------- reel ----------
OPEN = ["eff-1117-02", "aug-1123-01", "ep-1214-01", "bul-1201-03", "psc-1210-02", "rin-1204-01", "ful-1118-01", "dek-1208-01", "psc-1209-01", "eff-1117-05", "pau-1208-02", "psc-1117-01"]
rank = {k: i for i, k in enumerate(OPEN)}
reel = sorted(clips, key=lambda c: (rank.get(c["id"], 99), "" if c["id"] in rank else c["date"]), reverse=False)
reel = [c for c in reel if c["id"] in rank] + sorted([c for c in reel if c["id"] not in rank], key=lambda c: c["date"], reverse=True)
def rplace(c): return "Statewide" if c["pre"] == "psc" else pre2place.get(c["pre"], "")
def rpid(c): return "state" if c["pre"] == "psc" else "j-" + slug(rplace(c))
R = [dict(id=c["id"], st=c["stance"], sl=ST.get(c["stance"], ""), name=c["speaker_label"], l2=f'{c["meeting"]} · {cdate(c)}', q=c["quote"], du=c["dur"],
          place=rplace(c), pid=rpid(c), full=cfull(c), hr=(f'{H}/{c["person"]}' if c.get("person") else "")) for c in reel]
rc = collections.Counter(c["stance"] for c in reel)
def cap(r):
    return (f'<div class="fh"><span class="pill {r["st"]}">{E(r["sl"])}</span><b>{E(r["name"])}</b><span class="du">{r["du"]} s</span></div>'
            f'<span class="t">{E(r["l2"])}</span><q>{E(r["q"])}</q><div class="fl"><a href="#{r["pid"]}">More from {E(r["place"])} ↓</a>'
            + (f'<a href="{E(r["hr"])}">On HeyRecap ↗</a>' if r["hr"] else "") + (f'<a href="{E(r["full"])}">Full meeting at this point ↗</a>' if r["full"] else "") + "</div>")
reel_items = "".join(
    f'<li><button type="button" data-i="{i}" data-g="{r["st"]}"{" aria-current=true" if i == 0 else ""}><span class="th"><img src="clips/{E(r["id"])}.jpg" alt="" loading="{"eager" if i < 6 else "lazy"}" width="640" height="360"><span class="du">{r["du"]} s</span></span>'
    f'<span class="rm"><span class="pill {r["st"]}">{E(r["sl"])}</span><b>{E(r["name"])}</b><span class="t">{E(r["l2"])}</span></span></button></li>' for i, r in enumerate(R))
reel_chips = f'<button data-g="all" aria-pressed="true">All <span>{len(R)}</span></button>' + "".join(
    f'<button data-g="{g}" aria-pressed="false">{ST[g]} <span>{rc[g]}</span></button>' for g in ("for", "mixed", "against") if rc[g])
reel_json = json.dumps(R, ensure_ascii=False).replace("</", "<\\/")
n_meet = len({c["video_id"] for c in clips})

ntrack = len([p for p in places if p["status"] != "other"])
counts = {k: len(by[k]) for k in STATUS}
upd = TODAY.strftime("%b %-d, %Y")
chips = "".join(f'<button data-r="{k}" aria-pressed="false">{E(v)} <span>{sum(1 for p in places if p["region"] == k)}</span></button>' for k, v in REG.items() if any(p["region"] == k for p in places))
stchips = "".join(f'<button data-s="{k}" aria-pressed="false"><i class="sw s-{k}"></i>{E(STATUS[k][0])} <span>{counts[k]}</span></button>' for k in STATUS if counts[k])

CSS = open(f"{ROOT}/tools/style.css").read()
JS = open(f"{ROOT}/tools/app.js").read().replace("__REEL__", reel_json)
page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Data centers in Georgia: where every city and county stands</title>
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 16 16%22%3E%3Crect width=%2216%22 height=%2216%22 rx=%223%22 fill=%22%23E85D3D%22/%3E%3C/svg%3E">
<meta name="description" content="{E(META['lede'][:300])}">
<meta property="og:title" content="{E(META['title'])}"><meta property="og:description" content="{E(META['lede'][:200])}">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Zilla+Slab:wght@500;700&family=Source+Sans+3:wght@400;600;700&display=swap" rel="stylesheet">
<style>{CSS}</style></head><body>
<header class="top band"><div class="wrap">
<p class="kick">{E(META['kicker'])} · updated {E(upd)}</p>
<h1>{E(META['title'])}</h1>
<div class="intro"><div><p class="lede">{E(META['lede'])}</p>
<div class="figs"><div class="fig s-moratorium"><b>{counts['moratorium']}</b><span>moratoriums in effect</span></div><div class="fig s-ordinance"><b>{counts['ordinance']}</b><span>with rules adopted</span></div>
<div class="fig s-ban"><b>{counts['ban']}</b><span>ban or ban referendum</span></div><div class="fig s-pending"><b>{counts['pending']}</b><span>pending</span></div></div>
<p class="meta">{ntrack} verified jurisdictions · every status links to its record on <a href="{H}/{E(HR['hub']['slug'])}">HeyRecap</a> · {len(all_people)} officials linked · {len(clips)} meeting clips</p></div>
<figure class="mapf">{gmap}<figcaption class="legend">{legend}</figcaption></figure></div>
</div></header>
<section class="band" id="board"><div class="wrap"><h2>Status board</h2><p class="t" style="margin:0 0 14px">Sorted by when the pause or vote runs out. Click a place for its record.</p><div class="board">{board}</div></div></section>
<section class="band nextb" id="next"><div class="wrap"><h2>Dates to watch</h2><ul class="next">{nxt_html}</ul></div></section>
<section class="hero" id="tape"><div class="wrap">
<div class="stage"><figure class="feat"><video id="fv" controls playsinline preload="metadata" poster="clips/{E(R[0]['id'])}.jpg" src="clips/{E(R[0]['id'])}.mp4"></video>
<figcaption id="fc">{cap(R[0])}</figcaption></figure>
<div class="rl"><div class="rh"><h2>On tape: {len(R)} clips from {n_meet} meetings</h2><label class="ap"><input type="checkbox" id="auto" checked> Autoplay next</label></div>
<div class="rf" role="group" aria-label="Filter clips">{reel_chips}</div><ol class="reel" id="reel">{reel_items}</ol></div></div></div></section>
<div class="ctl" role="search"><input id="q" type="search" placeholder="Find a city or county" aria-label="Find a city or county" autocomplete="off">
<div class="chips" id="sch" role="group" aria-label="Status"><button data-s="all" aria-pressed="true">All <span>{len(places)}</span></button>{stchips}</div>
<select id="reg" aria-label="Region"><option value="all">All regions</option>{"".join(f'<option value="{k}">{E(v)}</option>' for k, v in REG.items() if any(p["region"] == k for p in places))}</select>
<select id="sort" aria-label="Sort"><option value="ends">Ends soonest</option><option value="az">A–Z</option><option value="county">By county</option></select>
<button id="vid" aria-pressed="false">Has video</button><button id="exp" aria-pressed="false">Expand all</button><span class="count" id="count"></span></div>
<section class="band" id="where"><div class="wrap"><h2>By jurisdiction</h2><p class="t" style="margin:0 0 16px">Open a city or county for its status, timeline, the officials on HeyRecap, and tape.</p>
<div class="jlist" id="jlist">{"".join(c["html"] for c in cards)}</div><p class="empty" id="empty">No jurisdiction matches.</p></div></section>
<section class="band statew" id="state"><div class="wrap"><h2>At the state level</h2><p class="lede" style="margin-bottom:18px">The Public Service Commission sets what data centers pay Georgia Power, and is deciding whether a private plant serving one can operate outside utility rules.</p>{state_html}</div></section>
<section class="band" id="who"><div class="wrap"><h2>Officials on the record</h2><p class="t" style="margin:0 0 14px">Every official, staff member, attorney and advocate linked above, with their HeyRecap profile. Residents aren't listed. Click a column to sort.</p>
<table class="stack" id="ptab"><thead><tr><th><button data-k="name">Name</button></th><th>Role</th><th><button data-k="place">Jurisdiction</button></th><th>Tape</th><th>In their words</th></tr></thead><tbody>{"".join(prow)}</tbody></table></div></section>
<footer class="band" id="method"><div class="wrap"><h2 style="font-size:22px;margin-bottom:8px">Method</h2><p>{E(META['method'])}</p>
<p>Data snapshot from HeyRecap: {E(HR['fetched'])}. Built {E(upd)}.</p></div></footer>
<script>{JS}</script></body></html>"""
open(f"{ROOT}/index.html", "w").write(page)
print(f"{ntrack} tracked + {len(places) - ntrack} other; {len(clips)} clips ({sum(1 for c in clips if c.get('person'))} linked to people); {len(all_people)} people; next dates {len(nd)}")
