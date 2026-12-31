"""Pack the page, data, map, logo and a font subset into one HTML file that opens without a network or a login.
Usage: python build_app.py [OUT.html]     (needs fonttools and brotli; default app/dist/가보샤.html)"""
import base64, datetime, hashlib, io, json, pathlib, re, sys
from concurrent.futures import ThreadPoolExecutor
from fontTools import subset
from fontTools.ttLib import TTFont

root = pathlib.Path(__file__).resolve().parent.parent; app = root / "app"; src = app / "src"
read = lambda p: (src / p).read_text(encoding="utf8")
data, S = json.loads(read("data.json")), json.loads(read("stats.json"))
UNUSED = {"gives", "needs", "submit", "codes", "country"}                       # the page shows keywords; rows a student in Korea cannot use stay out
shown = [{k: v for k, v in p.items() if k not in UNUSED and (v not in (None, False, "") and v != [] or k in ("get", "got", "cond", "docs", "rounds"))} for p in data if p["country"] in ("open", "no_limit_seen")]
sys.path.insert(0, str(root / "scripts")); from terms import TERMS  # noqa: E402
say = lambda d: f"{d.month}.{d.day}"; a, b = TERMS[2027, 1], TERMS[2027, 2]
day = datetime.timedelta(1); w = TERMS[2026, 2]                              # vacation here: after the last day of classes, before the next opening day
hint = {"vac": f"방학: 겨울 {say(w[1] + day)}–{say(a[0] - day)} / 여름 {say(a[1] + day)}–{say(b[0] - day)} (서울대 학사일정 기준, 2027학년도는 추정)",
        "noexam": f"제외한 기간: 중간고사 {say(a[3][0])}–{say(a[3][1])}, {say(b[3][0])}–{say(b[3][1])} / 기말고사 {say(a[4][0])}–{say(a[4][1])}, {say(b[4][0])}–{say(b[4][1])} (서울대 기준 추정, 수업마다 다름)"}
human = root / "survey/human_check.json"
h = json.loads(human.read_text()) if human.exists() else None
logo = (app / "logo/lockup.svg").read_text(); icon = "data:image/svg+xml;base64," + base64.b64encode((app / "logo/symbol.svg").read_bytes()).decode()
fill = {"N_CONF": str(S["listed"]), "N_SHOW": str(S["nopaper"]["programmes"]), "N_FOUND": str(S["found"]["conferences"]), "N_ITEM": str(S["found"]["items"]), "N_OKCONF": str(S["confirmed"]["conferences"]), "N_OK": str(S["confirmed"]["items"]), "N_AGREE": str(S["agree"]["percent"]), "N_FIXED": str(S["corrected"]), "TERMS": f"1학기 {say(a[0])}–{say(a[1])}, 여름방학 {say(a[2])}부터, 2학기 {say(b[0])}–{say(b[1])}, 겨울방학 {say(b[2])}부터",
        "HUMAN": f"사람이 표본 {h['n']}개 비교, {h['right']}개 일치" if h else "사람이 표본 20개 비교 중",
        "DATE": max(p["checked"] for p in data).replace("-", "."), "ICON": icon, "LOGO": logo, "CSS": read("style.css"), "GLOBE": read("globe.js"), "APP": read("app.js").replace("{{HINT}}", json.dumps(hint, ensure_ascii=False)), "LAND": read("land.json"),
        "DATA": json.dumps(shown, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")}
page = read("page.html")
text = page + fill["APP"] + fill["GLOBE"] + fill["DATA"] + fill["HUMAN"] + "".join(map(chr, range(32, 127))) + "–‘’“”€£…·"
cache = app / "vendor/font/subset"; cache.mkdir(exist_ok=True)


def pack(job):                                   # one weight, cut down to the characters in use; kept on disk until those characters change
    name, chars = job; source = app / f"vendor/font/WantedSans-{name}.otf"
    kept = cache / f"{name}-{hashlib.sha256((''.join(chars) + str(source.stat().st_size)).encode()).hexdigest()[:16]}.woff2"
    if not kept.exists():
        f = TTFont(source); o = subset.Options(flavor="woff2", layout_features=["kern", "liga", "calt", "ccmp", "locl", "mark", "mkmk"], hinting=False, desubroutinize=False, notdef_outline=True)
        s = subset.Subsetter(o); s.populate(text="".join(chars)); s.subset(f); b = io.BytesIO(); f.flavor = "woff2"; f.save(b)
        for old in cache.glob(f"{name}-*.woff2"): old.unlink()
        kept.write_bytes(b.getvalue())
    return kept.read_bytes()


bold = re.sub(r"[^\x20-\x7e가-힣–]", "", page + fill["APP"] + "".join(p["conf"] for p in shown))
weights = [("Regular", 400, text), ("SemiBold", 600, text), ("ExtraBold", 800, bold)]
with ThreadPoolExecutor(3) as ex: fonts = list(ex.map(pack, [(n, sorted(set(t))) for n, _, t in weights]))
css = "".join(f'@font-face{{font-family:"Wanted Sans";font-weight:{w};font-display:swap;src:url(data:font/woff2;base64,{base64.b64encode(b).decode()}) format("woff2")}}\n' for (_, w, _), b in zip(weights, fonts))
fill["FONTS"] = css
html = re.sub(r"\{\{([A-Z_]+)\}\}", lambda m: fill[m.group(1)], page)
assert "{{" not in re.sub(r"\$\{\{", "", re.sub(r"const (DATA|LAND) = .*", "", html)), "unfilled slot"
dst = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else app / "dist/가보샤.html"; dst.parent.mkdir(parents=True, exist_ok=True); dst.write_text(html, encoding="utf8")
print(dst.name, f"{dst.stat().st_size/1024:.0f} KB (fonts {len(css)/1024:.0f}, data {len(fill['DATA'].encode())/1024:.0f}, map {len(fill['LAND'])/1024:.0f})", len(shown), "programmes")
