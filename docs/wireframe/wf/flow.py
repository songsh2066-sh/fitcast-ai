"""화면 흐름 그림(UF-01~04)을 화면 PNG를 이어 붙여 만든다.

사용법: python3 flow.py <PNG 폴더> <출력 폴더>
"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

src, out = Path(sys.argv[1]), Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
FONT = "/home/claude/day3/fontpkg/package/dist/public/static/Pretendard-SemiBold.otf"
FONT_B = "/home/claude/day3/fontpkg/package/dist/public/static/Pretendard-Bold.otf"
f_lab = ImageFont.truetype(FONT_B, 26)
f_sub = ImageFont.truetype(FONT, 22)
f_act = ImageFont.truetype(FONT, 21)
INK, MUTED, DENIM, BG = (24, 33, 46), (90, 100, 114), (45, 74, 155), (255, 255, 255)

FLOWS = {
    "UF-01": [("scr001_clean", "SCR-001 랜딩", "시작하기"), ("scr002_clean", "SCR-002 로그인", "카카오·구글"),
              ("scr002_terms", "첫 로그인 약관 동의", "동의"), ("scr010_clean", "SCR-010 위치", "다음"),
              ("scr011_clean", "SCR-011 선호", "다음"), ("scr012_clean", "SCR-012 첫 등록", "지금 등록"),
              ("scr210_clean", "SCR-210 촬영·업로드", "확인하러 가기"), ("scr211_clean", "SCR-211 태깅 확인", "마지막 장 저장"),
              ("scr100_clean", "SCR-100 홈", None)],
    "UF-02": [("scr200_clean", "SCR-200 옷장", "+ 버튼"), ("scr210_clean", "SCR-210 촬영·업로드", "사진 선택"),
              ("scr211_analyzing", "SCR-211 분석 중", "분석 완료"), ("scr211_clean", "SCR-211 태깅 확인", "저장"),
              ("scr200_clean", "SCR-200 옷장 (추가됨)", None)],
    "UF-03": [("scr100_loading", "SCR-100 로딩", "코디 생성"), ("scr100_clean", "SCR-100 오늘의 코디", "아이템 탭"),
              ("scr310_clean", "SCR-310 코디 상세", "이걸로 입을게요"), ("scr100_confirmed", "SCR-100 확정됨", None)],
    "UF-04": [("scr300_empty", "SCR-300 빈 대화", "질문 전송"), ("scr300_stream", "SCR-300 생성 중", "응답 완료"),
              ("scr300_clean", "SCR-300 코디 카드 2안", "카드 탭"), ("scr310_clean", "SCR-310 코디 상세", "이걸로 입을게요"),
              ("scr100_confirmed", "SCR-100 확정됨", None)],
}
TW = 300  # 썸네일 너비
GAP = 92  # 화살표 칸
PER_ROW = 5


def arrow(d, x, y, label):
    d.line([(x + 10, y), (x + GAP - 14, y)], fill=DENIM, width=4)
    d.polygon([(x + GAP - 10, y), (x + GAP - 24, y - 9), (x + GAP - 24, y + 9)], fill=DENIM)
    if label:
        w = d.textlength(label, font=f_act)
        if w > GAP - 6:  # 긴 동작 이름은 두 줄
            mid = len(label) // 2
            sp = label.rfind(" ", 0, mid + 3)
            parts = [label[:sp], label[sp + 1:]] if sp > 0 else [label[:mid], label[mid:]]
        else:
            parts = [label]
        for i, t in enumerate(parts):
            tw = d.textlength(t, font=f_act)
            d.text((x + GAP / 2 - tw / 2, y - 16 - 26 * (len(parts) - i)), t, fill=MUTED, font=f_act)


for name, steps in FLOWS.items():
    thumbs = []
    for fid, lab, act in steps:
        im = Image.open(src / f"{fid}.png").convert("RGB")
        th = im.resize((TW, round(im.height * TW / im.width)), Image.LANCZOS)
        thumbs.append((th, lab, act))
    th_h = thumbs[0][0].height
    rows = [thumbs[i:i + PER_ROW] for i in range(0, len(thumbs), PER_ROW)]
    cols = min(PER_ROW, len(thumbs))
    W = cols * TW + (cols - 1) * GAP + 40
    RH = th_h + 70
    H = len(rows) * RH + 30
    c = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(c)
    for ri, row in enumerate(rows):
        y0 = 20 + ri * RH
        for ci, (th, lab, act) in enumerate(row):
            x0 = 20 + ci * (TW + GAP)
            d.rounded_rectangle([x0 - 2, y0 - 2, x0 + TW + 1, y0 + th_h + 1], radius=8, outline=(205, 211, 219), width=2)
            c.paste(th, (x0, y0))
            tw = d.textlength(lab, font=f_lab)
            d.text((x0 + TW / 2 - tw / 2, y0 + th_h + 14), lab, fill=INK, font=f_lab)
            last_in_row = ci == len(row) - 1
            if act and not last_in_row:
                arrow(d, x0 + TW, y0 + th_h / 2, act)
            elif act and last_in_row:  # 다음 줄로 이어짐 표시
                tw2 = d.textlength(f"{act} → 다음 줄", font=f_sub)
                d.text((x0 + TW / 2 - tw2 / 2, y0 + th_h + 44), f"{act} → 다음 줄", fill=DENIM, font=f_sub)
    c.save(out / f"flow_{name}.png")
    print("saved", name, c.size)
