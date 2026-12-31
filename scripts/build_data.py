"""Join the survey, the page checks and the ChatGPT Edu readings into the data the page shows.
Usage: python3 -I scripts/build_data.py [RUN]   -> app/src/data.json, app/src/stats.json
Only items whose quote was found on the official page are used. Text in app/src/checked.json (written after reading the page again) wins over the first reading."""
import collections, datetime, glob, json, pathlib, re, sys
from zoneinfo import ZoneInfo

root = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root / "scripts"))
import tags  # noqa: E402
from terms import season  # noqa: E402
from verify import fetch, squash  # noqa: E402  (fetch only reads the page cache here)

RUN = sys.argv[1] if len(sys.argv) > 1 else "run1"
load = lambda p: json.loads((root / p).read_text())
EV = {e["code"]: e for e in load("survey/events.json")}
P1 = {pathlib.Path(f).stem: json.loads(pathlib.Path(f).read_text()) for f in glob.glob(str(root / "survey/pass1/*.json"))}
V, FUNDS = ([x for x in load("survey/verified.json") if (x["code"] in P1) == listed] for listed in (True, False))   # FUNDS: not tied to one conference on the list
PLACES, AREAS, CHECKED, STEPS, COMMON, HOME, COVERS, PARTIAL = (load(f"app/src/{n}.json") for n in ("places", "areas", "checked", "steps", "common", "home", "covers", "partial"))
readings = lambda run: {r["id"]: r for f in sorted(glob.glob(str(root / f"survey/pass2/{run}/batch*.json"))) for r in json.loads(pathlib.Path(f).read_text())["results"]}
J, SECOND = readings(RUN), readings("second")
MONTHS = {m: i for i, m in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split(), 1)}
SHOW = {"NIPS": "NeurIPS", "Security": "USENIX Security", "WWW": "The Web Conference", "VLDB/PVLDB": "VLDB", "NAACL/HLT": "NAACL", "S&P": "IEEE S&P", "VR": "IEEE VR", "VIS": "IEEE VIS", "InfoVis": "IEEE VIS",
        "ICSME(ICSM)": "ICSME", "SEC(IFIP-SEC)": "IFIP SEC", "MM": "ACM MM", "CCS": "ACM CCS", "CLOUD": "IEEE CLOUD", "CLUSTER": "IEEE CLUSTER", "SAC": "ACM SAC", "Europar": "Euro-Par",
        "PERFORMANCE": "IFIP Performance", "MIDDLEWARE": "Middleware", "CODES": "CODES+ISSS"}
JOINT = {"esweek.org": "ESWEEK", "floc26.org": "FLoC", "etaps.org": "ETAPS", "splashcon.org": "SPLASH"}   # one event that holds several listed conferences
SEPARATE = ("eg.org/wp/eg-widening",)                                                                     # one fund used at several separate events


def dates(text, year):
    """'Sun 25 April - Sat 1 May 2027' -> ('2027-04-25', '4.25 – 5.1')"""
    if not text or not year: return None, None
    t = re.sub(r"\b20\d\d\b", " ", re.split(r";|Workshops", text)[0] or text)
    ms = [MONTHS[m.lower()[:3]] for m in re.findall(r"\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*", t)]
    ds = [int(d) for d in re.findall(r"(?<!\d)(\d{1,2})(?:st|nd|rd|th)?(?!\d)", t) if 1 <= int(d) <= 31]
    if not ms: return None, None
    if not ds: return f"{year}-{ms[0]:02d}", f"{ms[0]}월"
    a, b = (ms[0], ds[0]), (ms[-1], ds[-1])
    try: iso = datetime.date(year, *a).isoformat()
    except ValueError: return None, None
    return iso, f"{a[0]}.{a[1]}" + ("" if a == b else f" – {b[0]}.{b[1]}")


