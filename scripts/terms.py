"""When does a conference fall in the school year of Seoul National University: vacation, classes, or an exam period?
The official calendar gives classes and vacation (2025, 2026). Exam periods come from the school's own notices about extra night buses "시험기간 중".
2027 is not announced yet, so its dates follow a rule that reproduces every announced date below; the page marks them as an estimate.
Usage: python3 -I scripts/terms.py     checks the saved notices and the rule, then prints the 2027 estimate"""
import datetime, html, pathlib, re

root = pathlib.Path(__file__).resolve().parent.parent
D, days = datetime.date, datetime.timedelta
CALENDAR = "https://www.snu.ac.kr/academics/resources/calendar"
# opening day, last day of classes, first day of vacation, midterm period, final period (None: no notice found)
OFFICIAL = {(2025, 1): (D(2025, 3, 4), D(2025, 6, 16), D(2025, 6, 24), None, None), (2025, 2): (D(2025, 9, 1), D(2025, 12, 12), D(2025, 12, 22), None, None),
            (2026, 1): (D(2026, 3, 3), D(2026, 6, 15), D(2026, 6, 23), (D(2026, 4, 13), D(2026, 5, 1)), (D(2026, 5, 26), D(2026, 6, 15))),
            (2026, 2): (D(2026, 9, 1), D(2026, 12, 14), D(2026, 12, 22), (D(2026, 10, 12), D(2026, 10, 30)), (D(2026, 11, 30), D(2026, 12, 14)))}
NOTICES = {"calendar_2025.html": (CALENDAR + "?year=2025", ["04(화) 제1학기 개강", "16(월) 제1학기 종강", "24(화) 하계휴가 시작", "01(월) 제2학기 개강", "12(금) 제2학기 종강", "22(월) 동계휴가 시작"]),
           "calendar_2026.html": (CALENDAR, ["03(화) 제1학기 개강", "15(월) 제1학기 종강", "23(화) 하계휴가 시작", "01(화) 제2학기 개강", "14(월) 제2학기 종강", "22(화) 동계휴가 시작"]),
           "exam_2026_1.html": ("https://health.snu.ac.kr/?kboard_content_redirect=5243", ["시험기간 야간 도서관 증차", "4.13.(월)~5.1.(금)", "5.26.(화)~6.15.(월)"]),
           "exam_2026_2.html": ("https://cse.snu.ac.kr/ko/community/notice/25702", ["시험기간 중 야간 도서관 셔틀버스 증차", "2026. 10. 12.(월) ~ 10. 30.(금)", "2026. 11. 30.(월) ~ 12. 14.(월)"])}


def rule(opening, half):
    """15 weeks of classes, then a week for make-up classes, then vacation. Midterms: weeks 7 to 9. Finals: from week 13 (spring) or 14 (autumn) to the last day."""
    monday = opening - days(opening.weekday()); week = lambda n: monday + days(7 * (n - 1)); weekday = lambda d, step: d if d.weekday() < 5 else weekday(d + days(step), step)
    last = weekday(opening + days(7 * 15 - 1), -1)
    return opening, last, weekday(last + days(8), 1), (week(7), week(9) + days(4)), (week(13 if half == 1 else 14), last)


def opening(year, half):                          # the first weekday of the term that is not a holiday (1 March is)
    d = D(year, 3, 2) if half == 1 else D(year, 9, 1)
    return d + days((7 - d.weekday()) % 7 if d.weekday() > 4 else 0)


TERMS = {**OFFICIAL, **{(y, h): rule(opening(y, h), h) for y in (2027,) for h in (1, 2)}}


def season(dates):
    """The days of a conference -> dict(k=summer|winter|term|mid|fin, d=weekdays that fall into the term, sure=dates are announced), None when unknown.
    One day inside an exam period is enough for that label: the strictest reading wins."""
    found, lost, sure = set(), 0, True
    if not dates: return None
    for x in dates:
        year = x.year if x.month > 2 else x.year - 1
        if (year, 1) not in TERMS: return None
        s1, s2 = TERMS[year, 1], TERMS[year, 2]; sure &= year in {y for y, _ in OFFICIAL}
        t = next((t for t in (s1, s2) if t[0] <= x <= t[1]), None)
        if not t: found.add("winter" if x > s2[1] or x < s1[0] else "summer"); continue
        lost += x.weekday() < 5
        found.add("mid" if t[3] and t[3][0] <= x <= t[3][1] else "fin" if t[4] and t[4][0] <= x <= t[4][1] else "term")
    return dict(k=next(k for k in ("fin", "mid", "term", "summer", "winter") if k in found), d=lost, sure=sure)


if __name__ == "__main__":
    plain = lambda f: re.sub(r"\s+", "", html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<(script|style).*?</\1>", " ", (root / "source/snu" / f).read_text(encoding="utf8", errors="replace")))))
    for f, (url, words) in NOTICES.items():
        if not (root / "source/snu" / f).exists(): print("no saved copy, look for", words, "at", url); continue
        t = plain(f); assert all(re.sub(r"\s+", "", w) in t for w in words), (f, [w for w in words if re.sub(r"\s+", "", w) not in t])
    n = 0
    for (y, h), t in OFFICIAL.items():
        r = rule(t[0], h); assert opening(y, h) == t[0] or (y, h) in ((2025, 1), (2026, 1)), (y, h)      # 3 March 2025 was a substitute holiday, 2 March 2026 too
        assert r[1:3] == t[1:3], (y, h, r, t); n += 2
        for a, b in zip(r[3:], t[3:]):
            if b: assert b[1] == a[1] and 0 <= (b[0] - a[0]).days <= 1, (y, h, a, b); n += 2                # 25 May 2026 was a holiday, so that period opened on Tuesday
    print("rule matches", n, "announced dates in", len(OFFICIAL), "terms"); say = lambda v: "none" if v is None else f"{v.month}.{v.day}" if isinstance(v, D) else f"{v[0].month}.{v[0].day}-{v[1].month}.{v[1].day}"
    for k in ((2026, 1), (2026, 2), (2027, 1), (2027, 2)): print(k, "announced" if k in OFFICIAL else "estimate", *map(say, TERMS[k]))
