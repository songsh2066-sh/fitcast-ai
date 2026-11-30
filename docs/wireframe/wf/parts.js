// FitCast AI 와이어프레임 공통 부품: 아이콘, 의류 그림, 날씨 아이콘, 샘플 데이터
const ICON = {
  home: '<path d="M4 11 12 4l8 7v8.5a1 1 0 0 1-1 1h-4.5v-6h-5v6H5a1 1 0 0 1-1-1Z"/>',
  hanger: '<path d="M12 7.5a2 2 0 1 1 2-2c0 1.2-2 1.6-2 3.2v.6"/><path d="M12 9.3 3.2 15.6a1 1 0 0 0 .6 1.8h16.4a1 1 0 0 0 .6-1.8Z"/>',
  chat: '<path d="M5 5h14a1 1 0 0 1 1 1v10a1 1 0 0 1-1 1h-8l-4.5 3.5V17H5a1 1 0 0 1-1-1V6a1 1 0 0 1 1-1Z"/><path d="M12 8.2l.9 1.9 1.9.9-1.9.9-.9 1.9-.9-1.9-1.9-.9 1.9-.9Z"/>',
  user: '<circle cx="12" cy="8.5" r="3.8"/><path d="M4.5 20c1.2-3.8 4-5.6 7.5-5.6s6.3 1.8 7.5 5.6"/>',
  search: '<circle cx="11" cy="11" r="6.5"/><path d="m16 16 4 4"/>',
  filter: '<path d="M4 7h10M18 7h2M4 17h4M12 17h8"/><circle cx="16" cy="7" r="2"/><circle cx="10" cy="17" r="2"/>',
  close: '<path d="M6 6l12 12M18 6 6 18"/>',
  back: '<path d="M15 5l-7 7 7 7"/>',
  chev: '<path d="M9 5l7 7-7 7"/>',
  down: '<path d="M6 9l6 6 6-6"/>',
  bookmark: '<path d="M7 4h10a1 1 0 0 1 1 1v15l-6-4-6 4V5a1 1 0 0 1 1-1Z"/>',
  bookmarkf: '<path d="M7 4h10a1 1 0 0 1 1 1v15l-6-4-6 4V5a1 1 0 0 1 1-1Z" fill="currentColor"/>',
  camera: '<path d="M4 8h3.2l1.6-2.5h6.4L16.8 8H20a1 1 0 0 1 1 1v9.5a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V9a1 1 0 0 1 1-1Z"/><circle cx="12" cy="13.5" r="3.6"/>',
  image: '<rect x="3.5" y="4.5" width="17" height="15" rx="2"/><circle cx="9" cy="9.5" r="1.8"/><path d="m4 18 5.5-5 4 3.5 2.5-2 4 3.5"/>',
  pin: '<path d="M12 21s-6.5-6-6.5-11a6.5 6.5 0 0 1 13 0c0 5-6.5 11-6.5 11Z"/><circle cx="12" cy="10" r="2.4"/>',
  locate: '<circle cx="12" cy="12" r="6.5"/><circle cx="12" cy="12" r="2"/><path d="M12 2.5v3M12 18.5v3M2.5 12h3M18.5 12h3"/>',
  check: '<path d="m5 12.5 4.5 4.5L19 7.5"/>',
  refresh: '<path d="M19.5 12a7.5 7.5 0 1 1-2.2-5.3"/><path d="M19.5 4.5V9H15"/>',
  stop: '<rect x="7" y="7" width="10" height="10" rx="1.5" fill="currentColor" stroke="none"/>',
  send: '<path d="M12 19V5M6 11l6-6 6 6"/>',
  plus: '<path d="M12 5v14M5 12h14"/>',
  trash: '<path d="M5 7h14M10 7V5h4v2M7 7l1 13h8l1-13"/>',
  pencil: '<path d="M15.5 5.5l3 3L9 18H6v-3Z"/>',
  info: '<circle cx="12" cy="12" r="8.5"/><path d="M12 11v5.5M12 7.6v.2"/>',
  alert: '<path d="M12 4 21 19.5H3Z"/><path d="M12 10v4.5M12 17.2v.2"/>',
  wind: '<path d="M3 9h11a2.5 2.5 0 1 0-2.5-2.5M3 13h15a2.5 2.5 0 1 1-2.5 2.5M3 17h7"/>',
  drop: '<path d="M12 3.5s6 6.5 6 11a6 6 0 0 1-12 0c0-4.5 6-11 6-11Z"/>',
  umbrella: '<path d="M3.5 12a8.5 8.5 0 0 1 17 0Z"/><path d="M12 12v6.5a2 2 0 0 1-4 0"/>',
  therm: '<path d="M10 5a2 2 0 0 1 4 0v9.3a4 4 0 1 1-4 0Z"/><path d="M12 10v6"/>',
  clock: '<circle cx="12" cy="12" r="8.5"/><path d="M12 7.5V12l3 2"/>',
  sparkle: '<path d="M12 3.5l1.8 5.2 5.2 1.8-5.2 1.8L12 17.5l-1.8-5.2L5 10.5l5.2-1.8Z"/>',
  history: '<path d="M4.5 12a7.5 7.5 0 1 0 2.2-5.3"/><path d="M4.5 4.5V9H9"/><path d="M12 8v4.5l3 1.8"/>',
  edit: '<path d="M4 20h16"/><path d="M14.5 5.5l3 3L9 17H6v-3Z"/>',
  logout: '<path d="M10 5H5v14h5"/><path d="M14 8l4 4-4 4M18 12H9"/>',
  swap: '<path d="M7 7h11l-3-3M17 17H6l3 3"/>',
  sun: '<circle cx="12" cy="12" r="4"/><path d="M12 3v2M12 19v2M3 12h2M19 12h2M5.6 5.6l1.4 1.4M17 17l1.4 1.4M5.6 18.4 7 17M17 7l1.4-1.4"/>',
  grid: '<rect x="4" y="4" width="7" height="7" rx="1.5"/><rect x="13" y="4" width="7" height="7" rx="1.5"/><rect x="4" y="13" width="7" height="7" rx="1.5"/><rect x="13" y="13" width="7" height="7" rx="1.5"/>',
  sort: '<path d="M8 5v14M5 16l3 3 3-3M16 19V5M13 8l3-3 3 3"/>',
  zoom: '<circle cx="11" cy="11" r="6.5"/><path d="m16 16 4 4M11 8.5v5M8.5 11h5"/>',
};
function ic(name, cls = '', sw = 1.8) {
  return `<svg class="${cls}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="${sw}" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${ICON[name]}</svg>`;
}

