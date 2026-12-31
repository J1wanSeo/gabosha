"""Check every pass-1 quote against the live official page. No AI involved.
Usage: python3 -I scripts/verify.py [--refetch]
Pages are cached as text in survey/pages/ (local evidence, not for release). Result: survey/verified.json"""
import collections, datetime, glob, hashlib, html, ipaddress, json, pathlib, re, socket, subprocess, sys, tempfile, threading, time, unicodedata
import urllib.parse as U
from concurrent.futures import ThreadPoolExecutor

root = pathlib.Path(__file__).resolve().parent.parent
pages = root / "survey/pages"
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
MONTHS = ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december"]
MOVED = {"hpdc.utah.edu": "hpdc.sci.utah.edu"}   # same site, but the old name answers with a certificate for the new one
per_host = collections.defaultdict(lambda: threading.Semaphore(2))   # stay polite: at most 2 requests per site at once


def norm(s):
    s = unicodedata.normalize("NFKC", html.unescape(html.unescape(s)))
    return re.sub(r"[^a-z0-9$€£¥%]+", " ", s.lower()).strip()


def squash(s):
    return norm(s).replace(" ", "")


def to_text(body):
    body = re.sub(r"<!--.*?-->", " ", body, flags=re.S)
    body = re.sub(r"<(script|style|noscript|svg)\b.*?</\1\s*>", " ", body, flags=re.S | re.I)
    body = re.sub(r"</?(p|div|li|ul|ol|h[1-6]|tr|td|th|br|section|article|table|dd|dt)\b[^>]*>", "\n", body, flags=re.I)
    text = html.unescape(re.sub(r"<[^>]+>", " ", body))
    return re.sub(r"\n\s*\n+", "\n", re.sub(r"[ \t\xa0\r]+", " ", text)).strip()


def is_public(host):
    try:
        return all(ipaddress.ip_address(a[4][0]).is_global for a in socket.getaddrinfo(host, 443, proto=socket.IPPROTO_TCP))
    except (OSError, ValueError):
        return False


def home(url):
    s = U.urlsplit(url); return U.urlunsplit(s._replace(netloc=MOVED.get(s.netloc, s.netloc)))


def fetch(url):
    cache = pages / (hashlib.sha1(url.encode()).hexdigest()[:16] + ".json")
    if cache.exists() and "--refetch" not in sys.argv:
        return json.loads(cache.read_text())
    s = U.urlsplit(url); r = dict(url=url, final_url=url, code="000", kind="html", text="", fetched_at=time.strftime("%Y-%m-%dT%H:%M:%S%z"))
    if s.scheme not in ("http", "https") or not is_public(s.hostname or ""):
        r["code"] = "no-host"
    else:
        with per_host[s.hostname], tempfile.TemporaryDirectory(prefix="gabosha-page-") as d:
            f = pathlib.Path(d) / "body"
            p = subprocess.run(["curl", "-sSL", "-m", "20", "--max-filesize", "20000000", "--proto", "=http,https", "--proto-redir", "=http,https",
                                "--compressed", "-A", UA, "-o", str(f), "-w", "%{http_code} %{url_effective}", "--", url.split("#")[0]], capture_output=True)
            code, _, final = p.stdout.decode("utf8", "replace").partition(" ")
            r["code"], r["final_url"] = code, final or url
            raw = f.read_bytes() if f.exists() else b""
            if raw[:5] == b"%PDF-":
                q = subprocess.run(["pdftotext", "-q", str(f), "-"], capture_output=True, timeout=30)
                r["kind"], r["text"] = "pdf", q.stdout.decode("utf8", "replace")
            else:
                r["text"] = to_text(raw.decode("utf8", "replace"))
    cache.write_text(json.dumps(r, ensure_ascii=False))
    return r


