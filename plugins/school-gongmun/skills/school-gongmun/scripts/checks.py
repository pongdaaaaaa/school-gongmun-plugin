"""확정 전 자동 검사: 공문 표기, 금액 한글 병기, 양식에서 남은 옛 글.

paper.py가 불러 쓴다(serve 경고, verify 명령). 단독 실행은 하지 않는다.
"""
import json
import os
import re

NORM = re.compile(r"\s+")

# ------------------------------------------------------------------ 금액 한글
DIGITS = "영일이삼사오육칠팔구"
SMALL = ["", "십", "백", "천"]
BIG = ["", "만", "억", "조"]


def won_korean(n):
    """1350000 → 일백삼십오만 (공문 관행: 일천·일백·일십처럼 '일'을 붙인다)"""
    if n == 0:
        return "영"
    out, g = [], 0
    while n:
        n, part = divmod(n, 10000)
        if part:
            s = ""
            for i in range(3, -1, -1):
                d = part // (10 ** i) % 10
                if d:
                    s += DIGITS[d] + SMALL[i]
            out.append(s + BIG[g])
        g += 1
    return "".join(reversed(out))


def korean_won_value(s):
    """'일백삼십오만' → 1350000 (못 읽으면 None)"""
    s = s.replace(" ", "")
    total, section, num = 0, 0, 0
    small = {"십": 10, "백": 100, "천": 1000}
    big = {"만": 10 ** 4, "억": 10 ** 8, "조": 10 ** 12}
    for ch in s:
        if ch in DIGITS:
            num = DIGITS.index(ch)
        elif ch in small:
            section += (num or 1) * small[ch]
            num = 0
        elif ch in big:
            total += (section + num) * big[ch]
            section, num = 0, 0
        else:
            return None
    return total + section + num


AMOUNT = re.compile(r"금\s?([\d,]+)\s?원\s?\(\s?금?\s?([영일이삼사오육칠팔구십백천만억조\s]+)\s?원?\s?\)")


# ------------------------------------------------------------------ 표기 규칙
def lint_text(tx):
    """한 문단 글의 공문 표기 문제. 오탐이 적은 규칙만."""
    out = []
    t = tx.strip()
    for m in re.finditer(r"(?<![\d.])(20\d{2})\.(\d{1,2})\.(\d{1,2})\.?", t):   # 2026.9.13 → 2026. 9. 13.
        out.append(f"날짜 띄어쓰기: 「{m[0]}」 → 「{m[1]}. {int(m[2])}. {int(m[3])}.」")
    for m in re.finditer(r"(?<![\d.])(20\d{2})\.\s(\d{1,2})\.\s(\d{1,2})(?=[(（\s]|$)", t):   # 끝 마침표 빠짐
        out.append(f"날짜 끝 마침표: 「{m[0]}」 → 「{m[0]}.」")
    for m in re.finditer(r"(?:(오전|오후)\s?)?(?<!\d)(\d{1,2})\s?시\s?(?:(\d{1,2})\s?분|(?!간|경))", t):
        # 14시 30분 → 14:30, 오후 1시 30분 → 13:30, 오후 2시 → 14:00 (「3시간」「몇 시경」은 건드리지 않음)
        h, mi = int(m[2]), int(m[3] or 0)
        if not m[3] and not m[1]:
            continue          # 「5시」만 있으면 시각인지 확실하지 않아 넘긴다
        if m[1] == "오후" and h < 12:
            h += 12
        if m[1] == "오전" and h == 12:
            h = 0
        if h > 24 or mi > 59:
            continue
        out.append(f"시간 표기: 「{m[0].strip()}」 → 「{h:02d}:{mi:02d}」")
    for m in re.finditer(r"(?<![\d,])(\d{4,})(\s?)원", t):   # 1350000원 → 1,350,000원
        if m[2] and len(m[1]) == 4 and 1900 <= int(m[1]) <= 2100:
            continue   # 「2026 원격수업」「2027 원서접수」처럼 연도 뒤에 띄어 쓴 「원…」은 금액이 아니다
        out.append(f"금액 쉼표: 「{m[0]}」 → 「{int(m[1]):,}원」")
    for m in AMOUNT.finditer(t):   # 금1,350,000원(금일백삼십오만원) 숫자와 한글이 같은지
        n = int(m[1].replace(",", "") or 0)
        k = korean_won_value(m[2])
        if k is not None and k != n:
            out.append(f"금액 한글 병기가 숫자와 다름: 「{m[0]}」 → 「금{n:,}원(금{won_korean(n)}원)」")
    if re.search(r"(?<![가-힣])끝\s*$", t) and not t.endswith("끝."):
        out.append(f"「끝」 뒤 마침표: 「…{t[-12:]}」 → 「끝.」")
    if re.search(r"\S끝\.$", t) and not re.search(r"\s{2,}끝\.$|\s끝\.$", t):
        out.append(f"「끝.」 앞은 띄운다: 「…{t[-12:]}」")
    return out