// 팔레트 16색 (PRD 결정 11-17)
const PAL = {
  black: ['블랙', '#262626'], white: ['화이트', '#FBFBFA'], ivory: ['아이보리', '#F1EAD8'], gray: ['그레이', '#8E949B'],
  beige: ['베이지', '#D6C09C'], brown: ['브라운', '#7A5233'], khaki: ['카키', '#7F7A4E'], navy: ['네이비', '#26365F'],
  blue: ['블루', '#3D67AD'], sky_blue: ['스카이블루', '#A8CBE8'], green: ['그린', '#3C7A4E'], red: ['레드', '#B53A3A'],
  pink: ['핑크', '#E7A6B6'], orange: ['오렌지', '#DD8A3E'], yellow: ['옐로', '#E8C84B'], purple: ['퍼플', '#7A5AA4'],
};
function shade(hex, f) { // f<0 어둡게
  const n = parseInt(hex.slice(1), 16); let r = n >> 16, g = (n >> 8) & 255, b = n & 255;
  const t = f < 0 ? 0 : 255, p = Math.abs(f);
  r = Math.round((t - r) * p + r); g = Math.round((t - g) * p + g); b = Math.round((t - b) * p + b);
  return '#' + ((1 << 24) + (r << 16) + (g << 8) + b).toString(16).slice(1);
}

