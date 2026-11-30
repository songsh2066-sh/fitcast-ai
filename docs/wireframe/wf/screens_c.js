// 화면 C: 스타일리스트 채팅, 코디 카드 상세, 마이, 데스크톱, 공통 컴포넌트
const chatTop = (n1 = '') => `<div class="top nav" ${n1}><a class="ib">${ic('history')}</a><h1>스타일리스트</h1><a class="ib">${ic('edit')}</a></div>`;
const ctxBar = (n = '', region = '서교동') => `<div class="pad" ${n} style="padding-bottom:8px"><div class="chips nowrap"><span class="chip" style="height:32px">${ic('pin')}${region}</span><span class="chip" style="height:32px">${wxi('sun', 18)}1°C</span><span class="chip" style="height:32px">체감 -2°C</span></div></div>`;
const userMsg = (t, n = '') => `<div ${n} style="align-self:flex-end;max-width:78%;background:var(--denim);color:#fff;border-radius:18px 18px 4px 18px;padding:10px 14px;font-size:15px;line-height:1.5">${t}</div>`;
const prog = (steps, n = '') => `<div class="chips" ${n} style="gap:6px">${steps.map(([t, st]) => {
  const m = { ok: [`${ic('check', '', 2.6)}`, 'color:var(--ok);border-color:#BFDCCB;background:var(--ok-50)'], run: ['<span style="width:12px;height:12px;border-radius:6px;border:2px solid var(--denim);border-right-color:transparent;display:inline-block"></span>', 'color:var(--denim);border-color:#BCC9EA;background:var(--denim-50)'], fail: [`${ic('alert', '', 2.2)}`, 'color:var(--warn);border-color:#F0C5C0;background:var(--warn-50)'] }[st];
  return `<span class="chip" style="height:30px;font-size:13px;padding:0 10px;${m[1]}">${m[0]}${t}</span>`;
}).join('')}</div>`;
const agentText = (t, n = '') => `<div ${n} class="t15" style="max-width:100%;line-height:1.6">${t}</div>`;
const chatInput = (o = {}) => `<div class="pad" ${o.n || ''} style="padding-top:8px;padding-bottom:10px;background:var(--paper)"><div class="input" style="border-radius:26px;padding-right:6px;${o.busy ? 'background:#EEF0F3' : ''}"><span style="flex:1">${o.busy ? '답변을 만드는 중이에요' : '어떤 자리에 입고 가나요?'}</span>
  <span style="width:40px;height:40px;border-radius:20px;background:${o.busy ? 'var(--ink)' : '#C9CED6'};color:#fff;display:grid;place-items:center">${o.busy ? ic('stop', '', 2) : ic('send', '', 2.2)}</span></div></div>`;
const DATE_A = { kick: '1안 · 저녁 7시 기준', title: '깔끔한 소개팅 룩', badges: [['therm', '체감 0°C 대응']], items: [['아우터', 'coat', 'navy'], ['상의', 'knit', 'black'], ['하의', 'slacks', 'beige'], ['신발', 'boots', 'brown']], why: '저녁 체감 온도가 0°C라 울 코트에 터틀넥을 받쳤어요. 첫 만남 자리라 차분한 색으로 맞췄어요.' };
const DATE_B = { kick: '2안 · 저녁 7시 기준', title: '따뜻함 우선 룩', badges: [['therm', '체감 0°C 대응']], items: [['아우터', 'puffer', 'black'], ['상의', 'knit', 'ivory'], ['하의', 'slacks', 'black'], ['신발', 'loafers', 'black']], why: '' };
const twoCards = (n = '') => `<div ${n} style="display:flex;gap:10px;margin-right:-20px"><div style="flex:0 0 300px">${tagCard({ ...DATE_A })}</div><div style="flex:0 0 300px">${tagCard({ ...DATE_B, why: '패딩으로 바람을 막고 니트로 보온을 더했어요.' })}</div></div>`;
const msgs = (inner) => `<div class="body"><div style="flex:1;overflow:hidden;display:flex;flex-direction:column;justify-content:flex-end;gap:12px;padding:0 20px 8px">${inner}</div>`;