def korea(day, tz, due=None):
    """The end of the announced day in its own time zone, told in Korean time."""
    zone = {"AoE": datetime.timezone(datetime.timedelta(hours=-12)), "PT": ZoneInfo("America/Los_Angeles"), "UTC": datetime.timezone.utc}[tz]
    k = datetime.datetime.fromisoformat(due or day + "T23:59").replace(tzinfo=zone).astimezone(ZoneInfo("Asia/Seoul"))
    return f"{k.month}월 {k.day}일 {k:%H:%M}"


def tidy(s):
    """Lab style: parallel items with a slash, one way to write money."""
    if not s: return s
    s = re.sub(r"면제(?![하받되를])", "무료", re.sub(r"\s*[·+]\s*", " / ", s))
    s = re.sub(r"(?:US\$|USD\s*)(?=\d)", "$", s); s = re.sub(r"\$([\d,]+)\s*USD", r"$\1", s); s = re.sub(r"(?<![\d$,])([\d,]+)\s*USD", r"$\1", s)
    return re.sub(r"\$(\d{4,})", lambda m: f"${int(m[1]):,}", s).strip().rstrip(".")


def on_page(q, url):
    """Every sentence shown in the tool has to be on the official page, also the ones picked while rereading."""
    assert squash(q) in squash(fetch(url)["text"]), f"not on the page: {q} / {url}"
    return re.sub(r"\s+([,.;])", r"\1", re.sub(r"\s+", " ", q)).strip()


def proven(step, url):
    """A timeline step stays only if its sentence is on the official page and names the same month and day."""
    on_page(step["q"], step.get("u") or url)
    for day in [step["d"], step.get("to")]:
        if not day or "w" in step and not re.search(r"\d{4}", step["q"]): continue
        m, d = int(day[5:7]), int(day[8:10]); names = {i for w, i in MONTHS.items() if re.search(rf"(?i)\b{w}", step["q"])}
        assert m in names and ("w" in step or re.search(rf"(?<!\d){d}(?!\d)", step["q"])), f"date mismatch: {day} / {step['q']}"
    return {k: step[k] for k in ("d", "to", "w", "t", "s") if step.get(k)}


for code, p in load("app/src/event_proofs.json").items():   # dates and cities the first check could not match, each with the official sentence
    q = on_page(p["q"], p["url"]); ds, qs = (set(re.findall(r"(?<!\d)\d{1,2}(?!\d)", t)) for t in (p.get("dates") or "", q)); assert ds <= qs, (code, ds - qs)
    EV[code].update(dates=p.get("dates"), place=p["place"], year=2027, place_ok=True, date_ok=not p.get("tentative"))


def dated(s, key):
    """A date Edu read from the page counts only when its quote is on the page and names that month and day."""
    v = s.get(key) or ""; m = re.fullmatch(r"(20\d\d)-(\d\d)(?:-(\d\d))?", v)
    if not m or not s.get(key + "_quote_ok"): return None
    q = s[key + "_quote"]; month = any(int(m[2]) == i and re.search(rf"(?i)\b{w}", q) for w, i in MONTHS.items()) or re.search(rf"(?<!\d)0?{int(m[2])}[/.-]", q)
    if not month or m[3] and not re.search(rf"(?<!\d)0?{int(m[3])}(?!\d)", q): return None
    return v if m[3] else v + {"early": "-05", "mid": "-15", "late": "-25"}.get((re.search(r"(?i)\b(early|mid|late)\b", q) or [""])[0].lower(), "-15")


groups = collections.OrderedDict()
for x in V:
    if x["status"] not in ("확인", "부분확인") or P1[x["code"]]["status"] == "discontinued": continue
    u = x["url"].split("#")[0]
    groups.setdefault((u, squash(x["quote"]), x["code"] if any(s in u for s in SEPARATE) else ""), []).append(x)
G = []
for (u, _, alone), xs in groups.items():        # co-located conferences quote the same programme with different sentences
    same = next((g for g in G if not alone and g["u"] == u and g["kinds"] == {x["type"] for x in xs} and g["xs"][0]["deadline"] == xs[0]["deadline"] and not {x["code"] for x in g["xs"]} & {x["code"] for x in xs}), None)
    if same: same["xs"] += xs
    else: G.append(dict(u=u, kinds={x["type"] for x in xs}, xs=list(xs)))
