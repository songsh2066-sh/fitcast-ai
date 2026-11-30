// 화면 A: 랜딩, 로그인, 온보딩, 홈, 날씨 상세
const FRAMES = [];
const F = (id, cap, html, o = {}) => FRAMES.push({ id, cap, html, cls: o.cls || '', annot: !!o.annot });

/* SCR-001 랜딩 */
F('scr001', 'SCR-001 랜딩', `${sb()}
<div class="body"><div class="pad" style="padding-top:28px">
  <div class="row" style="gap:8px"><span style="width:28px;height:28px;border-radius:8px;background:var(--denim);display:grid;place-items:center;color:#fff">${ic('hanger', '', 2)}</span><span class="h3" style="font-weight:800">FitCast</span></div>
  <div data-n="1" style="margin-top:36px"><div class="h1" style="font-size:28px">오늘 날씨에 맞는 코디를<br>내 옷장에서 골라 드려요</div>
  <p class="t15 mu" style="margin-top:10px">옷을 사진으로 등록하면, 체감 온도와 일정에 맞춰 입을 옷을 정해 줍니다.</p></div>
  <div style="margin-top:28px;transform:rotate(-2deg);transform-origin:left top">${tagCard({ ...TODAY, kick: '예시 · 맑음 1°C', noActs: true })}</div>
</div>
<div style="flex:1"></div>
<div class="cta" data-n="2" data-pos="tl"><a class="btn pri">시작하기</a><a class="btn ghost" style="margin-top:4px">가입 없이 체험</a></div><div class="homebar"></div></div>`, { annot: true, cls: '' });

/* SCR-002 로그인 */
F('scr002', 'SCR-002 로그인', `${sb()}
<div class="top nav"><a class="ib">${ic('back')}</a><h1></h1><span style="width:44px"></span></div>
<div class="body"><div class="pad" style="padding-top:20px">
  <div class="h1">로그인하고<br>내 옷장을 만들어 보세요</div>
  <p class="t15 mu" style="margin-top:10px">카카오나 구글 계정으로 바로 시작합니다. 비밀번호는 만들지 않아요.</p>
</div><div style="flex:1"></div>
<div class="pad" data-n="1" data-pos="tl" style="display:grid;gap:10px">
  <a class="btn" style="background:#FEE500;color:#191600"><span style="width:20px;height:18px;background:#191600;border-radius:50% 50% 50% 50%/55% 55% 45% 45%;display:inline-block"></span>카카오로 시작하기</a>
  <a class="btn sec2"><span style="width:20px;height:20px;border-radius:10px;border:2px solid #8E949B;font-size:12px;font-weight:800;display:grid;place-items:center">G</span>Google로 계속하기</a>
</div>
<p class="t12 mu pad" data-n="2" style="margin:16px 0 18px;text-align:center">처음 로그인하면 이용약관, 개인정보 처리방침,<br>위치정보 이용에 동의한 뒤 시작합니다.</p><div class="homebar"></div></div>`, { annot: true });

/* SCR-002 상태: 첫 로그인 약관 동의 */
F('scr002_terms', 'SCR-002 첫 로그인: 약관 동의', `${sb()}
<div class="top nav"><a class="ib">${ic('back')}</a><h1></h1><span style="width:44px"></span></div>
<div class="body"><div class="pad"><div class="h2">서비스 이용에 동의해 주세요</div></div>
<div class="dimmed" style="top:0"></div>
<div class="sheet" style="padding-bottom:22px"><div class="grab"></div>
  <div class="h3" style="margin-bottom:12px">약관 동의</div>
  <div class="li" style="padding:12px 0;border-bottom:1px solid var(--line)"><span style="width:24px;height:24px;border-radius:12px;background:var(--denim);color:#fff;display:grid;place-items:center">${ic('check', '', 2.4)}</span><span class="k b">모두 동의합니다</span></div>
  ${['이용약관 (필수)', '개인정보 처리방침 (필수)', '위치정보 이용 동의 (필수)'].map(t => `<div class="li" style="padding:6px 0;border:0;min-height:44px"><span style="color:var(--denim)">${ic('check', '', 2.4)}</span><span class="k" style="font-size:14px">${t}</span><span class="t13 mu" style="text-decoration:underline">보기</span></div>`).join('')}
  <div class="note info" style="margin:8px 0 14px">${ic('info')}<span>등록한 옷 사진과 스타일리스트 대화는 추천을 위해 외부 AI 모델(Anthropic Claude)로 전송됩니다.</span></div>
  <a class="btn pri">동의하고 시작하기</a></div></div>`);

