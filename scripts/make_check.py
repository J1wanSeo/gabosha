"""Make the sheet a person fills in: (1) time a search by hand, (2) compare a random sample with the official pages, (3) open pages that refuse programs.
Usage: python3 -I scripts/make_check.py [N] [SEED]   -> 확인표/확인표.html   (the copied answers go to survey/human_check.json)"""
import html, json, pathlib, random, sys

root = pathlib.Path(__file__).resolve().parent.parent
N, SEED = int(sys.argv[1]) if len(sys.argv) > 1 else 20, int(sys.argv[2]) if len(sys.argv) > 2 else 20261228
D = json.loads((root / "app/src/data.json").read_text()); BK = {x["code"]: x for x in json.loads((root / "source/bk21_cs.json").read_text())}
pool = sorted((p for p in D if not p.get("kind") and p["paper"] in ("non_author_first", "stated", "not_needed", "author_first") and p["country"] in ("open", "no_limit_seen")), key=lambda p: p["id"])
draw = random.Random(SEED); pick = draw.sample(pool, N)
hand = draw.sample(sorted({c for p in pool for c in p["codes"]} - {c for p in pick for c in p["codes"]}), 3)
KIND = {"travel": "여비 지원", "registration": "등록비 지원", "volunteer": "학생 자원봉사", "workshop": "박사 컨소시엄"}; CLOSED = {}
for x in json.loads((root / "survey/verified.json").read_text()):       # pages that refuse programs, with what Edu said is there
    if x["status"] == "접속불가" and x["code"] in BK: CLOSED.setdefault(x["url"], (f'{x["abbr"]} {x["edition"]}', [], x["code"]))[1].append(KIND[x["type"]])
CLOSED = [(n, " / ".join(dict.fromkeys(k)), u) for u, (n, k, _) in CLOSED.items()]
PAPER = {"non_author_first": "논문 없는 학생 우선", "stated": "논문이 없어도 된다고 적혀 있음", "not_needed": "논문을 요구하지 않음", "author_first": "논문이 없어도 되지만 저자 우선"}
LEVEL = {"any_student": "학부, 석사, 박사 모두", "graduate_only": "대학원생만", "phd_only": "박사과정만", "undergrad_only": "학부생만", "unclear": "학년 표시 없음"}
COUNTRY = {"open": "모든 나라 가능이라고 적혀 있음", "no_limit_seen": "나라 제한 없음"}
COVERS = {}                                                             # what is paid, with the official sentences that say so
for n in ("covers", "partial"):
    for k, v in json.loads((root / f"app/src/{n}.json").read_text()).items(): COVERS[k] = f'{COVERS[k]} … {v["q"]}' if k in COVERS else v["q"]
