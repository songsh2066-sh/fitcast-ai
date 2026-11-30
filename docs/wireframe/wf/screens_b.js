// 화면 B: 옷장, 등록, 아이템 상세
const itemCard = ([t, c, name], o = {}) => `<div style="position:relative"><div class="slot" style="aspect-ratio:1/1.1;background:${o.bg || 'var(--surface)'};border-radius:12px;${o.sel ? 'outline:2.5px solid var(--denim);outline-offset:-2px' : ''}">${g(t, c)}</div>
  <div class="t12" style="margin-top:5px;font-weight:600;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">${name}</div></div>`;
const wardTop = (n1 = '', n2 = '', n3 = '', n4 = '') => `<div class="top"><h1 ${n1}>옷장 <span class="mu" style="font-weight:600">23벌</span></h1><a class="ib" ${n1 ? '' : ''}>${ic('search')}</a></div>
<div class="pad" ${n2} style="display:flex;gap:18px;border-bottom:1px solid var(--line);margin:0 0 0;overflow:hidden;white-space:nowrap">
  ${[['전체', 23], ['상의', 9], ['하의', 5], ['아우터', 4], ['원피스', 1], ['신발', 3], ['액세서리', 1]].map(([l, n], i) => `<span style="padding:10px 0 9px;font-size:15px;font-weight:${i ? 600 : 800};color:${i ? 'var(--muted)' : 'var(--ink)'};border-bottom:${i ? '0' : '2.5px solid var(--ink)'}">${l} <span class="t12" style="font-weight:600;color:var(--muted)">${n}</span></span>`).join('')}
</div>
<div class="pad row" style="padding-top:12px;padding-bottom:12px;justify-content:space-between">
  <div class="chips nowrap" ${n3}><span class="chip">${ic('filter')}필터</span><span class="chip">계절 ${ic('down')}</span><span class="chip">색상 ${ic('down')}</span></div>
  <a class="t13 sb6 mu row" ${n4} style="gap:2px;white-space:nowrap">최근 등록순${ic('down').replace('<svg', '<svg style="width:16px;height:16px"')}</a>
</div>`;
const fab = (n = '') => `<a ${n} style="position:absolute;right:20px;bottom:92px;width:56px;height:56px;border-radius:28px;background:var(--denim);color:#fff;display:grid;place-items:center;box-shadow:0 6px 16px rgba(45,74,155,.35)">${ic('plus', '', 2.2)}</a>`;

/* SCR-200 옷장 */
F('scr200', 'SCR-200 옷장', `${sb()}${wardTop('data-n="1"', 'data-n="2"', 'data-n="3"', 'data-n="4"')}
<div class="body"><div class="scroll"><div data-n="5" style="display:grid;grid-template-columns:repeat(3,1fr);gap:12px 10px">
  ${ITEMS.slice(0, 15).map(it => itemCard(it)).join('')}
</div></div>${fab('data-n="6"')}</div>${tabs('옷장')}`, { annot: true });

F('scr200_filter', 'SCR-200 필터 시트', `${sb()}${wardTop()}
<div class="body"><div class="scroll"><div style="display:grid;grid-template-columns:repeat(3,1fr);gap:12px 10px">${ITEMS.slice(0, 9).map(it => itemCard(it)).join('')}</div></div>
<div class="dimmed"></div>
<div class="sheet" style="padding-bottom:22px"><div class="grab"></div>
  <div class="row" style="justify-content:space-between"><div class="h3">필터</div><a class="t13 sb6 mu">초기화</a></div>
  <div class="sec" style="margin-top:14px">계절 <small>여러 개 선택</small></div>
  <div class="chips">${['봄', '여름', '가을', '겨울'].map((s, i) => `<span class="chip ${i === 3 ? 'on' : ''}">${s}</span>`).join('')}</div>
  <div class="sec">주 색상</div>
  <div style="display:grid;grid-template-columns:repeat(8,1fr);gap:10px 6px">${Object.entries(PAL).map(([k, [n, h]]) => `<div style="text-align:center"><span style="display:inline-block;width:30px;height:30px;border-radius:15px;background:${h};border:${['white', 'ivory'].includes(k) ? '1.5px solid var(--line)' : '0'};${['navy', 'black'].includes(k) ? 'box-shadow:0 0 0 2px #fff,0 0 0 4px var(--denim)' : ''}"></span><div style="font-size:10px;color:var(--muted);margin-top:3px;white-space:nowrap">${n}</div></div>`).join('')}</div>
  <a class="btn pri" style="margin-top:20px">9벌 보기</a></div></div>`);

