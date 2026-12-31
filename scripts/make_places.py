"""Korean names, regions and coordinates for every host city. Coordinates come from GeoNames cities15000 (CC BY 4.0).
Usage: python3 -I scripts/make_places.py   -> app/src/places.json, app/src/areas.json"""
import csv, json, pathlib, re, sys, unicodedata
root = pathlib.Path(__file__).resolve().parent.parent
# English city as written on the official page | country code | Korean label | region
P = """Abu Dhabi|AE|아랍에미리트 아부다비|기타
Amsterdam|NL|네덜란드 암스테르담|유럽
Anaheim|US|미국 애너하임|북미
Athens|GR|그리스 아테네|유럽
Atlanta|US|미국 애틀랜타|북미
Auckland|NZ|뉴질랜드 오클랜드|오세아니아
Baltimore|US|미국 볼티모어|북미
Bangkok|TH|태국 방콕|아시아
Barbados|BB|바베이도스|기타
Bengaluru|IN|인도 벵갈루루|아시아
Berlin|DE|독일 베를린|유럽
Bilbao|ES|스페인 빌바오|유럽
Boston|US|미국 보스턴|북미
Boulder|US|미국 볼더|북미
Brisbane|AU|호주 브리즈번|오세아니아
Budapest|HU|헝가리 부다페스트|유럽
Buenos Aires|AR|아르헨티나 부에노스아이레스|기타
Cancun|MX|멕시코 칸쿤|기타
Chicago|US|미국 시카고|북미
Columbia|US|미국 컬럼비아|북미
Copenhagen|DK|덴마크 코펜하겐|유럽
Dallas|US|미국 댈러스|북미
Dallas–Fort Worth|US|미국 댈러스|북미
Denver|US|미국 덴버|북미
Dresden|DE|독일 드레스덴|유럽
Dublin|IE|아일랜드 더블린|유럽
Eindhoven|NL|네덜란드 에인트호번|유럽
El Paso|US|미국 엘패소|북미
Genova|IT|이탈리아 제노바|유럽
Ghent|BE|벨기에 겐트|유럽
Glasgow|GB|영국 글래스고|유럽
Goa|IN|인도 고아|아시아
Groningen|NL|네덜란드 흐로닝언|유럽
Gwangju|KR|광주|한국
Göttingen|DE|독일 괴팅겐|유럽
Hangzhou|CN|중국 항저우|아시아
Hanoi|VN|베트남 하노이|아시아
Helsinki|FI|핀란드 헬싱키|유럽
Heraklion|GR|그리스 크레타 이라클리오|유럽
Ho Chi Minh City|VN|베트남 호찌민|아시아
Hong Kong|HK|홍콩|아시아
Hong Kong SAR|HK|홍콩|아시아
Honolulu|US|미국 호놀룰루|북미
Huntington Beach|US|미국 헌팅턴비치|북미
Kobe|JP|일본 고베|아시아
Kraków|PL|폴란드 크라쿠프|유럽
Kyoto|JP|일본 교토|아시아
Lille|FR|프랑스 릴|유럽
Limassol|CY|키프로스 리마솔|유럽
Linköping|SE|스웨덴 린셰핑|유럽
Lisbon|PT|포르투갈 리스본|유럽
Liverpool|GB|영국 리버풀|유럽
Long Beach|US|미국 롱비치|북미
Los Angeles|US|미국 로스앤젤레스|북미
Lucca|IT|이탈리아 루카|유럽
Macau|MO|마카오|아시아
Madrid|ES|스페인 마드리드|유럽
Malmö|SE|스웨덴 말뫼|유럽
Melbourne|AU|호주 멜버른|오세아니아
Mexico City|MX|멕시코 멕시코시티|기타
Milan|IT|이탈리아 밀라노|유럽
Montreal|CA|캐나다 몬트리올|북미
Montréal|CA|캐나다 몬트리올|북미
Naples|IT|이탈리아 나폴리|유럽
Neuchâtel|CH|스위스 뇌샤텔|유럽
New York City|US|미국 뉴욕|북미
New York|US|미국 뉴욕|북미
Nijmegen|NL|네덜란드 네이메헌|유럽
Osaka|JP|일본 오사카|아시아
Philadelphia|US|미국 필라델피아|북미
Pittsburgh|US|미국 피츠버그|북미
Prague|CZ|체코 프라하|유럽
Providence|US|미국 프로비던스|북미
Rabat|MA|모로코 라바트|기타
Rennes|FR|프랑스 렌|유럽
Renton|US|미국 렌턴|북미
Reykjavik|IS|아이슬란드 레이캬비크|유럽
Rio de Janeiro|BR|브라질 리우데자네이루|기타
Rome|IT|이탈리아 로마|유럽
Salt Lake City|US|미국 솔트레이크시티|북미
San Francisco|US|미국 샌프란시스코|북미
San Jose|US|미국 새너제이|북미
San Sebastian|ES|스페인 산세바스티안|유럽
Seattle|US|미국 시애틀|북미
Sendai|JP|일본 센다이|아시아
Sentosa|SG|싱가포르|아시아
Seoul|KR|서울|한국
Shenyang|CN|중국 선양|아시아
Shenzhen|CN|중국 선전|아시아
Singapore|SG|싱가포르|아시아
Sydney|AU|호주 시드니|오세아니아
Taipa|MO|마카오|아시아
Tempe|US|미국 템피|북미
Tokyo|JP|일본 도쿄|아시아
Toronto|CA|캐나다 토론토|북미
Turin|IT|이탈리아 토리노|유럽
Vancouver|CA|캐나다 밴쿠버|북미
Vienna|AT|오스트리아 빈|유럽
Wellington|NZ|뉴질랜드 웰링턴|오세아니아
Łódź|PL|폴란드 우치|유럽"""
FIX = {"Barbados": (13.1, -59.6), "Goa": (15.4, 73.9), "Sentosa": (1.25, 103.83), "Taipa": (22.16, 113.56), "Dallas–Fort Worth": (32.78, -96.8), "Hong Kong SAR": (22.28, 114.16),
       "Rennes": (48.11, -1.67), "San Jose": (37.34, -121.89), "Columbia": (34.0, -81.03)}