/* SCR-300 스타일리스트 채팅 (응답 완료) */
F('scr300', 'SCR-300 스타일리스트 채팅', `${sb()}${chatTop('data-n="1"')}${ctxBar('data-n="2"')}
${msgs(`${userMsg('오늘 저녁에 소개팅 있는데 춥지 않으면서 깔끔하게 입고 싶어', 'data-n="3" data-pos="tl"')}
  ${prog([['날씨 확인', 'ok'], ['옷장 살펴보기', 'ok'], ['조합 고르기', 'ok']], 'data-n="4"')}
  ${agentText('저녁 7시 체감 온도가 0°C까지 내려가요. 단정해 보이면서 따뜻한 조합 두 가지를 골랐어요.', 'data-n="5"')}
  ${twoCards('data-n="6" data-pos="tl"')}`)}
${chatInput({ n: 'data-n="7"' })}</div>${tabs('스타일리스트')}`, { annot: true });

F('scr300_empty', 'SCR-300 빈 대화', `${sb()}${chatTop()}${ctxBar()}
<div class="body"><div class="pad" style="padding-top:40px;flex:1">
  <span style="width:48px;height:48px;border-radius:14px;background:var(--denim-50);color:var(--denim);display:grid;place-items:center">${ic('sparkle')}</span>
  <div class="h2" style="margin-top:14px">어디에 입고 갈 옷을 찾나요?</div>
  <p class="t15 mu" style="margin-top:6px">일정과 장소를 말하면 오늘 날씨와 내 옷장에 맞춰 골라 드려요.</p>
  <div style="display:grid;gap:8px;margin-top:22px">${['오늘 저녁 약속 있어요', '내일 비 온다는데 뭐 입지?', '주말에 가볍게 등산 가요', '이 니트랑 어울리는 바지 골라 줘'].map(s => `<span class="chip" style="height:46px;border-radius:12px;justify-content:space-between">${s}${ic('chev').replace('<svg', '<svg style="color:var(--faint)"')}</span>`).join('')}</div>
</div>${chatInput()}</div>${tabs('스타일리스트')}`);

F('scr300_stream', 'SCR-300 답변 생성 중', `${sb()}${chatTop()}${ctxBar()}
${msgs(`${userMsg('오늘 저녁에 소개팅 있는데 춥지 않으면서 깔끔하게 입고 싶어')}
  ${prog([['날씨 확인', 'ok'], ['옷장 살펴보기', 'ok'], ['조합 고르는 중', 'run']])}
  ${agentText('저녁 7시 체감 온도가 0°C까지 내려가요. 단정해 보이면서<span class="caret"></span>')}
  <div class="tag" style="width:300px"><span class="hole"></span><div class="sk" style="width:110px;height:12px"></div><div class="sk" style="width:170px;height:20px;margin-top:8px"></div>
    <div class="slots" style="grid-template-columns:repeat(4,1fr)">${'<div class="slot sk"></div>'.repeat(4)}</div><div class="sk" style="height:13px;margin-top:14px"></div><div class="sk" style="height:13px;margin-top:8px;width:60%"></div></div>`)}
${chatInput({ busy: 1 })}</div>${tabs('스타일리스트')}`);

F('scr300_clarify', 'SCR-300 되묻기', `${sb()}${chatTop()}${ctxBar()}
${msgs(`${userMsg('주말에 친구 결혼식 가는데 뭐 입지?')}
  ${prog([['날씨 확인', 'ok']])}
  ${agentText('토요일은 낮과 저녁 기온 차가 9°C나 돼요. 예식이 점심인가요, 저녁인가요?')}
  <div class="chips">${['점심', '저녁'].map(s => `<span class="chip on" style="height:40px;padding:0 18px">${s}</span>`).join('')}</div>`)}
${chatInput()}</div>${tabs('스타일리스트')}`);

