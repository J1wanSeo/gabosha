const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const DAY = 864e5, today = new Date(); today.setHours(0, 0, 0, 0);
const date = s => new Date(s + 'T00:00:00'), md = s => { const d = date(s); return `${d.getMonth() + 1}월 ${d.getDate()}일`; };
const left = p => Math.round((date(p.deadline) - today) / DAY);
const PAPER = { non_author_first: ['없는 학생 우선'], stated: ['없어도 됨', '공고에 적혀 있음'], not_needed: ['없어도 됨'], author_first: ['없어도 됨', '저자 우선'], required: ['필요'] };
const LEVEL = { any_student: '학부 석사 박사', graduate_only: '석사 박사', phd_only: '박사', undergrad_only: '학부' };
const TERM = { summer: '여름방학', winter: '겨울방학', term: '학기 중', mid: '중간고사 기간', fin: '기말고사 기간' };
const FITS = { ug: ['any_student', 'undergrad_only'], ms: ['any_student', 'graduate_only'], phd: ['any_student', 'graduate_only', 'phd_only'] };
const FIRST = 12, open = { wait: FIRST, tbd: FIRST };
const nextDay = s => { const d = date(s); d.setDate(d.getDate() + 1); return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0'); };
DATA.filter(p => p.rounds).forEach(p => {        // shared funds: the next round is the deadline, yearly rounds come back
  while (p.yearly && p.rounds.length && date(p.rounds[0].d) < today) { const r = p.rounds.shift(); p.rounds.push({ ...r, d: +r.d.slice(0, 4) + 1 + r.d.slice(4) }); }
  p.rounds = p.rounds.filter(r => date(r.d) >= today); p.deadline = p.rounds.length ? p.rounds[0].d : null;
});
let chosen = null, sheet = null, mine = false;             // mine: picked by the reader, so a filter change keeps it while it still fits

// The dates and city we know belong to p.year. They help only while that edition can still be applied for.
const over = p => p.start && p.start.length > 7 && date(p.start) < today;
const missed = p => p.deadline && left(p) < 0 && p.edition >= p.year;
const ahead = p => p.year && !over(p) && !missed(p);
const group = p => p.kind ? p.kind : p.deadline && left(p) >= 0 || p.open && ahead(p) ? 'now' : !p.deadline && p.edition >= p.year && ahead(p) ? 'tbd' : 'wait';
function nextTurn(p) {                           // when last year's deadline comes round again
  if (!p.deadline) return Infinity;
  const d = date(p.deadline); while (d < today) d.setFullYear(d.getFullYear() + 1); return +d;
}
function shown() {
  const f = Object.fromEntries(new FormData($('.filters')));
  return DATA.filter(p => !(p.kind === 'home' && (over(p) || f.get || f.major)) && inTime(p, f.when) && (f.paper === 'yes' || (p.paper !== 'required' && PAPER[p.paper])) && (!f.level || FITS[f.level].includes(p.level))
    && (!f.major || p.major) && (!f.get || p.get.includes(f.get)) && (!f.region || p.kind === 'common' || (ahead(p) && p.region === f.region)) && (!f.area || !p.area || p.area === f.area));
}
// seasons follow the school year of Seoul National University; shared funds work for any conference, an unknown date is never called a vacation
const inTime = (p, w) => !w || p.kind === 'common' || (w === 'vac' ? ['summer', 'winter'].includes(p.sea?.k) : !['mid', 'fin'].includes(p.sea?.k));
const conf = p => p.kind !== 'common' && ahead(p) ? `${p.conf} ${p.year}` : p.conf;
function where(p) {
  if (p.kind === 'common') return p.covers;
  if (p.apart) return `${p.edition}년에 함께 개최, 다음은 학회마다 따로`;
  if (!ahead(p) || !p.place) return `${(p.year || 2026) + (ahead(p) ? 0 : 1)}년 장소 미정`;
  return p.place + (p.when ? `, ${p.when}` : '') + (p.sure ? '' : ' (미확인)');
}
const marks = p => [p.paper === 'non_author_first' && (p.mark || '논문 없는 학생 우선'), p.major && '전공 무관', ahead(p) && p.region === '한국' && '국내 개최'].filter(Boolean);
const season = p => p.sea && p.kind !== 'common' ? `<i class="sea ${p.sea.k}${ahead(p) ? '' : ' last'}">${ahead(p) ? '' : '지난 회차 '}${TERM[p.sea.k]}</i>` : '';
const chips = (list, cls = '') => list.map(w => `<i${cls && ` class="${cls}"`}>${esc(w)}</i>`).join('');
const paid = p => (p.got.length ? `<span class="got">${p.got.map(w => p.part?.includes(w) ? `<i class="half" title="${w} 일부 지원">${w}<span class="sr"> 일부</span></i>` : `<i>${w}</i>`).join('')}</span>` : '') + (p.rest ? `<span class="much">${esc(p.rest)}</span>` : '');      // half filled: paid in part
const pays = p => p.got.length ? p.got.map(w => w + (p.part?.includes(w) ? ' 일부' : '')).join(', ') + (p.rest ? ` (${p.rest})` : '') : p.much;          // the same in words, for letters
const stop = p => p.warn || (p.funds === 'not_allowed' ? '다른 여비 있으면 불가' : '');
function row(p, g) {
  const n = p.deadline ? left(p) : null, on = chosen === p.id, live = g === 'now' || g === 'common', two = (a, b, soon) => `<b>${a}</b><small${soon ? ' class="soon"' : ''}>${b}</small>`;
  const day = g === 'home' ? two(md(p.start), Math.round((date(p.start) - today) / DAY) + '일 뒤 시작')
    : p.deadline ? two(md(p.deadline), live ? (n ? n + '일 남음' : '오늘 마감') : date(p.deadline).getFullYear() + '년 마감', live && n <= 14)
    : g === 'now' ? two('접수 중', '마감 날짜 없음') : g !== 'common' ? two('미정', p.edition + '년 공고') : p.last ? two('미정', `지난 마감 ${+p.last.slice(5, 7)}.${+p.last.slice(8)}`) : two('학회별', '각 학회에서 공고');
  const sub = [...(g === 'home' ? [] : marks(p)).map(m => `<em>${m}</em>`), p.paper === 'required' && '논문이나 선발 필요', p.paper === 'author_first' && '저자 우선', ...p.cond.map(esc), esc(stop(p))].filter(Boolean).join(' / ');
  return `<li><button type="button" class="row" data-id="${p.id}"${on ? ' aria-current="true"' : ''}><span class="day">${day}</span>
    <span><b>${esc(conf(p))}</b><small>${p.members ? esc(p.members) + '<br>' : ''}${esc(where(p))}</small></span><span class="get"><span class="pay">${paid(p)}${p.sea?.k === 'term' ? '' : season(p)}</span><small>${sub}</small></span></button>
    ${on ? `<div class="inline"><div class="info">${info(p)}</div></div>` : ''}</li>`;
}
const day = d => d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0');
const span = (a, b) => !b || a === b ? md(a) : a.slice(0, 7) === b.slice(0, 7) ? `${md(a).slice(0, -1)}–${+b.slice(8)}일` : `${md(a)} – ${md(b)}`.replace(/월 /g, '월\u00a0');
const about = d => `${d.getFullYear()}년 ${d.getMonth() + 1}월 ${d.getDate() <= 10 ? '초' : d.getDate() <= 20 ? '중순' : '말'}`;
const ends = p => { const m = /– (\d+)\.(\d+)$/.exec(p.when || ''); return m ? `${p.start.slice(0, 4)}-${m[1].padStart(2, '0')}-${m[2].padStart(2, '0')}` : p.start; };
function timeline(p) {                           // dated steps from the official page, plus estimates from the last round when the next one is not out
  const g = group(p), now = day(today), N = [], add = (d, when, text, kind = '', sub = '') => N.push({ d, when, text, kind, sub });
  const last = p.last || p.deadline, letter = p.letter;
  if (g === 'common') p.rounds.slice(0, 4).forEach((r, i) => add(r.d, md(r.d), p.yearly && i && p.rounds[0].t === r.t ? '다음 마감' : `신청 마감 (${r.t})`, i ? '' : 'due', p.tz === 'AoE' ? `한국시간 ${md(nextDay(r.d))} 20:59` : ''));
  (p.steps || []).forEach(s => { if (g !== 'wait') add(s.d, s.w || span(s.d, s.to), s.t, '', s.s); });
  if (g === 'now' && p.deadline) add(p.deadline, md(p.deadline), '신청 마감', 'due', p.kst ? `한국시간 ${p.kst}` : '');
  else if (g !== 'common' && last) {                               // same season as last time, always marked as an estimate
    const t = new Date(nextTurn({ deadline: last })), years = t.getFullYear() - date(last).getFullYear(), move = d => { const x = date(d); x.setFullYear(x.getFullYear() + years); return x; };
    add(last, `${+last.slice(0, 4)}.${+last.slice(5, 7)}.${+last.slice(8)}`, '지난 마감');
    if (!(ahead(p) && p.start && day(t) > p.start)) {
      if (p.opens) add(day(move(p.opens)), about(move(p.opens)), '모집 시작 (추정)', 'guess');
      add(day(t), about(t), '신청 마감 (추정)', 'guess');
      if (p.result) add(day(move(p.result)), about(move(p.result)), '결과 발표 (추정)', 'guess');
    }
  }
  if ((g === 'tbd' || p.open) && !last) add(now + '~', '미정', '신청 마감 (공고에 날짜 없음)', 'guess');
  if (g === 'common' && !p.deadline) add(now + '~', '미정', p.last ? `신청 마감 (지난 마감 ${p.last.slice(0, 4)}년 ${md(p.last)})` : '신청 마감 (각 학회에서 공고)', 'guess');
  if (g !== 'common' && ahead(p) && p.start) add(p.start + '~', p.start.length > 7 ? span(p.start, ends(p)) : `${+p.start.slice(5)}월`, `${conf(p)}${p.place ? ', ' + p.place : ''}`, 'meet');
  const tasks = p.now || [letter && '교수님께 추천서나 확인서 부탁', { now: '온라인으로 신청', tbd: '공식 페이지에서 신청 날짜 확인', wait: '공식 페이지에서 지난 조건 읽기', common: p.deadline ? '갈 학회를 정하고 온라인으로 신청' : '갈 학회의 공고 확인', home: '공식 페이지에서 등록비와 등록 시작 확인' }[g], g === 'home' && '교수님께 등록비 지원 여쭤보기'].filter(Boolean);
  add(now, '지금', tasks, 'now'); const rank = n => n.d + (n.kind === 'now' ? '' : '!');
  return N.sort((a, b) => rank(a) < rank(b) ? -1 : 1).map(n => ({ ...n, kind: n.d < now ? 'past' : n.kind }));
}
const line = p => `<ol class="tl">${timeline(p).map(n => `<li class="${n.kind}"><time>${esc(n.when)}</time><div>${[].concat(n.text).map(t => `<p>${esc(t)}</p>`).join('')}${n.sub ? `<small>${esc(n.sub)}</small>` : ''}</div></li>`).join('')}</ol>`;
function info(p) {
  const past = group(p) === 'wait', home = p.kind === 'home', s = p.kind !== 'common' && p.sea, asked = p.cond.filter(w => !p.docs.includes(w));
  const facts = [
    ['시기', s && season(p) + (s.d ? `평일 ${s.d}일` : ['summer', 'winter'].includes(s.k) ? '' : '주말')],
    ...(home ? [['참고', chips(p.cond)]] : [
      ['학년', LEVEL[p.level] && ['학부', '석사', '박사'].map(l => `<i class="${LEVEL[p.level].includes(l) ? 'yes' : 'no'}">${l}</i>`).join('')],
      ['논문', p.mark ? '<i class="up">없는 학생만</i>' : PAPER[p.paper] && chips(PAPER[p.paper].slice(0, 1), p.paper === 'non_author_first' ? 'up' : '') + chips(PAPER[p.paper].slice(1))],
      ['전공', p.major && '<i class="up">무관</i>'],
      ['조건', (stop(p) ? `<i class="stop">${esc(stop(p))}</i>` : '') + chips(asked) + (p.funds === 'must_explain' ? '<i>다른 재원 설명</i>' : '')],
      ['내는 것', chips(p.docs)], ['참고', p.note && p.note.split(' / ').map(n => `<span>${esc(n)}</span>`).join('')]])].filter(f => f[1]);
  return `<h2>${esc(conf(p))}</h2><p class="where">${esc(where(p))}</p><p class="pay">${paid(p)}</p>
    <dl>${facts.map(([k, v]) => `<dt>${k}</dt><dd>${v}</dd>`).join('')}</dl>
    <h3>Timeline</h3>${line(p)}
    <details class="proof"><summary>공식 문장${past ? ` (${p.edition}년 공고)` : ''}</summary><blockquote><p lang="en">${esc(p.q)}</p><p>${esc(p.qk)}</p></blockquote></details>
    <p class="src"><a href="${esc(p.url)}" target="_blank" rel="noopener noreferrer">공식 페이지 열기</a>, ${p.checked.replaceAll('-', '.')} 확인</p>
    <div class="acts">${home ? '' : '<button type="button" class="main-act" data-sheet="edu">Edu로 지원 글 준비</button>'}<button type="button"${home ? ' class="main-act"' : ''} data-sheet="prof">교수님께 보낼 글</button></div>
    ${sheet ? `<div class="text"><pre>${esc(sheet === 'edu' ? edu(p) : prof(p))}</pre><button type="button" data-copy>복사</button></div>` : ''}`;
}
const what = p => p.volunteer ? '학생 자원봉사' : '학생 참가 지원';
function prof(p) {                               // a message to a real person, so full polite sentences
  if (p.kind === 'home') return `교수님 안녕하세요. [이름]입니다.
${p.place === '온라인' ? '온라인으로' : p.place + '에서'} 열리는 ${conf(p)}(${p.when})에 참석하고 싶어 여쭤봅니다.

${p.place === '온라인' ? '온라인 학회라' : '국내에서 열려'} 해외 여비 없이 등록비만 필요합니다. 연구실에서 등록비를 지원받을 수 있을까요?

공식 안내: ${p.url}

감사합니다.
[이름] 드림`;
  const letter = p.letter, q = [];
  if (p.funds === 'not_allowed') q.push('다른 곳에서 여비를 받을 수 있으면 신청할 수 없습니다. 연구실에서 여비를 지원받을 수 있을까요?');
  q.push(p.funds === 'not_allowed' ? '어렵다면 이 지원에 신청해도 괜찮을까요?' : '신청해도 괜찮을까요?');
  if (letter) q.push('신청에 교수님 추천서나 확인서가 필요합니다. 부탁드려도 될까요?');
  if (!p.get.includes('t')) q.push('여비는 지원되지 않습니다. 연구실에서 여비를 지원받을 수 있을까요?');
  const shared = p.kind === 'common';
  return `교수님 안녕하세요. [이름]입니다.
${shared ? '[학회 이름]' : `${ahead(p) && p.place ? `${p.place}에서 열리는 ` : ''}${conf(p)}${ahead(p) && p.when ? `(${p.when})` : ''}`}에 참석하고 싶어 여쭤봅니다.

${shared ? `학회 참가를 돕는 '${p.conf}' 제도가 있습니다.` : `학회에 ${what(p)} 제도가 있습니다.`} 지원 내용은 '${pays(p)}'입니다.${p.deadline && ['now', 'common'].includes(group(p)) ? ` 마감은 ${md(p.deadline)}입니다.` : ''}

${q.map((x, i) => `${i + 1}. ${x}`).join('\n')}

공식 안내: ${p.url}

감사합니다.
[이름] 드림`;
}
function edu(p) {
  return `역할: 지원 글 도우미. 대신 쓰기 금지. 질문, 빠진 것 찾기, 다듬기만 담당

신청하는 것: ${p.kind === 'common' ? `${p.conf} (${p.name})\n- 갈 학회: [학회 이름]` : `${conf(p)} ${what(p)} (${p.name})`}
- 공식 페이지: ${p.url}
- 공식 문장: "${p.q}"
- 받는 것: ${pays(p)}${p.cond.length ? `\n- 조건: ${p.cond.join(', ')}` : ''}${p.docs.length ? `\n- 내는 것: ${p.docs.join(', ')}` : ''}

순서
1. 공식 페이지를 열어 마감, 자격, 내는 것, AI 사용 규정 대조. 위와 다르면 먼저 알리기. AI 사용 금지면 규정을 보여 주고 중단
2. 학년과 전공, 가고 싶은 이유, 다녀와서 달라질 점, 여비 사정을 하나씩 질문. 답이 막연하면 다시 질문
3. 내가 초안을 쓴 뒤 빠진 것과 근거가 약한 문장 지적
4. 영어로 옮기고 문법과 표현만 수정. 바꾼 곳은 이유와 함께 표로 정리
5. 내가 말하지 않은 사실, 숫자, 경험 추가 금지. 마지막에 문장마다 내 답의 어디에서 나왔는지 표시`;
}

const globe = Globe($('.globe'), LAND, pin => { const p = shown().find(x => x.lat === pin.lat && x.lon === pin.lon && ahead(x)); if (p) { mine = true; choose(p.id, true); } });
const HINT = {{HINT}};
const due = (a, b) => (a.deadline || '9').localeCompare(b.deadline || '9'), begins = (a, b) => (a.start || '9').localeCompare(b.start || '9');
const ORDER = { now: due, common: due, home: begins, tbd: begins, wait: (a, b) => nextTurn(a) - nextTurn(b) };
const sorted = L => Object.fromEntries(Object.entries(ORDER).map(([k, by]) => [k, L.filter(p => group(p) === k).sort(by)]));
function draw() {
  $('.hint').textContent = HINT[new FormData($('.filters')).get('when')] || '';
  const L = shown(), G = sorted(L);
  const T = { now: '지금 신청 가능', common: '여러 학회에 쓸 수 있는 지원', home: '비행기 없이 갈 수 있는 학회', tbd: '2027년 공고 있음, 마감 날짜 미정', wait: '다음 공고 대기' };
  $('#list').innerHTML = ['now', 'common', 'home', 'tbd', 'wait'].map(k => {
    const all = G[k], n = open[k] || all.length; if (!all.length && k !== 'now') return '';
    return `<section class="group"><h2>${T[k]} ${all.length}</h2>${all.length ? `<ul>${all.slice(0, n).map(p => row(p, k)).join('')}</ul>` : '<p class="empty">조건에 맞는 곳 없음. 지역이나 분야를 넓혀 보기</p>'}
      ${all.length > n ? `<button type="button" class="more" data-more="${k}">${all.length - n}개 더 보기</button>` : ''}</section>`;
  }).join('');
  const seen = new Set(); globe.pins(L.filter(p => p.lat != null && ahead(p) && !seen.has(p.lat + ',' + p.lon) && seen.add(p.lat + ',' + p.lon)).map(p => ({ lat: p.lat, lon: p.lon })));
  const p = DATA.find(x => x.id === chosen); $('.side .info').innerHTML = p ? info(p) : '';
}
function choose(id, scroll) {
  if (id !== chosen) { sheet = null; $('.side').scrollTop = 0; } chosen = id; const p = DATA.find(x => x.id === id);
  if (scroll) open[group(p)] = 999;
  draw(); globe.go(p && ahead(p) && p.lat != null ? { lat: p.lat, lon: p.lon, label: p.place.split(' ').slice(-1)[0] } : null);
  if (scroll) $(`.row[data-id="${id}"]`)?.scrollIntoView({ block: 'center' });
}
document.addEventListener('click', e => {
  const r = e.target.closest('.row'); if (r) { const id = r.dataset.id; mine = true; choose(id); $(`.row[data-id="${id}"]`)?.focus({ preventScroll: true }); return; }
  const m = e.target.closest('[data-more]'); if (m) { open[m.dataset.more] = 999; draw(); return; }
  const s = e.target.closest('[data-sheet]'); if (s) { const box = s.closest('.side') ? '.side' : '.inline'; sheet = sheet === s.dataset.sheet ? null : s.dataset.sheet; draw(); $(`${box} [data-sheet="${s.dataset.sheet}"]`)?.focus({ preventScroll: true }); $(`${box} .text`)?.scrollIntoView({ block: 'nearest' }); return; }
  const c = e.target.closest('[data-copy]'); if (c) {
    const pre = c.previousElementSibling, sel = () => { const x = getSelection(), y = document.createRange(); y.selectNodeContents(pre); x.removeAllRanges(); x.addRange(y); };
    (navigator.clipboard ? navigator.clipboard.writeText(pre.textContent) : Promise.reject()).then(() => { c.textContent = '복사됨'; }, () => { sel(); c.textContent = document.execCommand('copy') ? '복사됨' : '선택됨. 직접 복사하기'; });
  }
});
$('.filters').addEventListener('change', () => { open.wait = open.tbd = FIRST; if (mine && shown().some(p => p.id === chosen)) return draw(); mine = false; const p = best(); if (p) choose(p.id); else { chosen = null; draw(); globe.go(null, 0); } });
const areas = [...new Set(DATA.map(p => p.area).filter(Boolean))].sort((a, b) => a.localeCompare(b, 'ko')); $('select[name=area]').append(...areas.map(a => new Option(a, a)));
$('select[name=region]').append(...['한국', '아시아', '유럽', '북미', '오세아니아', '기타'].filter(a => DATA.some(p => p.region === a && ahead(p))).map(a => new Option(a, a)));
const best = () => { const G = sorted(shown()); return [...G.now].sort((a, b) => (b.star || 0) - (a.star || 0))[0] || G.home[0] || G.tbd[0] || G.wait[0]; };
const first = best(); draw(); if (first) choose(first.id); else globe.go(null, 0);