gone = {i for c in CHECKED.values() for i in c.get("merge", [])}

out, left, n_steps = [], collections.Counter(), 0
for g in G:
    xs, url = g["xs"], g["u"]
    if xs[0]["id"] in gone: left["joined with another row"] += 1; continue
    j = next((J[x["id"]] for x in xs if x["id"] in J), None)
    c = next((CHECKED[x["id"]] for x in xs if x["id"] in CHECKED), {})
    if not j and not c.get("gives"): left["not read yet"] += 1; continue
    j = j or {}
    if c.get("skip"): left["dropped: " + c["skip"]] += 1; continue
    if j.get("student") == "no" and not c.get("gives"): left["not for students"] += 1; continue
    x = xs[0]; names = list(dict.fromkeys(SHOW.get(y["abbr"], y["abbr"]) for y in xs)); codes = sorted({y["code"] for y in xs})
    joint = next((v for k, v in JOINT.items() if k in url), None) if len(names) > 1 else None
    es = [EV[k] for k in dict.fromkeys(y["code"] for y in xs)]; nxt = [e for e in es if (e["year"] or 0) >= 2027 and e["place"]] or es
    city = lambda e: (e["place"] or "").split(",")[0].strip()
    apart = len({city(e) for e in nxt}) > 1; e = nxt[0]; p = {} if apart else PLACES.get(city(e), {})
    iso, when = (None, None) if apart else dates(e["dates"], e["year"])
    kinds = {y["type"] for y in xs}; gives = c.get("gives") or tidy(j.get("gives_ko")); text = f"{gives} {j.get('gives_ko', '')}"
    paper = j.get("paper", "unclear")
    if paper == "not_needed" and j.get("paper_stated") and j.get("paper_quote_ok"): paper = "stated"
    deadline = c.get("deadline") or (x["deadline"] if x["deadline_on_page"] else None); s = SECOND.get(x["id"], {})
    if c.get("deadline"): proven(dict(d=c["deadline"], q=c["deadline_q"]), url)   # a date set by hand needs its official sentence too
    st = {**next((STEPS[y["id"]] for y in xs if y["id"] in STEPS), {}), **({"note": c["note"]} if c.get("note") else {})}; steps = [proven(k, url) for k in st.get("steps", [])]; n_steps += len(steps)
    if st.get("last"): assert squash(st["last_q"]) in squash(fetch(url)["text"])
    out.append(dict(
        id=x["id"], conf=joint or ", ".join(names), members=", ".join(names) if joint else None, codes=codes, area=AREAS[x["abbr"]], year=None if apart else e["year"], when=when, start=iso,
        place=p.get("ko"), region=p.get("region"), lat=p.get("lat"), lon=p.get("lon"), sure=bool(e["place_ok"] and (e["date_ok"] or not e["dates"])) or e["abbr"] == "SC", apart=apart,
        get=[k for k, ok in (("t", "travel" in kinds or re.search("여비|숙박|숙소|항공|호텔", text)), ("r", bool(kinds & {"volunteer", "registration"}) or "등록비" in text)) if ok],
        volunteer="volunteer" in kinds, name=c.get("name") or x["title"], edition=c.get("edition") or x["edition"], deadline=deadline, open=c.get("open_now"),
        gives=gives, needs=c.get("needs") or tidy(j.get("condition_ko")), submit=c.get("submit") or tidy(j.get("submit_ko")),
        paper=c.get("paper") or paper, country=c.get("country") or j.get("country", "unclear"), level=c.get("level") or j.get("level", "unclear"), funds=c.get("funds") or j.get("other_funds", "none_seen"),
        major=(c["major"] or None) if "major" in c else "all" if s.get("major") == "all_stated" and s.get("major_quote_ok") else None, mark=c.get("mark"),
        q=on_page(c.get("q") or x["quote"], url) if x["status"] == "확인" else x["quote"], qk=c.get("qk") or tidy(j.get("quote_ko")),
        url=url, checked=x["fetched_at"][:10], now=st.get("now"), note=st.get("note"), steps=steps, last=st.get("last"), opens=dated(s, "opens"), result=dated(s, "result"), warn=c.get("warn"), kst=korea(deadline, c["tz"], c.get("due")) if c.get("tz") and deadline else None, star=c.get("star")))