F('scr300_error', 'SCR-300 날씨 조회 실패: 마지막 데이터로 추천', `${sb()}${chatTop()}${ctxBar()}
${msgs(`${userMsg('오늘 출근룩 좀 골라 줘')}
  <div class="row" style="gap:6px;flex-wrap:wrap">${prog([['날씨 확인 실패', 'fail'], ['옷장 살펴보기', 'ok'], ['조합 고르기', 'ok']])}</div>
  <div class="note warn">${ic('alert')}<span style="flex:1">날씨를 새로 불러오지 못해 <b>오전 7시 10분 기준</b> 날씨로 골랐어요.</span><a class="b" style="white-space:nowrap;text-decoration:underline">다시 시도</a></div>
  <div style="width:300px">${tagCard({ ...TODAY, kick: '7시 10분 날씨 기준' })}</div>`)}
${chatInput()}</div>${tabs('스타일리스트')}`);

F('scr300_cut', 'SCR-300 연결 끊김·옷장 부족', `${sb()}${chatTop()}${ctxBar()}
${msgs(`${userMsg('비 오는 날 출근룩 추천해 줘')}
  ${prog([['날씨 확인', 'ok'], ['옷장 살펴보기', 'ok']])}
  ${agentText('오늘 오후 3시부터 비 소식이 있어요. 방수되는 아우터로')}
  <div class="note plain">${ic('info')}<span style="flex:1">연결이 끊겨 답변이 중간에 멈췄어요.</span><a class="b" style="white-space:nowrap;color:var(--denim)">이어서 받기</a></div>
  ${userMsg('원피스로 코디해 줘')}
  ${agentText('옷장에 원피스가 없어서 이 조건으로는 코디를 만들 수 없어요.')}
  <a class="btn sec2 sm" style="width:auto;align-self:flex-start;padding:0 16px">${ic('plus', '', 2)}원피스 등록하기</a>`)}
${chatInput()}</div>${tabs('스타일리스트')}`);

F('scr300_history', 'SCR-300 대화 기록', `${sb()}${chatTop()}${ctxBar()}
<div class="body"><div class="dimmed"></div>
<div class="sheet" style="top:56px;padding-bottom:22px"><div class="grab"></div>
  <div class="row" style="justify-content:space-between"><div class="h3">대화 기록</div><a class="btn pri sm" style="width:auto;padding:0 14px;height:40px">${ic('plus', '', 2)}새 대화</a></div>
  <p class="t13 mu" style="margin-top:6px">새 대화를 시작해도 내 설정과 옷장은 그대로예요.</p>
  <div style="margin-top:10px">${[['저녁 소개팅 코디', '오늘 7:28'], ['비 오는 날 출근룩', '11월 17일'], ['주말 결혼식 하객룩', '11월 16일'], ['이 니트랑 어울리는 바지', '11월 16일']].map(([t, d]) => `<div class="li" style="padding:12px 0"><span style="color:var(--muted)">${ic('chat')}</span><span class="k">${t}</span><span class="t13 mu">${d}</span></div>`).join('')}</div>
</div></div>`);

/* SCR-310 코디 카드 상세 (바텀시트) */
const slotRow = (lb, t, c, name, o = {}) => `<div class="li" style="padding:8px 0;${o.sel ? 'border-bottom:0' : ''}"><div class="slot" style="width:56px;flex:0 0 56px;aspect-ratio:1;${o.sel ? 'outline:2.5px solid var(--denim);outline-offset:-2px' : ''}">${g(t, c)}</div>
  <div style="flex:1"><div class="t12 mu sb6">${lb}</div><div class="t15 b" style="text-decoration:underline;text-decoration-color:var(--line);text-underline-offset:3px">${name}</div></div>
  <a class="chip" style="height:34px;${o.sel ? 'border-color:var(--denim);color:var(--denim);background:var(--denim-50)' : ''}">${ic('swap')}교체</a></div>`;