e = lambda s: html.escape(str(s or "")); link = lambda u, t: f'<a href="{e(u)}" target="_blank" rel="noopener noreferrer">{t}</a>'
radio = lambda name, pairs: "".join(f'<label><input type="radio" name="{name}" value="{v}"> {t}</label>' for v, t in pairs); memo = '<input class="memo" placeholder="메모">'
A = "".join(f'''<section data-part="hand" data-id="{c}"><h3>{e(BK[c]["name"])} ({e(BK[c]["abbr"])})</h3><div class="a"><button type="button" class="timer">시작</button><output>0:00</output>{radio("h" + c, (("found", "찾음"), ("none", "못 찾음")))}{memo}</div></section>''' for c in hand)
B = ""
for i, p in enumerate(pick, 1):
    facts = [("논문", PAPER[p["paper"]]), ("한국 학생", COUNTRY[p["country"]]), ("학년", LEVEL[p["level"]]), ("받는 것", ", ".join(w + " 일부" * (w in p["part"]) for w in p["got"]) + (f' ({p["rest"]})' if p["rest"] else "")), ("조건", ", ".join(p["cond"]) or "표시 없음"), ("마감", p["deadline"] or "표시 없음")]
    B += f'''<section data-part="check" data-id="{e(p["id"])}"><h3>{i}. {e(p["conf"])} {p["edition"]} <span>{e(p["name"])}</span></h3><p>{link(p["url"], "공식 페이지 열기")}</p>
<ul>{"".join(f'<li><label><input type="checkbox" value="{e(k)}"><b>{e(k)}</b>{e(v)}</label></li>' for k, v in facts)}</ul><blockquote lang="en">{e(p["q"])}</blockquote>{f'<p class="paid">받는 것의 근거</p><blockquote lang="en">{e(COVERS[p["id"]])}</blockquote>' if p["id"] in COVERS else ""}
<div class="a">{radio(f"r{i}", (("right", "전부 맞음"), ("wrong", "틀린 줄 있음"), ("unsure", "모르겠음")))}{memo}</div></section>'''
C = "".join(f'''<section data-part="closed" data-id="{e(n)}"><h3>{e(n)} <span>{e(k)}</span></h3><p>{link(u, "공식 페이지 열기")}</p><div class="a">{radio(f"c{i}", (("yes", "지원 있음"), ("no", "지원 없음"), ("shut", "안 열림")))}{memo}</div></section>''' for i, (n, k, u) in enumerate(CLOSED))
page = f'''<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>가보샤 확인표</title><style>
:root{{--ink:#17364a;--navy:#1f4b63;--sky:#e4f4fc;--mid:#a6d7ee;--line:#dbe7ed;--soft:#5d6d77;--coral:#c9371a}}*{{box-sizing:border-box}}body{{max-width:760px;margin:0 auto;padding:32px 20px 130px;font:16px/1.6 "Wanted Sans","Apple SD Gothic Neo","Malgun Gothic",sans-serif;color:#404040;word-break:keep-all}}
.logo svg{{height:38px;width:auto;display:block}}h1{{color:var(--ink);font-size:28px;margin:22px 0 4px}}h2{{color:var(--ink);font-size:21px;margin:44px 0 2px}}h3{{color:var(--ink);font-size:17px;margin:0}}h3 span{{font-weight:400;font-size:15px;color:var(--soft)}}p{{margin:2px 0 8px}}section{{border-top:1px solid var(--line);padding:18px 0}}h2+p{{margin-bottom:16px}}
a{{color:#1b7389;font-weight:600}}ul{{list-style:none;margin:0;padding:0}}li label{{display:flex;gap:10px;cursor:pointer;padding:2px 0}}li b{{flex:0 0 74px;color:var(--soft);font-weight:400}}li input{{margin-top:6px}}li:has(:checked){{color:var(--coral)}}blockquote{{margin:10px 0 12px;padding:10px 14px;background:var(--sky);border-radius:10px;font-size:14px}}.paid{{font-size:14px;color:var(--soft);margin:0 0 -6px}}
.a{{display:flex;flex-wrap:wrap;gap:8px 18px;align-items:center}}.a label{{cursor:pointer}}.memo{{flex:1;min-width:170px;border:1px solid var(--mid);border-radius:8px;padding:6px 10px;font:inherit;font-size:14px}}button{{border:0;border-radius:8px;padding:8px 16px;font:inherit;font-weight:700;cursor:pointer;background:var(--navy);color:#fff}}.timer.on{{background:#ff5c3e}}output{{font-variant-numeric:tabular-nums;font-weight:700;color:var(--ink);min-width:48px}}
footer{{position:fixed;left:0;right:0;bottom:0;background:#fff;border-top:1px solid var(--line);padding:12px 20px;display:flex;gap:18px;justify-content:center;align-items:center}}:focus-visible{{outline:3px solid #ff5c3e;outline-offset:2px}}</style>
<div class="logo">{(root / "app/logo/lockup.svg").read_text()}</div><h1>확인표</h1><p>위에서부터 차례로. 답은 저절로 저장됨. 끝나면 아래 '결과 복사'를 눌러 채팅에 붙여 넣기</p>
<h2>1. 손으로 찾기 3곳</h2><p>'시작'을 누르고 검색으로 찾기: 논문 없이 신청할 수 있는 학생 지원이 있는지. 가보샤는 보지 않음. 찾으면 '멈춤'. 10분이 넘으면 그만</p>{A}
<h2>2. 공식 페이지와 비교 {N}개</h2><p>무작위로 뽑음. 공식 페이지를 열어 여섯 줄이 맞는지 확인. 틀린 줄은 체크</p>{B}
<h2>3. 프로그램으로 열리지 않은 페이지 {len(CLOSED)}개</h2><p>직접 열어서 학생 지원이 있는지만 확인. 있으면 메모에 받는 것과 마감</p>{C}
<footer><span id="n"></span><button type="button" id="copy">결과 복사</button></footer><script>
const S=[...document.querySelectorAll('section')],K='gabosha-check-{SEED}',T=new Map(),clock=s=>Math.floor(s/60)+':'+String(Math.floor(s%60)).padStart(2,'0');
const read=()=>S.map(s=>({{part:s.dataset.part,id:s.dataset.id,answer:s.querySelector('input[type=radio]:checked')?.value||null,wrong:[...s.querySelectorAll('input[type=checkbox]:checked')].map(x=>x.value),memo:s.querySelector('.memo').value,seconds:s.dataset.part==='hand'?+(s.dataset.sec||0):undefined}}));
try{{JSON.parse(localStorage.getItem(K)||'[]').forEach((r,i)=>{{const s=S[i];if(!s||s.dataset.id!==r.id)return;if(r.answer)s.querySelector(`input[value=${{r.answer}}]`).checked=true;s.querySelectorAll('input[type=checkbox]').forEach(x=>x.checked=r.wrong.includes(x.value));s.querySelector('.memo').value=r.memo;if(r.seconds){{s.dataset.sec=r.seconds;s.querySelector('output').textContent=clock(r.seconds)}}}})}}catch(e){{}}
const show=()=>{{const r=read();document.getElementById('n').textContent=`${{r.filter(x=>x.answer).length}} / ${{r.length}} 완료`;try{{localStorage.setItem(K,JSON.stringify(r))}}catch(e){{}}}};addEventListener('input',show);show();
document.querySelectorAll('.timer').forEach(b=>b.onclick=()=>{{const s=b.closest('section'),o=s.querySelector('output');if(T.has(s)){{clearInterval(T.get(s));T.delete(s);b.textContent='이어서';b.classList.remove('on');show();return}}const from=Date.now()-1000*(s.dataset.sec||0);b.textContent='멈춤';b.classList.add('on');T.set(s,setInterval(()=>{{s.dataset.sec=Math.round((Date.now()-from)/1000);o.textContent=clock(+s.dataset.sec)}},250))}});
document.getElementById('copy').onclick=e=>{{const t=JSON.stringify({{seed:{SEED},items:read()}});(navigator.clipboard?navigator.clipboard.writeText(t):Promise.reject()).then(()=>e.target.textContent='복사됨',()=>prompt('아래 글을 복사하기',t))}};
</script></html>'''
dst = root / "확인표/확인표.html"; dst.parent.mkdir(exist_ok=True); dst.write_text(page, encoding="utf8")
print(f"{len(hand)} searches, {len(pick)} of {len(pool)} programmes, {len(CLOSED)} closed pages, seed {SEED} -> {dst.name}")
