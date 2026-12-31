"""Compare the two independent ChatGPT Edu readings and list every programme where they disagree, with both evidence sentences.
Usage: python3 -I scripts/compare.py [show]"""
import glob, json, pathlib, sys

root = pathlib.Path(__file__).resolve().parent.parent
R = lambda run: {r["id"]: r for f in sorted(glob.glob(str(root / f"survey/pass2/{run}/batch*.json"))) for r in json.loads(pathlib.Path(f).read_text())["results"]}
A, B = R("run1"), R("second"); V = {x["id"]: x for x in json.loads((root / "survey/verified.json").read_text())}
CHECKED = json.loads((root / "app/src/checked.json").read_text())
OK = ("non_author_first", "not_needed", "author_first")
ASK = {  # question: (first reading, second reading, first evidence, second evidence)
    "논문 없이 신청": (lambda a: a["paper"] in OK if a["paper"] != "unclear" else None, "can_apply", "paper_quote"),
    "한국 학생 제외": (lambda a: a["country"] == "restricted" if a["country"] != "unclear" else None, "korea_blocked", "country_quote"),
    "저자 우선": (lambda a: a["paper"] == "author_first" if a["paper"] in OK else None, "author_first", "paper_quote"),
    "논문 없는 학생 우선": (lambda a: a["paper"] == "non_author_first" if a["paper"] in OK else None, "non_author_first", "paper_quote"),
    "학부생 가능": (lambda a: a["level"] in ("any_student", "undergrad_only") if a["level"] != "unclear" else None, "undergrad", "level_quote"),
}
out, both = {}, sorted(set(A) & set(B))
for name, (first, key, ev) in ASK.items():
    same, diff = 0, []
    for i in both:
        a, b = first(A[i]), {"yes": True, "no": False}.get(B[i][key])
        if a is None or b is None: continue                 # one of the two found no sentence to decide on
        if a == b: same += 1
        else: diff.append(i)
    out[name] = dict(compared=same + len(diff), same=same, differ=diff)
    print(f"{name}: {same}/{same + len(diff)} 일치")
    if len(sys.argv) > 1:
        for i in diff: print(f"  {'(정리됨) ' if i in CHECKED else ''}{i} {V[i]['abbr']} {V[i]['edition']} {V[i]['title'][:50]} | 1차 {A[i]['paper']}/{A[i]['country']}/{A[i]['level']} | 2차 {key}={B[i][key]}\n     1: {(A[i][ev] or '-')[:260]}\n     2: {(B[i][key + '_quote'] or '-')[:260]}")
(root / "survey/pass2/compare.json").write_text(json.dumps(dict(judged_twice=len(both), questions=out), ensure_ascii=False, indent=1))
print(f"{len(both)} programmes read twice, {len({i for q in out.values() for i in q['differ']})} differ in at least one answer")