const altRow = (sel) => `<div style="display:flex;gap:8px;overflow:hidden;margin:0 -20px 0 0;padding:4px 0 12px">${[['knit', 'ivory', '아이보리 니트', 1], ['knit', 'brown', '브라운 카디건', 1], ['sweat', 'gray', '그레이 맨투맨', 0], ['shirt', 'white', '화이트 옥스퍼드 셔츠', 0], ['shirt', 'sky_blue', '스카이블루 셔츠', 0]].map(([t, c, n, fit], i) => `<div style="flex:0 0 76px"><div class="slot" style="aspect-ratio:1;background:var(--paper);${i === sel ? 'outline:2.5px solid var(--denim);outline-offset:-2px' : ''}">${g(t, c)}${fit ? `<span style="position:absolute;left:4px;bottom:4px;font-size:10px;font-weight:700;color:var(--ok);background:#fff;border-radius:4px;padding:1px 4px">날씨 맞음</span>` : ''}</div><div class="t12" style="margin-top:4px;line-height:1.3;height:31px;overflow:hidden">${n}</div></div>`).join('')}</div>`;
const sheet310 = (o) => `<div class="sheet" style="top:96px;padding-bottom:0;display:flex;flex-direction:column"><div class="grab"></div>
  <div class="kick t12 mu sb6">1안 · 저녁 7시 기준 · 체감 0°C</div><div class="h2">깔끔한 소개팅 룩</div>
  <div ${o.n1 || ''} style="margin-top:8px">${slotRow('아우터', 'coat', 'navy', '네이비 울 코트')}
  ${slotRow('상의', o.alt === 3 ? 'shirt' : 'knit', o.alt === 3 ? 'white' : 'black', o.alt === 3 ? '화이트 옥스퍼드 셔츠' : '블랙 터틀넥', { sel: 1 })}</div>
  <div ${o.n2 || ''}>${altRow(o.alt)}</div>
  <div ${o.n1b || ''}>${slotRow('하의', 'slacks', 'beige', '베이지 치노')}${slotRow('신발', 'boots', 'brown', '브라운 첼시 부츠')}</div>
  <div ${o.n3 || ''} style="margin-top:12px">${o.alt === 3 ? `<div class="note warn">${ic('alert')}<span>오늘 날씨에 조금 추울 수 있어요. 셔츠 위에 니트를 겹치거나 두꺼운 상의를 골라 보세요.</span></div>` : `<div class="note" style="background:var(--ok-50);color:var(--ok)">${ic('check', '', 2.2)}<span>저녁 체감 0°C에 맞는 보온이에요.</span></div>`}</div>
  <div style="flex:1"></div>
  <div ${o.n4 || ''} style="display:grid;grid-template-columns:52px 1fr;gap:8px;padding:12px 0 30px"><a class="sv" style="width:52px;height:52px">${ic('bookmark')}</a><a class="btn pri">이걸로 입을게요</a></div></div>`;
F('scr310', 'SCR-310 코디 카드 상세', `${sb()}${chatTop()}${ctxBar()}<div class="body"></div><div class="dimmed"></div>${sheet310({ alt: -1, n1: 'data-n="1"', n2: 'data-n="2"', n3: 'data-n="3"', n4: 'data-n="4"' })}`, { annot: true });
F('scr310_warn', 'SCR-310 교체 후 보온 부족 안내', `${sb()}${chatTop()}${ctxBar()}<div class="body"></div><div class="dimmed"></div>${sheet310({ alt: 3 })}`);

/* SCR-500 마이 */
const savedMini = (title, temp, items) => `<div style="flex:0 0 132px;background:var(--surface);border-radius:14px;padding:10px">
  <div style="display:grid;grid-template-columns:1fr 1fr;gap:4px">${items.map(([t, c]) => `<div class="slot" style="aspect-ratio:1;border-radius:8px">${g(t, c)}</div>`).join('')}</div>
  <div class="t13 b" style="margin-top:8px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">${title}</div>
  <div class="row" style="justify-content:space-between"><span class="t12 mu">기준 ${temp}</span><span style="color:var(--denim)">${ic('bookmarkf').replace('<svg', '<svg style="width:18px;height:18px"')}</span></div></div>`;