def lint(paras):
    seen, out = set(), []
    texts = [p["text"].strip() for p in paras if p["text"].strip()]
    # 계획안·공문은 붙임 줄이나 본문 끝에 「끝.」이 있어야 한다(가정통신문은 날짜·학교장으로 맺으므로 붙임이 있을 때만 본다)
    is_plan = any(re.search(r"계획\s*\((안|수정안)\)|기안", t) for t in texts[:8])
    has_attach = any(re.match(r"붙\s?임", t) for t in texts)
    is_letter = any(re.search(r"가정\s?통신문|학부모님", t) for t in texts[:15])   # 가정통신문은 날짜·학교장으로 맺는다
    if (is_plan or has_attach) and not is_letter and not any(re.search(r"끝\.?\s*$", t) for t in texts):
        out.append("「끝.」 빠짐: 붙임 줄 끝(붙임이 없으면 본문 마지막 줄 끝)에 두 칸 띄우고 「끝.」을 붙이세요")
    for p in paras:
        for w in lint_text(p["text"]):
            if w not in seen:
                seen.add(w)
                out.append(w)
    return out


# ------------------------------------------------------------------ 양식에서 남은 옛 글
COMMON = {NORM.sub("", x) for x in [
    "학부모님 안녕하십니까?", "학부모님 안녕하십니까", "가정통신문", "붙임", "끝.", "구분", "비고", "합계", "계",
    "학부모님의 많은 관심과 참여를 부탁드립니다.", "감사합니다.", "위와 같이 계획을 수립하여 시행하고자 합니다.",
    "추진 목적", "추진 방침", "세부 추진 계획", "기대 효과", "소요 예산", "목적", "방침", "운영 계획",
]}

