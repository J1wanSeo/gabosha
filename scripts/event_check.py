"""Check each conference's date and place against its official site. No AI. Usage: python3 -I scripts/event_check.py
Result: survey/events.json   place_ok / date_ok = the city and the start day are both really on the official page."""
import glob, json, pathlib, re, sys, time
from concurrent.futures import ThreadPoolExecutor
root = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root / "scripts"))
from verify import fetch, norm, render, squash  # noqa: E402

C = [json.loads(pathlib.Path(f).read_text()) for f in sorted(glob.glob(str(root / "survey/pass1/*.json")))]
urls = sorted({c["official_url"] for c in C if c["official_url"]}); t0 = time.time()
with ThreadPoolExecutor(20) as ex: P = dict(zip(urls, ex.map(fetch, urls)))
thin = [u for u in urls if P[u]["code"][:1] == "2" and P[u]["kind"] == "html" and len(squash(P[u]["text"])) < 400]
with ThreadPoolExecutor(3) as ex: P.update(zip(thin, ex.map(render, thin)))
out = []
for c in C:
    e = c["event"] or {}; p = P.get(c["official_url"]); t = f" {norm(p['text'])} " if p else ""
    city = norm((e.get("place") or "").split(",")[0]); dates = norm(e.get("dates") or "")
    out.append(dict(code=c["code"], abbr=c["abbr"], year=e.get("year"), dates=e.get("dates"), place=e.get("place"), url=c["official_url"], http=p["code"] if p else None, chars=len(t),
                    place_ok=bool(city) and city in t, date_ok=bool(dates) and (dates in t or dates.replace(" to ", " ") in t.replace(" to ", " "))))
(root / "survey/events.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
n = [x for x in out if x["place"]]
print(f"{len(out)} conferences, {time.time()-t0:.0f}s | place given {len(n)}, place on page {sum(x['place_ok'] for x in n)} | dates given {sum(bool(x['dates']) for x in out)}, on page {sum(x['date_ok'] for x in out)} | rendered {len(thin)}")
print("not readable:", [(x["abbr"], x["http"]) for x in out if not x["http"] or x["http"][:1] != "2" or x["chars"] < 400])
print("2027 editions:", sum(x["year"] == 2027 for x in out))
for x in out:
    if x["place"] and re.search("korea|한국", x["place"], re.I): print("KOREA", x["abbr"], x["year"], x["dates"], x["place"], "place", x["place_ok"], "date", x["date_ok"], x["url"])