/* SCR-010 위치 */
F('scr010', 'SCR-010 온보딩 1: 위치 설정', `${sb()}
<div class="steps" data-n="1"><i class="on"></i><i></i><i></i></div>
<div class="body"><div class="pad" style="padding-top:28px">
  <div class="t13 mu sb6">1 / 3</div>
  <div class="h1" style="margin-top:4px">어디의 날씨로<br>코디를 추천할까요?</div>
  <p class="t15 mu" style="margin-top:8px">동네 단위로만 저장하고, 정확한 좌표는 저장하지 않아요.</p>
  <a class="btn sec2" data-n="2" style="margin-top:24px;color:var(--denim)">${ic('locate')}현재 위치 사용</a>
  <div class="input" data-n="3" style="margin-top:10px">${ic('search')}동 이름으로 검색 (예: 서교동)</div>
  <div data-n="4" style="margin-top:20px;background:var(--surface);border-radius:14px;padding:16px;display:flex;align-items:center;gap:12px">
    <span style="color:var(--denim)">${ic('pin')}</span><div style="flex:1"><div class="b t15">서울 마포구 서교동</div><div class="t13 mu">지금 1°C · 체감 -2°C</div></div>${wxi('sun', 40)}</div>
</div><div style="flex:1"></div>
<div class="cta" data-n="5" data-pos="tl"><a class="btn pri">다음</a></div><div class="homebar"></div></div>`, { annot: true });

/* SCR-010 상태: 권한 거부 → 검색 */
F('scr010_denied', 'SCR-010 위치 권한 거부: 지역 검색', `${sb()}
<div class="steps"><i class="on"></i><i></i><i></i></div>
<div class="body"><div class="pad" style="padding-top:20px">
  <div class="note plain">${ic('info')}<span>위치 권한이 꺼져 있어요. 동 이름으로 찾아 주세요.</span></div>
  <div class="input focus" style="margin-top:14px">${ic('search')}<span style="color:var(--ink)">서교<span class="caret"></span></span></div>
  <div class="list" style="margin-top:10px">
    ${['서울 마포구 서교동', '서울 마포구 서강동', '경기 성남시 분당구 서현동'].map((t, i) => `<div class="li"><span style="color:var(--muted)">${ic('pin')}</span><span class="k">${i < 2 ? t.replace('서교', '<b>서교</b>') : t}</span></div>`).join('')}
  </div>
</div><div style="flex:1"></div>
<div class="cta"><a class="btn dis">다음</a><p class="t12 mu" style="text-align:center;margin-top:8px">지역을 고르면 다음으로 넘어갈 수 있어요</p></div><div class="homebar"></div></div>`);