F('scr200_empty', 'SCR-200 빈 옷장', `${sb()}<div class="top"><h1>옷장 <span class="mu" style="font-weight:600">0벌</span></h1></div>
<div class="body"><div class="pad" style="text-align:center;padding-top:110px">
  <div style="display:flex;justify-content:center;gap:8px">${['tee', 'jeans', 'jacket'].map(t => `<div class="slot empty" style="width:80px">${g(t, '#E3E6EB').replace('class="g"', 'style="width:62%"')}</div>`).join('')}</div>
  <div class="h2" style="margin-top:22px">첫 옷을 등록해 보세요</div>
  <p class="t15 mu" style="margin-top:8px">사진을 찍으면 종류, 색상, 두께를 알아서 채워요.</p>
  <a class="btn pri" style="margin-top:22px">${ic('camera', '', 2)}옷 등록하기</a>
</div></div>${tabs('옷장')}`);

F('scr200_nores', 'SCR-200 필터 결과 없음', `${sb()}${wardTop()}
<div class="body"><div class="pad"><div class="chips"><span class="chip on">여름 ${ic('close')}</span><span class="chip on">퍼플 ${ic('close')}</span></div>
  <div style="text-align:center;padding-top:96px"><div class="h3">조건에 맞는 옷이 없어요</div>
  <p class="t13 mu" style="margin-top:6px">여름 · 퍼플 조건으로 찾은 옷이 없어요.</p>
  <a class="btn sec2 sm" style="width:auto;display:inline-flex;padding:0 20px;margin-top:16px">${ic('refresh')}필터 초기화</a></div>
</div>${fab()}</div>${tabs('옷장')}`);

F('scr200_deleted', 'SCR-200 삭제 후 되돌리기', `${sb()}${wardTop()}
<div class="body"><div class="scroll"><div style="display:grid;grid-template-columns:repeat(3,1fr);gap:12px 10px">${ITEMS.slice(1, 13).map(it => itemCard(it)).join('')}</div></div>
<div class="toast" style="bottom:92px">네이비 울 코트를 삭제했어요<a>되돌리기</a></div></div>${tabs('옷장')}`);