IDENT = [
    ("날짜", re.compile(r"(?<!\d)20\d{2}\.\s?\d{1,2}\.\s?\d{1,2}\.?(?:\s?\([월화수목금토일]\))?")),
    ("전화번호", re.compile(r"(?<!\d)0\d{1,2}[-)\s]\d{3,4}-\d{4}(?!\d)")),
    ("전자우편", re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")),
    ("누리집 주소", re.compile(r"(?:https?://|www\.)[^\s)]+")),
    ("금액", re.compile(r"(?<![\d,])\d{1,3}(?:,\d{3})+\s?원")),
    ("기관·학교명", re.compile(r"[가-힣]{2,}(?:초등학교|중학교|고등학교|교육지원청|교육청|교육원|연수원|대학교)")),
    ("문서 번호", re.compile(r"[가-힣]{2,}-\d{3,}")),
]


def base_texts_path(work_path):
    return os.path.join(os.path.dirname(os.path.abspath(work_path)), ".기록", "양식글.json")


def save_base_texts(work_path, texts):
    p = base_texts_path(work_path)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    json.dump([t for t in texts if NORM.sub("", t)], open(p, "w", encoding="utf-8"), ensure_ascii=False)


def load_base_texts(work_path):
    p = base_texts_path(work_path)
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else None


def leftovers(base_texts, paras, fixed=None):
    """양식(바탕 문서)의 글 가운데 새 문서에 그대로 남은 것.
    - ident: 날짜·전화·주소·금액·기관명처럼 문서마다 달라야 하는 값 (고정 사항·사용자가 준 값과 같으면 뺀다)
    - lines: 12자 넘는 문단이 글자 하나 다르지 않고 그대로 남은 것 (인사말 같은 흔한 글은 뺀다)"""
    new_full = "\n".join(p["text"] for p in paras)
    new_norm = NORM.sub("", new_full)
    one = re.compile(r"\s+")
    new_lines = {one.sub(" ", p["text"]).strip() for p in paras}   # 띄어쓰기만 고친 줄은 「그대로 남음」이 아니다
    keep = NORM.sub("", " ".join(str(v) for v in (fixed or {}).values()))
    ident, lines, seen = [], [], set()
    for t in base_texts:
        for kind, rx in IDENT:
            for m in rx.finditer(t):
                v = m.group().strip()
                nv = NORM.sub("", v)
                if "○" in v or nv in seen or nv not in new_norm or nv in keep:
                    continue
                seen.add(nv)
                ident.append({"kind": kind, "text": v})
        n = NORM.sub("", t)
        if len(n) > 12 and one.sub(" ", t).strip() in new_lines and n not in COMMON and n not in seen and "○" not in t:
            seen.add(n)
            lines.append(t.strip()[:60])
    return {"ident": ident, "lines": lines}


# ------------------------------------------------------------------ 예산표 계산
def _num(v):
    v = str(v).replace(",", "").replace("원", "").strip()
    return int(v) if re.fullmatch(r"\d+", v) else None


def table_math(paras, where):
    """예산표(머리 칸에 수량·단가·금액)가 있으면 행마다 수량×단가=금액, 합계·소계 행이 위 행들의 합과 같은지 본다.
    where: {pid: "표3 2행 4열"} (paper.cell_positions). 값이 ○○처럼 숫자가 아니면 건너뛴다."""
    grid = {}
    for p in paras:
        w = where.get(p["pid"])
        m = re.match(r"표(\d+) (\d+)행 (\d+)열", w or "")
        if not m:
            continue
        key = (int(m[1]), int(m[2]), int(m[3]))
        grid[key] = (grid.get(key, "") + " " + p["text"]).strip()
    out = []
    for tno in sorted({k[0] for k in grid}):
        cells = {(r, c): v for (t, r, c), v in grid.items() if t == tno}
        rows = sorted({r for r, _ in cells})
        head = None
        for r in rows[:3]:
            names = {c: NORM.sub("", v) for (rr, c), v in cells.items() if rr == r}
            col = lambda *ks: next((c for c, v in names.items() if any(v.startswith(k) for k in ks)), None)
            q, u, a = col("수량", "인원"), col("단가"), col("금액", "소요액", "예산액")
            if a is not None:
                head = (r, q, u, a)
                break
        if not head:
            continue
        hr, q, u, a = head
        acc = sub = 0
        for r in rows:
            if r <= hr:
                continue
            label = NORM.sub("", " ".join(v for (rr, c), v in cells.items() if rr == r and c < a))
            amt = _num(cells.get((r, a), ""))
            if label.startswith("소계"):
                if amt is not None and acc and amt != acc:
                    out.append(f"예산표 소계가 다름: 표{tno} {r}행 「{amt:,}」 → 위 행들의 합 「{acc:,}」")
                sub += amt if amt is not None else acc
                acc = 0
                continue
            if re.search(r"합계|총계|총액", label) or label == "계":
                want = acc + sub
                if amt is not None and want and amt != want:
                    out.append(f"예산표 합계가 다름: 표{tno} {r}행 「{amt:,}」 → 위 행들의 합 「{want:,}」")
                acc = sub = 0      # 「1인 합계」 뒤 「총계(4명)」처럼 배수로 적는 행은 비교하지 않는다
                continue
            if amt is None:
                continue
            acc += amt
            if q is not None and u is not None:
                qv, uv = _num(cells.get((r, q), "")), _num(cells.get((r, u), ""))
                if qv is not None and uv is not None and qv * uv != amt:
                    out.append(f"예산표 계산이 다름: 표{tno} {r}행 「{cells.get((r, q))} × {cells.get((r, u))} = {amt:,}」 → 「{qv * uv:,}」")
    return out