const secC = (t, sm) => `<div class="sec" style="margin:16px 0 8px">${t} <small>${sm}</small></div>`;
const my500 = (saved, n = {}) => `${sb()}<div class="top"><h1>마이</h1></div>
<div class="body"><div class="scroll">
  <div ${n[1] || ''} class="row" style="background:var(--surface);border-radius:14px;padding:10px 16px;gap:12px">
    <span style="width:40px;height:40px;border-radius:20px;background:var(--denim-50);color:var(--denim);display:grid;place-items:center">${ic('user')}</span>
    <div style="flex:1"><div class="row" style="gap:4px"><span class="h3">지수</span>${ic('pencil').replace('<svg', '<svg style="width:16px;height:16px;color:var(--muted)"')}</div><div class="t13 mu">카카오 계정으로 로그인</div></div></div>
  ${secC('추천 설정', '바꾸면 다음 추천부터 반영')}
  <div class="list" ${n[2] || ''}>${[['기본 지역', '서울 마포구 서교동'], ['체감 민감도', '조금 탐'], ['선호 스타일', '미니멀, 클래식'], ['기본 외출 시간대', '08:00 ~ 20:00']].map(([k, v]) => `<div class="li" style="min-height:46px;padding:6px 16px"><span class="k">${k}</span><span class="v">${v}</span>${ic('chev', 'chev')}</div>`).join('')}</div>
  ${secC('저장한 코디', saved ? '3개 · 최근 저장순' : '0개')}
  ${saved ? `<div ${n[3] || ''} style="display:flex;gap:8px;margin-right:-20px;overflow:hidden">
    ${savedMini('깔끔한 소개팅 룩', '0°C', [['coat', 'navy'], ['knit', 'black'], ['slacks', 'beige'], ['boots', 'brown']])}
    ${savedMini('바람 막는 출근 룩', '-2°C', [['coat', 'navy'], ['knit', 'ivory'], ['slacks', 'gray'], ['loafers', 'black']])}
    ${savedMini('가벼운 주말 룩', '9°C', [['jacket', 'khaki'], ['tee', 'white'], ['jeans', 'blue'], ['sneakers', 'white']])}
  </div>` : `<div style="background:var(--surface);border-radius:14px;padding:22px 16px;text-align:center;height:176px;display:flex;flex-direction:column;align-items:center;justify-content:center"><span style="color:var(--faint)">${ic('bookmark')}</span><p class="t13 mu" style="margin-top:6px">코디 카드의 저장 아이콘으로 모아 보세요.</p></div>`}
  ${secC('계정', '')}
  <div class="list" ${n[4] || ''}>${[['로그아웃', 'logout', ''], ['계정 삭제', 'trash', 'color:var(--warn)']].map(([k, i, st]) => `<div class="li" style="min-height:46px;padding:6px 16px;${st}"><span style="${st || 'color:var(--muted)'}">${ic(i)}</span><span class="k">${k}</span></div>`).join('')}</div>
</div></div>${tabs('마이')}`;
F('scr500', 'SCR-500 마이', my500(true, { 1: 'data-n="1"', 2: 'data-n="2"', 3: 'data-n="3"', 4: 'data-n="4"' }), { annot: true });