/* SCR-210 촬영·업로드 */
const upl = (t, c, st) => {
  const m = {
    up: `<div style="position:absolute;inset:auto 8px 8px;height:4px;border-radius:2px;background:#D5DAE1"><i style="display:block;width:62%;height:100%;border-radius:2px;background:var(--denim)"></i></div><span class="t12 mu" style="position:absolute;top:6px;left:8px;font-weight:600">올리는 중</span>`,
    an: `<span class="t12" style="position:absolute;top:6px;left:8px;font-weight:700;color:var(--denim)">분석 중</span>`,
    ok: `<span style="position:absolute;top:6px;left:6px;width:22px;height:22px;border-radius:11px;background:var(--ok);color:#fff;display:grid;place-items:center">${ic('check', '', 2.6).replace('<svg', '<svg style="width:14px;height:14px"')}</span>`,
    fail: `<div style="position:absolute;inset:0;border-radius:12px;background:rgba(252,237,235,.85);display:flex;flex-direction:column;align-items:center;justify-content:center;gap:4px;color:var(--warn)">${ic('refresh', '', 2)}<span class="t12 b">다시 올리기</span></div>`,
  };
  return `<div class="slot" style="aspect-ratio:1;background:var(--surface);border-radius:12px;position:relative">${g(t, c)}${m[st]}<span style="position:absolute;top:4px;right:4px;width:24px;height:24px;border-radius:12px;background:rgba(24,33,46,.6);color:#fff;display:grid;place-items:center">${ic('close', '', 2.4).replace('<svg', '<svg style="width:12px;height:12px"')}</span></div>`;
};
F('scr210', 'SCR-210 의류 등록: 촬영·업로드', `${sb()}
<div class="top nav"><a class="ib">${ic('close')}</a><h1>옷 등록</h1><span style="width:44px"></span></div>
<div class="body"><div class="pad">
  <div data-n="1" style="background:var(--surface);border-radius:14px;padding:14px 16px">
    <div class="row" style="justify-content:space-between"><span class="t15 b">이렇게 찍어 주세요</span>${ic('down').replace('<svg', '<svg style="width:18px;height:18px;transform:rotate(180deg);color:var(--muted)"')}</div>
    <div style="display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin-top:10px">${[['sun', '밝은 곳에서'], ['hanger', '한 벌씩'], ['image', '펼쳐서']].map(([i, t]) => `<div style="background:var(--paper);border-radius:10px;padding:10px 4px;text-align:center"><span style="color:var(--denim);display:inline-block">${ic(i)}</span><div class="t12 sb6" style="margin-top:4px">${t}</div></div>`).join('')}</div>
  </div>
  <div data-n="2" style="display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-top:12px">
    <a class="btn sec2" style="height:84px;flex-direction:column;gap:6px;font-size:14px">${ic('camera')}사진 촬영</a>
    <a class="btn sec2" style="height:84px;flex-direction:column;gap:6px;font-size:14px">${ic('image')}앨범에서 선택</a>
  </div>
  <p class="t12 mu" style="margin-top:8px">최대 10장 · JPEG, PNG, HEIC, WebP · 장당 10MB 이하</p>
  <div class="sec" style="margin-top:18px">선택한 사진 <small>4 / 10</small></div>
  <div data-n="3" style="display:grid;grid-template-columns:repeat(3,1fr);gap:8px">
    ${upl('coat', 'navy', 'ok')}${upl('knit', 'brown', 'ok')}${upl('jeans', 'blue', 'an')}${upl('sneakers', 'white', 'fail')}
  </div>
</div><div style="flex:1"></div>
<div class="cta" data-n="4" data-pos="tl"><a class="btn pri">확인하러 가기 (2장 완료)</a></div><div class="homebar"></div></div>`, { annot: true });

/* SCR-211 태깅 확인 */
const attr = (k, v, o = {}) => `<div class="li" style="padding:8px 16px;min-height:52px"><span class="t13 mu" style="width:64px">${k}${o.req ? '<span style="color:var(--warn)"> *</span>' : ''}</span>
  <span class="k" style="display:flex;gap:6px;flex-wrap:wrap">${v}</span>${o.check ? `<span class="t12 b" style="color:#8C5A00;background:#FFF3D6;padding:3px 7px;border-radius:6px;white-space:nowrap">확인 필요</span>` : ''}${ic('chev', 'chev')}</div>`;
const pill = (t, sw) => `<span class="row" style="gap:5px;font-size:14px;font-weight:600">${sw ? `<i style="width:14px;height:14px;border-radius:7px;background:${sw};display:inline-block"></i>` : ''}${t}</span>`;
const tagHead = (step = '3 / 4') => `<div class="top nav"><a class="ib">${ic('back')}</a><h1>태그 확인 <span class="mu t15" style="font-weight:600">${step}</span></h1><a class="ib">${ic('close')}</a></div>`;
F('scr211', 'SCR-211 의류 등록: 태깅 확인', `${sb()}${tagHead()}
<div class="body"><div class="scroll">
  <div data-n="1" class="slot" style="aspect-ratio:auto;height:206px;background:var(--surface);border-radius:16px">${g('coat', 'navy').replace('class="g"', 'style="height:170px"')}</div>
  <div data-n="2" class="input" style="margin-top:12px;color:var(--ink);font-weight:700;justify-content:space-between">네이비 울 코트 ${ic('pencil')}</div>
  <div data-n="3" class="list" style="margin-top:10px">
    ${attr('카테고리', pill('아우터'), { req: 1 })}${attr('세부 종류', pill('울 코트'))}${attr('주 색상', pill('네이비', PAL.navy[1]))}
    ${attr('두께', pill('두꺼움'), { check: 1 })}${attr('계절', pill('가을') + pill('겨울'))}${attr('스타일', pill('미니멀') + pill('클래식'))}${attr('소재', pill('울'), { check: 1 })}
  </div>
</div>
<div class="cta" data-n="4" data-pos="tl" style="display:grid;grid-template-columns:1fr 2fr;gap:8px"><a class="btn sec2">건너뛰기</a><a class="btn pri">저장</a></div><div class="homebar"></div></div>`, { annot: true });