/* SCR-011 선호 */
const SENS = ['추위 많이 탐', '조금 탐', '보통', '더위 조금 탐', '더위 많이 탐'];
F('scr011', 'SCR-011 온보딩 2: 체감·스타일 선호', `${sb()}
<div class="steps"><i class="on"></i><i class="on"></i><i></i></div>
<div class="body"><div class="top" style="height:44px;flex:0 0 44px;justify-content:flex-end"><a class="t15 sb6 mu" data-n="4" style="padding:12px 4px">건너뛰기</a></div>
<div class="pad">
  <div class="t13 mu sb6">2 / 3</div>
  <div class="h1" style="margin-top:4px">추위를 얼마나 타나요?</div>
  <div data-n="1" style="margin-top:22px;background:var(--surface);border-radius:14px;padding:18px 16px 14px">
    <div style="position:relative;height:28px">
      <div style="position:absolute;left:12px;right:12px;top:12px;height:4px;border-radius:2px;background:linear-gradient(90deg,#4F7BC9,#D5DAE1 50%,#DD8A3E)"></div>
      ${[0, 1, 2, 3, 4].map(i => `<span style="position:absolute;top:${i === 1 ? 2 : 8}px;left:calc(${i * 25}% - ${i * 6}px + ${i === 1 ? 0 : 6}px);width:${i === 1 ? 24 : 12}px;height:${i === 1 ? 24 : 12}px;border-radius:50%;background:${i === 1 ? '#fff' : '#C3CAD4'};border:${i === 1 ? '3px solid var(--denim)' : '0'};box-shadow:${i === 1 ? '0 1px 4px rgba(0,0,0,.18)' : 'none'}"></span>`).join('')}
    </div>
    <div style="display:flex;justify-content:space-between;margin-top:8px">${SENS.map((s, i) => `<span class="t12 ${i === 1 ? 'b' : 'mu'}" style="width:62px;text-align:center;${i === 1 ? 'color:var(--denim)' : ''}">${s}</span>`).join('')}</div>
    <div class="note info" data-n="2" style="margin-top:14px">${ic('therm')}<span>추천 기준 온도를 <b>1.5°C 낮게</b> 잡아 한 겹 더 따뜻하게 추천해요.</span></div>
  </div>
  <div class="sec" style="margin-top:28px">좋아하는 스타일 <small>최대 3개</small></div>
  <div class="chips" data-n="3">${['캐주얼', '미니멀', '스트리트', '포멀', '스포티', '클래식'].map((s, i) => `<span class="chip ${[1, 5].includes(i) ? 'on' : ''}">${[1, 5].includes(i) ? ic('check', '', 2.4) : ''}${s}</span>`).join('')}</div>
</div><div style="flex:1"></div>
<div class="cta" data-n="5" data-pos="tl"><a class="btn pri">다음</a></div><div class="homebar"></div></div>`, { annot: true });

/* SCR-012 첫 등록 */
F('scr012', 'SCR-012 온보딩 3: 첫 옷 등록', `${sb()}
<div class="steps"><i class="on"></i><i class="on"></i><i class="on"></i></div>
<div class="body"><div class="pad" style="padding-top:28px">
  <div class="t13 mu sb6">3 / 3</div>
  <div class="h1" style="margin-top:4px">옷 5벌만 등록하면<br>첫 코디를 받을 수 있어요</div>
  <div data-n="1" style="margin-top:22px;display:grid;grid-template-columns:repeat(3,1fr);gap:8px">
    ${[['상의', 'knit', 'ivory', 2], ['하의', 'slacks', 'gray', 2], ['아우터', 'coat', 'navy', 1]].map(([l, t, c, n]) => `<div style="background:var(--surface);border-radius:14px;padding:12px 8px 10px;text-align:center">${g(t, c).replace('class="g"', 'style="width:52px;height:52px"')}<div class="t13 b" style="margin-top:4px">${l} ${n}벌</div></div>`).join('')}
  </div>
  <div class="sec" style="margin-top:26px">이렇게 찍으면 정확해요</div>
  <div data-n="2" class="list">
    ${[['sun', '밝은 곳에서', '그림자가 적을수록 색을 정확히 읽어요'], ['hanger', '한 벌씩', '여러 벌이 함께 찍히면 가장 큰 옷만 인식해요'], ['image', '펼쳐서', '바닥에 펴거나 옷걸이에 걸어 주세요']].map(([i, a, b]) => `<div class="li"><span style="width:36px;height:36px;border-radius:10px;background:var(--denim-50);color:var(--denim);display:grid;place-items:center">${ic(i)}</span><div style="flex:1"><div class="t15 b">${a}</div><div class="t13 mu">${b}</div></div></div>`).join('')}
  </div>
</div><div style="flex:1"></div>
<div class="cta" data-n="3" data-pos="tl"><a class="btn pri">${ic('camera', '', 2)}지금 등록</a><a class="btn ghost" style="margin-top:4px">나중에</a></div><div class="homebar"></div></div>`, { annot: true });