// 의류 평면 그림 (64x64)
const GARMENT = {
  coat: ['M22 7 12 11 6 47l7 2 4-24v35h30V25l4 24 7-2-6-36-10-4-10 15Z', 'M32 22v38M22 7l7 13M42 7l-7 13M24 40h5M35 40h5'],
  jacket: ['M22 9 12 13 7 44l7 2 4-20v24h28V26l4 20 7-2-5-31-10-4-10 13Z', 'M32 22v28M18 44h28M24 33h4M36 33h4'],
  puffer: ['M22 9 12 13 7 44l7 2 4-20v25h28V26l4 20 7-2-5-31-10-4Q32 15 22 9Z', 'M18 25h28M18 33h28M18 41h28M9 30l7 1M55 30l-7 1M32 14v37'],
  knit: ['M22 10 12 14 6 42l7 2 5-19v31h28V25l5 19 7-2-6-28-10-4Q32 17 22 10Z', 'M18 52h28M7 39l7 2M57 39l-7 2M25 11q7 6 14 0'],
  sweat: ['M22 10 12 14 6 42l7 2 5-19v31h28V25l5 19 7-2-6-28-10-4Q32 17 22 10Z', 'M18 52h28M7 39l7 2M57 39l-7 2'],
  shirt: ['M23 9 12 13 6 42l7 2 5-19v31h28V25l5 19 7-2-6-29-11-4-9 6Z', 'M23 9l9 6 9-6M32 15v40M34.5 22h.1M34.5 30h.1M34.5 38h.1M34.5 46h.1'],
  tee: ['M22 10 13 14 6 24l7 5 5-4v31h28V25l5 4 7-5-7-10-9-4Q32 17 22 10Z', ''],
  hoodie: ['M22 12 12 15 6 42l7 2 5-19v31h28V25l5 19 7-2-6-27-10-3c0-6-4-8-10-8s-10 2-10 8Z', 'M24 13q8 8 16 0M29 18v8M35 18v8M23 40h18v10H23Z'],
  slacks: ['M18 8h28l2 50H36l-4-33-4 33H16Z', 'M18 13h28M25 14l1 42M39 14l-1 42'],
  jeans: ['M18 8h28l2 50H36l-4-33-4 33H16Z', 'M18 13h28M20 14q4 6 9 2M44 14q-4 6-9 2M32 13v12'],
  skirt: ['M22 12h20l9 40H13Z', 'M22 17h20M27 18l-3 33M37 18l3 33'],
  dress: ['M24 6h4q4 7 8 0h4l2 15-4 4 12 33H14l12-33-4-4Z', 'M24 21h16'],
  sneakers: ['M7 41v-9q2-5 8-3l10 4 14 3q12 2 17 9v4H7Z', 'M7 45h49M18 31l3 6M24 33l3 6'],
  loafers: ['M7 42v-6q3-3 10-2l15 3q14 2 22 7v3H7Z', 'M7 45h47M26 37q6 3 12 0'],
  boots: ['M18 8h15v28q13 1 21 7v6H18Z', 'M18 46h36M33 18v14'],
  cap: ['M14 36q0-18 18-18t18 18Z', 'M10 36h44l-4 5H14Z'],
};
function g(type, color, cls = 'g') {
  const hex = PAL[color] ? PAL[color][1] : color;
  const light = ['white', 'ivory', 'beige', 'sky_blue', 'yellow', 'pink'].includes(color);
  const stroke = light ? '#8B929B' : shade(hex, -0.35);
  const det = light ? '#A5ABB3' : shade(hex, 0.28);
  const [body, detail] = GARMENT[type];
  return `<svg class="${cls}" viewBox="0 0 64 64" aria-hidden="true"><path d="${body}" fill="${hex}" stroke="${stroke}" stroke-width="1.6" stroke-linejoin="round"/>` +
    (detail ? `<path d="${detail}" fill="none" stroke="${det}" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/>` : '') + '</svg>';
}