AREAS = {"보안·암호": "CCS S&P EUROCRYPT CRYPTO Security ACSAC ESORICS RAID NDSS ASIACCS FC CSF ASIACRYPT SEC(IFIP-SEC) SOUPS TCC",
 "AI": "AAAI KDD NIPS ICML IJCAI COLT UAI ICDM KR AAMAS ECAI GECCO AISTATS ICAPS PAKDD SDM CogSci ITS", "언어": "ACL EMNLP NAACL/HLT EACL COLING",
 "비전·그래픽스": "MM CVPR VIS SIGGRAPH ICCV Eurographics ECCV PG i3DG ACCV SGP InfoVis AVSS ICPR VR VRST ISMAR ICMR MICCAI NOSSDAV", "HCI": "CHI CSCW UbiComp IUI UIST",
 "데이터·웹": "SIGIR SIGMOD VLDB/PVLDB WWW CIKM WSDM PODS ICDE EDBT ISWC RecSys DASFAA ICWS",
 "시스템·구조": "SOSP ASPLOS HPCA MICRO ISCA OSDI PPoPP SC DAC ICCAD PACT ATC FAST EuroSys ICS DATE IPDPS HPDC MASCOTS PERFORMANCE SIGMETRICS EMSOFT CASES CODES RTSS RTAS ECRTS LCTES CC CGO VEE SOCC CLUSTER ICCD HiPC MSST ISLPED ISPASS IISWC SRDS CCGrid HiPEAC Europar ICPP MIDDLEWARE ICDCS DSN SAC CLOUD",
 "네트워크·모바일": "MobiCom SIGCOMM INFOCOM NSDI SenSys MobiSys MobiHoc IPSN PerCom CoNEXT IMC ICNP SECON ANCS MASS NOMS",
 "SW공학·언어론": "FSE OOPSLA CAV ICSE PLDI POPL ASE ISSTA MODELS ECOOP ESOP ICSME(ICSM) RE ICFP TACAS CSEET ICST ISSRE FASE ICSOC SAS ICLP",
 "이론": "STOC FOCS SPAA PODC LICS SODA SoCG CCC ESA ICALP DISC CONCUR IJCAR ISAAC STACS", "로봇·바이오": "RSS ICRA BIBM ISMB RECOMB"}
fold = lambda s: "".join(c for c in unicodedata.normalize("NFKD", s.replace("Ł", "L").replace("ł", "l")) if not unicodedata.combining(c)).lower()
geo = {}
csv.field_size_limit(10**8)
for r in csv.reader(open(root / "app/vendor/geonames/cities15000.txt", encoding="utf8"), delimiter="\t", quoting=csv.QUOTE_NONE):
    names = {fold(r[1]), fold(r[2])} | {fold(x) for x in r[3].split(",") if x}
    for n in names:
        k = (n, r[8]); pop = int(r[14] or 0)
        if k not in geo or pop > geo[k][2]: geo[k] = (round(float(r[4]), 2), round(float(r[5]), 2), pop, r[1])
out, miss = {}, []
for l in P.splitlines():
    en, cc, ko, reg = l.split("|"); g = FIX.get(en) or geo.get((fold(en), cc))
    if not g: miss.append(en); continue
    out[en] = dict(ko=ko, region=reg, lat=g[0], lon=g[1])
E = json.loads((root / "survey/events.json").read_text())
unmapped = sorted({e["place"] for e in E if e["place"] and e["place"] != "Online" and e["place"].split(",")[0].strip() not in out})
B = {b["abbr"] for b in json.loads((root / "source/bk21_cs.json").read_text())}; amap = {a: k for k, v in AREAS.items() for a in v.split()}
(root / "app/src/places.json").write_text(json.dumps(out, ensure_ascii=False, indent=0)); (root / "app/src/areas.json").write_text(json.dumps(amap, ensure_ascii=False, indent=0))
print(len(out), "cities, no coordinates:", miss, "| places not covered:", unmapped, "| conferences without an area:", sorted(B - set(amap)), "| extra:", sorted(set(amap) - B))
for c in ("Renton", "Athens", "Melbourne", "Boulder", "Seoul", "Lucca", "Dublin", "Glasgow", "Boston", "Vancouver", "Wellington", "Macau", "Gwangju"): print(c, out[c]["lat"], out[c]["lon"], end=" ; ")