BLANK = dict(kind=None, members=None, codes=[], when=None, start=None, place=None, region=None, lat=None, lon=None, sure=True, apart=False, get=[], volunteer=False, deadline=None, funds="none_seen", major=None, mark=None, now=None, note=None, steps=[], last=None, opens=None, result=None, warn=None, kst=None, star=None)
more = []
for c in COMMON:                                # funds usable at many conferences, each with its own rounds
    x = next(x for x in FUNDS if x["id"] == c["id"]); assert x["status"] == "확인"
    for p in c.pop("proofs"): on_page(*(p if isinstance(p, list) else (p, x["url"])))
    rounds = [proven(dict(d=d if len(d) > 5 else f"2027-{d}", t=t, q=q), x["url"]) for d, t, q in c.pop("rounds")]
    more.append({**BLANK, **c, "kind": "common", "edition": 2027, "q": on_page(c["q"], x["url"]), "url": x["url"], "checked": x["fetched_at"][:10], "rounds": rounds})
for h in HOME:                                  # held in Korea or online next year: no flight needed, so worth knowing even without a grant
    e = EV[h["code"]]; p = PLACES[e["place"].split(",")[0].strip()]; iso, when = dates(e["dates"], e["year"]); assert e["date_ok"] and (h.get("online") or p["region"] == "한국" and e["place_ok"])
    proven(dict(d=iso, t="", q=h.get("proof") or h["q"]), e["url"])
    more.append({**BLANK, "id": "HOME-" + h["code"], "kind": "home", "conf": SHOW.get(e["abbr"], e["abbr"]), "codes": [h["code"]], "area": AREAS[e["abbr"]], "year": e["year"], "edition": e["year"], "when": when, "start": iso, "place": p["ko"], "region": p["region"], "lat": p["lat"], "lon": p["lon"],
                 "name": "온라인 개최" if h.get("online") else "한국 개최", "gives": "등록비만 필요", "needs": h["help"], "submit": None, "paper": "not_needed", "country": "open", "level": "any_student", "q": on_page(h["q"], e["url"]), "qk": h["qk"], "url": e["url"], "checked": fetch(e["url"])["fetched_at"][:10]})
assert {h["code"] for h in HOME if not h.get("online")} == {k for k, e in EV.items() if (e["year"] or 0) >= 2027 and PLACES.get((e["place"] or "").split(",")[0].strip(), {}).get("region") == "한국"}, "a conference in Korea is missing"

def days_of(p):                                 # the days a conference takes: first day to last day, or the days listed when it has a gap
    if not p["start"] or len(p["start"]) < 10: return []
    gap = next((h["days"] for h in HOME if h.get("days") and h["code"] in p["codes"]), None)
    if gap: return [datetime.date.fromisoformat(d) for d in gap]
    a = datetime.date.fromisoformat(p["start"]); m = re.search(r"– (\d+)\.(\d+)$", p["when"] or ""); b = datetime.date(a.year, int(m[1]), int(m[2])) if m else a
    return [a + datetime.timedelta(i) for i in range((b - a).days + 1)]


