"""Has the next call opened? Take every programme known only from an earlier edition, move the year in its address forward and see if the official site already answers.
Usage: python3 -I scripts/next_edition.py   -> survey/next_edition.json   (no AI involved; a hit still goes through the normal quote check and readings)"""
import json, pathlib, re, sys
from concurrent.futures import ThreadPoolExecutor

root = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root / "scripts"))
from verify import fetch, squash  # noqa: E402

V, EV = json.loads((root / "survey/verified.json").read_text()), {e["code"]: e for e in json.loads((root / "survey/events.json").read_text())}
WORDS = re.compile(r"(?i)travel (?:grant|award|support|fund|stipend|scholarship)|student (?:grant|volunteer|support|scholarship)|stipend|scholarship|financial (?:aid|support|assistance)|registration (?:waiver|fee waiver|grant)|volunteer")


def moved(url, a, b):
    """fc26.ifca.ai/stipends -> fc27.ifca.ai/stipends, /2026/ -> /2027/"""
    u = re.sub(rf"(?<!\d){a}(?!\d)", str(b), url.split("#")[0])
    return re.sub(rf"(?<=[A-Za-z_\-'/]){a % 100:02d}(?!\d)", f"{b % 100:02d}", u)


todo, listed = {}, {x["url"].split("#")[0].rstrip("/") for x in V}
for x in V:
    a = x["edition"]
    if x["code"] not in EV or not a: continue
    for b in range(a + 1, 2028):
        u = moved(x["url"], a, b)
        if u != x["url"].split("#")[0] and u.rstrip("/") not in listed: todo.setdefault(u, (x, b))


def look(item):
    u, (x, b) = item; new, old = fetch(u), fetch(x["url"]); t = new["text"]
    ok = new["code"][:1] == "2" and len(t) > 300 and str(b) in new["final_url"] + t[:6000] + f"{b % 100:02d}" * 0 and squash(t) != squash(old["text"])
    hits = [re.sub(r"\s+", " ", t[max(0, m.start() - 90): m.end() + 150]) for m in WORDS.finditer(t)] if ok else []
    return dict(id=x["id"], abbr=x["abbr"], title=x["title"], old=x["url"], new=u, final=new["final_url"], edition=b, code=new["code"], chars=len(t), hits=hits[:6], n_hits=len(hits))


with ThreadPoolExecutor(12) as ex: out = list(ex.map(look, todo.items()))
(root / "survey/next_edition.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
live = [r for r in out if r["n_hits"]]
print(f"{len(todo)} addresses tried, {sum(r['code'][:1] == '2' for r in out)} answered, {len(live)} mention support")
for r in live: print(f"{r['id']} {r['abbr']} {r['edition']} | {r['new']}" + (f" -> {r['final']}" if r["final"].rstrip("/") != r["new"].rstrip("/") else "") + f" | {r['chars']} chars, {r['n_hits']} hits\n    " + " // ".join(h[:200] for h in r["hits"][:2]))