/* SCR-100 홈 */
const homeTop = (n = '') => `<div class="top" ${n}><div style="flex:1"><div class="row" style="gap:2px"><span class="h3">서교동</span>${ic('down').replace('<svg', '<svg style="width:18px;height:18px"')}</div><div class="t12 mu">11월 30일 월요일</div></div></div>`;
const quick = (n = '') => `<div class="chips nowrap" ${n} style="margin-top:16px">${['저녁 약속 있어요', '비 오는데 뭐 입지?', '운동 갈 거예요'].map(s => `<span class="chip">${s}</span>`).join('')}</div>`;
const askBar = (n = '') => `<div class="input" ${n} style="margin-top:10px;border-radius:26px">${ic('sparkle')}오늘 어떤 일정이 있나요?</div>`;
F('scr100', 'SCR-100 홈', `${sb()}${homeTop('data-n="1"')}
<div class="body"><div class="scroll">
  ${wxCard({ n: 'data-n="2"' })}
  <div style="margin-top:12px">${tagCard({ ...TODAY, n: 'data-n="3"' })}</div>
  ${quick('data-n="4"')}${askBar('data-n="5"')}
</div></div>${tabs('홈')}`, { annot: true });

F('scr100_loading', 'SCR-100 로딩: 날씨 먼저, 코디는 스켈레톤', `${sb()}${homeTop()}
<div class="body"><div class="scroll">
  ${wxCard()}
  <div class="tag" style="margin-top:12px"><span class="hole"></span>
    <div class="sk" style="width:90px;height:12px"></div><div class="sk" style="width:180px;height:22px;margin-top:8px"></div>
    <div class="row" style="margin-top:10px"><div class="sk" style="width:96px;height:26px"></div><div class="sk" style="width:96px;height:26px"></div></div>
    <div class="slots" style="grid-template-columns:repeat(4,1fr)">${'<div class="slot sk"></div>'.repeat(4)}</div>
    <div class="sk" style="height:14px;margin-top:14px"></div><div class="sk" style="height:14px;margin-top:8px;width:70%"></div>
    <div class="row t13 mu" style="margin-top:16px;justify-content:center;gap:6px">${ic('hanger').replace('<svg', '<svg style="width:16px;height:16px"')}옷장에서 오늘 입을 옷을 고르는 중</div>
  </div>
</div></div>${tabs('홈')}`);

F('scr100_empty', 'SCR-100 빈 옷장', `${sb()}${homeTop()}
<div class="body"><div class="scroll">
  ${wxCard()}
  <div class="tag" style="margin-top:12px;text-align:center;padding:28px 20px 20px"><span class="hole"></span>
    <div style="display:flex;justify-content:center;gap:6px">${['knit', 'slacks', 'coat'].map(t => `<div class="slot empty" style="width:64px">${g(t, '#E9ECF0').replace('class="g"', 'style="width:60%"')}</div>`).join('')}</div>
    <div class="h3" style="margin-top:16px">아직 등록한 옷이 없어요</div>
    <p class="t13 mu" style="margin-top:6px">상의 1벌과 하의 1벌(또는 원피스 1벌)을 등록하면<br>오늘 날씨에 맞는 코디를 골라 드려요.</p>
    <a class="btn pri sm" style="margin-top:16px">${ic('plus', '', 2)}옷 등록하기</a>
  </div>
  ${quick()}
</div></div>${tabs('홈')}`);

F('scr100_wxfail', 'SCR-100 날씨 조회 실패: 마지막 데이터 표시', `${sb()}${homeTop()}
<div class="body"><div class="scroll">
  <div class="note warn" style="margin-bottom:10px">${ic('alert')}<span style="flex:1">날씨를 새로 불러오지 못했어요. <b>오전 7시 10분 기준</b> 날씨예요.</span><a class="b" style="white-space:nowrap;text-decoration:underline">다시 시도</a></div>
  <div style="opacity:.72">${wxCard({ sum: '오전 7시 10분에 조회한 날씨' })}</div>
  <div style="margin-top:12px">${tagCard({ ...TODAY, kick: '오늘의 코디 · 출근 · 7시 10분 날씨 기준' })}</div>
</div></div>${tabs('홈')}`);