F('scr211_analyzing', 'SCR-211 분석 중', `${sb()}${tagHead()}
<div class="body"><div class="scroll">
  <div class="slot" style="aspect-ratio:auto;height:206px;background:var(--surface);border-radius:16px">${g('jeans', 'blue').replace('class="g"', 'style="height:160px;opacity:.5"')}
    <div style="position:absolute;left:20px;right:20px;bottom:14px;background:rgba(255,255,255,.92);border-radius:10px;padding:8px 12px"><div class="t13 b" style="color:var(--denim);text-align:center">옷 종류와 색을 읽는 중</div><div style="height:4px;border-radius:2px;background:#D5DAE1;margin-top:8px"><i style="display:block;width:45%;height:100%;border-radius:2px;background:var(--denim)"></i></div></div></div>
  <div class="sk" style="height:52px;margin-top:12px;border-radius:12px"></div>
  <div class="list" style="margin-top:10px">${'<div class="li"><div class="sk" style="width:56px;height:14px"></div><div class="sk" style="width:120px;height:18px"></div></div>'.repeat(6)}</div>
</div>
<div class="cta" style="display:grid;grid-template-columns:1fr 2fr;gap:8px"><a class="btn sec2">건너뛰기</a><a class="btn dis">저장</a></div><div class="homebar"></div></div>`);

F('scr211_fail', 'SCR-211 인식 실패', `${sb()}${tagHead('4 / 4')}
<div class="body"><div class="pad" style="padding-top:8px">
  <div class="slot" style="aspect-ratio:auto;height:206px;background:#E6E8EC;border-radius:16px">${ic('image', '', 1.4).replace('<svg', '<svg style="width:64px;height:64px;color:#A9B0BA"')}</div>
  <div style="text-align:center;margin-top:24px"><div class="h2">옷을 찾지 못했어요</div>
  <p class="t15 mu" style="margin-top:8px">옷이 화면 가운데 오도록 다시 찍거나,<br>종류와 색을 직접 입력해 주세요.</p></div>
</div><div style="flex:1"></div>
<div class="cta" style="display:grid;gap:8px"><a class="btn pri">${ic('camera', '', 2)}다시 촬영</a><a class="btn sec2">직접 입력</a></div><div class="homebar"></div></div>`);

F('scr211_sheet', 'SCR-211 속성 선택 시트: 두께', `${sb()}${tagHead()}
<div class="body"><div class="scroll"><div class="slot" style="aspect-ratio:auto;height:206px;background:var(--surface);border-radius:16px">${g('coat', 'navy').replace('class="g"', 'style="height:170px"')}</div></div>
<div class="dimmed"></div>
<div class="sheet" style="padding-bottom:22px"><div class="grab"></div>
  <div class="h3">두께</div><p class="t13 mu" style="margin-top:4px">자동 분석은 <b>두꺼움</b>으로 읽었어요. 신뢰도가 낮아 확인이 필요해요.</p>
  <div class="list" style="margin-top:12px;border:1.5px solid var(--line)">
    ${[['얇음', '보온 -1'], ['보통', '기본'], ['두꺼움', '보온 +1']].map(([t, d], i) => `<div class="li"><span class="k">${t}</span><span class="t13 mu">${d}</span>${i === 2 ? `<span style="color:var(--denim)">${ic('check', '', 2.4)}</span>` : '<span style="width:24px"></span>'}</div>`).join('')}
  </div><p class="t12 mu" style="margin-top:8px">두께는 보온 지수 계산에 쓰여요.</p></div></div>`);