F('scr500_delete', 'SCR-500 계정 삭제 2단계 확인', `${sb()}<div class="top"><h1>마이</h1></div>
<div class="body"><div class="dimmed"></div>
<div class="dialog"><div class="t12 mu sb6">2 / 2</div><div class="h3" style="margin-top:2px">계정을 정말 삭제할까요?</div>
<p class="t13 mu" style="margin-top:8px">옷 사진, 코디 기록, 대화, 추천 설정이 7일 안에 모두 파기되고 되돌릴 수 없어요.</p>
<div class="row" style="margin-top:14px;gap:10px"><span style="width:22px;height:22px;border-radius:6px;background:var(--warn);color:#fff;display:grid;place-items:center">${ic('check', '', 2.6).replace('<svg', '<svg style="width:15px;height:15px"')}</span><span class="t13 b">위 내용을 확인했어요</span></div>
<div style="display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-top:18px"><a class="btn sec2 sm">취소</a><a class="btn warn sm">계정 삭제</a></div></div></div>${tabs('마이')}`);

F('scr500_nosaved', 'SCR-500 저장한 코디 없음', my500(false));

/* 데스크톱 (1280 이상): 좌측 사이드바 + 우측 채팅 패널 */
F('desk100', '데스크톱 홈 (1280px): 사이드바와 채팅 패널', `
<aside style="width:220px;background:var(--surface);border-right:1px solid var(--line);padding:24px 16px">
  <div class="row" style="gap:8px;padding:0 8px"><span style="width:28px;height:28px;border-radius:8px;background:var(--denim);display:grid;place-items:center;color:#fff">${ic('hanger', '', 2)}</span><span class="h3" style="font-weight:800">FitCast</span></div>
  <div style="margin-top:28px;display:grid;gap:4px">${[['home', '홈', 1], ['hanger', '옷장'], ['chat', '스타일리스트'], ['user', '마이']].map(([i, l, on]) => `<a class="row" style="height:44px;padding:0 12px;border-radius:10px;gap:10px;font-weight:${on ? 700 : 600};${on ? 'background:var(--denim-50);color:var(--denim)' : 'color:var(--muted)'}">${ic(i)}${l}</a>`).join('')}</div>
</aside>
<main style="flex:1;padding:28px 32px;overflow:hidden">
  <div class="row" style="justify-content:space-between"><div><div class="h2">서교동 ${ic('down').replace('<svg', '<svg style="width:18px;height:18px"')}</div><div class="t13 mu">11월 30일 월요일</div></div><a class="btn pri sm" style="width:auto;padding:0 16px">${ic('plus', '', 2)}옷 등록</a></div>
  <div style="display:grid;grid-template-columns:300px 1fr;gap:16px;margin-top:20px;align-items:start">${wxCard()}${tagCard({ ...TODAY })}</div>
  ${quick()}
</main>
<section style="width:380px;background:var(--surface);border-left:1px solid var(--line);display:flex;flex-direction:column">
  <div class="top nav" style="border-bottom:1px solid var(--line)"><a class="ib">${ic('history')}</a><h1>스타일리스트</h1><a class="ib">${ic('edit')}</a></div>
  <div style="flex:1;display:flex;flex-direction:column;justify-content:flex-end;gap:12px;padding:16px 20px">
    ${userMsg('이 코디에 신발만 스니커즈로 바꾸면 어때?')}
    ${prog([['옷장 살펴보기', 'ok']])}
    ${agentText('화이트 스니커즈로 바꿔도 보온에는 문제없어요. 다만 슬랙스와 함께라면 로퍼가 더 단정해 보여요.')}
  </div>
  <div style="padding:0 20px 20px"><div class="input" style="border-radius:26px">어떤 자리에 입고 가나요?</div></div>
</section>`, { cls: 'desk' });

/* 공통 컴포넌트: 코디 카드 해부 */
F('comp_card', '공통 컴포넌트: 코디 카드', `<div style="padding:24px 20px;display:grid;gap:20px">
  ${tagCard({ ...TODAY, nT: 'data-n="1"', nB: 'data-n="2"', nS: 'data-n="3"', nW: 'data-n="4"', nA: 'data-n="5"' })}
  ${tagCard({ kick: '원피스 코디 · 확정됨', title: '단정한 원피스 룩', badges: [['therm', '체감 6°C 대응'], ['umbrella', '비 예보 반영']], items: [['아우터', 'coat', 'beige'], ['원피스', 'dress', 'navy'], ['신발', 'boots', 'brown']], why: '오후 비 예보가 있어 트렌치 코트를 골랐어요. 원피스는 상의와 하의 자리를 합쳐 보여 줘요.', confirmed: true })}
</div>`, { annot: true, cls: 'auto' });