F('scr100_confirmed', 'SCR-100 코디 확정 후', `${sb()}${homeTop()}
<div class="body"><div class="scroll">
  ${wxCard()}
  <div style="margin-top:12px">${tagCard({ ...TODAY, confirmed: true })}</div>
  ${quick()}${askBar()}
</div>
<div class="toast" style="bottom:92px">오늘의 코디로 확정했어요<a>되돌리기</a></div></div>${tabs('홈')}`);

F('scr100_demo', 'SCR-100 가입 없이 체험 중', `${sb()}<div class="demo">샘플 옷장으로 체험 중 · 추천 4회 남음<a>로그인</a></div>${homeTop()}
<div class="body"><div class="scroll">
  ${wxCard()}
  <div style="margin-top:12px">${tagCard({ ...TODAY, kick: '오늘의 코디 · 샘플 옷장' })}</div>
</div>
<div class="dimmed"></div>
<div class="dialog" style="text-align:center"><div class="h3">로그인하면 코디를 확정할 수 있어요</div>
<p class="t13 mu" style="margin-top:8px">체험 중에는 추천만 받을 수 있어요. 옷 등록, 확정, 저장은 내 옷장에서 할 수 있어요.</p>
<div style="display:grid;gap:8px;margin-top:18px"><a class="btn pri sm">로그인하기</a><a class="btn ghost sm">계속 둘러보기</a></div></div></div>${tabs('홈')}`);

/* SCR-110 날씨 상세 (바텀시트) */
const HOURS = [['7시', 'sun', 1, 0], ['8시', 'sun', 1, 0], ['9시', 'sun', 2, 0], ['10시', 'sun', 4, 0], ['11시', 'partly', 5, 10], ['12시', 'partly', 6, 10], ['13시', 'partly', 7, 10], ['14시', 'cloud', 7, 20]];
F('scr110', 'SCR-110 날씨 상세', `${sb()}${homeTop()}
<div class="body"><div class="scroll">${wxCard()}</div>
<div class="dimmed"></div>
<div class="sheet" style="height:700px"><div class="grab"></div>
  <div class="row" style="justify-content:space-between"><div class="h3">서교동 날씨</div><span class="t12 mu">7:20 기상청 발표</span></div>
  <div class="sec" style="margin-top:16px">24시간 예보 <small>옆으로 넘겨 보기</small></div>
  <div data-n="1" style="display:flex;gap:4px;overflow:hidden;margin-right:-20px">
    ${HOURS.map(([h, w, t, p], i) => `<div style="flex:0 0 52px;text-align:center;padding:10px 0;border-radius:12px;${i === 0 ? 'background:var(--denim-50)' : ''}"><div class="t12 ${i === 0 ? 'b' : 'mu'}">${i === 0 ? '지금' : h}</div><div style="margin:6px auto 2px;width:32px">${wxi(w, 32)}</div><div class="t15 b">${t}°</div><div class="t12" style="color:#3D67AD;font-weight:600">${p}%</div></div>`).join('')}
  </div>
  <div data-n="2" style="display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-top:16px">
    ${[['therm', '체감 온도', '-2°C'], ['drop', '습도', '45%'], ['wind', '풍속', '4m/s'], ['sun', '일교차', '8°C']].map(([i, k, v]) => `<div style="background:var(--paper);border-radius:12px;padding:12px 14px"><div class="row t13 mu" style="gap:6px">${ic(i).replace('<svg', '<svg style="width:16px;height:16px"')}${k}</div><div class="h3" style="margin-top:4px">${v}</div></div>`).join('')}
  </div>
  <p class="t12 mu" style="margin-top:6px">일교차가 10°C 이상이면 강조해 보여 줍니다.</p>
  <div class="sec" style="margin-top:18px">외출 시간대</div>
  <div data-n="3" class="row"><div class="input" style="flex:1;color:var(--ink);justify-content:space-between">08:00 ${ic('down')}</div><span class="mu">~</span><div class="input" style="flex:1;color:var(--ink);justify-content:space-between">20:00 ${ic('down')}</div></div>
  <div class="note info" style="margin-top:10px">${ic('info')}<span>이 시간대의 최저 체감 온도 <b>-2°C</b>(8시)를 추천 기준으로 써요. 바꾸면 기본 외출 시간대도 함께 바뀌어요.</span></div>
</div></div>`, { annot: true });