// 날씨 아이콘 (색 있음)
function wxi(kind, size = 64) {
  const sun = '<circle cx="26" cy="26" r="10" fill="#F2B43C"/><g stroke="#F2B43C" stroke-width="3" stroke-linecap="round"><path d="M26 6v5M26 41v5M6 26h5M41 26h5M12 12l3.5 3.5M36.5 36.5 40 40M12 40l3.5-3.5M36.5 15.5 40 12"/></g>';
  const cloud = (x = 0, y = 0, c = '#C3CAD4') => `<path transform="translate(${x} ${y})" d="M20 50h26a10 10 0 0 0 0-20 14 14 0 0 0-27-2 11 11 0 0 0 1 22Z" fill="${c}"/>`;
  const m = {
    sun: sun,
    partly: sun + cloud(6, 6, '#D5DBE3'),
    cloud: cloud(0, 0, '#B9C1CC'),
    rain: cloud(0, -6, '#9EA8B6') + '<g stroke="#3D67AD" stroke-width="3" stroke-linecap="round"><path d="M24 50l-3 7M34 50l-3 7M44 50l-3 7"/></g>',
    snow: cloud(0, -6, '#B9C1CC') + '<g fill="#7FA7D6"><circle cx="23" cy="53" r="2.6"/><circle cx="33" cy="57" r="2.6"/><circle cx="43" cy="53" r="2.6"/></g>',
    moon: '<path d="M38 12a18 18 0 1 0 14 26 15 15 0 0 1-14-26Z" fill="#9AA6C4"/>',
  };
  return `<svg viewBox="0 0 64 64" width="${size}" height="${size}" aria-hidden="true">${m[kind]}</svg>`;
}

// 상태 표시줄, 하단 탭
function sb(color = 'var(--ink)') {
  return `<div class="sb" style="color:${color}"><span>7:30</span><span class="r"><span class="sig"><i style="height:4px"></i><i style="height:6px"></i><i style="height:8px"></i><i style="height:11px"></i></span><span class="bat"></span></span></div>`;
}
function tabs(on, n = '') {
  const t = [['home', '홈'], ['hanger', '옷장'], ['chat', '스타일리스트'], ['user', '마이']];
  return `<nav class="tabs" ${n ? `data-n="${n}"` : ''}>${t.map(([i, l]) => `<a class="${l === on ? 'on' : ''}">${ic(i)}${l}</a>`).join('')}</nav>`;
}

// 샘플 옷장 (23벌)
const ITEMS = [
  ['coat', 'navy', '네이비 울 코트'], ['knit', 'ivory', '아이보리 니트'], ['slacks', 'gray', '그레이 슬랙스'], ['loafers', 'black', '블랙 로퍼'],
  ['coat', 'beige', '베이지 트렌치 코트'], ['puffer', 'black', '블랙 숏패딩'], ['jacket', 'khaki', '카키 필드 재킷'], ['knit', 'black', '블랙 터틀넥'],
  ['shirt', 'white', '화이트 옥스퍼드 셔츠'], ['shirt', 'sky_blue', '스카이블루 셔츠'], ['sweat', 'gray', '그레이 맨투맨'], ['hoodie', 'navy', '네이비 후드티'],
  ['jeans', 'blue', '데님 팬츠'], ['slacks', 'beige', '베이지 치노'], ['slacks', 'black', '블랙 와이드 슬랙스'], ['sneakers', 'white', '화이트 스니커즈'],
  ['boots', 'brown', '브라운 첼시 부츠'], ['knit', 'brown', '브라운 카디건'], ['tee', 'white', '화이트 티셔츠'], ['skirt', 'khaki', '카키 롱스커트'],
  ['dress', 'navy', '네이비 원피스'], ['tee', 'black', '블랙 티셔츠'], ['cap', 'navy', '네이비 볼캡'],
];