def render(url):
    """Some sites build the page with JavaScript. Open those in a throwaway headless Chrome profile and read the finished page."""
    cache = pages / (hashlib.sha1(url.encode()).hexdigest()[:16] + ".json"); r = json.loads(cache.read_text())
    if r["kind"] == "rendered": return r
    with tempfile.TemporaryDirectory(prefix="gabosha-chrome-", ignore_cleanup_errors=True) as d:
        try:
            p = subprocess.run(["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "--headless=new", "--disable-gpu", "--no-first-run", "--mute-audio",
                                f"--user-data-dir={d}", "--virtual-time-budget=12000", "--timeout=20000", "--dump-dom", url.split("#")[0]], capture_output=True, timeout=45)
            text = to_text(p.stdout.decode("utf8", "replace"))
        except (OSError, subprocess.TimeoutExpired):
            return r
    if len(text) > len(r["text"]):
        r.update(text=text, kind="rendered", fetched_at=time.strftime("%Y-%m-%dT%H:%M:%S%z")); cache.write_text(json.dumps(r, ensure_ascii=False))
    return r


def quote_status(q, page):
    if page["code"][:1] != "2": return "접속불가"
    text = squash(page["text"])
    parts = [squash(x) for x in re.split(r"\.\.\.|…", q)]; parts = [x for x in parts if x]
    if parts and all(len(x) >= 12 and x in text for x in parts): return "확인" if len(parts) == 1 else "부분확인"
    if len(text) < 400: return "본문없음"
    return "불일치"


def date_on_page(iso, text):
    try: d = datetime.date.fromisoformat(iso)
    except ValueError: return None
    t = f" {norm(text)} "; m = MONTHS[d.month - 1]; days = {str(d.day), f"{d.day:02d}"}
    ords = {f"{d.day}{x}" for x in ("st", "nd", "rd", "th")}
    names = {m, m[:3], m[:4]}
    pats = [f" {n} {x} " for n in names for x in days | ords] + [f" {x} {n} " for n in names for x in days | ords] + [f" {x} of {m} " for x in ords]
    pats += [f" {d.year} {d.month:02d} {d.day:02d} ", f" {d.year} {d.month} {d.day} ", f" {d.month} {d.day} {d.year} ", f" {d.month:02d} {d.day:02d} {d.year} ", f" {d.day:02d} {d.month:02d} {d.year} "]
    return any(p in t for p in pats)


if __name__ == "__main__":
    pages.mkdir(parents=True, exist_ok=True); t0 = time.time()
    confs = [json.loads(pathlib.Path(f).read_text()) for f in sorted(glob.glob(str(root / "survey/pass1/*.json")))]
    for more in ("retry", "common"): confs += [dict(json.loads(pathlib.Path(f).read_text()), extra=more) for f in sorted(glob.glob(str(root / f"survey/{more}/*.json")))]   # later searches (survey_common.py), always at the end
    items = [(c, n, {**i, "url": home(i["url"])}) for c in confs for n, i in enumerate(c["items"])]
    urls = sorted({i["url"] for *_, i in items})
    with ThreadPoolExecutor(20) as ex: P = dict(zip(urls, ex.map(fetch, urls)))
    thin = [u for u in urls if P[u]["code"][:1] == "2" and P[u]["kind"] == "html" and len(squash(P[u]["text"])) < 400]
    with ThreadPoolExecutor(2) as ex: P.update(zip(thin, ex.map(render, thin)))
    out = []
    for c, n, i in items:
        p = P[i["url"]]
        nums = re.findall(r"\d[\d,]*", i["amount"] or "")
        out.append(dict(id=f"{c['code']}-{n+1}", code=c["code"], abbr=c["abbr"], bk_if=c["bk_if"], extra=c.get("extra"), **i, status=quote_status(i["quote"], p), http=p["code"], kind=p["kind"],
                        final_url=p["final_url"], fetched_at=p["fetched_at"], page_chars=len(p["text"]),
                        deadline_on_page=date_on_page(i["deadline"], p["text"]) if i["deadline"] else None,
                        amount_on_page=(all(x.replace(",", "") in p["text"].replace(",", "") for x in nums) if nums else None)))
    (root / "survey/verified.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
    C = collections.Counter
    print(f"{len(confs)} conferences, {len(items)} items, {len(urls)} pages, {time.time()-t0:.0f}s")
    print("quote", dict(C(x["status"] for x in out)))
    ok = [x for x in out if x["status"] in ("확인", "부분확인")]
    print("conferences with a confirmed quote", len({x["code"] for x in ok}))
    print("deadline on page (confirmed items)", dict(C(str(x["deadline_on_page"]) for x in ok)), "| amount on page", dict(C(str(x["amount_on_page"]) for x in ok)))
    print("http", dict(C(P[u]["code"] for u in urls)))