ORDER = [k for k, _ in tags.GOT]
for p in out + more:                            # keywords for the page. What is paid is tied to an official sentence wherever the first reading was vague
    got, much = tags.gives(p["gives"]); c = COVERS.get(p["id"])
    if c: on_page(c["q"], c.get("u") or p["url"]); got, much = c["got"], c["much"]
    docs, cond = tags.submit(p["submit"]), list(tags.needs(p["needs"])); letter = next((d for d in docs if re.match("추천|교수", d)), None)
    if letter and "선택" not in letter and not any(re.search("추천|교수님", w) for w in cond): cond.append(letter)
    part, rest = tags.partly(got, much); part = (c or {}).get("part", part); h = PARTIAL.get(p["id"])
    if h: on_page(h["q"], h.get("u") or p["url"]); assert not part and set(h["part"]) <= set(got), p["id"]; part = h["part"]; much = rest = h.get("much", much)      # an amount is given, and the page also calls it partial
    p.update(got=sorted(got, key=ORDER.index), much=much, part=part, rest=rest, cond=cond, docs=docs, letter=bool(letter and "선택" not in letter) or any(re.search("추천|교수님", w) for w in cond), sea=season(days_of(p)))
    if p.get("kind") != "home": p["get"] = [k for k, w in (("t", "여비"), ("r", "등록비")) if w in got or "참가 비용" in got]
    long = [w for w in [*got, *cond, *docs, much] if len(w) > 18]; assert not long, (p["id"], long)

NOPAPER, KOREA = ("non_author_first", "stated", "not_needed", "author_first"), ("open", "no_limit_seen")
main = [p for p in out if p["paper"] in NOPAPER and p["country"] in KOREA]; today = datetime.date.today().isoformat()
confs = lambda ps: len({c for p in ps for c in p["codes"]}); two = lambda ps: dict(programmes=len(ps), conferences=confs(ps))
okd = [x for x in V if x["status"] in ("확인", "부분확인")]; Q = [r[k] for r in J.values() for k in r if k.endswith("_quote_ok") and r[k] is not None]
two_readings = load("survey/pass2/compare.json"); same, asked = (sum(q[k] for q in two_readings["questions"].values()) for k in ("same", "compared"))
S = dict(made=today, listed=len(P1), found=dict(items=len(V), conferences=len({x["code"] for x in V})), confirmed=dict(items=len(okd), conferences=len({x["code"] for x in okd})),
         status=dict(collections.Counter(x["status"] for x in V)), judged=len(J), judged_common=sum(i.startswith("COMMON") for i in J), judged_twice=two_readings["judged_twice"], agree=dict(answers=asked, same=same, percent=round(100 * same / asked, 1)), common=dict(found=len(FUNDS), shown=len(COMMON)), home=len(HOME), evidence=dict(given=len(Q), on_page=sum(Q)), corrected=sum(1 for i, c in CHECKED.items() if c.get("why") and i in J),
         shown=two(out), nopaper=two(main), open_now=two([p for p in main if (p["deadline"] or "") >= today or p["open"]]), first=two([p for p in main if p["paper"] == "non_author_first"]),
         stated=two([p for p in main if p["paper"] == "stated"]), all_majors=two([p for p in main if p["major"]]), undergrad=two([p for p in main if p["level"] in ("any_student", "undergrad_only")]),
         season={k: two([p for p in main if p["sea"] and p["start"] >= today and p["sea"]["k"] in ks]) for k, ks in (("vacation", ("summer", "winter")), ("term", ("term",)), ("exam", ("mid", "fin")))},
         travel=two([p for p in main if "t" in p["get"]]), registration=two([p for p in main if "r" in p["get"]]), timeline_steps=n_steps, left=dict(left))
(root / "app/src/data.json").write_text(json.dumps(out + more, ensure_ascii=False, separators=(",", ":")))
(root / "app/src/stats.json").write_text(json.dumps(S, ensure_ascii=False, indent=1))
print(json.dumps(S, ensure_ascii=False))
print("without a map point:", sorted({p["conf"] for p in main if p["lat"] is None and not p["apart"]}), "| no date:", sorted({p["conf"] for p in main if not p["start"] and not p["apart"]}), "| long gives:", [p["gives"] for p in main if len(p["gives"] or "") > 22])