// 꼬리표 코디 카드
function tagCard(o) {
  const slots = o.items.map(([lb, t, c]) => `<div class="slot">${lb ? `<span class="lb">${lb}</span>` : ''}${g(t, c)}</div>`).join('');
  const acts = o.confirmed
    ? `<div class="done" ${o.nA || ''}>${ic('check')}오늘의 코디로 확정됨</div>`
    : `<div class="acts" ${o.nA || ''}><a class="btn pri">이걸로 입을게요</a><a class="btn sec2">다른 코디</a><a class="sv ${o.saved ? 'on' : ''}">${ic(o.saved ? 'bookmarkf' : 'bookmark')}</a></div>`;
  return `<div class="tag" ${o.n || ''} style="${o.style || ''}"><span class="hole"></span>
    <div ${o.nT || ''}><div class="kick">${o.kick}</div><div class="ttl">${o.title}</div></div>
    <div class="care" ${o.nB || ''}>${o.badges.map(b => `<span class="${b[2] || ''}">${ic(b[0], '', 2)}${b[1]}</span>`).join('')}</div>
    <div class="slots" ${o.nS || ''} style="grid-template-columns:repeat(${o.items.length},1fr)">${slots}</div>
    <div class="why" ${o.nW || ''}>${o.why}</div>${o.noActs ? '' : acts}</div>`;
}
const TODAY = {
  kick: '오늘의 코디 · 출근', title: '바람 막는 출근 룩',
  badges: [['therm', '체감 -2°C 대응'], ['wind', '바람 4m/s 반영']],
  items: [['아우터', 'coat', 'navy'], ['상의', 'knit', 'ivory'], ['하의', 'slacks', 'gray'], ['신발', 'loafers', 'black']],
  why: '아침 최저 체감 온도가 -2°C라 울 코트에 니트를 겹쳤어요. 출근하는 날이라 슬랙스와 로퍼로 단정하게 맞췄어요.',
};

// 날씨 카드
function wxCard(o = {}) {
  return `<div class="wx" ${o.n || ''}>
    <div><div class="now">1<sup>°C</sup></div><div class="feel">체감 -2°C · 맑음</div></div>
    <div class="ico">${wxi('sun', 64)}</div>
    <div class="meta"><span>최고 7° / 최저 -1°</span><span>${ic('umbrella')}10%</span><span>${ic('wind')}4m/s</span></div>
    <div class="sum">${o.sum || '아침 최저 체감 -2°C, 낮엔 7°C까지 올라요'}${ic('chev')}</div></div>`;
}

// 주석 번호 붙이기: data-n 요소마다 오른쪽 위에 번호를 단다
function annotate(frame) {
  const fr = frame.getBoundingClientRect();
  frame.querySelectorAll('[data-n]').forEach(el => {
    // 스크롤 영역 밖으로 넘친 부분은 잘라서 표시한다
    const raw = el.getBoundingClientRect();
    const clip = (el.parentElement.closest('.scroll, .body, .sheet') || frame).getBoundingClientRect();
    const top = Math.max(raw.top, clip.top), bottom = Math.min(raw.bottom, clip.bottom);
    const r = { left: raw.left, right: raw.right, width: raw.width, top, bottom, height: bottom - top };
    const box = document.createElement('div'); box.className = 'mkbox';
    Object.assign(box.style, { left: (r.left - fr.left - 2) + 'px', top: (r.top - fr.top - 2) + 'px', width: (r.width + 4) + 'px', height: (r.height + 4) + 'px' });
    const m = document.createElement('div'); m.className = 'mk'; m.textContent = el.dataset.n;
    const pos = el.dataset.pos || 'tr';
    let x = pos.includes('l') ? r.left - fr.left - 11 : r.right - fr.left - 11;
    let y = pos.includes('b') ? r.bottom - fr.top - 11 : r.top - fr.top - 11;
    x = Math.max(2, Math.min(fr.width - 24, x)); y = Math.max(2, Math.min(fr.height - 24, y));
    Object.assign(m.style, { left: x + 'px', top: y + 'px' });
    frame.appendChild(box); frame.appendChild(m);
  });
}