/* v1.1 미리보기: 날씨 테마 6종 */
const THEMES = [
  ['맑음', 'sun', 'linear-gradient(160deg,#BFE0F5,#EAF5FC)', '#13324F', '4°C', '강수 없음, 하늘 맑음'],
  ['흐림', 'cloud', 'linear-gradient(160deg,#C9D2DC,#E7EBF0)', '#1F2A37', '9°C', '강수 없음, 구름 많음·흐림'],
  ['비', 'rain', 'linear-gradient(160deg,#5E6E84,#8696AB)', '#FFFFFF', '12°C', '강수 형태 비 (빗방울 모션)'],
  ['눈', 'snow', 'linear-gradient(160deg,#E9EEF4,#FAFBFD)', '#1F2A37', '-1°C', '강수 형태 눈 (눈송이 모션)'],
  ['한파', 'moon', 'linear-gradient(160deg,#1E2A52,#34477E)', '#FFFFFF', '-12°C', '체감 -10°C 이하, 경고 배지'],
  ['폭염', 'sun', 'linear-gradient(160deg,#F6B26B,#FBD9A6)', '#3A1E00', '34°C', '체감 33°C 이상, 경고 배지'],
];
F('comp_theme', 'v1.1 미리보기: 날씨 테마 6종', `<div style="padding:24px;display:grid;grid-template-columns:repeat(3,1fr);gap:14px">${THEMES.map(([n, i, bg, fg, t, d]) => `<div>
  <div style="background:${bg};color:${fg};border-radius:16px;padding:16px;height:150px;position:relative">
    <div class="t13 b">${n}</div><div style="font-size:40px;font-weight:800;letter-spacing:-1.5px;margin-top:6px">${t}</div>
    <div style="position:absolute;right:12px;top:12px">${wxi(i, 52)}</div>
    ${['한파', '폭염'].includes(n) ? `<span style="position:absolute;left:16px;bottom:14px;font-size:12px;font-weight:800;background:${n === '한파' ? '#FFFFFF' : '#B3261E'};color:${n === '한파' ? '#1E2A52' : '#FFFFFF'};padding:3px 8px;border-radius:6px">${n} 주의</span>` : ''}
  </div><div class="t12 mu" style="margin-top:6px">${d}</div></div>`).join('')}</div>`, { cls: 'auto wide' });

/* 의류 그림 세트 */
const GNAMES = { coat: '코트', jacket: '재킷', puffer: '패딩', knit: '니트', sweat: '맨투맨', shirt: '셔츠', tee: '티셔츠', hoodie: '후드티', slacks: '슬랙스', jeans: '데님', skirt: '스커트', dress: '원피스', sneakers: '스니커즈', loafers: '로퍼', boots: '부츠', cap: '모자' };
const GCOL = ['navy', 'khaki', 'black', 'ivory', 'gray', 'sky_blue', 'white', 'green', 'beige', 'blue', 'purple', 'red', 'white', 'brown', 'brown', 'orange'];
F('comp_garment', '의류 그림 세트 (와이어프레임용 자리표시)', `<div style="padding:24px;display:grid;grid-template-columns:repeat(8,1fr);gap:10px">${Object.keys(GARMENT).map((k, i) => `<div style="text-align:center"><div class="slot" style="background:var(--surface)">${g(k, GCOL[i])}</div><div class="t12 sb6" style="margin-top:4px">${GNAMES[k]}</div><div style="font-size:10px;color:var(--muted)">${PAL[GCOL[i]][0]}</div></div>`).join('')}</div>`, { cls: 'auto wide' });