F('scr211_dup', 'SCR-211 비슷한 옷 확인', `${sb()}${tagHead('2 / 4')}
<div class="body"><div class="scroll">
  <div class="note warn" style="margin-bottom:10px">${ic('alert')}<span>이미 등록한 옷과 비슷해요. 같은 옷이면 건너뛰세요.</span></div>
  <div style="display:grid;grid-template-columns:1fr 1fr;gap:8px">
    <div><div class="slot" style="aspect-ratio:1;background:var(--surface);border-radius:14px">${g('knit', 'ivory')}</div><div class="t12 mu" style="margin-top:6px;text-align:center">지금 등록하는 사진</div></div>
    <div><div class="slot" style="aspect-ratio:1;background:var(--surface);border-radius:14px">${g('knit', 'ivory')}</div><div class="t12 mu" style="margin-top:6px;text-align:center">아이보리 니트 · 11월 17일 등록</div></div>
  </div>
  <div class="list" style="margin-top:12px">${attr('카테고리', pill('상의'), { req: 1 })}${attr('주 색상', pill('아이보리', PAL.ivory[1]))}${attr('두께', pill('보통'))}</div>
</div>
<div class="cta" style="display:grid;grid-template-columns:1fr 1fr;gap:8px"><a class="btn sec2">같은 옷이에요</a><a class="btn pri">다른 옷이에요</a></div><div class="homebar"></div></div>`);

/* SCR-220 아이템 상세 */
F('scr220', 'SCR-220 아이템 상세', `${sb()}
<div class="top nav"><a class="ib">${ic('back')}</a><h1></h1><a class="ib t15 sb6" data-n="2" style="width:auto;flex:0 0 auto;padding:0 12px;color:var(--denim)">수정</a></div>
<div class="body"><div class="scroll">
  <div data-n="1" class="slot" style="aspect-ratio:auto;height:230px;background:var(--surface);border-radius:16px">${g('coat', 'navy').replace('class="g"', 'style="height:190px"')}<span style="position:absolute;right:10px;bottom:10px;color:var(--muted)">${ic('zoom')}</span></div>
  <div class="h2" style="margin-top:16px">네이비 울 코트</div><div class="t13 mu">아우터 · 울 코트 · 11월 17일 등록</div>
  <div data-n="3" class="list" style="margin-top:14px">
    ${[['주 색상', pill('네이비', PAL.navy[1])], ['두께', pill('두꺼움')], ['계절', pill('가을') + pill('겨울')], ['스타일', pill('미니멀') + pill('클래식')], ['소재', pill('울')]].map(([k, v]) => `<div class="li" style="min-height:48px"><span class="t13 mu" style="width:64px">${k}</span><span class="k" style="display:flex;gap:8px">${v}</span></div>`).join('')}
  </div>
  <a class="btn pri" data-n="4" style="margin-top:16px">${ic('sparkle', '', 2)}이 옷으로 코디 추천받기</a>
  <a class="btn ghost" data-n="5" style="margin-top:4px;color:var(--warn)">${ic('trash')}삭제</a>
</div></div>`, { annot: true });

F('scr220_delete', 'SCR-220 삭제 확인', `${sb()}
<div class="top nav"><a class="ib">${ic('back')}</a><h1></h1><span style="width:44px"></span></div>
<div class="body"><div class="scroll"><div class="slot" style="aspect-ratio:auto;height:230px;background:var(--surface);border-radius:16px">${g('coat', 'navy').replace('class="g"', 'style="height:190px"')}</div></div>
<div class="dimmed"></div>
<div class="dialog"><div class="h3">네이비 울 코트를 삭제할까요?</div>
<p class="t13 mu" style="margin-top:8px">삭제하면 추천에서 바로 빠져요. 30일 안에는 옷장에서 되돌릴 수 있어요. 이미 확정한 코디 기록은 그대로 남아요.</p>
<div style="display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-top:18px"><a class="btn sec2 sm">취소</a><a class="btn warn sm">삭제</a></div></div></div>`);
