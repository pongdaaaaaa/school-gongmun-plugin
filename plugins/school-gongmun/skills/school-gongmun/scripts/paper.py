"""작업본(양식 사본) 방식 시안: 사용자가 준 한글 양식을 그대로 열어 내용을 채우고, 그 모습 그대로 검토한다.

작업본 = `작업폴더/시안/작업본.hwpx` (양식의 사본. 원본 양식은 건드리지 않는다)
Claude는 작업본의 문단을 아래 명령으로 고치고, `serve`로 검토 화면을 띄운다.
검토 화면은 한글이 있으면 한글이 직접 조판한 쪽 그림(정확)을, 없으면 kordoc 근사 그림을 보여 준다.

명령 (모두 JSON 한 줄을 출력):
    python paper.py paras <작업본.hwpx> [--all]
        문단 목록: [{"pid": "p12", "text": "…", "table": true}, …]  (--all이면 빈 문단도)
        pid는 문서 순서 번호라서 문단을 더하거나 지우면 뒤쪽 번호가 바뀐다. 구조를 바꾼 뒤에는 다시 목록을 본다.
    python paper.py paras <작업본.hwpx> --out 목록.json
        같은 목록을 UTF-8 파일로(파이프 인코딩 문제 없음). 표 칸 문단에는 "cell": "표2 3행 1열", "block": 바깥 블록 pid.
    python paper.py outline <작업본.hwpx>
        양식을 블록(바깥 문단) 목록으로: 상자·표 R행×C열·글·빈 줄, 상자·표 안 문단(inner). 뼈대 짜기 전에 본다.
    python paper.py arrange <작업본.hwpx> @뼈대.json
        블록을 원하는 순서·개수로 늘어놓아 본문을 새로 짠다(목록에 없는 블록은 지워짐).
        {"blocks": ["p3", {"from": "p8", "text": "…", "texts": {"p9": "…"}, "table": {"rows": [[…]]}, "keep": true, "break": true}],
         "drop_other_sections": true, "header_texts": {"p34": "머리말 글"}}
        keep: 다음 내용과 같은 쪽에. 머리말·꼬리말은 블록을 빼도 남고, 쓰지 않는 양식 그림은 지운다.
        "suggest": true인 블록은 넣은 글에 바로 노란 「제안」 표시(suggest를 따로 부르지 않음).
        결과에 새 pid 목록(paras)과 rhwp 쪽수(layout.body_pages)가 함께 나온다 — 따로 paras·fit --report를 부르지 않는다.
        처음 부를 때 양식 사본을 .기록/arrange-base.hwpx에 저절로 남긴다. 다시 짤 때는 --fresh(그 사본에서 새로).
        블록마다 "align": "c|l|r|j", "bold": true/false, "pt": 12 (그 줄만). 글에 \\n을 넣으면 같은 모양 문단 여러 줄.
        표가 없는 블록에 "table"을 주면 기본 표 디자인을 이 문서 본문 글꼴로 만들어 넣는다(양식에 표가 없을 때).
    python paper.py table <작업본.hwpx> <표 안 pid> @표.json
        표를 양식 칸 모양으로 다시 만든다: {"rows": [["머리", …], […]], "widths": [1, 2], "align": ["c", "r"], "header": 1, "row_height": 2300}
        align은 본문 열 정렬(c·l·j·r, 양식에 없는 정렬도 됨). 행 높이는 생략하면 한 줄 높이로 촘촘하게.
    python paper.py delete-section <작업본.hwpx> <구역 번호>
        뒤쪽 구역(붙임 서식 등)을 지운다.
    python paper.py set <작업본.hwpx> '{"p12": "새 글", "p13": "…"}'   또는   set <작업본.hwpx> @바꿀목록.json
        문단 글자 바꾸기. 글자 단위로 비교해 그대로인 부분은 원래 모양(굵게 등)을 지키고,
        새로 들어간 글자는 바로 앞 글자의 모양을 따른다. 여러 문단을 한 번에.
        paras 결과의 "look"(정렬·글꼴·크기·굵게)을 보고 그 자리 역할에 맞는 문단을 고른다(빈 간격 줄에 본문을 넣지 않기).
        열쇠에 pid 대신 문단 안의 글 조각을 써도 된다({"일시: ○○": "일시: 2027. 3. 5.(금)"}) — 하나로 찾아질 때만 바꾸고, 아니면 ambiguous.
        --pages: 바꾼 뒤 rhwp 쪽수(layout), --paras: 바뀐 pid 목록을 결과에 함께.
    python paper.py clone <작업본.hwpx> <pid> "새 글" [--before]
        그 문단을 복제해 바로 뒤(앞)에 넣고 글을 채운다. 목록 항목을 늘릴 때.
    python paper.py delete <작업본.hwpx> <pid> [<pid> …] [--force]
        문단 지우기(표 칸의 마지막 문단은 글만 비운다). 표·상자·그림을 품은 문단은 --force 없이는 지우지 않는다.
    python paper.py clone-row <작업본.hwpx> <칸 안 문단 pid> [--count N]
        그 칸이 든 표 행을 복제해 바로 아래에 붙인다(행 수·주소 자동 조정). 새 행의 글은 비운다.
    python paper.py keep <작업본.hwpx> <pid> [<pid> …] [--off]
        그 문단에 '다음 문단과 함께'를 켠다(표를 소개하는 줄·절 제목이 표·내용과 떨어지지 않게). 그 문단만 바뀐다.
    python paper.py break <작업본.hwpx> <pid> [--off]
        그 문단부터 새 쪽에서 시작(쪽 나눔). fit이 알려 준 '쪽 끝에 홀로 남은 제목'을 다음 쪽으로 넘길 때.
    python paper.py delete-row <작업본.hwpx> <칸 안 문단 pid>
        그 칸이 든 표 행을 지운다. 위에서 이 행까지 합친 칸은 한 행 줄인다. 행이 하나뿐인 표(제목 상자)는 지우지 않는다.
    python paper.py clone-col <작업본.hwpx> <칸 안 문단 pid> [--before]
        그 칸의 열을 복제해 오른쪽(--before면 왼쪽)에 빈 열을 넣는다. 가로로 합친 칸은 넓혀서 새 열까지 덮는다.
    python paper.py delete-col <작업본.hwpx> <칸 안 문단 pid>
        그 칸의 열을 지운다. 그 열을 덮던 합친 칸은 좁힌다. 두 명령 모두 표 전체 너비는 그대로(열 너비 같은 비율).
    python paper.py valign <작업본.hwpx> <칸 안 pid> [top|center|bottom]
        그 표 칸의 글 세로 정렬. 행 높이가 고정된 양식 칸(회의록 「회의내용」 등)에 글이 적어 위아래가 비면 top으로 위에 붙인다.
    python paper.py emph <작업본.hwpx> <pid> "구절" [--bold] [--underline] [--color 빨강|파랑|남색|초록|주황|#RRGGBB]
        문단 안 한 구절만 꾸민다(기한·날짜·핵심어 강조). 한 문단에 여러 구절이면 여러 번 부른다.
    python paper.py suggest <작업본.hwpx> <pid> [<pid> …] [--off]
        사용자가 주지 않은 내용을 보강해 넣은 문단을 「제안」으로 표시한다(검토 화면에서 노란 바탕·「제안」).
        사용자가 고치면 표시가 저절로 빠지고, 지우라면 delete로 지운다. 한글 파일에는 아무 표시도 남지 않는다.
    python paper.py verify <작업본.hwpx> [--base 바탕.hwpx]
        확정 전 자동 검사: 고정 사항 값이 다 들어갔는지, 양식(바탕 문서)의 옛 날짜·전화·주소·금액·기관명·문장이
        그대로 남았는지, 공문 표기(날짜 띄어쓰기·시간·금액 쉼표·금액 한글 병기·「끝.」)·요일.
        --base를 주지 않으면 forms.py copy가 기록해 둔 양식 글(.기록/양식글.json)과 비교한다.
        결과: {"ok", "missing_fixed", "leftover_values", "leftover_lines", "format", "weekday", "note"}
    python paper.py fit <작업본.hwpx> [--pages N] [--shrink] [--report]
        자동 줄 다듬기(한글 필요). 여러 번 돌려도 이전 fit이 바꾼 것을 되돌린 뒤 다시 맞춘다(겹쳐 줄지 않음).
          1) 줄 나눔을 어절 단위로(낱말이 줄 끝에서 잘리지 않게). --break 글자 면 글자 단위로 둔다
          2) 마지막 줄에 한두 낱말만 남은 문단은 그 문단만 자간을 줄여(최대 -10%) 한 줄을 당김
          3) 쪽 끝에 홀로 남은 제목은 '다음 문단과 함께'를 켜서 다음 쪽 내용과 붙임
          4) --pages N: 넘치면 줄간격·문단 간격을 같은 비율로(최대 약 18%) 줄이고,
             모자라면 같은 비율로 늘려(최대 15%) 보고, 그래도 모자라면 "underfill"로 알린다(빈 쪽으로 채우지 않음)
          5) --shrink: 그래도 넘치면 글자 크기를 같은 비율로(본문 11.5pt까지). 사용자가 허락했을 때만.
          --report: 아무것도 바꾸지 않고 낱말 잘림·홀로 남은 제목·짧은 끝줄·쪽수만 알려 준다("원본 모양 그대로" 요청일 때).
          --break 글자: 1)을 하지 않고 본문 줄 나눔을 글자 단위로 둔다(양쪽 정렬에서 띄어쓰기가 벌어지지 않는다.
             교육청·기관 계획서처럼 글자 단위로 조판하는 문서). finalize에도 같은 옵션. 환경 변수 GONGMUN_BREAK=글자 도 같다.
    python paper.py indent <작업본.hwpx> [pid …] [--bullet-only] [--label-max N]
        내어쓰기 맞추기(한글 필요): 한글에서 문단마다 내용이 시작하는 자리에 커서를 두고 Shift+Tab(내어쓰기)을 실행한다.
        둘째 줄부터가 첫 줄의 내용 시작 위치에 정확히 맞는다(글꼴·장평·양쪽 정렬이 반영된 한글의 실제 위치).
          - 「◦항 목: 내용」처럼 짧은 항목 이름(공백 빼고 N자 이하, 기본 5)과 쌍점이 있으면 쌍점 뒤에 맞춘다(이름이 길면 둘째 줄이 너무 깊이 들어가 기호 뒤에 맞춘다).
          - 그 밖의 기호 줄(❍ ◦ □ ○ - · ※, 1. 가. 1) 가) (1) (가) ① 등)은 기호 뒤에 맞춘다.
          - --bullet-only: 항목 이름이 있어도 늘 기호 뒤에 맞춘다. pid를 주면 그 문단만.
        표 칸·제목 상자 안 문단은 건드리지 않는다. 글을 다 고친 뒤 확정 직전에 한 번 돌린다(finalize --indent가 같은 일을 한다).
        결과: {"ok", "aligned", "label", "bullet", "missed"}
    python paper.py bullets <작업본.hwpx> [--map "❍=□,◦=○"] [--lead "□=0,○=2,-=4,·=6,※=4"] [--space]
        줄 머리 기호 보기·바꾸기. --map 없이 부르면 본문 줄 머리 기호를 들여쓰기(앞 공백 수)별로 세어 보여 준다
        (위계가 다른데 모양이 같은 기호, 같은 위계인데 다른 기호를 찾을 때). --map을 주면 줄 머리의 그 기호만 바꾼다
        (문장 속 같은 글자는 그대로). 기호를 바꾼 뒤에는 indent를 다시 돌린다(기호 너비가 달라진다).
        --lead: 기호마다 줄 시작 칸(앞 공백 수)을 맞춘다. 위계가 하나 내려갈 때마다 2칸(한글 1자)이 기준이다
        (□=0, ○=2, -=4, ·=6). 양식 줄에 박힌 앞 공백(「 ❍ 」 1칸, 「    ◦」 4칸)을 그대로 쓰면 아래 위계가 너무 들어간다.
        --space: 기호와 글 사이를 한 칸으로 맞춘다(「○글」 → 「○ 글」, 여러 칸도 한 칸으로).
        결과: {"ok", "levels": [{"indent", "bullet", "count", "sample"}], "changed"}
    python paper.py table-pad <작업본.hwpx> [--lr 510] [--tb 283]
        표 칸 안쪽 여백을 넓힌다(HWPUNIT, 기본 좌우 1.8mm·상하 1.0mm). 글이 칸 선에 붙어 보일 때.
        글이 40자 이하인 작은 표(제목·장·절 상자, 한 줄 띠)는 양식 디자인이라 건드리지 않는다(▶·▼가 든 흐름도·체계도는 넣는다).
        이미 더 넓은 여백은 줄이지 않는다. 결과: {"ok", "tables", "cells", "skipped"}
        결과: {"pages", "tightened", "suggest_shorten", "word_splits", "orphan_headings", "line_scale", "font_scale", "note"}
    python paper.py serve <작업본.hwpx> [--no-open] [--timeout 분]
        검토 화면을 띄우고 기다린다. **Claude Code에서는 백그라운드로 실행**한다.
        사용자의 더블클릭 수정은 그 자리에서 작업본에 바로 반영된다(이 명령이 고친다).
        「Claude에게 의견 전송」·「확정하고 한글 파일로 만들기」를 누르면 결과를 출력하고 끝난다.

    python paper.py ask <작업본.hwpx> @물음.json [--wait 초] | --cancel
        의견을 받은 뒤 고치는 동안 기다리는 검토 화면에 질문을 띄우고 답을 기다린다({"question","header","options":[{"label","description"}]}).
        화면이 없거나 답이 없으면 ok:false → AskUserQuestion으로 묻는다. 백그라운드로 띄운다.
    python paper.py note <작업본.hwpx> "한 일"
        기다리는 검토 화면의 「한 일」 목록에 한 줄(보통은 set의 "_note"로 충분).
    python paper.py finalize <작업본.hwpx> <최종.hwpx> [--pages N] [--shrink] [--overwrite]
        확정: 쪽 다듬기(fit) → 최종 파일 저장 → 한글로 다시 저장을 한글 하나로(「접근 허용」은 여기서 한 번).
        한글이 없으면 rhwp로 재서 맞춘다. --pages를 빼면 고정.json의 쪽수. 넘치면 over_pages.
        --overwrite: 이번 작업에서 finalize로 만든 최종 파일을 고쳐 다시 만들 때만.
    python paper.py ready <작업폴더>
        처음 한 번 준비 점검. 폴더 쓰기·휴지통·검토 화면 주소·한글 자동화를 미리 한 번씩 해서
        「허용」 창이 작업 첫 1분에 몰려 뜨게 한다(뒤에서는 다시 묻지 않게).
    python paper.py finish <작업본.hwpx> <최종.hwpx> [--keep]
        확정 뒤 마무리. 작업 폴더에 작업기록.html(모든 판의 글·바뀐 곳·의견)을 만들고, 작업 중 생긴 것(시안 폴더·요청.md)은
        휴지통으로 옮긴다(지우지 않음, --keep이면 남김). 사용자가 원래 넣어 둔 자료는 건드리지 않는다.
        탐색기(맥은 Finder)로 최종 파일을 고른 채 폴더를 열고, 기다리던 검토 화면에 「완성」을 알린다.

검토 화면 주소는 작업 폴더마다 정해진 포트(47100~47899)라서, 의견을 보낸 뒤 serve를 다시 띄우면
열려 있던 화면이 스스로 새 판으로 바뀐다(새 창을 열지 않음). 화면이 닫혀 있으면 새로 연다.

검토 결과(serve의 마지막 줄):
    {"ok": true, "event": "feedback"|"confirm"|"timeout", "version": 3,
     "comments": [{"pid": "p12", "no": 5, "page": 1, "para": "문단 글 앞부분", "text": "의견"}],
     "overall": "전체 의견", "edited": [{"pid": "p7", "before": "…", "after": "…"}],   # 이미 작업본에 반영됨
     "locked": ["마감한 문단 글", …], "fixed": {"날짜": "…"}, "warnings": [...]}

마감: 사용자가 마감한 문단(직접 고친 문단 포함)의 글은 `.기록/마감.json`에 남는다.
      다음 판을 띄울 때 그 글이 작업본에서 사라졌으면 가장 비슷한 문단을 원래 글로 되돌리고 경고한다.
고정 사항: `시안/고정.json` ({"날짜": "…"}). 화면에서 고칠 수 있고, 문서에 값이 없으면 경고한다.
"""
import datetime
import difflib
import html
import json
import time
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import hwpx_edit as hx  # noqa: E402

DAYS = "월화수목금토일"


# ================================================================ 문단 모델
def _unesc(s):
    return html.unescape(s)


def _esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


TOK = re.compile(r"<hp:p[ >]|</hp:p>|<hp:t>|<hp:t/>|<hp:tbl[ >]|</hp:tbl>")


def scan(t):
    """section XML에서 문단을 문서 순서대로 찾는다. 각 문단: start, end, t_spans(내용 위치), in_table."""
    out, stack, tbl = [], [], 0
    pos = 0
    while True:
        m = TOK.search(t, pos)
        if not m:
            break
        g = m.group()
        if g.startswith("<hp:p"):
            head = t[m.start():t.find(">", m.start())]
            stack.append({"start": m.start(), "t": [], "table": tbl > 0, "pb": 'pageBreak="1"' in head})
            pos = m.end()
        elif g == "</hp:p>":
            p = stack.pop()
            p["end"] = m.end()
            out.append(p)
            pos = m.end()
        elif g == "<hp:t>":
            close = t.find("</hp:t>", m.end())
            if stack:
                stack[-1]["t"].append((m.end(), close))
            pos = close + 7
        elif g == "<hp:t/>":
            pos = m.end()
        elif g.startswith("<hp:tbl"):
            tbl += 1
            pos = m.end()
        else:
            tbl -= 1
            pos = m.end()
    out.sort(key=lambda p: p["start"])
    return out


def para_text(t, p):
    return "".join(_unesc(re.sub(r"<[^>]+>", "", t[a:b])) for a, b in p["t"])


def model(path):
    infos, data = hx.load(path)
    paras = []
    for n in hx.sections(data):
        t = data[n].decode("utf-8")
        ps = scan(t)
        tops = [p for p in ps if not any(q is not p and q["start"] < p["start"] and q["end"] >= p["end"] for q in ps)]
        for p in ps:
            p["sec"] = n
            p["text"] = para_text(t, p)
            m = re.search(r'paraPrIDRef="(\d+)"', t[p["start"]:t.find(">", p["start"])])
            p["pp"] = m.group(1) if m else None
            p["outer_start"] = next((q["start"] for q in tops if q["start"] <= p["start"] and q["end"] >= p["end"]), p["start"])
            p["box"] = False
            if p["table"]:   # 행 2개 이하·글 40자 이하 표 = 장·절 제목 상자
                sp = hx.element_span(t, p["start"] + 3, "tbl")
                if sp:
                    tb = t[sp[0]:sp[1]]
                    rc = re.search(r'rowCnt="(\d+)"', tb)
                    p["box"] = bool(rc and int(rc.group(1)) <= 2 and len(re.sub(r"<[^>]+>", "", tb).strip()) <= 40)
            paras.append(p)
    for i, p in enumerate(paras, 1):
        p["pid"] = f"p{i}"
    by_start = {(p["sec"], p["start"]): p["pid"] for p in paras}
    for p in paras:
        p["outer"] = by_start.get((p["sec"], p["outer_start"]), p["pid"])
    return infos, data, paras


def strip_lineseg(data):
    for n in hx.sections(data):
        t = data[n].decode("utf-8")
        data[n] = re.sub(r"<hp:linesegarray>.*?</hp:linesegarray>", "", t, flags=re.S).encode("utf-8")


def _distribute(old_parts, new):
    """서식 보존: 글자 단위로 옛 글과 새 글을 비교해, 그대로인 글자는 원래 조각(=원래 글자 모양)에,
    새로 들어간 글자는 바로 앞 글자의 조각에 넣는다. 굵게·색 등이 섞인 문단을 고쳐도 모양이 유지된다."""
    old = "".join(old_parts)
    if not old:
        return [new] + [""] * (len(old_parts) - 1)
    lead_ws = len(old) - len(old.lstrip())
    if lead_ws and new and not new[0].isspace():   # 새 글이 공백 없이 시작하면 원래 들여쓰기 공백은 둔다
        new = old[:lead_ws] + new
    owner = [i for i, s in enumerate(old_parts) for _ in s]
    out = [""] * len(old_parts)
    i0 = next((i for i, s in enumerate(old_parts) if s), 0)
    lab = old_parts[i0]
    if len(set(owner)) > 1 and old.startswith(lab) and 0 < len(lab.strip()) <= 6 and len(lab) < len(old) and new.startswith(lab.rstrip()):
        cut = len(lab) if new.startswith(lab) else len(lab.rstrip())   # 「제목  」·「수신  」처럼 첫 조각이 짧은 꼬리표면 그 모양을 지킨다
        out[i0] += new[:cut]
        _assign(old[len(lab):], owner[len(lab):], new[cut:], out)
        return out
    mo, mn = LABEL.match(old), LABEL.match(new)
    if mo and mn and mo.end() < len(old):   # 앞머리 꼬리표 「(기간)」와 나머지를 따로 맞춘다
        _assign(old[:mo.end()], owner[:mo.end()], new[:mn.end()], out)
        _assign(old[mo.end():], owner[mo.end():], new[mn.end():], out)
    else:
        _assign(old, owner, new, out)
    return out


LABEL = re.compile(r"^[\s\-–◦❍○●•·▪ㅇo□■※]*[\(<\[][^()<>\[\]]{1,14}[\)>\]]")


def _assign(old, owner, new, out):
    """old(글자마다 조각 번호 owner)를 new로 바꿀 때 new 글자를 조각에 나눠 담는다.
    거의 다른 글(비슷한 정도 0.4 미만)이면 글자가 가장 많은 조각 하나에 몰아 넣고,
    두 글자 이하의 우연한 일치에는 옛 모양을 남기지 않는다."""
    if not new:
        return
    if len(set(owner)) == 1:
        out[owner[0]] += new
        return
    sm = difflib.SequenceMatcher(None, old, new, autojunk=False)
    if sm.ratio() < 0.4:
        # 문단의 바탕 모양 = 마지막 글자(공백 아닌)의 조각. 굵은 강조 조각이 커도 새 글 전체로 번지지 않게
        k = max((i for i, ch in enumerate(old) if not ch.isspace()), default=len(old) - 1)
        out[owner[k]] += new
        return
    ops = []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if ops and ops[-1][0] != "equal" and (tag != "equal" or (i2 - i1 <= 2 and i1 > 0)):
            ops[-1] = ("replace", ops[-1][1], i2, ops[-1][3], j2)
            continue
        ops.append((tag, i1, i2, j1, j2))
    for tag, i1, i2, j1, j2 in ops:
        if tag == "equal":
            for k in range(i2 - i1):
                out[owner[i1 + k]] += new[j1 + k]
        elif i1 < i2:
            out[owner[i1]] += new[j1:j2]
        else:
            out[owner[i1 - 1] if i1 > 0 else owner[0]] += new[j1:j2]


def _set_in_section(t, p, new):
    """문단 p(이 section 안 위치)의 글을 new로 바꾼 section 문자열(문단 안 글자 모양 보존)."""
    if p["t"]:
        old_parts = [_unesc(re.sub(r"<[^>]+>", "", t[x:y])) for x, y in p["t"]]
        parts = _distribute(old_parts, new)
        pieces, last = [], p["start"]
        for (x, y), part in zip(p["t"], parts):
            pieces.append(t[last:x])
            pieces.append(_esc(part))
            last = y
        return t[:p["start"]] + "".join(pieces) + t[last:]
    new = _esc(new)
    seg = t[p["start"]:p["end"]]
    m = re.search(r"<hp:run ([^>]*?)/>", seg)
    if m:
        seg = seg[:m.start()] + f"<hp:run {m.group(1)}><hp:t>{new}</hp:t></hp:run>" + seg[m.end():]
    else:
        m = re.search(r"</hp:run>", seg)
        if not m:
            return t
        seg = seg[:m.start()] + f"<hp:t>{new}</hp:t>" + seg[m.start():]
    return t[:p["start"]] + seg + t[p["end"]:]


HYPER = re.compile(r'<hp:ctrl>\s*<hp:fieldBegin [^>]*type="HYPERLINK".*?</hp:fieldBegin>\s*</hp:ctrl>', re.S)


def _strip_links(seg):
    """문단 안 하이퍼링크(필드 시작·끝)를 지운다. 글은 남긴다."""
    ids = re.findall(r'<hp:fieldBegin [^>]*?id="(\d+)"[^>]*type="HYPERLINK"', seg) + \
        re.findall(r'<hp:fieldBegin [^>]*type="HYPERLINK"[^>]*?\bid="(\d+)"', seg)
    if not ids:
        return seg
    seg = HYPER.sub("", seg)
    for i in set(ids):
        seg = re.sub(r'<hp:ctrl>\s*<hp:fieldEnd [^>]*beginIDRef="%s"[^>]*/>\s*</hp:ctrl>' % i, "", seg)
    return seg


def _plain_color(seg, hedit, red_only=False):
    """표 칸 글을 새 글로 바꿨을 때, 옛 글의 강조 글자색(빨강·파랑 등)이 새 글에 묻어 가지 않게 검정으로.
    밝은 글자색(어두운 칸 바탕의 흰 글자 등)은 그대로 둔다."""
    def dark(c):
        r, g, b = int(c[1:3], 16), int(c[3:5], 16), int(c[5:7], 16)
        return (0.299 * r + 0.587 * g + 0.114 * b) / 255 < 0.6
    def fix(m):
        cp = m.group(1)
        col = hedit.char_color(cp)
        if col and col != "#000000" and dark(col) and (not red_only or (int(col[1:3], 16) > 150 and int(col[3:5], 16) < 90)):
            return f'charPrIDRef="{hedit.char_variant(cp, color="#000000")}"'
        return m.group()
    return re.sub(r'(?<=<hp:run )charPrIDRef="(\d+)"', fix, seg)


def _copy_para(seg):
    """복제·줄 나눔으로 생기는 사본 문단: 구역 설정(secPr)·조판 부호(ctrl: 단 설정·쪽 번호·머리말)와 쪽 나눔을 뗀다.
    그대로 두면 문서에 구역 설정이 둘 생기거나(용지·여백이 꼬임) 쪽 나눔이 줄마다 생긴다."""
    seg = re.sub(r"<hp:secPr\b.*?</hp:secPr>", "", seg, flags=re.S)
    seg = re.sub(r"<hp:ctrl>.*?</hp:ctrl>", "", seg, flags=re.S)
    seg = re.sub(r'(<hp:p [^>]*?)pageBreak="1"', r'\1pageBreak="0"', seg, count=1)
    seg = re.sub(r'(<hp:p [^>]*?)columnBreak="1"', r'\1columnBreak="0"', seg, count=1)
    return seg


def set_texts(path, changes, out=None):
    """changes: {pid: 새 글}. 같은 section 안에서는 뒤쪽부터 바꿔 위치가 어긋나지 않게 한다."""
    import blocks
    infos, data, paras = model(path)
    hedit = blocks.HeaderEdit(data["Contents/header.xml"].decode("utf-8"))
    by = {p["pid"]: p for p in paras}
    missing = [k for k in changes if k not in by]
    for n in hx.sections(data):
        t = data[n].decode("utf-8")
        targets = sorted((by[k] for k in changes if k in by and by[k]["sec"] == n), key=lambda p: -p["start"])
        for p in targets:
            new = str(changes[p["pid"]])
            seg = t[p["start"]:p["end"]]
            q = dict(p, start=0, end=len(seg), t=[(x - p["start"], y - p["start"]) for x, y in p["t"]])
            if "\n" in new and not re.search(r"<hp:tbl[ >]", seg):   # 줄마다 같은 모양 문단
                lines_ = new.split("\n")
                seg2 = _set_in_section(seg, q, lines_[0]) + "".join(_copy_para(_set_in_section(seg, q, ln)) for ln in lines_[1:])
            else:
                seg2 = _set_in_section(seg, q, new)
            had_link = 'type="HYPERLINK"' in seg2
            seg2 = _strip_links(seg2)   # 양식의 옛 누리집 주소(하이퍼링크)가 새 글에 남지 않게
            if had_link:   # 링크를 걷어낸 글에 남은 링크 모양(파랑·보라 글자, 밑줄)도 보통 글자로
                seg2 = re.sub(r'(?<=<hp:run )charPrIDRef="(\d+)"',
                              lambda m: f'charPrIDRef="{hedit.char_variant(m.group(1), color="#000000", underline=False)}"'
                              if hedit.char_underlined(m.group(1)) else m.group(), seg2)
            old_t, new_t = NORM.sub("", p["text"]), NORM.sub("", new)
            if p["table"] and new_t and new_t != old_t:   # 칸 글이 바뀌면 그 칸의 강조색(빨강 등)은 뜻을 잃는다
                seg2 = _plain_color(seg2, hedit)
            elif not p["table"] and new_t and difflib.SequenceMatcher(None, old_t, new_t).ratio() < 0.4:
                seg2 = _plain_color(seg2, hedit, red_only=True)   # 본문 줄: 옛 「※ 기한 엄수」 같은 빨간 강조만 뺀다
            t = t[:p["start"]] + seg2 + t[p["end"]:]
        data[n] = t.encode("utf-8")
    data["Contents/header.xml"] = hedit.result().encode("utf-8")
    strip_lineseg(data)
    hx.save(out or path, infos, data)
    return missing


def _cell_of(t, p):
    span = hx.element_span(t, p["start"] + 3, "tc")
    return span


def cmd_clone(path, pid, text, before=False):
    infos, data, paras = model(path)
    p = next((x for x in paras if x["pid"] == pid), None)
    if not p:
        return {"ok": False, "reason": f"{pid} 없음"}
    t = data[p["sec"]].decode("utf-8")
    seg = t[p["start"]:p["end"]]
    if "<hp:tbl" in seg:
        return {"ok": False, "reason": "표가 든 문단은 복제할 수 없습니다. 표 행은 clone-row를 쓰세요."}
    q = dict(p)
    q["start"], q["end"] = 0, len(seg)
    q["t"] = [(a - p["start"], b - p["start"]) for a, b in p["t"]]
    seg2 = _copy_para(_set_in_section(seg, q, text))
    pos = p["start"] if before else p["end"]
    if before and re.search(r"<hp:secPr\b", seg):
        pos = p["end"]   # 구역 설정이 든 첫 문단 앞에는 넣지 않는다(설정이 둘째 문단으로 밀려 무시됨) → 바로 뒤에 넣고 알린다
    data[p["sec"]] = (t[:pos] + seg2 + t[pos:]).encode("utf-8")
    strip_lineseg(data)
    hx.save(path, infos, data)
    return {"ok": True, "note": "뒤쪽 pid가 하나씩 밀렸습니다. 다시 paras로 확인하세요."}


def cmd_delete(path, pids, force=False):
    infos, data, paras = model(path)
    by = {p["pid"]: p for p in paras}
    done, emptied, refused = [], [], []
    if not force:
        for k in list(pids):
            if k in by:
                seg = data[by[k]["sec"]].decode("utf-8")[by[k]["start"]:by[k]["end"]]
                if re.search(r"<hp:(tbl|rect|pic|container|ellipse|ole)[ >]", seg):
                    refused.append(k)
        pids = [k for k in pids if k not in refused]
    sel = [by[k] for k in dict.fromkeys(pids) if k in by]   # 다른 고른 문단 안에 든 문단은 바깥 것을 지울 때 함께 사라진다
    pids = [p["pid"] for p in sel if not any(q is not p and q["sec"] == p["sec"] and q["start"] <= p["start"] and p["end"] <= q["end"]
                                             for q in sel)]
    for n in hx.sections(data):
        t = data[n].decode("utf-8")
        for p in sorted((by[k] for k in pids if k in by and by[k]["sec"] == n), key=lambda p: -p["start"]):
            if re.search(r"<hp:secPr\b", t[p["start"]:p["end"]]):   # 구역 설정(용지·여백)이 든 첫 문단: 지우지 않고 글만 비운다
                t = _set_in_section(t, p, "")
                emptied.append(p["pid"])
                continue
            cell = _cell_of(t, p)
            if cell:
                inside = [x for x in scan(t[cell[0]:cell[1]]) if not x["table"] or True]
                own = [x for x in scan(t[cell[0]:cell[1]])]
                if len(own) <= 1:
                    t = _set_in_section(t, p, "")
                    if force:   # 칸 안 그림(로고 등)·글상자도 함께 지운다
                        seg = t[p["start"]:p["end"]]
                        seg2 = re.sub(r"<hp:(pic|rect|ellipse|container|ole)\b[^>]*>.*?</hp:\1>", "", seg, flags=re.S)
                        t = t[:p["start"]] + seg2 + t[p["end"]:]
                    emptied.append(p["pid"])
                    continue
            t = t[:p["start"]] + t[p["end"]:]
            done.append(p["pid"])
        data[n] = t.encode("utf-8")
    strip_lineseg(data)
    hx.save(path, infos, data)
    res = {"ok": not refused, "deleted": done, "emptied": emptied}
    if refused:
        res["refused"] = refused
        res["reason"] = ("표·상자·그림을 품은 문단이라 지우지 않았습니다. 정말 지우려면 --force를 붙이세요"
                         "(outline에서 그 블록이 무엇인지 먼저 확인).")
    return res


def _row_ctx(path, pid):
    infos, data, paras = model(path)
    p = next((x for x in paras if x["pid"] == pid), None)
    if not p or not p["table"]:
        return None
    t = data[p["sec"]].decode("utf-8")
    ts, te = hx.element_span(t, p["start"] + 3, "tbl")
    tbl = t[ts:te]
    rows = hx.top_rows(tbl)
    rel = p["start"] - ts
    ri = next(i for i, (a, b) in enumerate(rows) if a <= rel < b)
    return infos, data, p, t, ts, te, tbl, rows, ri


def _renumber(tbl, rows_xml):
    out = []
    for i, r in enumerate(rows_xml):
        r = re.sub(r'(<hp:cellAddr colAddr="\d+" rowAddr=")\d+(")', lambda m: f"{m.group(1)}{i}{m.group(2)}", r)
        out.append(r)
    return out


def cmd_clone_row(path, pid, count=1):
    ctx = _row_ctx(path, pid)
    if not ctx:
        return {"ok": False, "reason": "표 칸 안의 문단 pid가 아닙니다"}
    infos, data, p, t, ts, te, tbl, rows, ri = ctx
    row = tbl[rows[ri][0]:rows[ri][1]]
    if re.search(r'rowSpan="([2-9]|\d{2,})"', row):
        return {"ok": False, "reason": "세로로 합친 칸이 있는 행은 복제할 수 없습니다"}
    blank = row
    for q in sorted(scan(row), key=lambda q: -q["start"]):
        blank = _set_in_section(blank, q, "")
    rows_xml = [tbl[a:b] for a, b in rows]
    # 위 행에서 세로로 합쳐 이 행을 덮는 칸(예: 「준비」 rs=2)은 새 행까지 덮도록 늘린다. 안 늘리면 새 행에 칸 없는 빈자리가 생긴다.
    import blocks
    cells = [blocks._cells(r) for r in rows_xml]
    rh_ = max([c["h"] for c in cells[ri] if c["rs"] == 1] or [2300])
    for r_ in range(ri):
        for c in cells[r_]:
            if c["rs"] > 1 and r_ + c["rs"] - 1 >= ri:
                tail_at = c["xml"].rfind("</hp:subList>")
                tail_ = c["xml"][tail_at:]
                tail_ = re.sub(r'(<hp:cellSpan colSpan="\d+" rowSpan=")(\d+)', lambda m: f"{m.group(1)}{int(m.group(2)) + count}", tail_, count=1)
                tail_ = re.sub(r'(<hp:cellSz width="\d+" height=")(\d+)', lambda m: f"{m.group(1)}{int(m.group(2)) + rh_ * count}", tail_, count=1)
                rows_xml[r_] = rows_xml[r_].replace(c["xml"], c["xml"][:tail_at] + tail_, 1)
    rows_xml[ri + 1:ri + 1] = [blank] * count
    rows_xml = _renumber(tbl, rows_xml)
    head, tail = tbl[:rows[0][0]], tbl[rows[-1][1]:]
    head = re.sub(r'rowCnt="(\d+)"', lambda m: f'rowCnt="{len(rows_xml)}"', head, count=1)
    new_tbl = head + "".join(rows_xml) + tail
    data[p["sec"]] = (t[:ts] + new_tbl + t[te:]).encode("utf-8")
    strip_lineseg(data)
    hx.save(path, infos, data)
    return {"ok": True, "rows": len(rows_xml), "note": "새 행의 칸은 비어 있습니다. paras로 새 pid를 확인해 set으로 채우세요."}


def cmd_delete_row(path, pid):
    ctx = _row_ctx(path, pid)
    if not ctx:
        return {"ok": False, "reason": "표 칸 안의 문단 pid가 아닙니다"}
    infos, data, p, t, ts, te, tbl, rows, ri = ctx
    if len(rows) <= 1:
        return {"ok": False, "reason": "행이 하나뿐인 표(제목 상자 등)입니다. 표를 통째로 지우려면 그 블록 pid로 delete --force를 쓰세요."}
    import blocks
    rows_xml = [tbl[a:b] for a, b in rows]
    cells = [blocks._cells(r) for r in rows_xml]
    rh = [max([c["h"] for c in cs if c["rs"] == 1] or [0]) for cs in cells]

    def span_set(x, rs=None, h=None, row=None):
        tail_at = x.rfind("</hp:subList>")
        head_, tail_ = x[:tail_at], x[tail_at:]
        if rs is not None:
            tail_ = re.sub(r'(<hp:cellSpan colSpan="\d+" rowSpan=")\d+', lambda m: f"{m.group(1)}{rs}", tail_, count=1)
        if h is not None:
            tail_ = re.sub(r'(<hp:cellSz width="\d+" height=")\d+', lambda m: f"{m.group(1)}{max(283, h)}", tail_, count=1)
        return head_ + tail_
    # 위에서 이 행까지 세로로 합친 칸은 한 행 줄인다
    for r_ in range(ri):
        for c in cells[r_]:
            if c["rs"] > 1 and r_ + c["rs"] - 1 >= ri:
                new = span_set(c["xml"], rs=c["rs"] - 1, h=c["h"] - (rh[ri] or 0))
                rows_xml[r_] = rows_xml[r_].replace(c["xml"], new, 1)
    # 이 행에서 시작해 아래로 합친 칸은 다음 행으로 옮긴다
    moving = [c for c in cells[ri] if c["rs"] > 1]
    if moving and ri + 1 < len(rows_xml):
        nxt = rows_xml[ri + 1]
        ncells = blocks._cells(nxt)
        for c in moving:
            new = span_set(c["xml"], rs=c["rs"] - 1, h=c["h"] - (rh[ri] or 0))
            after = [x for x in ncells if x["col"] < c["col"]]
            pos = after[-1]["end"] if after else nxt.find(">") + 1
            nxt = nxt[:pos] + new + nxt[pos:]
            ncells = blocks._cells(nxt)
        rows_xml[ri + 1] = nxt
    del rows_xml[ri]
    rows_xml = _renumber(tbl, rows_xml)
    head, tail = tbl[:rows[0][0]], tbl[rows[-1][1]:]
    head = re.sub(r'rowCnt="(\d+)"', lambda m: f'rowCnt="{len(rows_xml)}"', head, count=1)
    data[p["sec"]] = (t[:ts] + head + "".join(rows_xml) + tail + t[te:]).encode("utf-8")
    strip_lineseg(data)
    hx.save(path, infos, data)
    return {"ok": True, "rows": len(rows_xml)}


def _col_widths(rows_cells, ncol):
    """열마다 너비: 합치지 않은 칸에서 읽고, 없으면 합친 칸 너비를 나눠 어림."""
    w = [None] * ncol
    for cells in rows_cells:
        for c in cells:
            if c["cs"] == 1 and c["col"] < ncol and w[c["col"]] is None:
                w[c["col"]] = c["w"]
    for cells in rows_cells:
        for c in cells:
            span = range(c["col"], min(ncol, c["col"] + c["cs"]))
            miss = [k for k in span if w[k] is None]
            if miss:
                known = sum(w[k] for k in span if w[k] is not None)
                for k in miss:
                    w[k] = max(1, (c["w"] - known) // len(miss))
    return [x or 1 for x in w]


def _set_cell_geom(x, col=None, cs=None, w=None, blank=False):
    tail_at = x.rfind("</hp:subList>")
    head, tail = x[:tail_at], x[tail_at:]
    if col is not None:
        tail = re.sub(r'(<hp:cellAddr colAddr=")\d+', lambda m: f"{m.group(1)}{col}", tail, count=1)
    if cs is not None:
        tail = re.sub(r'(<hp:cellSpan colSpan=")\d+', lambda m: f"{m.group(1)}{cs}", tail, count=1)
    if w is not None:
        tail = re.sub(r'(<hp:cellSz width=")\d+', lambda m: f"{m.group(1)}{w}", tail, count=1)
    if blank:
        for q in sorted(scan(head), key=lambda q: -q["start"]):
            head = _set_in_section(head, q, "")
    return head + tail


def cmd_col(path, pid, op, before=False):
    """표 열 하나를 복제(op='clone', 오른쪽에 빈 열; before면 왼쪽)하거나 지운다(op='delete').
    합친 칸(가로로 여러 열을 덮는 칸)은 지우지 않고 넓히거나 좁힌다. 표 전체 너비는 그대로(열 너비를 같은 비율로)."""
    import blocks
    ctx = _row_ctx(path, pid)
    if not ctx:
        return {"ok": False, "reason": "표 칸 안의 문단 pid가 아닙니다"}
    infos, data, p, t, ts, te, tbl, rows, ri = ctx
    rows_xml = [tbl[a:b] for a, b in rows]
    rows_cells = [blocks._cells(r) for r in rows_xml]
    rel = p["start"] - ts - rows[ri][0]
    me = next((c for c in rows_cells[ri] if c["start"] <= rel < c["end"]), None)
    if not me:
        return {"ok": False, "reason": "칸을 찾지 못했습니다"}
    if me["cs"] > 1:
        return {"ok": False, "reason": "가로로 합친 칸입니다. 합치지 않은 칸(같은 열의 다른 행) 안의 pid를 주세요"}
    c0 = me["col"]
    ncol = int(re.search(r'colCnt="(\d+)"', tbl).group(1))
    widths = _col_widths(rows_cells, ncol)
    total = sum(widths)
    if op == "delete":
        if ncol <= 1:
            return {"ok": False, "reason": "열이 하나뿐입니다"}
        neww = widths[:c0] + widths[c0 + 1:]
    else:
        at = c0 if before else c0 + 1
        neww = widths[:at] + [widths[c0]] + widths[at:]
    fixed0 = 0 if c0 == 0 else neww[0]   # 첫 열(항목 이름 열)은 너비를 그대로 두고 나머지 열에서 맞춘다
    rest = sum(neww) - fixed0
    s = (total - fixed0) / rest if rest else 1
    neww = ([fixed0] if fixed0 else []) + [max(1, int(round(w * s))) for w in neww[(1 if fixed0 else 0):]]
    neww[-1] += total - sum(neww)
    out_rows = []
    for r, cells in zip(rows_xml, rows_cells):
        pieces, last = [], 0
        for c in cells:
            pieces.append(r[last:c["start"]])
            last = c["end"]
            a, b = c["col"], c["col"] + c["cs"]   # 이 칸이 덮는 열 [a, b)
            x = c["xml"]
            if op == "delete":
                if a == c0 and c["cs"] == 1:
                    continue   # 지운 열의 칸
                na = a - 1 if a > c0 else a
                ncs = c["cs"] - 1 if a <= c0 < b else c["cs"]
            else:
                at = c0 if before else c0 + 1
                if c["cs"] > 1 and a <= c0 < b:   # 복제하는 열을 덮는 합친 칸은 한 열 넓힌다(시작 열 그대로)
                    na, ncs = a, c["cs"] + 1
                else:
                    na, ncs = (a + 1 if a >= at else a), c["cs"]
            x2 = _set_cell_geom(x, col=na, cs=ncs, w=sum(neww[na:na + ncs]))
            if op != "delete" and a == c0 and c["cs"] == 1:   # 복제할 열의 칸: 빈 사본을 옆에
                at = c0 if before else c0 + 1
                dup = _set_cell_geom(x, col=at, cs=1, w=neww[at], blank=True)
                inner = next((q for q in cells if q["col"] + q["cs"] == c0 and q["cs"] == 1), None)
                ibf = inner and re.search(r'borderFillIDRef="(\d+)"', inner["xml"][:inner["xml"].find(">")])
                if before:
                    x2 = _set_cell_geom(x, col=c0 + 1, cs=1, w=neww[c0 + 1])
                    if c0 == 0:   # 첫 열 앞에 넣으면 원래 첫 열 칸은 안쪽 칸 테두리로
                        right = next((q for q in cells if q["col"] == c0 + 1 and q["cs"] == 1), None)
                        rbf = right and re.search(r'borderFillIDRef="(\d+)"', right["xml"][:right["xml"].find(">")])
                        if rbf:
                            x2 = re.sub(r'borderFillIDRef="\d+"', f'borderFillIDRef="{rbf.group(1)}"', x2, count=1)
                    pieces.append(dup + x2)
                else:
                    if c0 + 1 == len(widths) and ibf:   # 마지막 열 뒤에 넣으면 원래 마지막 열 칸은 안쪽 칸 테두리로
                        x2 = re.sub(r'borderFillIDRef="\d+"', f'borderFillIDRef="{ibf.group(1)}"', x2, count=1)
                    pieces.append(x2 + dup)
                continue
            pieces.append(x2)
        pieces.append(r[last:])
        out_rows.append("".join(pieces))
    head, tail = tbl[:rows[0][0]], tbl[rows[-1][1]:]
    head = re.sub(r'colCnt="\d+"', f'colCnt="{len(neww)}"', head, count=1)
    head = re.sub(r"<hp:cellzoneList>.*?</hp:cellzoneList>", "", head, flags=re.S)
    data[p["sec"]] = (t[:ts] + head + "".join(out_rows) + tail + t[te:]).encode("utf-8")
    strip_lineseg(data)
    hx.save(path, infos, data)
    return {"ok": True, "cols": len(neww),
            "note": ("열을 지웠습니다." if op == "delete" else "빈 열을 넣었습니다. paras로 새 pid를 확인해 set으로 채우세요.")
            + " 합친 칸은 그대로 두고 넓이만 맞췄습니다. 표 전체 너비는 같습니다."}


ALIGN = {"LEFT": "왼쪽", "RIGHT": "오른쪽", "CENTER": "가운데", "JUSTIFY": "양쪽", "DISTRIBUTE": "배분", "DISTRIBUTE_SPACE": "나눔"}


def cell_positions(data, paras):
    """표 칸 문단의 위치: {pid: "표3 2행 1열"} (표 번호는 문서 순서, 행·열은 1부터)."""
    out, tbl_no = {}, {}
    for p in paras:
        if not p["table"]:
            continue
        t = data[p["sec"]].decode("utf-8")
        tb = hx.element_span(t, p["start"] + 3, "tbl")
        tc = hx.element_span(t, p["start"] + 3, "tc")
        if not tb or not tc:
            continue
        key = (p["sec"], tb[0])
        tbl_no.setdefault(key, len(tbl_no) + 1)
        tail = t[tc[0]:tc[1]]
        tail = tail[tail.rfind("</hp:subList>"):]
        m = re.search(r'colAddr="(\d+)" rowAddr="(\d+)"', tail)
        if m:
            out[p["pid"]] = f"표{tbl_no[key]} {int(m.group(2)) + 1}행 {int(m.group(1)) + 1}열"
    return out


def para_looks(data, paras):
    """문단마다 '가운데·휴먼명조 14pt·굵게' 같은 모양 요약. 빈 문단의 역할(간격 줄인지 본문 줄인지)을 가리는 데 쓴다."""
    h = data["Contents/header.xml"].decode("utf-8")
    fonts = {}
    m = re.search(r'<hh:fontface lang="HANGUL".*?</hh:fontface>', h, re.S)
    if m:
        fonts = dict(re.findall(r'<hh:font id="(\d+)" face="([^"]+)"', m.group()))
    out = {}
    for p in paras:
        seg = data[p["sec"]].decode("utf-8")[p["start"]:p["end"]]
        pp = re.search(r'paraPrIDRef="(\d+)"', seg)
        cp = re.search(r'charPrIDRef="(\d+)"', seg)
        bits = []
        if pp:
            a = re.search(r'<hh:paraPr id="%s"[ >].*?<hh:align horizontal="(\w+)"' % pp.group(1), h, re.S)
            ls = re.search(r'<hh:paraPr id="%s"[ >].*?<hh:lineSpacing type="PERCENT" value="(\d+)"' % pp.group(1), h, re.S)
            if a:
                bits.append(ALIGN.get(a.group(1), a.group(1)))
            if ls:
                bits.append(f"줄간격 {ls.group(1)}%")
        if cp:
            c = re.search(r'<hh:charPr id="%s" height="(\d+)".*?</hh:charPr>' % cp.group(1), h, re.S)
            if c:
                f = re.search(r'<hh:fontRef hangul="(\d+)"', c.group())
                bits.append(f'{fonts.get(f.group(1), "") if f else ""} {int(c.group(1)) / 100:g}pt'.strip())
                if "<hh:bold" in c.group():
                    bits.append("굵게")
        out[p["pid"]] = "·".join(bits)
    return out


# ================================================================ 그리기 + 짝짓기
def kordoc_cmd():
    exe = shutil.which("kordoc")
    if exe:
        return [exe]
    npx = shutil.which("npx")
    return [npx, "-y", "kordoc@4.7.2"] if npx else None


def render(path):
    """작업본을 SVG로 그린다(조판 캐시를 지운 사본으로). (svg 문자열, 쪽 수)"""
    infos, data = hx.load(path)
    strip_lineseg(data)
    tmpdir = tempfile.mkdtemp(prefix="gongmun-render-")
    tmp = os.path.join(tmpdir, "r.hwpx")
    hx.save(tmp, infos, data)
    cmd = kordoc_cmd()
    if not cmd:
        raise RuntimeError("kordoc을 찾을 수 없습니다(Node.js 필요)")
    out = os.path.join(tmpdir, "r.svg")
    r = subprocess.run(cmd + ["render", tmp, "-o", out, "--silent"], capture_output=True, text=True, encoding="utf-8")
    if not os.path.exists(out):
        raise RuntimeError("그리기 실패: " + (r.stderr or r.stdout)[-300:])
    svg = open(out, encoding="utf-8").read()
    shutil.rmtree(tmpdir, ignore_errors=True)
    pages = len(re.findall(r'<g data-page="', svg))
    return svg, pages


NORM = re.compile(r"\s+")


def link(svg, paras):
    """SVG의 줄(<text>)을 문단과 짝지어 data-pid를 붙인다. 줄은 문서 순서로 나온다고 본다."""
    cand = [(p["pid"], KEYCLEAN.sub("", p["text"])) for p in paras if KEYCLEAN.sub("", p["text"])]
    i, used = 0, {}
    page = 0
    pieces, last = [], 0
    line_page = {}
    for m in re.finditer(r'<g data-page="(\d+)"|<text ([^>]*)>([^<]*)</text>', svg):
        if m.group(1):
            page = int(m.group(1))
            continue
        raw = _unesc(m.group(3))
        key = NORM.sub("", raw)
        pid = None
        if key:
            # 현재 문단의 남은 글이 이 줄로 시작하면 이어서, 아니면 앞으로 몇 문단 찾아 본다
            for j in range(i, min(i + 12, len(cand))):
                ppid, ptext = cand[j]
                rest = ptext[used.get(ppid, 0):]
                if rest.startswith(key) or (len(key) > 3 and key in rest[:len(key) + 6]):
                    pid = ppid
                    used[ppid] = used.get(ppid, 0) + (rest.find(key) + len(key))
                    if used[ppid] >= len(ptext):
                        i = j + 1
                    else:
                        i = j
                    break
        if pid:
            line_page.setdefault(pid, page)
            pieces.append(svg[last:m.start()])
            pieces.append(f'<text data-pid="{pid}" {m.group(2)}>{m.group(3)}</text>')
            last = m.end()
    pieces.append(svg[last:])
    out = "".join(pieces)
    out = re.sub(r'<svg ([^>]*?)width="[^"]+" height="[^"]+"', r'<svg \1', out, count=1)
    return out, line_page


KEYCLEAN = re.compile(r"[\s-]+")   # 공백과 사용자 정의 글자(번호 상자 등)는 줄 맞추기에서 뺀다
BULLET = re.compile(r"^[\-–·•Ÿ•]+")


def link_lines(texts, paras):
    """줄 글자 목록 → 각 줄의 pid(없으면 None). 문서 순서로 맞춰 가고, 안 맞으면 전체에서 찾는다."""
    cand = [(p["pid"], NORM.sub("", p["text"])) for p in paras if NORM.sub("", p["text"])]
    i, used, out = 0, {}, []
    for raw in texts:
        key = KEYCLEAN.sub("", raw)
        pid = None
        for k in (key, BULLET.sub("", key), key[1:] if len(key) > 3 else ""):   # 자동 글머리(-, Ÿ)·번호 글자는 문단 글에 없을 수 있다
            if not k or pid:
                continue
            for j in range(i, min(i + 15, len(cand))):
                ppid, pt = cand[j]
                rest = pt[used.get(ppid, 0):]
                # 「○ ○」처럼 빈칸 표시만 있는 짧은 줄은 문단 글 전체와 같을 때만 짝짓는다
                # (붙임 서식의 「○○」 칸이 본문 끝 「○○중학교장」에 붙어 본문 쪽수를 1쪽 더 세던 문제)
                if not k.strip("○◯") and rest != k:
                    continue
                if rest.startswith(k):
                    pid = ppid
                    used[ppid] = used.get(ppid, 0) + len(k)
                    i = j + 1 if used[ppid] >= len(pt) else j
                    break
            if not pid and len(k) >= 2:
                hit = [ppid for ppid, pt in cand if k in pt]
                if len(hit) == 1:
                    pid = hit[0]
        out.append(pid)
    return out


def hangul_available():
    if os.name != "nt":
        return False
    try:
        import win32com.client  # noqa: F401
        try:
            import pymupdf as fitz  # 새 이름(옛 fitz는 경고 뒤 사라질 예정)
        except ImportError:
            import fitz  # noqa: F401
        return True
    except ImportError:
        return False


class _HangulSession:
    """한글 프로그램 하나를 켜 둔 채 이 파이썬 프로세스가 끝날 때까지 다시 쓴다.

    한글은 자동화로 파일을 열 때 「접근 허용」 창을 띄울 수 있고, 그 허용은 켜져 있는 한글 하나에만 남는다.
    쪽 그림을 그릴 때마다 한글을 새로 켜면(쪽 다듬기 한 번에 10~20번) 그때마다 창이 다시 뜬다.
    그래서 한글을 다루는 일은 모두 전용 스레드 하나(COM 개체는 만든 스레드에서만 쓸 수 있다)에 맡긴다.
    검토 화면(serve)은 요청마다 다른 스레드에서 부르지만 실제 한글 호출은 이 스레드에서만 한다."""

    def __init__(self):
        import queue
        import threading
        self.jobs = queue.Queue()
        self.thread = None
        self.guard = threading.Lock()

    def _start(self, hwp_factory):
        hwp = hwp_factory()
        try:
            hwp.XHwpWindows.Item(0).Visible = False
        except Exception:
            pass
        try:   # 사용자가 한컴 공식 보안 모듈을 직접 등록해 두었으면 그것을 쓴다(없으면 아무 일도 하지 않음)
            hwp.RegisterModule("FilePathCheckDLL", "FilePathCheckerModule")
        except Exception:
            pass
        return hwp

    def _loop(self):
        import pythoncom
        import win32com.client
        import win32com.client.dynamic
        pythoncom.CoInitialize()
        hwp = None
        try:
            while True:
                job = self.jobs.get()
                if job is None:
                    break
                fn, box, done = job
                for _ in range(2):   # 한글이 꺼졌거나 멈췄으면 새로 켜서 한 번 더
                    try:
                        if hwp is None:
                            hwp = self._start(lambda: win32com.client.dynamic.Dispatch("HWPFrame.HwpObject"))   # gen_py 캐시를 거치지 않게
                        box.pop("err", None)
                        box["ok"] = fn(hwp)
                        break
                    except Exception as e:  # noqa: BLE001
                        box["err"] = e
                        try:
                            hwp.Quit()
                        except Exception:
                            pass
                        hwp = None
                done.set()
        finally:
            if hwp is not None:
                try:
                    hwp.Quit()
                except Exception:
                    pass
            pythoncom.CoUninitialize()

    def run(self, fn, timeout=600):
        import threading
        with self.guard:
            if self.thread is None or not self.thread.is_alive():
                self.thread = threading.Thread(target=self._loop, name="hangul", daemon=True)
                self.thread.start()
        box, done = {}, threading.Event()
        self.jobs.put((fn, box, done))
        if not done.wait(timeout):
            raise RuntimeError("한글이 응답하지 않습니다. 한글의 「접근 허용」 창이 떠 있으면 허용을 눌러 주세요.")
        if "ok" in box:
            return box["ok"]
        raise box["err"]

    def close(self):
        if self.thread is not None and self.thread.is_alive():
            self.jobs.put(None)
            self.thread.join(15)


HANGUL = _HangulSession()
import atexit  # noqa: E402
atexit.register(HANGUL.close)


def render_hangul(path, images=True):
    """한글로 PDF를 만들어 쪽 그림 + 줄 위치를 얻는다(실제 한글 조판 그대로).
    한글은 프로세스마다 하나만 켜 두고 다시 쓴다(HANGUL)."""
    import base64
    try:
        import pymupdf as fitz  # 새 이름(옛 fitz는 경고 뒤 사라질 예정)
    except ImportError:
        import fitz
    tmpdir = tempfile.mkdtemp(prefix="gongmun-hwp-")
    pdf = os.path.join(tmpdir, "r.pdf")
    src = os.path.abspath(path)

    def job(hwp):
        if not hwp.Open(src, "HWPX", "forceopen:true"):
            raise RuntimeError("한글이 작업본을 열지 못함")
        try:
            n = int(hwp.PageCount)
        except Exception:
            n = 0
        try:
            hwp.SaveAs(pdf, "PDF", "")
        finally:
            hwp.Clear(1)   # 문서를 닫아야 다음에 같은 파일을 고쳐 쓸 수 있다
        return n

    real_pages = HANGUL.run(job)
    doc = fitz.open(pdf)
    pages = []
    # 모아찍기: 한글 쪽수가 PDF 장 수보다 많으면 한 장을 가로로 나눠 쪽마다 따로 본다
    nup = 1
    if real_pages and len(doc) and real_pages > len(doc):
        nup = max(1, min(4, round(real_pages / len(doc))))
    for pg in doc:
        W, H = pg.rect.width, pg.rect.height
        raw = []
        for b in pg.get_text("dict")["blocks"]:
            for l in b.get("lines", []):
                tx = "".join(s["text"] for s in l["spans"])
                if tx.strip():
                    raw.append((l["bbox"], tx))
        n_here = nup if W > H else 1
        for k in range(n_here):
            x_lo, x_hi = W * k / n_here, W * (k + 1) / n_here
            if len(pages) >= (real_pages or 10 ** 6):
                break
            clip = fitz.Rect(x_lo, 0, x_hi, H)
            w, h = x_hi - x_lo, H
            png = pg.get_pixmap(dpi=144, clip=clip).tobytes("png") if images else b""   # 쪽 맞춤(fit)은 줄 위치만 쓴다
            lines = []
            for (x0, y0, x1, y1), tx in raw:
                cx = (x0 + x1) / 2
                if x_lo <= cx < x_hi:
                    lines.append({"x": (x0 - x_lo) / w, "y": y0 / h, "w": (x1 - x0) / w, "h": (y1 - y0) / h, "text": tx})
            lines.sort(key=lambda l: (round(l["y"], 3), l["x"]))
            pages.append({"ratio": h / w, "img": "data:image/png;base64," + base64.b64encode(png).decode(), "lines": lines})
    doc.close()
    shutil.rmtree(tmpdir, ignore_errors=True)
    return pages


def attach_pids(pages, paras):
    texts = [l["text"] for p in pages for l in p["lines"]]
    pids = iter(link_lines(texts, paras))
    line_page = {}
    for n, p in enumerate(pages, 1):
        for l in p["lines"]:
            l["pid"] = next(pids)
            if l["pid"]:
                line_page.setdefault(l["pid"], n)
    return line_page


SENT_END = ("함", "음", "임", "됨", "다", ".")


HEAD_FONTS = ("헤드라인", "견고딕", "울릉도", "중고딕", "태고딕", "그래픽", "견명조")


def _pt(look):
    m = re.search(r"([\d.]+)pt", look or "")
    return float(m.group(1)) if m else 0.0


def heading_like(text, look="", box=False, body_pt=0.0):
    if re.search(r"[:：]\s*\S", text.strip()):   # 「주    관: ○○중학교」처럼 꼬리표: 값 줄은 목록 항목
        return False
    """쪽 끝에 홀로 남으면 안 되는 제목 줄인가.
    □·■·①·1.·가.·Ⅰ로 시작하는 짧은 줄, 제목 상자, 꼬리표만 있는 글머리 줄(「ㅇ (연수 일정)」)은 제목.
    내용이 붙은 글머리 줄(「ㅇ (예산 과목) 교원 연수비」, 「◦ 희망 교사 …」)과 문장(…함.)은 제목이 아니다."""
    t = text.strip()
    if t and "" <= t[0] <= "":   # 사용자 정의 글자(번호 상자 등)로 시작하면 번호 제목처럼 본다
        return len(t) <= 25 and not t.endswith(SENT_END)
    if not t or len(t) > 40:
        return False
    if box:
        return True
    if re.match(r"[□■❏▣◆◇▶▷►]", t):
        return True
    if re.match(r"([①-⑳]|\d{1,2}\.\s|\d{1,2}\)|[가-하]\.\s|[ⅠⅡⅢⅣⅤⅥⅦⅧⅨⅩ])", t):
        return len(t) <= 25 and not t.endswith(SENT_END)
    m = re.match(r"[◦❍○●•·▪\-–※ㅇoO>]\s*", t)
    if m:
        rest = t[m.end():].strip()
        if t.startswith("※"):
            return False
        if re.fullmatch(r"[\(<\[]?[^()<>\[\]]{1,14}[\)>\]]", rest):
            return True                      # 꼬리표만: (연수 일정), <운영 방법>
        return "굵게" in look and len(rest) <= 15 and not rest.endswith(SENT_END)
    # 글머리 글자가 없는 줄(그림 글머리 항목 포함): 굵거나 본문보다 크거나 제목 글꼴일 때만 제목
    if t.endswith(SENT_END) or len(t) > 30:
        return False
    big = body_pt and _pt(look) >= body_pt + 1
    return "굵게" in look or bool(big) or any(f in (look or "") for f in HEAD_FONTS)


def analyze(pages, paras, looks=None):
    """조판 결과 점검: 줄 끝에서 낱말이 잘린 곳, 쪽 끝에 홀로 남은 제목."""
    text = {p["pid"]: p for p in paras}
    from collections import Counter
    pts = Counter(_pt((looks or {}).get(p["pid"], "")) for p in paras if not p["table"] and NORM.sub("", p["text"]))
    pts.pop(0.0, None)
    body_pt = pts.most_common(1)[0][0] if pts else 0.0
    flat = [(n, l) for n, p in enumerate(pages, 1) for l in p["lines"] if l.get("pid")]
    splits = []
    for (n1, a), (n2, b) in zip(flat, flat[1:]):
        if a["pid"] != b["pid"] or a["text"].endswith(" ") or b["text"].startswith(" "):
            continue
        A, B = a["text"].rstrip(), b["text"].lstrip()
        if A and B and re.match(r"[가-힣]", A[-1]) and re.match(r"[가-힣]", B[0]):
            splits.append({"pid": a["pid"], "at": A[-6:] + "/" + B[:5], "table": bool(text.get(a["pid"], {}).get("table"))})
    orphans = []
    for n, p in enumerate(pages[:-1], 1):
        ls = [l for l in p["lines"] if l.get("pid")]
        if not ls:
            continue
        last = ls[-1]
        nxt = next((l for l in pages[n]["lines"] if l.get("pid")), None)
        para = text.get(last["pid"])
        nxt_para = text.get(nxt["pid"]) if nxt else None
        if nxt_para and nxt_para.get("pb"):
            continue
        if n == 1 and len(ls) <= 8:
            continue   # 줄이 적은 1쪽(표지)의 끝 줄(부서명 등)은 제목으로 보지 않는다
        intro = bool(para and nxt_para and nxt_para.get("table") and not nxt_para.get("box") and not para["table"]
                     and len(para["text"].strip()) <= 20 and not para["text"].strip().endswith(SENT_END)
                     and not re.search(r"[:：]\s*\S", para["text"]))
        is_head = not para or intro or heading_like(para["text"], (looks or {}).get(last["pid"], ""), para.get("box"), body_pt)
        if is_head and (para and (not para["table"] or para.get("box")) and len(para["text"].strip()) <= 40 and last["y"] + last["h"] > 0.72
                and sum(1 for l in ls if l["pid"] == last["pid"]) == 1 and nxt and nxt["pid"] != last["pid"]):
            orphans.append({"pid": last["pid"], "page": n, "text": para["text"].strip()[:30]})
            continue
        # 장 제목 + 짧은 설명 몇 줄만 쪽 끝에 남고 그 장의 표는 다음 쪽 첫머리로 넘어간 경우: 제목부터 다음 쪽으로
        if nxt_para and nxt_para.get("table") and not nxt_para.get("box"):
            tail_pids = []
            for l in reversed(ls):
                if l["pid"] not in tail_pids:
                    tail_pids.append(l["pid"])
                if len(tail_pids) > 4:
                    break
            tail_pids = tail_pids[:4]
            for k, pid_ in enumerate(tail_pids[1:], 1):   # 마지막 줄이 아닌, 그 위 1~3문단 중 제목
                hp = text.get(pid_)
                if not hp or (hp["table"] and not hp.get("box")):
                    break
                if heading_like(hp["text"], (looks or {}).get(pid_, ""), hp.get("box"), body_pt):
                    first_line = next(l for l in ls if l["pid"] == pid_)
                    between = [text.get(q) for q in tail_pids[:k]]
                    if first_line["y"] > 0.55 and all(b and not b["table"] for b in between) \
                            and sum(1 for l in ls if l["pid"] in tail_pids[:k]) <= 4:
                        orphans.append({"pid": pid_, "page": n, "text": hp["text"].strip()[:30], "kind": "section_before_table"})
                    break
    return splits, orphans


RHWP_VER = "0.9.1"
RHWP_HOME = os.path.join(os.environ.get("LOCALAPPDATA") or os.path.expanduser("~/.cache"), "5e-gongmun")


def rhwp_ready(install=True):
    """rhwp(@rhwp/core)가 깔려 있는지. 없으면 처음 한 번 사용자 캐시 폴더에 깐다(약 33MB, 인터넷 필요)."""
    node = shutil.which("node")
    if not node:
        return None
    if os.path.exists(os.path.join(RHWP_HOME, "node_modules", "@rhwp", "core", "rhwp_bg.wasm")):
        return node
    npm = shutil.which("npm")
    if not (install and npm):
        return None
    os.makedirs(RHWP_HOME, exist_ok=True)
    subprocess.run([npm, "install", "--prefix", RHWP_HOME, "--no-audit", "--no-fund", "--silent", f"@rhwp/core@{RHWP_VER}"],
                   capture_output=True, text=True, timeout=300)
    return node if os.path.exists(os.path.join(RHWP_HOME, "node_modules", "@rhwp", "core", "rhwp_bg.wasm")) else None


def render_rhwp(path):
    """한글이 없는 PC에서 rhwp로 쪽 그림 + 줄 위치(한글 조판 결과와 같은 꼴)."""
    import base64
    node = rhwp_ready()
    if not node:
        raise RuntimeError("rhwp를 쓸 수 없습니다(Node.js·npm 필요)")
    infos, data = hx.load(path)
    strip_lineseg(data)   # 옛 줄 배치 캐시를 지워 지금 글로 다시 배치하게
    # 쪽 전체를 덮는 큰 표의 높이 고정 칸(기본 가정통신문 본문 칸): rhwp는 한글보다 조금 높게 잡아 끝 행(날짜·○○중학교장)을
    # 그리지 않거나 다음 쪽으로 민다. 그림용 사본에서만 그 칸을 3% 낮춰 한글 조판에 맞춘다(파일은 그대로).
    for n in hx.sections(data):
        t = data[n].decode("utf-8")
        hs = [int(h) for h in re.findall(r'<hp:cellSz width="\d+" height="(\d+)"/>', t)]
        if hs and max(hs) > 40000:
            mx = max(hs)
            t = t.replace(f'height="{mx}"/>', f'height="{int(mx * 0.97)}"/>')
            data[n] = t.encode("utf-8")
    tmpdir = tempfile.mkdtemp(prefix="gongmun-rhwp-")
    tmp = os.path.join(tmpdir, "r.hwpx")
    hx.save(tmp, infos, data)
    script = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(HERE))), "bin", "rhwp-render.mjs")
    r = subprocess.run([node, script, tmp, RHWP_HOME], capture_output=True, text=True, encoding="utf-8", timeout=180)
    shutil.rmtree(tmpdir, ignore_errors=True)
    if r.returncode != 0 or not r.stdout.strip():
        raise RuntimeError("rhwp 그리기 실패: " + (r.stderr or "")[-300:])
    out = []
    for p in json.loads(r.stdout)["pages"]:
        out.append({"ratio": p["h"] / p["w"], "img": "data:image/svg+xml;base64," + base64.b64encode(p["svg"].encode("utf-8")).decode(),
                    "lines": p["lines"]})
    return out


HIDE_HEADER = ('<hp:ctrl><hp:pageHiding hideHeader="1" hideFooter="0" hideMasterPage="0" hideBorder="0" '
               'hideFill="0" hidePageNum="0"/></hp:ctrl>')


def hide_header_on_attachments(path):
    """양식 머리말(학교 로고·교육 목표 그림 등)이 뒤쪽 [붙임 n] 서식 쪽에도 반복되던 것을, 붙임 제목이 있는 쪽에서만 감춘다
    (한글의 「현재 쪽만 감추기」). 머리말이 없는 문서는 그대로."""
    infos, data, paras = model(path)
    done = []
    for n in hx.sections(data):
        t = data[n].decode("utf-8")
        if "<hp:header" not in t:
            continue
        tops = {}
        for p in paras:
            if p["sec"] == n and re.match(r"\s*\[\s*붙임\s*\d+\s*\]", p["text"]):
                top = next((q for q in paras if q["pid"] == p["outer"]), p)
                tops[top["start"]] = (top, p["text"].strip()[:30])
        for st, (top, txt) in sorted(tops.items(), reverse=True):
            seg = t[top["start"]:top["end"]]
            m = re.search(r"<hp:run\b[^>]*>", seg)
            if not m or 'hideHeader="1"' in seg[:m.end() + len(HIDE_HEADER) + 50]:
                continue
            k = top["start"] + m.end()
            t = t[:k] + HIDE_HEADER + t[k:]
            done.append(txt)
        data[n] = t.encode("utf-8")
    if done:
        hx.save(path, infos, data)
    return done


def _arrange_base(path):
    return os.path.join(os.path.dirname(os.path.abspath(path)), ".기록", "arrange-base.hwpx")


def cmd_arrange_full(path, spec, fresh=False):
    """arrange + 뒷일 한 번에: 처음 부를 때 양식 사본을 .기록에 저절로 남기고(--fresh면 그 사본에서 다시 짬),
    붙임 쪽 머리말 감추기, "suggest": true 블록 제안 표시, 새 pid 목록·rhwp 쪽수까지."""
    import blocks
    base = _arrange_base(path)
    if fresh and os.path.exists(base):
        shutil.copyfile(base, path)
    elif not os.path.exists(base):
        os.makedirs(os.path.dirname(base), exist_ok=True)
        shutil.copyfile(path, base)
    res = blocks.cmd_arrange(path, spec)
    if not res.get("ok"):
        return res
    res["header_hidden_on"] = list(reversed(hide_header_on_attachments(path)))
    # texts로 새 글을 넣은 문단에 양식의 옛 하이퍼링크(보라 밑줄)가 남던 것: set과 같게 링크를 걷는다
    given = {NORM.sub("", ln) for e in spec.get("blocks", []) if isinstance(e, dict)
             for t in ([e.get("text")] if e.get("text") else []) + list((e.get("texts") or {}).values())
             for ln in str(t).split("\n") if NORM.sub("", ln)}
    _, d_, ps0 = model(path)
    linked = {p["pid"]: p["text"] for p in ps0 if NORM.sub("", p["text"]) in given
              and 'type="HYPERLINK"' in d_[p["sec"]].decode("utf-8")[p["start"]:p["end"]]}
    if linked:
        set_texts(path, linked)
    res["links_removed"] = len(linked)
    infos_, data_, ps_ = model(path)
    sg = [t for e in spec.get("blocks", []) if isinstance(e, dict) and e.get("suggest")
          for t in ([e.get("text")] if e.get("text") else []) + list((e.get("texts") or {}).values())]
    sg = [ln for t in sg for ln in str(t).split("\n") if NORM.sub("", ln)]
    if sg:   # 보강 블록에 "suggest": true면 따로 suggest를 부르지 않아도 노란 제안 표시
        have = {NORM.sub("", p["text"]): p["text"] for p in ps_}
        cur = load_suggestions(path)
        cur += [have[NORM.sub("", t)] for t in sg if NORM.sub("", t) in have and have[NORM.sub("", t)] not in cur]
        os.makedirs(os.path.dirname(_sugg_path(path)), exist_ok=True)
        json.dump(cur, open(_sugg_path(path), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        res["suggested"] = len(cur)
    res["paras"] = short_paras(ps_, data_)
    res["layout"] = quick_pages(path, ps_)
    res["note"] = ("뼈대를 새로 짰습니다. 아래 paras가 새 pid입니다(따로 paras를 부르지 않아도 됨). layout.body_pages로 넘침을 보고, "
                   "넘치면 layout.last_page_starts(본문 끝쪽에 밀려난 문단)를 보고 보강 블록을 줄여 `arrange --fresh`로 다시 짭니다.")
    return res


def cut_tail(paras, line_page):
    """본문 끝(첫 [붙임] 앞) 문단 가운데 쪽 그림에 한 줄도 안 나온 것. 높이가 고정된 큰 표(기본 가정통신문)에서
    내용이 넘치면 rhwp가 끝 행(날짜·○○중학교장)을 그리지 않고 쪽수는 그대로 1쪽으로 센다 — 이것을 넘침으로 본다."""
    import checks as _ck
    st = _ck.attach_start(paras)
    body = [p for p in paras if NORM.sub("", p["text"])]
    if st:
        order = {p["pid"]: i for i, p in enumerate(paras)}
        body = [p for p in body if order[p["pid"]] < order[st]]
    last = max((i for i, p in enumerate(body) if p["pid"] in line_page), default=-1)
    return [[p["pid"], p["text"].strip()[:30]] for p in body[last + 1:]] if last >= 0 else []


def quick_pages(path, paras=None):
    """rhwp로 쪽수만 빨리(0.5초 안팎). 초안을 짜면서 넘치는지 바로 보려고 arrange·set 결과에 붙인다."""
    try:
        if paras is None:
            paras = model(path)[2]
        pages = render_rhwp(path)
        lp = attach_pids(pages, paras)
        import checks as _ck
        try:
            body = _ck.body_page_count(len(pages), paras, lp)
        except Exception:  # noqa: BLE001
            body = len(pages)
        fill = round(max([l["y"] + l["h"] for l in pages[body - 1]["lines"] if l["y"] < 0.93] or [0]), 2) if body else 0
        out = {"pages": len(pages), "body_pages": body, "last_body_fill": fill, "engine": "rhwp"}
        ct = cut_tail(paras, lp)
        out["cut_tail"] = ct
        if ct:
            out["cut_note"] = "본문 끝 줄이 쪽 그림에 안 나옵니다(고정 높이 칸이 넘쳤을 수 있음). 확정 때 fit이 줄간격으로 맞추니 내용을 지우지 말고 그대로 둡니다."
        if body >= 2:   # 넘칠 때 무엇을 줄일지 고르기 쉽게: 본문 끝쪽에 있는 문단 글 앞부분
            txt = {p["pid"]: p["text"] for p in paras}
            seen_ = []
            for l in pages[body - 1]["lines"]:
                if l.get("pid") and l["pid"] not in seen_:
                    seen_.append(l["pid"])
            out["last_page_starts"] = [[k, txt.get(k, "")[:30]] for k in seen_[:8]]
        return out
    except Exception as e:  # noqa: BLE001
        return {"error": str(e)[:120]}


def short_paras(paras, data=None):
    """빈 문단을 뺀 [pid, 글(, 표 칸 위치)] 목록(arrange·set 뒤 paras를 따로 부르지 않아도 되게)."""
    where = cell_positions(data, paras) if data is not None else {}
    out = []
    for p in paras:
        if NORM.sub("", p["text"]):
            out.append([p["pid"], p["text"][:80]] + ([where[p["pid"]]] if p["pid"] in where else []))
        elif data is not None and "<hp:tbl" in data[p["sec"]].decode("utf-8")[p["start"]:p["end"]]:
            out.append([p["pid"], "(표를 품은 문단 — 지우면 표째 지워짐)"] + ([where[p["pid"]]] if p["pid"] in where else []))
    return out


def resolve_text_keys(paras, changes):
    """set의 열쇠가 pid가 아니라 글 조각이면 그 글이 든 문단 하나를 찾는다(여럿이거나 없으면 그대로 남겨 missing으로)."""
    out, amb = {}, []
    for k, v in changes.items():
        if re.fullmatch(r"p\d+", k):
            out[k] = v
            continue
        hit = [p["pid"] for p in paras if k in p["text"]] or [p["pid"] for p in paras if NORM.sub("", k) and NORM.sub("", k) in NORM.sub("", p["text"])]
        if len(hit) == 1:
            out[hit[0]] = v
        else:
            amb.append({"key": k, "found": hit[:5]})
    return out, amb


def build_view(path, paras, exact=False):
    """화면용 쪽 데이터. 검토 중에는 rhwp(2초 안팎, 한글을 켜지 않아 「접근 허용」 창도 안 뜸)로 그리고,
    exact=True(「한글로 정확히 보기」)이거나 rhwp를 못 쓸 때만 한글 조판. 둘 다 안 되면 kordoc(근사)."""
    if not exact:
        try:
            pages = render_rhwp(path)
            line_page = attach_pids(pages, paras)
            return {"kind": "rhwp", "pages": pages}, line_page
        except Exception as e:  # noqa: BLE001
            sys.stderr.write(f"rhwp 그리기 실패, 다른 방법으로 그립니다: {e}\n")
    if hangul_available():
        try:
            pages = render_hangul(path)
            line_page = attach_pids(pages, paras)
            return {"kind": "hangul", "pages": pages}, line_page
        except Exception as e:  # 한글 자동화 실패 시 rhwp·kordoc으로
            sys.stderr.write(f"한글 그리기 실패, 다른 방법으로 그립니다: {e}\n")
    try:
        pages = render_rhwp(path)
        line_page = attach_pids(pages, paras)
        return {"kind": "rhwp", "pages": pages}, line_page
    except Exception as e:  # noqa: BLE001
        sys.stderr.write(f"rhwp 그리기 실패, kordoc으로 그립니다: {e}\n")
    svg, _ = render(path)
    svg, line_page = link(svg, paras)
    return {"kind": "kordoc", "svg": svg}, line_page


# ================================================================ 자동 줄 다듬기
FIT_MAX = 10          # 자간은 최대 -10%까지
SHORT_TAIL = 0.14     # 마지막 줄이 줄 너비의 14% 이하면(한두 낱말) 당긴다
BODY_MIN = 1150       # 글자 비율을 줄여도 본문은 11.5pt 아래로 내리지 않는다
# 한글 HWPX 실측: breakNonLatinWord="BREAK_WORD"가 '어절' 단위(낱말을 자르지 않음),
# "KEEP_WORD"가 '글자' 단위다(이름과 반대). 그래서 어절 줄나눔은 BREAK_WORD로 맞춘다.
WORD_BREAK = 'breakNonLatinWord="BREAK_WORD"'
BREAK_MODE = {"char": None}   # 명령줄 --break가 있으면 True/False, 없으면 None(문서에 저장된 값을 씀)


def _settings_path(path):
    return os.path.join(os.path.dirname(os.path.abspath(path)), ".기록", "설정.json")


def save_break_mode(path, char):
    """--break 글자/어절을 그 작업본의 설정으로 남긴다. 다음 fit·finalize·serve가 옵션 없이도 같은 값을 쓴다
    (예전에는 명령마다 붙여야 해서, 확정 때 한 번 빠뜨리면 어절 단위로 돌아갔다)."""
    sp = _settings_path(path)
    if not os.path.isdir(os.path.dirname(sp)):
        return
    try:
        cur = json.load(open(sp, encoding="utf-8")) if os.path.exists(sp) else {}
    except (OSError, ValueError):
        cur = {}
    cur["줄 나눔"] = "글자" if char else "어절"
    json.dump(cur, open(sp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def char_break(path=None):
    """본문 줄 나눔을 글자 단위로 둘지. 순서: 명령줄 --break > 작업본 설정(.기록/설정.json) > 환경 변수 GONGMUN_BREAK=글자."""
    if BREAK_MODE["char"] is not None:
        return BREAK_MODE["char"]
    if path:
        try:
            v = json.load(open(_settings_path(path), encoding="utf-8")).get("줄 나눔")
            if v:
                return v == "글자"
        except (OSError, ValueError):
            pass
    return os.environ.get("GONGMUN_BREAK", "").strip().lower() in ("글자", "char")


def _base_path(path):
    return os.path.join(os.path.dirname(os.path.abspath(path)), ".기록", "fit-base.json")


def _restore_base(path):
    """이전 fit이 바꾼 것(줄간격·문단 간격·글자 크기·자간 복제본)을 되돌린다. 처음이면 기준을 기록한다."""
    bp = _base_path(path)
    infos, data = hx.load(path)
    h = data["Contents/header.xml"].decode("utf-8")
    if os.path.exists(bp):
        base = json.load(open(bp, encoding="utf-8"))
        sig = base.get("clone_sig", {})
        for cid, want in sig.items():   # fit이 만든 글자 모양이 그대로 있어야 같은 문서다
            m = re.search(r'<hh:charPr id="%s"[ >].*?</hh:charPr>' % cid, h, re.S)
            if not m or str(hash(re.sub(r'<hh:charPr id="\d+"', "", m.group()))) != want:
                base = None
                break
        if base is None or len(re.findall(r'<hh:paraPr id="', h)) < len(base.get("para", {})):
            os.remove(bp)
    if os.path.exists(bp):
        base = json.load(open(bp, encoding="utf-8"))
        for pid_, vals in base["para"].items():
            m = re.search(r'<hh:paraPr id="%s"[ >].*?</hh:paraPr>' % pid_, h, re.S)
            if not m:
                continue
            seg = m.group()
            it = iter(vals["line"])
            seg = re.sub(r'(<hh:lineSpacing type="PERCENT" value=")\d+"', lambda x: f'{x.group(1)}{next(it, 160)}"', seg)
            it2 = iter(vals["gap"])
            seg = re.sub(r'(<hc:(?:prev|next) value=")\d+"', lambda x: f'{x.group(1)}{next(it2, 0)}"', seg)
            h = h[:m.start()] + seg + h[m.end():]
        if base.get("font_scaled"):
            for cid, ht in base["height"].items():
                h = re.sub(r'(<hh:charPr id="%s" height=")\d+"' % cid, lambda x: f'{x.group(1)}{ht}"', h)
        clones = base.get("clones", {})
        for n in hx.sections(data):
            t = data[n].decode("utf-8")
            t = re.sub(r'charPrIDRef="(\d+)"', lambda x: f'charPrIDRef="{clones.get(x.group(1), x.group(1))}"', t)
            data[n] = t.encode("utf-8")
        for cid in clones:
            h = re.sub(r'<hh:charPr id="%s"[ >].*?</hh:charPr>' % cid, "", h, flags=re.S)
        cnt = len(re.findall(r'<hh:charPr id="', h))
        h = re.sub(r'<hh:charProperties itemCnt="\d+"', f'<hh:charProperties itemCnt="{cnt}"', h, count=1)
        data["Contents/header.xml"] = h.encode("utf-8")
        hx.save(path, infos, data)
        base.update({"clones": {}, "font_scaled": False})
    else:
        base = {"para": {}, "height": {}, "clones": {}, "font_scaled": False}
        for m in re.finditer(r'<hh:paraPr id="(\d+)"[ >].*?</hh:paraPr>', h, re.S):
            seg = m.group()
            base["para"][m.group(1)] = {"line": [int(v) for v in re.findall(r'<hh:lineSpacing type="PERCENT" value="(\d+)"', seg)],
                                       "gap": [int(v) for v in re.findall(r'<hc:(?:prev|next) value="(\d+)"', seg)]}
        base["height"] = {cid: int(ht) for cid, ht in re.findall(r'<hh:charPr id="(\d+)" height="(\d+)"', h)}
    os.makedirs(os.path.dirname(bp), exist_ok=True)
    json.dump(base, open(bp, "w", encoding="utf-8"), ensure_ascii=False)
    return base


def _body_height(h, data):
    """가장 많이 쓰인 글자 모양(본문)의 크기."""
    from collections import Counter
    c = Counter()
    for n in hx.sections(data):
        c.update(re.findall(r'<hp:run charPrIDRef="(\d+)"><hp:t>', data[n].decode("utf-8")))
    if not c:
        return None
    m = re.search(r'<hh:charPr id="%s" height="(\d+)"' % c.most_common(1)[0][0], h)
    return int(m.group(1)) if m else None


def _apply_layout(src, dst, deltas, line_scale=1.0, font_scale=1.0, keep_next=()):
    """원본(src)에서 출발해 어절 줄나눔, 문단별 자간(deltas: {pid: -n}), 줄간격·문단 간격 비율,
    글자 크기 비율, '다음 문단과 함께'(keep_next: paraPr id들)를 적용해 dst로 저장. 자간 복제본 지도(복제→원래)를 돌려준다."""
    infos, data, paras = model(src)
    h = data["Contents/header.xml"].decode("utf-8")
    body_pp = {p["pp"] for p in paras if not p["table"] and p["pp"]}
    cell_pp = set()
    for p in paras:   # 표 칸: 양쪽·배분 정렬이 아니면 어절 줄나눔이어도 띄어쓰기가 벌어지지 않는다
        if p["table"] and p["pp"] and p["pp"] not in body_pp:
            m = re.search(r'<hh:paraPr id="%s"[ >].*?<hh:align horizontal="(\w+)"' % p["pp"], h, re.S)
            if m and m.group(1) not in ("JUSTIFY", "DISTRIBUTE", "DISTRIBUTE_SPACE"):
                cell_pp.add(p["pp"])
    table_pp = {p["pp"] for p in paras if p["table"] and p["pp"]}

    def pp_span(pp):
        return re.search(r'<hh:paraPr id="%s"[ >].*?</hh:paraPr>' % pp, h, re.S)

    def centered(pp):
        m = pp_span(pp)
        m = m and re.search(r'<hh:align horizontal="(\w+)"', m.group())
        return bool(m and m.group(1) == "CENTER")
    for pp in body_pp | cell_pp:   # 표 칸에서만 쓰는 모양은 그대로(좁은 칸에서 어절 줄나눔은 띄어쓰기를 크게 벌린다)
        # 글자 단위는 본문만(이름과 반대로 KEEP_WORD가 글자 단위). 가운데·왼쪽 정렬 표 칸은 어절 단위로 둔다(좁은 칸에서 「가/치」처럼 꺾이지 않게).
        # 본문의 가운데 줄(제목 등)과 표 칸이 같은 문단 모양을 나눠 쓰면 표 칸 쪽을 따른다(가운데 줄은 벌어질 띄어쓰기가 없다)
        want = "KEEP_WORD" if char_break(src) and pp in body_pp and not (pp in table_pp and centered(pp)) else "BREAK_WORD"
        m = pp_span(pp)   # 그 문단 모양 안에서만 바꾼다(밖까지 찾으면 값이 이미 맞을 때 다음 문단 모양이 바뀐다)
        if m:
            h = h[:m.start()] + re.sub(r'breakNonLatinWord="\w+"', f'breakNonLatinWord="{want}"', m.group(), count=1) + h[m.end():]
    if line_scale != 1.0:
        h = re.sub(r'(<hh:lineSpacing type="PERCENT" value=")(\d+)"',
                   lambda m: f'{m.group(1)}{max(100, round(int(m.group(2)) * line_scale))}"', h)
        h = re.sub(r'(<hc:(?:prev|next) value=")(\d+)"', lambda m: f'{m.group(1)}{round(int(m.group(2)) * line_scale)}"', h)
    if font_scale != 1.0:
        h = re.sub(r'(<hh:charPr id="\d+" height=")(\d+)"', lambda m: f'{m.group(1)}{round(int(m.group(2)) * font_scale)}"', h)
    for pp in keep_next:
        h = re.sub(r'(<hh:paraPr id="%s"[ >].*?keepWithNext=")0"' % pp, r'\g<1>1"', h, count=1, flags=re.S)
    made, back, next_id = {}, {}, max(int(x) for x in re.findall(r'<hh:charPr id="(\d+)"', h)) + 1
    new_defs = []

    def clone(base, d):
        nonlocal next_id
        if (base, d) in made:
            return made[(base, d)]
        m = re.search(r'<hh:charPr id="%s"[ >].*?</hh:charPr>' % base, h, re.S)
        if not m:
            return base
        x = re.sub(r'<hh:charPr id="\d+"', f'<hh:charPr id="{next_id}"', m.group(), count=1)
        x = re.sub(r'<hh:spacing ([^/]*)/>', lambda s: "<hh:spacing " + re.sub(
            r'="(-?\d+)"', lambda v: f'="{max(-50, min(50, int(v.group(1)) + d))}"', s.group(1)) + "/>", x, count=1)
        new_defs.append(x)
        made[(base, d)] = str(next_id)
        back[str(next_id)] = base
        next_id += 1
        return made[(base, d)]

    by = {p["pid"]: p for p in paras}
    for n in hx.sections(data):
        t = data[n].decode("utf-8")
        for pid, d in sorted(((k, v) for k, v in deltas.items() if k in by and by[k]["sec"] == n and v),
                             key=lambda kv: -by[kv[0]]["start"]):
            p = by[pid]
            seg = t[p["start"]:p["end"]]
            if "<hp:tbl" in seg or "<hp:p " in seg[5:]:
                continue
            seg = re.sub(r'<hp:run charPrIDRef="(\d+)"', lambda m: f'<hp:run charPrIDRef="{clone(m.group(1), d)}"', seg)
            # 앞 공백(글머리 들여쓰기)은 원래 모양으로 남겨 ◦·❍ 위치가 다른 줄과 같게
            seg = re.sub(r'<hp:run charPrIDRef="(\d+)"><hp:t>([ \u3000]+)([^<]+)</hp:t>',
                         lambda m: (f'<hp:run charPrIDRef="{back.get(m.group(1), m.group(1))}"><hp:t>{m.group(2)}</hp:t></hp:run>'
                                    f'<hp:run charPrIDRef="{m.group(1)}"><hp:t>{m.group(3)}</hp:t>'), seg, count=1)
            t = t[:p["start"]] + seg + t[p["end"]:]
        data[n] = t.encode("utf-8")
    if new_defs:
        h = h.replace("</hh:charProperties>", "".join(new_defs) + "</hh:charProperties>", 1)
        cnt = len(re.findall(r'<hh:charPr id="', h))
        h = re.sub(r'<hh:charProperties itemCnt="\d+"', f'<hh:charProperties itemCnt="{cnt}"', h, count=1)
    data["Contents/header.xml"] = h.encode("utf-8")
    strip_lineseg(data)
    hx.save(dst, infos, data)
    return back


def _measure(path, paras):
    """한글 조판으로(한글이 없으면 rhwp로) 문단별 줄 수·마지막 줄 비율, 쪽 수, 낱말 잘림·홀로 남은 제목을 잰다."""
    global MEASURES
    MEASURES += 1
    pages = render_hangul(path, images=False) if hangul_available() else render_rhwp(path)
    lp_ = attach_pids(pages, paras)
    rows = {}
    for n, p in enumerate(pages):
        for l in p["lines"]:
            if not l.get("pid"):
                continue
            lst = rows.setdefault(l["pid"], [])
            for r in lst:   # 같은 쪽·같은 높이의 조각(탭으로 띄운 「붙임」 등)은 한 줄
                if r[0] == n and abs(r[1] - l["y"]) < l["h"] * 0.5:
                    r[2], r[3] = max(r[2], l["x"] + l["w"]), min(r[3], l["x"])
                    break
            else:
                lst.append([n, l["y"], l["x"] + l["w"], l["x"]])
    per = {pid: [r[2] - r[3] for r in lst] for pid, lst in rows.items()}
    info = {pid: ({"lines": len(ws), "tail": ws[-1] / max(ws[:-1])} if len(ws) >= 2 else {"lines": 1, "tail": 1.0})
            for pid, ws in per.items()}
    _, data, _ = model(path)
    splits, orphans = analyze(pages, paras, para_looks(data, paras))
    # 쪽수 맞추기는 본문에만: 뒤쪽 [붙임 n] 서식 쪽은 세지 않는다(붙임 쪽은 아래가 비는 게 보통이라 채움 검사에서도 뺀다)
    body = len(pages)
    try:
        import checks as _ck
        body = _ck.body_page_count(len(pages), paras, _ck.pages_to_line_page(pages))
    except Exception:  # noqa: BLE001
        pass
    global LAST_FILL, LAST_CUT
    LAST_CUT = cut_tail(paras, lp_)
    if LAST_CUT:   # 끝 줄이 안 그려졌으면(고정 높이 표 넘침) 한 쪽 넘친 것으로 센다
        body += 1
    LAST_FILL = [round(max([l["y"] + l["h"] for l in pg["lines"] if l["y"] < 0.93] or [0]), 2) for pg in pages[:body]]
    return info, body, splits, orphans


LAST_FILL = []
LAST_CUT = []
MEASURES = 0   # fit 한 번에 조판을 몇 번 다시 쟀는지(윈도우 한글 확정 시간 보기용)


def set_page_break(path, pid, on=True):
    """pid가 든 바깥 문단(제목 상자면 상자를 품은 문단)부터 새 쪽에서 시작하게 한다(on=False면 그 쪽 나눔을 없앤다)."""
    infos, data, paras = model(path)
    p = next((x for x in paras if x["pid"] == pid), None)
    if not p:
        return None
    o = next(x for x in paras if x["pid"] == p["outer"])
    t = data[o["sec"]].decode("utf-8")
    head_end = t.find(">", o["start"])
    head = t[o["start"]:head_end]
    want = "1" if on else "0"
    head = re.sub(r'pageBreak="\d"', f'pageBreak="{want}"', head) if 'pageBreak="' in head else head + f' pageBreak="{want}"'
    data[o["sec"]] = (t[:o["start"]] + head + t[head_end:]).encode("utf-8")
    strip_lineseg(data)
    hx.save(path, infos, data)
    return o["pid"]


def set_valign(path, pid, where):
    """pid가 든 표 칸의 글 세로 정렬(top·center·bottom). 행 높이가 고정된 양식 칸에 글이 적어 위아래가 빌 때 위로 붙인다."""
    va = {"top": "TOP", "위": "TOP", "center": "CENTER", "가운데": "CENTER", "bottom": "BOTTOM", "아래": "BOTTOM"}.get(where.lower())
    if not va:
        return None
    infos, data, paras = model(path)
    p = next((x for x in paras if x["pid"] == pid), None)
    if not p:
        return None
    t = data[p["sec"]].decode("utf-8")
    tc = t.rfind("<hp:tc ", 0, p["start"])
    if tc < 0 or t.rfind("</hp:tc>", 0, p["start"]) > tc:
        return None
    sl = t.find("<hp:subList", tc)
    sl_end = t.find(">", sl)
    head = t[sl:sl_end]
    head = re.sub(r'vertAlign="\w+"', f'vertAlign="{va}"', head) if "vertAlign=" in head else head + f' vertAlign="{va}"'
    data[p["sec"]] = (t[:sl] + head + t[sl_end:]).encode("utf-8")
    hx.save(path, infos, data)
    return va


def _para_pr(path, pid):
    """그 문단의 문단 모양 id. 같은 모양을 쓰는 문단 중 긴 글(본문)이 하나라도 있으면 None
    ('다음 문단과 함께'를 켜면 그 모양을 쓰는 모든 문단에 걸리므로 제목 전용 모양일 때만 쓴다)."""
    infos, data, paras = model(path)
    by = {x["pid"]: x for x in paras}
    if pid not in by:
        return None
    pid = by[pid]["outer"]
    pp_of = {x["pid"]: x["pp"] for x in paras}
    pp = pp_of.get(pid)
    if not pp:
        return None
    if any(len(x["text"].strip()) > 40 for x in paras if pp_of.get(x["pid"]) == pp):
        return None
    return pp


def _spacer_pps_after(path, pid):
    """제목 바로 뒤 빈 간격 줄(최대 2개)의 문단 모양 — 제목과 함께 '다음 문단과 함께'를 켜야 표·본문까지 이어 붙는다.
    그 모양을 쓰는 문단이 모두 짧은(빈) 줄일 때만."""
    _, _, paras = model(path)
    by = {x["pid"]: x for x in paras}
    if pid not in by:
        return set()
    o = by[by[pid]["outer"]]
    tops = [x for x in paras if x["outer"] == x["pid"] and x["sec"] == o["sec"]]
    i = next((k for k, x in enumerate(tops) if x["pid"] == o["pid"]), None)
    out = set()
    if i is None:
        return out
    for x in tops[i + 1:i + 3]:
        if NORM.sub("", x["text"]) or x["table"] or not x["pp"]:
            break
        if all(len(y["text"].strip()) <= 40 for y in paras if y["pp"] == x["pp"]):
            out.add(x["pp"])
    return out


def _float_tables(path):
    """행이 3개 이상인 바깥 표 중 '글자처럼 취급'(treatAsChar=1)인 것을 쪽에서 나뉠 수 있는 표로 바꾼다. 바꾼 개수."""
    infos, data = hx.load(path)
    n = 0
    for sec in hx.sections(data):
        t = data[sec].decode("utf-8")
        out, last, depth = [], 0, 0
        for m in re.finditer(r"<hp:tbl [^>]*>|</hp:tbl>", t):
            if m.group().startswith("</"):
                depth -= 1
                continue
            depth += 1
            if depth != 1 or int((re.search(r'rowCnt="(\d+)"', m.group()) or [0, 0])[1]) < 3:
                continue
            pm = re.compile(r'<hp:pos treatAsChar="1"').search(t, m.end(), m.end() + 600)
            if pm:
                out.append(t[last:pm.start()] + '<hp:pos treatAsChar="0"')
                last = pm.end()
                n += 1
        if n:
            data[sec] = ("".join(out) + t[last:]).encode("utf-8")
    if n:
        hx.save(path, infos, data)
    return n


def cmd_fit(path, target_pages=None, shrink=False, report_only=False):
    """어절 줄나눔 → 짧은 끝줄 자간 당기기(최대 -10%) → 홀로 남은 제목 붙이기
    → (쪽수가 넘치면) 줄간격·문단 간격 비율 → (--shrink면) 글자 크기 비율(본문 11.5pt까지)."""
    engine = "hangul" if hangul_available() else ("rhwp" if rhwp_ready() else None)
    if not engine:
        return {"ok": False, "reason": "한글도 rhwp(Node.js)도 없어 쪽 다듬기를 할 수 없습니다. 한글에서 직접 확인해 주세요."}
    global MEASURES
    MEASURES = 0
    t0 = time.time()
    res = _cmd_fit(path, target_pages, shrink, report_only)
    res["engine"] = engine
    res["measures"], res["sec"] = MEASURES, round(time.time() - t0, 1)
    res["cut_tail"] = LAST_CUT
    if engine == "rhwp":
        res["engine_note"] = "한글이 없어 rhwp로 쟀습니다(실제 한글과 줄이 조금 다를 수 있음). 쪽수가 넘치지 않는 쪽으로 맞춥니다."
    return res


def _cmd_fit(path, target_pages=None, shrink=False, report_only=False):
    path = os.path.abspath(path)
    _, _, paras = model(path)
    text = {p["pid"]: p["text"] for p in paras}
    if report_only:
        info, pages, splits, orphans = _measure(path, paras)
        short = [{"pid": k, "text": text[k].strip()[:30]} for k, v in info.items() if v["lines"] >= 2 and v["tail"] <= SHORT_TAIL]
        fill_ = list(LAST_FILL)
        return {"ok": True, "report_only": True, "pages": pages, "target_pages": target_pages, "page_fill": fill_,
                "sparse_pages": [i + 1 for i, f in enumerate(fill_[:-1]) if f < 0.65], "last_page_fill": fill_[-1] if fill_ else None,
                "underfill": bool(target_pages and pages < target_pages),
                "word_splits": splits, "orphan_headings": orphans, "short_tails": short}
    base = _restore_base(path)
    orig = path + ".fit-orig"
    shutil.copyfile(path, orig)
    deltas, gave_up, scale, fscale, keep_next, clones, breaks, skipped = {}, [], 1.0, 1.0, set(), {}, [], []

    def apply():
        clones.update(_apply_layout(orig, path, deltas, scale, fscale, keep_next))
        return _measure(path, paras)

    try:
        info, pages, splits, orphans = apply()
        base_lines = {k: v["lines"] for k, v in info.items()}
        pages0 = pages   # 손대기 전 쪽수(다듬기가 쪽수를 늘리지 않았는지 볼 기준)
        todo = {pid: v for pid, v in info.items() if v["lines"] >= 2 and v["tail"] <= SHORT_TAIL}
        for _ in range(4):
            if not todo:
                break
            for pid, v in todo.items():
                need = int(100 * v["tail"] / max(1, v["lines"] - 1)) + 2
                deltas[pid] = -min(FIT_MAX, max(abs(deltas.get(pid, 0)) + 1, need))
            info, pages, splits, orphans = apply()
            nxt = {}
            for pid in todo:
                now = info.get(pid, {"lines": base_lines.get(pid, 0)})
                if now["lines"] < base_lines.get(pid, 0):
                    continue
                if abs(deltas[pid]) >= FIT_MAX:
                    gave_up.append(pid)
                    deltas.pop(pid)
                else:
                    deltas[pid] -= 2
                    nxt[pid] = now if "tail" in now else todo[pid]
            todo = nxt
        if gave_up:
            info, pages, splits, orphans = apply()
        # 쪽 끝에 홀로 남은 제목: 제목 전용 문단 모양이면 '다음 문단과 함께', 아니면 그 제목부터 새 쪽(쪽 나눔)
        tried = set()
        for _ in range(4):
            if not orphans:
                break
            changed_ = False
            for o in orphans:
                pp = _para_pr(orig, o["pid"])
                if pp and o["text"] not in tried and o.get("kind") != "section_before_table":   # 1차: 제목(+뒤 빈 간격 줄)에 '다음 문단과 함께'
                    tried.add(o["text"])
                    new_ = ({pp} | _spacer_pps_after(orig, o["pid"])) - keep_next
                    if new_:
                        keep_next |= new_
                        changed_ = True
                        continue
                if not any(b["text"] == o["text"] for b in breaks + skipped):   # 2차: 그래도 남으면 쪽 나눔
                    keep = orig + ".before-break"
                    shutil.copyfile(orig, keep)
                    pages_before = pages
                    done_ = set_page_break(orig, o["pid"])
                    if done_:
                        _, pages2, _, _ = apply()
                        # 쪽 나눔이 쪽수를 늘리면(목표를 넘거나 쪽이 하나 더 생김) 되돌리고 보고만
                        if pages2 > pages_before or (target_pages and pages2 > target_pages):
                            shutil.copyfile(keep, orig)
                            skipped.append({"pid": o["pid"], "text": o["text"]})
                            info, pages, splits, orphans = apply()
                        else:
                            breaks.append({"pid": done_, "text": o["text"]})
                            changed_ = True
                    os.remove(keep)
            if not changed_:
                break
            info, pages, splits, orphans = apply()
        # 쪽 아래가 크게 빈 것이 '글자처럼 취급' 표(쪽을 넘어 나뉘지 못하고 통째로 넘어감) 때문이면,
        # 표를 쪽에서 나뉠 수 있게 바꿔 본다. 빈 쪽이 줄지 않거나 쪽수가 늘면 되돌린다.
        floated = 0
        if any(f < 0.8 for f in LAST_FILL[:-1]):
            sparse_before, pages_before = sum(1 - f for f in LAST_FILL[:-1]), pages
            keep_ = orig + ".before-float"
            shutil.copyfile(orig, keep_)
            n_ = _float_tables(orig)
            if n_:
                info, pages, splits, orphans = apply()
                if pages > pages_before or (target_pages and pages > target_pages) \
                        or sum(1 - f for f in LAST_FILL[:-1]) >= sparse_before - 0.05:
                    shutil.copyfile(keep_, orig)
                    info, pages, splits, orphans = apply()
                else:
                    floated = n_
            os.remove(keep_)
        # 「다음 문단과 함께」 묶음이 길게 이어져 내용이 통째로 밀리면 쪽이 늘 수 있다: 그러면 묶음을 되돌린다
        dropped_keep = []
        if pages > pages0 and keep_next:
            dropped_keep = sorted(keep_next)
            keep_next.clear()
            info, pages, splits, orphans = apply()
        # 쪽수 맞추기 1: 줄간격·문단 간격을 같은 비율로(최대 약 18%)
        if target_pages and pages > target_pages:
            best = (pages, 1.0)
            for s_ in (0.95, 0.9, 0.86, 0.82):
                scale = s_
                info, pages, splits, orphans = apply()
                if pages < best[0]:
                    best = (pages, s_)
                if pages <= target_pages:
                    break
            if pages > best[0] or (pages > target_pages and best[1] != scale):
                # 목표에 못 닿았으면 쪽수가 가장 적었던(같으면 덜 줄인) 비율로 되돌린다.
                # 줄간격을 줄이다 큰 묶음이 다음 쪽으로 밀려 오히려 쪽이 늘 수 있다.
                scale = best[1]
                info, pages, splits, orphans = apply()
        # 쪽수가 모자라면: 줄간격·문단 간격을 같은 비율로 늘려(최대 15%) 목표 쪽수에 닿는지 본다.
        # 닿지 않으면 원래대로 두고 보고만 한다(빈 쪽 나눔으로 채우지 않는다).
        under = None
        if target_pages and pages < target_pages:
            reached = False
            for s_ in (1.05, 1.1, 1.15):
                scale = s_
                info, pages, splits, orphans = apply()
                if pages >= target_pages:
                    reached = pages == target_pages
                    break
            if not reached:
                scale = 1.0
                info, pages, splits, orphans = apply()
                under = {"pages": pages, "target_pages": target_pages,
                         "note": ("내용이 목표 쪽수보다 적습니다. 빈 줄·쪽 나눔으로 채우지 말고, 날짜·금액·이름 없는 "
                                  "보강 항목(유의 사항, 홍보 방법, 평가·환류 등)을 사용자에게 「제안」으로 묻거나 그대로 보고하세요.")}
        # 쪽수 맞추기 2: 글자 크기를 같은 비율로(사용자가 허락했을 때만, 본문 11.5pt까지)
        if shrink and target_pages and pages > target_pages:
            body = _body_height(open_header(orig), load_data(orig)) or 1400
            for f in (0.95, 0.9, 0.86, 0.82):
                if body * f < BODY_MIN:
                    break
                fscale = f
                info, pages, splits, orphans = apply()
                if pages <= target_pages:
                    break
        base["clones"] = clones
        base["font_scaled"] = fscale != 1.0
        h_now = open_header(path)
        base["clone_sig"] = {}
        for cid in clones:
            m = re.search(r'<hh:charPr id="%s"[ >].*?</hh:charPr>' % cid, h_now, re.S)
            if m:
                base["clone_sig"][cid] = str(hash(re.sub(r'<hh:charPr id="\d+"', "", m.group())))
        json.dump(base, open(_base_path(path), "w", encoding="utf-8"), ensure_ascii=False)
    finally:
        os.remove(orig)
    over = bool(target_pages and pages > target_pages)
    splits = [x for x in splits if not x.get("table")]
    fill = list(LAST_FILL)
    sparse = [i + 1 for i, f in enumerate(fill[:-1]) if f < 0.65]
    return {"ok": True, "pages": pages, "target_pages": target_pages,
            "tightened": [{"pid": k, "pct": v, "text": text[k].strip()[:30]} for k, v in deltas.items()],
            "suggest_shorten": [{"pid": k, "text": text[k].strip()[:40]} for k in gave_up],
            "line_scale": scale, "font_scale": fscale, "word_break": "글자" if char_break(path) else "어절",
            "word_splits": splits, "orphan_headings": orphans, "kept_with_next": sorted(keep_next), "page_breaks": breaks,
            "underfill": under,
            "split_tables": floated,
            "dropped_keep": dropped_keep,
            "page_fill": fill,
            "sparse_pages": [{"page": n, "note": "이 쪽 아래가 35% 넘게 비었습니다(keep·쪽 나눔으로 다음 내용이 통째로 넘어감). keep 묶음을 줄이거나 표 행 높이를 낮추세요."} for n in sparse],
            "last_page_fill": fill[-1] if fill else None,
            "note": ("쪽수를 맞추지 못했습니다. 내용을 줄이거나(사용자 허락) --shrink로 글자 크기를 같은 비율로 줄이세요."
                     if over else "")}


def open_header(path):
    return hx.load(path)[1]["Contents/header.xml"].decode("utf-8")


def load_data(path):
    return hx.load(path)[1]


# ================================================================ 검사
def check(paras, fixed):
    warnings, unfilled = [], 0
    alltext = "\n".join(p["text"] for p in paras)
    full = re.compile(r"(\d{4})\.\s*(\d{1,2})\.\s*(\d{1,2})\.\s*\((.)\)")
    short = re.compile(r"(?<![\d.])(\d{1,2})\.\s*(\d{1,2})\.\s*\(([월화수목금토일])\)")
    years = [int(y) for y in re.findall(r"(20\d{2})\.\s*\d{1,2}\.", alltext)]
    year = max(set(years), key=years.count) if years else None
    sy = re.search(r"(20\d{2})\s*학년도", alltext)
    school_year = int(sy.group(1)) if sy else None
    last_full = None   # 문서 순서로 앞에 나온 가장 가까운 전체 날짜 (해, 월)

    def year_for(month, before_txt):
        """짧은 날짜(1. 8.(금))의 해: 같은 문단 앞이나 그 전에 나온 가장 가까운 전체 날짜의 해를 따르고,
        그보다 달이 앞서면 해를 넘긴 것으로 본다(2026. 12. 21.~1. 8.). 전체 날짜가 없으면 「20○○학년도」(1~2월은 다음 해)."""
        near = list(re.finditer(r"(20\d{2})\.\s*(\d{1,2})\.", before_txt))
        base = (int(near[-1][1]), int(near[-1][2])) if near else last_full
        if base:   # 가장 그럴듯한 해 먼저, 그다음 해도 후보(일정표가 해를 넘나들 수 있음)
            first = base[0] + (1 if month < base[1] else 0)
            return [first] + [y for y in (base[0], base[0] + 1) if y != first]
        if school_year:   # 학년도는 3월~다음 해 2월로 해가 하나로 정해진다
            return [school_year + (1 if month <= 2 else 0)]
        return [year, year + 1] if year else []
    for p in paras:
        tx = p["text"]
        unfilled += len(re.findall(r"○{2,}", tx))   # 글머리 ○ 하나는 빈칸이 아니다
        for m in full.finditer(tx):
            try:
                real = DAYS[datetime.date(int(m[1]), int(m[2]), int(m[3])).weekday()]
                if m[4] != real:
                    warnings.append(f"「{m[0]}」 실제로는 {real}요일")
                elif real in "토일":
                    warnings.append(f"「{m[0]}」 주말입니다(맞는지 확인)")
            except ValueError:
                warnings.append(f"「{m[0]}」 없는 날짜")
        for m in short.finditer(tx):
            if full.search(tx[max(0, m.start() - 6):m.end()]):
                continue
            cands = year_for(int(m[1]), tx[:m.start()])
            if not cands:
                continue
            try:
                # 후보 해 가운데 요일이 맞는 해가 있으면 그 해로 본다(앞뒤 해가 섞인 일정표의 오탐 방지)
                ok_y = next((y for y in cands if DAYS[datetime.date(y, int(m[1]), int(m[2])).weekday()] == m[3]), None)
                if ok_y is None:
                    real = DAYS[datetime.date(cands[0], int(m[1]), int(m[2])).weekday()]
                    warnings.append(f"「{m[0]}」 {cands[0]}년 기준 실제로는 {real}요일")
                elif m[3] in "토일":
                    warnings.append(f"「{m[0]}」 주말입니다(맞는지 확인)")
            except ValueError:
                pass
        fulls = list(re.finditer(r"(20\d{2})\.\s*(\d{1,2})\.", tx))
        if fulls:
            last_full = (int(fulls[-1][1]), int(fulls[-1][2]))
        if re.search(r"\d \~|\~ \d", tx):
            warnings.append(f"물결표(~) 앞뒤 띄어쓰기: 「{tx.strip()[:24]}」")
    import checks
    warnings += checks.lint(paras)
    warnings = list(dict.fromkeys(warnings))
    ns = NORM.sub("", alltext)
    for k, v in (fixed or {}).items():
        v = str(v).strip()
        if not v or k in ("쪽수", "분량"):
            continue
        parts = [x.strip() for x in re.split(r"[,，、/]", v)] if "참석자" in k else [v]
        sep = re.compile(r"[·,，、/ㆍ‧]")   # 「필기도구·물·도시락」과 「필기도구, 물, 도시락」은 같은 값
        ns2 = sep.sub("", ns)
        miss = [x for x in parts if x and NORM.sub("", x) not in ns and sep.sub("", NORM.sub("", x)) not in ns2]
        if miss:
            warnings.append(f"고정 사항 「{k}: {', '.join(miss)}」이(가) 문서에 없습니다")
    return warnings, unfilled


def cmd_verify(path, base=None):
    """확정 전 자동 검사(고정 사항·양식 흔적·표기·요일)."""
    import checks
    _, _, paras = model(path)
    fx = os.path.join(os.path.dirname(os.path.abspath(path)), "고정.json")
    fixed = json.load(open(fx, encoding="utf-8-sig")) if os.path.exists(fx) else {}
    warnings, unfilled = check(paras, fixed)
    missing = [w for w in warnings if w.startswith("고정 사항")]
    fmt = checks.lint(paras) + [w for w in warnings if w.startswith("물결표")]
    try:
        _, d0_, _ = model(path)
        budget = checks.table_math(paras, cell_positions(d0_, paras))
    except Exception as e:  # noqa: BLE001
        budget = [f"예산표 검사를 하지 못했습니다: {e}"]
    weekday = [w for w in warnings if "요일" in w or "주말" in w or "없는 날짜" in w]
    if base:
        _, _, bparas = model(base)
        btexts = [p["text"] for p in bparas]
    else:
        btexts = checks.load_base_texts(path)
    left = checks.leftovers(btexts, paras, fixed) if btexts else None
    meta_left = []   # 파일 속성(문서 정보)에 남은 옛 작성자·제목
    try:
        _, d_ = hx.load(path)
        hpf = next((d_[k].decode("utf-8") for k in d_ if k.endswith("content.hpf")), "")
        for name in ("creator", "subject", "description", "keyword"):
            m_ = re.search(r'<opf:meta name="%s"[^>]*>([^<]+)</opf:meta>' % name, hpf)
            if m_ and m_.group(1).strip():
                meta_left.append(f"{name}: {m_.group(1).strip()[:40]}")
        tm = re.search(r"<opf:title>([^<]+)</opf:title>", hpf)
        if tm and btexts and NORM.sub("", tm.group(1)) and NORM.sub("", tm.group(1)) not in NORM.sub("", " ".join(p["text"] for p in paras)):
            meta_left.append(f"title: {tm.group(1).strip()[:40]}")
    except Exception:
        pass
    ok = not missing and not (left and (left["ident"] or left["lines"])) and not fmt and not weekday and not meta_left and not budget
    note = []
    if btexts is None:
        note.append("양식 글 기록이 없어 옛 글 검사는 못 했습니다(--base 바탕.hwpx로 다시 돌리세요).")
    if left and left["ident"]:
        note.append("leftover_values: 양식에 있던 값이 그대로 있습니다. 이번 문서의 값이 맞는지 하나씩 확인하고, 아니면 고치거나 ○○로 비우세요.")
    if left and left["lines"]:
        note.append("leftover_lines: 양식 문장이 글자 하나 다르지 않고 남았습니다. 이번 문서에 맞는 글인지 확인하세요.")
    if meta_left:
        note.append("file_info: 파일 속성(문서 정보)에 옛 작성자·제목이 남았습니다. `python scripts/hwpx_edit.py scrub-meta <작업본>`으로 지우세요.")
    if fmt:
        note.append("format: 공문 표기를 제안대로 고치세요(바탕 문서에 원래 있던 오류면 고치고 보고에 적기).")
    if unfilled:
        note.append(f"○○ 빈칸 {unfilled}곳이 남았습니다(사용자가 채울 칸이면 보고에 적기).")
    if budget:
        note.append("budget: 예산표의 수량×단가·합계가 맞지 않습니다. 어느 값이 맞는지 사용자 자료와 대조해 고치세요(지어내지 말 것).")
    return {"ok": ok, "missing_fixed": missing, "budget": budget, "leftover_values": (left or {}).get("ident", []),
            "leftover_lines": (left or {}).get("lines", [])[:30], "format": fmt, "weekday": weekday,
            "unfilled": unfilled, "file_info": meta_left, "note": " ".join(note)}


COLOR_NAMES = {"빨강": "#C00000", "red": "#C00000", "파랑": "#0047AB", "blue": "#0047AB", "초록": "#1E7B34", "green": "#1E7B34",
               "남색": "#1F3864", "navy": "#1F3864", "주황": "#C55A11", "orange": "#C55A11", "검정": "#000000", "black": "#000000"}


def cmd_emph(path, pid, phrase, bold=None, underline=None, color=None):
    """문단 안 한 구절만 굵게·밑줄·글자색으로(공문 강조: 기한·날짜·핵심어). 그 구절이 든 글 조각을 셋으로 나눠
    가운데만 같은 글자 모양을 복제해 꾸민다. 구절은 한 글 조각 안에 있어야 한다(set으로 쓴 문단은 대개 한 조각)."""
    import blocks
    import html as _html
    infos, data, paras = model(path)
    p = next((x for x in paras if x["pid"] == pid), None)
    if not p:
        return {"ok": False, "reason": f"{pid} 없음"}
    t = data[p["sec"]].decode("utf-8")
    seg = t[p["start"]:p["end"]]
    key = _html.escape(phrase, quote=False)
    hedit = blocks.HeaderEdit(data["Contents/header.xml"].decode("utf-8"))
    col = COLOR_NAMES.get(str(color).lower(), color) if color else None
    for m in re.finditer(r'<hp:run charPrIDRef="(\d+)"><hp:t>([^<]*)</hp:t></hp:run>', seg):
        txt = m.group(2)
        i = txt.find(key)
        if i < 0:
            continue
        cp = m.group(1)
        ncp = hedit.char_variant(cp, bold=True if bold else None, underline=True if underline else None, color=col)
        run = lambda c, s_: f'<hp:run charPrIDRef="{c}"><hp:t>{s_}</hp:t></hp:run>' if s_ else ""
        new = run(cp, txt[:i]) + run(ncp, key) + run(cp, txt[i + len(key):])
        seg = seg[:m.start()] + new + seg[m.end():]
        data[p["sec"]] = (t[:p["start"]] + seg + t[p["end"]:]).encode("utf-8")
        data["Contents/header.xml"] = hedit.result().encode("utf-8")
        strip_lineseg(data)
        hx.save(path, infos, data)
        return {"ok": True, "pid": pid, "phrase": phrase}
    return {"ok": False, "reason": "그 구절을 한 글 조각 안에서 찾지 못했습니다(구절을 짧게 하거나, set으로 문단을 다시 쓴 뒤 하세요)."}


def _sugg_path(path):
    return os.path.join(os.path.dirname(os.path.abspath(path)), ".기록", "제안.json")


def load_suggestions(path):
    sp = _sugg_path(path)
    return json.load(open(sp, encoding="utf-8")) if os.path.exists(sp) else []


def cmd_suggest(path, pids, on=True):
    """사용자가 주지 않은 내용을 Claude가 보강해 넣은 문단을 「제안」으로 표시(검토 화면에서 노란색). 글이 바뀌면 표시는 저절로 빠진다."""
    _, _, paras = model(path)
    by = {p["pid"]: p["text"] for p in paras}
    now = {NORM.sub("", t) for t in by.values()}
    cur = [t for t in load_suggestions(path) if NORM.sub("", t) in now]   # 지금 문서에 없는 옛 글은 버린다
    texts = [by[x] for x in pids if x in by and NORM.sub("", by[x])]
    if on:
        cur += [t for t in texts if t not in cur]
    else:
        cur = [t for t in cur if t not in texts]
    os.makedirs(os.path.dirname(_sugg_path(path)), exist_ok=True)
    json.dump(cur, open(_sugg_path(path), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return {"ok": True, "marked": len(texts), "suggested_total": len(cur), "missing": [x for x in pids if x not in by]}


def _lock_items(raw):
    return [x if isinstance(x, dict) else {"text": x, "prev": None, "next": None} for x in raw]


def enforce_locks(path, rec):
    """마감한 글이 작업본에서 사라졌으면 원래 자리(앞뒤 문단으로 찾음)나 가장 비슷한 문단을 원래 글로 되돌린다."""
    lp = os.path.join(rec, "마감.json")
    if not os.path.exists(lp):
        return []
    items = _lock_items(json.load(open(lp, encoding="utf-8")))
    _, _, paras = model(path)
    ne = [p for p in paras if NORM.sub("", p["text"])]
    texts = [p["text"] for p in ne]
    ntexts = {NORM.sub("", x) for x in texts}
    locked_texts = {x["text"] for x in items}
    fix, warn = {}, []
    for it in items:
        txt = it["text"]
        if txt in texts or NORM.sub("", txt) in ntexts:
            continue
        best = None
        for i, p in enumerate(ne):                       # 1) 앞뒤 문단이 같은 자리
            if p["pid"] in fix or p["text"] in locked_texts:
                continue
            prev_ok = it.get("prev") is not None and i > 0 and ne[i - 1]["text"] == it["prev"]
            next_ok = it.get("next") is not None and i + 1 < len(ne) and ne[i + 1]["text"] == it["next"]
            if prev_ok or next_ok:
                best = p
                break
        if not best:                                      # 2) 가장 비슷한 문단
            score = 0.0
            for p in ne:
                if p["pid"] in fix or p["text"] in locked_texts:
                    continue
                r = difflib.SequenceMatcher(None, p["text"], txt).ratio()
                if r > score:
                    best, score = p, r
            if score < 0.5:
                best = None
        if best:
            fix[best["pid"]] = txt
            warn.append(f"마감한 문단이 바뀌어 원래대로 되돌렸습니다: 「{txt.strip()[:24]}」")
        else:
            warn.append(f"마감한 문단이 없어졌습니다: 「{txt.strip()[:24]}」 (다시 넣어 주세요)")
    if fix:
        set_texts(path, fix)
    return warn


# ================================================================ 화면
PAGE = open(os.path.join(HERE, "paper_page.html"), encoding="utf-8").read() if os.path.exists(os.path.join(HERE, "paper_page.html")) else ""


def build_page(state, versions=(), worries=None):
    j = lambda o: json.dumps(o, ensure_ascii=False).replace("</", "<\\/")
    return (PAGE.replace("__STATE__", j(state)).replace("__VERS__", j(list(versions))).replace("__WORRIES__", j(worries or {"items": []}))
            .replace("__TITLE__", html.escape(state["title"])).replace("__FOLDER__", html.escape(state["folder"]))
            .replace("__VER__", str(state["version"])))


class Session:
    def __init__(self, path):
        self.path = os.path.abspath(path)
        self.dir = os.path.dirname(self.path)
        self.rec = os.path.join(self.dir, ".기록")
        os.makedirs(self.rec, exist_ok=True)
        self.fixed_path = os.path.join(self.dir, "고정.json")
        self.lock_path = os.path.join(self.rec, "마감.json")
        self.edited = []

    def _lock_raw(self):
        try:
            return _lock_items(json.load(open(self.lock_path, encoding="utf-8"))) if os.path.exists(self.lock_path) else []
        except (OSError, ValueError):
            return []

    def locks(self):
        return [x["text"] for x in self._lock_raw()]

    def auto_locks(self):
        """직접 수정으로 저절로 마감된 글(사용자가 [마감]을 누른 것이 아님). 판이 바뀌어도 다시 고칠 수 있다.
        예전에는 이 표시가 serve 한 번 동안만 메모리에 있어, 다음 판에서 같은 문장(예: 제목)을 또 고치면 「찾을 수 없습니다」로 막혔다."""
        return [x["text"] for x in self._lock_raw() if x.get("auto")]

    def save_locks(self, texts, auto=None):
        # 줄바꿈이 든 글(직접 수정에서 Shift+Enter)은 문단이 여러 개가 되므로 줄마다 따로 마감한다.
        # 한 덩어리로 두면 판마다 「마감한 문단이 바뀌었다」며 첫 줄을 다시 넣어 문단이 하나씩 늘었다. 빈 글은 넣지 않는다.
        texts = [ln for t in texts for ln in str(t).split("\n") if NORM.sub("", ln)]
        auto = set(self.auto_locks()) if auto is None else {ln for t in auto for ln in str(t).split("\n")}
        _, _, paras = model(self.path)
        ne = [p for p in paras if NORM.sub("", p["text"])]
        pos = {p["text"]: i for i, p in enumerate(ne)}
        npos = {NORM.sub("", p["text"]): i for i, p in enumerate(ne)}
        items = []
        for t in dict.fromkeys(texts):
            i = pos.get(t)
            if i is None and NORM.sub("", t) in npos:   # 앞 공백 등만 다르면 문서의 실제 글로 맞춘다
                i = npos[NORM.sub("", t)]
                t = ne[i]["text"]
            it = {"text": t, "prev": ne[i - 1]["text"] if i not in (None, 0) else None,
                  "next": ne[i + 1]["text"] if i is not None and i + 1 < len(ne) else None}
            if t in auto:
                it["auto"] = True
            items.append(it)
        json.dump(items, open(self.lock_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    def fixed(self):
        return json.load(open(self.fixed_path, encoding="utf-8-sig")) if os.path.exists(self.fixed_path) else {}

    def state(self, version, changed_texts, extra_warn, exact=False):
        _, _, paras = model(self.path)
        # 작업본이 그대로면(고정 사항만 고친 경우 등) 쪽 그림을 다시 그리지 않는다(한글·kordoc 재실행은 느리다)
        st_ = os.stat(self.path)
        key = (st_.st_mtime_ns, st_.st_size)
        key = key + (bool(exact),)
        if getattr(self, "_view_cache", None) and self._view_cache[0] == key:
            view, line_page = self._view_cache[1]
        else:
            view, line_page = build_view(self.path, paras, exact)
            self._view_cache = (key, (view, line_page))
        pages = len(view["pages"]) if view["kind"] in ("hangul", "rhwp") else len(re.findall(r'<g data-page="', view["svg"]))
        fixed = self.fixed()
        warnings, unfilled = check(paras, fixed)
        if view["kind"] in ("hangul", "rhwp"):
            _, data_, _ = model(self.path)
            sp, orph = analyze(view["pages"], paras, para_looks(data_, paras))
            if view["kind"] == "rhwp":
                sp = []   # rhwp 줄 나눔은 한글과 조금 달라 낱말 잘림 경고는 한글 조판에서만
            if sp and not char_break(self.path):
                warnings.append(f"줄 끝에서 낱말이 잘린 곳 {len(sp)}곳(확정 때 fit이 어절 단위로 고칩니다): " + ", ".join(x["at"] for x in sp[:3]))
            for o in orph:
                warnings.append(f"{o['page']}쪽 끝에 제목만 남음: 「{o['text']}」(확정 때 fit이 다음 쪽으로 붙입니다)")
        want = next((v for k, v in fixed.items() if k in ("쪽수", "분량")), None)
        m = re.search(r"\d+", str(want or ""))
        import checks as _ck   # 고정 쪽수는 본문에만(붙임 서식 쪽은 따로)
        try:
            body = _ck.body_page_count(pages, paras, line_page)
        except Exception:  # noqa: BLE001
            body = pages
        extra = f"(붙임 {pages - body}쪽 별도)" if body < pages else ""
        if view["kind"] == "rhwp":
            extra += "(한글 없이 rhwp로 잰 쪽수 — 실제 한글과 조금 다를 수 있음)"
        elif view["kind"] != "hangul":
            extra += "(근사 그림 기준이라 실제 한글 쪽수와 다를 수 있음 — 이 경고만 보고 내용을 줄이지 말 것)"
        if m and body > int(m.group()):
            warnings.append(f"고정 사항 쪽수 {m.group()}쪽인데 지금 본문 {body}쪽입니다{extra}(확정 때 맞춥니다)")
        elif m and body < int(m.group()) and not (re.search(r"정도|가량|내외|안팎|쯤", str(want)) and body >= int(m.group()) - 1):
            warnings.append(f"고정 사항 쪽수 {m.group()}쪽인데 지금 본문 {body}쪽입니다{extra}(내용이 모자랍니다. 보강할지 정해 주세요)")
        if view["kind"] in ("rhwp", "hangul"):
            ct = cut_tail(paras, line_page)
            if ct:
                warnings.append(f"본문 끝 「{ct[-1][1]}」 등 {len(ct)}줄이 쪽 그림에 안 보입니다(칸이 넘쳤을 수 있음 — 확정 때 줄간격으로 맞춥니다)")
        locks = set(self.locks())
        sugg = {NORM.sub("", x) for x in load_suggestions(self.path)}
        rows, no = [], 0
        for p in paras:
            if not NORM.sub("", p["text"]):
                continue
            no += 1
            # 바뀐 문단에 Claude가 제안 표시를 다시 걸어도 「바뀜」으로 센다(전에는 노란 제안에 가려 바뀜 0으로 보였다)
            st = "lock" if p["text"] in locks else ("chg" if p["text"] in changed_texts
                                                      else ("sug" if NORM.sub("", p["text"]) in sugg else ""))
            rows.append({"pid": p["pid"], "no": no, "page": line_page.get(p["pid"], "-"), "table": p["table"],
                         "text": p["text"], "st": st, "shown": p["pid"] in line_page})
        key = re.compile(r"계획|안내|알림|개최|회의|협의|보고|결과|신청|협조|운영|통신|공고|공문")
        rows_t = [dict(r, text=re.sub(r"^\s*제\s*목\s+", "", r["text"])) for r in rows]
        title = next((r["text"].strip() for r in rows_t[:25] if key.search(r["text"]) and 6 <= len(r["text"].strip()) <= 60
                      and not re.search(r"[가-힣] [가-힣] [가-힣] [가-힣]", r["text"])), None) \
            or next((r["text"].strip() for r in rows_t if len(r["text"].strip()) > 4), os.path.basename(self.path))
        return {"version": version, "view": view, "pages": pages, "approx": view["kind"] != "hangul", "hangul": hangul_available(), "rows": rows, "fixed": fixed, "locks": sorted(locks),
                "warnings": extra_warn + warnings, "unfilled": unfilled, "nchg": sum(1 for r in rows if r["st"] == "chg"), "nsug": sum(1 for r in rows if NORM.sub("", r["text"]) in sugg),
                "auto_locks": sorted(set(self.auto_locks()) & locks), "title": title[:60], "folder": os.path.basename(os.path.dirname(self.dir)) or os.path.basename(self.dir),
                "questions": self.questions(), "eta": eta_calibration(), "worries_done": worries_done()}

    def questions(self):
        """시안/질문.json: Claude가 사용자에게 물을 것 [{"id","q","suggest"}]. 검토 화면 「확인할 것」에 답 칸으로 나온다."""
        qp = os.path.join(self.dir, "질문.json")
        try:
            raw = json.load(open(qp, encoding="utf-8-sig")) if os.path.exists(qp) else []
        except (OSError, ValueError):
            return []
        out = []
        for i, x in enumerate(raw, 1):
            if isinstance(x, str):
                x = {"q": x}
            if isinstance(x, dict) and str(x.get("q", "")).strip():
                out.append({"id": str(x.get("id", i)), "q": str(x["q"]).strip(), "suggest": str(x.get("suggest", "") or "").strip()})
        return out

    def apply_edit(self, pid, text, old=None, unlock=False):
        """화면에서 두 번 눌러 고친 글을 작업본에 넣는다. 돌려주는 값: (True, None) 또는 (False, 이유 코드).
        이유 코드: locked(사용자가 마감) · notfound(그 문장을 못 찾음). old(화면이 본 원래 글)가 오면 pid가 밀렸어도 글로 다시 찾는다."""
        _, _, paras = model(self.path)
        p = next((x for x in paras if x["pid"] == pid), None)
        if old is not None and (not p or p["text"] != old):   # 화면과 작업본의 문단 번호가 어긋났으면 글로 찾는다
            same = [x for x in paras if x["text"] == old] or [x for x in paras if NORM.sub("", x["text"]) == NORM.sub("", old) and NORM.sub("", old)]
            p = same[0] if len(same) == 1 else (min(same, key=lambda x: abs(int(x["pid"][1:]) - int(str(pid)[1:] or 0))) if same else None)
        if not p:
            return False, "notfound"
        locks = self.locks()
        # 직접 수정으로 저절로 마감된 문단은 다시 고칠 수 있게 한다(오타를 또 고치는 일). 사용자가 [마감]한 문단만 막는다.
        auto = set(self.auto_locks()) | {ln for e in self.edited for ln in e["after"].split("\n")}
        if p["text"] in locks and p["text"] not in auto and not unlock:
            return False, "locked"
        set_texts(self.path, {p["pid"]: text})
        self.edited.append({"pid": p["pid"], "before": p["text"], "after": text})
        self.save_locks([t for t in locks if t != p["text"]] + [text], auto=(auto - {p["text"]}) | set(text.split("\n")))
        return True, None

    def old_view(self, n):
        """지난 판(.기록/vN.hwpx)의 쪽 그림과 문단. 판 파일은 바뀌지 않으므로 한 번 그리면 다시 쓴다(처음 0.5~3초)."""
        cache = self.__dict__.setdefault("_old_views", {})
        lock = self.__dict__.setdefault("_old_lock", threading.Lock())
        with lock:
            if n in cache:
                return cache[n]
            src = os.path.join(self.rec, f"v{n}.hwpx")
            if not os.path.exists(src):
                return None
            _, _, ops = model(src)
            pages = render_rhwp(src)
            attach_pids(pages, ops)
            rows = [{"pid": q["pid"], "text": q["text"]} for q in ops if NORM.sub("", q["text"])]
            cache[n] = (pages, rows)
            return cache[n]

    def compare(self, n, cur_rows):
        """판 비교: 지난 판 쪽 그림 + 바뀐 곳 목록(문단 글을 순서대로 맞춰 봄) + 같은 문단 짝(같이 넘기기용)."""
        ov = self.old_view(n)
        if not ov:
            return {"ok": False, "reason": f"v{n} 판 파일이 없습니다"}
        pages, orows = ov
        a, b = [r["text"] for r in orows], [r["text"] for r in cur_rows]
        sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
        pairs, changes = [], []
        cut = lambda t: re.sub(r"\s+", " ", t).strip()
        for tag, i1, i2, j1, j2 in sm.get_opcodes():
            if tag == "equal":
                pairs += [[orows[i1 + k]["pid"], cur_rows[j1 + k]["pid"]] for k in range(i2 - i1)]
                continue
            old, new = orows[i1:i2], cur_rows[j1:j2]
            kind = {"replace": "바뀜", "delete": "지움", "insert": "새로 넣음"}[tag]
            lab = cut((new or old)[0]["text"])[:34]
            changes.append({"kind": kind, "label": lab, "old": [r["pid"] for r in old], "new": [r["pid"] for r in new],
                            "ao": orows[i1 - 1]["pid"] if i1 > 0 else None, "an": cur_rows[j1 - 1]["pid"] if j1 > 0 else None,
                            "oldt": [cut(r["text"]) for r in old][:6], "newt": [cut(r["text"]) for r in new][:6]})
            if old and new:
                pairs.append([old[0]["pid"], new[0]["pid"]])
        return {"ok": True, "v": n, "pages": pages, "rows": orows, "changes": changes, "pairs": pairs}

    def change_locks(self, lock=(), unlock=()):
        """검토 화면의 [마감]·[마감취소]를 바로 저장한다(예전에는 의견 전송 때만 반영돼, 마감을 풀어도 직접 수정이 막혔다)."""
        drop = set(unlock)
        # 사용자가 [마감]을 누른 글은 「저절로 마감」이 아니다(다시 고치려면 마감을 풀어야 함)
        auto = set(self.auto_locks()) - set(lock)
        self.save_locks([t for t in self.locks() if t not in drop] + [t for t in lock if t not in drop], auto=auto)


def _quiet(fn, *a):
    try:
        return fn(*a)
    except Exception:  # noqa: BLE001
        return None


def next_version(rec):
    n = 0
    for f in os.listdir(rec):
        m = re.fullmatch(r"v(\d+)\.hwpx", f)
        if m:
            n = max(n, int(m[1]))
    return n + 1


def _fixed_port(work_dir):
    """작업 폴더마다 정해진 포트. 판이 바뀌어도 같은 주소라서 열려 있던 검토 화면이 새 판을 스스로 불러온다."""
    import zlib
    return 47100 + zlib.crc32(os.path.abspath(work_dir).encode("utf-8")) % 800


def _versions_text(rec, upto):
    """지난 판들의 글(비교용). 쪽 그림 없이 문단 글만 담아 가볍다."""
    out = []
    for n in range(1, upto + 1):
        f = os.path.join(rec, f"v{n}.hwpx")
        if not os.path.exists(f):
            continue
        try:
            _, _, ps = model(f)
        except Exception:  # noqa: BLE001
            continue
        out.append({"n": n, "texts": [p["text"] for p in ps if NORM.sub("", p["text"])]})
    return out


# ---------------------------------------------------------------- 기다리는 동안: 개발자의 고민 상담·어림 시간
WORRIES_URL = "https://paper.5e.ai.kr/worries.json"   # 사이트만 고쳐 고민 목록을 바꿀 수 있게(없거나 늦으면 플러그인 안의 것)
FIRESTORE_COMMIT = ("https://firestore.googleapis.com/v1/projects/edunote-96bd7/databases/(default)/documents:commit"
                    "?key=AIzaSyAbHRNi10RttJNoLJCuxZQHucwp5Vttn90")
_WORRY_CACHE = {}


def _worries_local():
    try:
        d = json.load(open(os.path.join(HERE, "worries.json"), encoding="utf-8"))
        return d if isinstance(d, dict) and isinstance(d.get("items"), list) else {"items": []}
    except (OSError, ValueError):
        return {"items": []}


def _worries_remote(timeout=3):
    """사이트의 고민 목록(3초 안에 받아지면). 한 번 받은 것은 이 실행 동안 다시 받지 않는다."""
    if "remote" in _WORRY_CACHE:
        return _WORRY_CACHE["remote"]
    got = None
    try:
        import urllib.request
        with urllib.request.urlopen(urllib.request.Request(WORRIES_URL, headers={"User-Agent": "5e-gongmun"}), timeout=timeout) as r:
            d = json.loads(r.read().decode("utf-8"))
        if isinstance(d, dict) and isinstance(d.get("items"), list) and d["items"]:
            got = d
    except Exception:  # noqa: BLE001 — 오프라인·404면 플러그인 안의 목록
        got = None
    _WORRY_CACHE["remote"] = got
    return got


def _plugin_version():
    try:
        return str(json.load(open(os.path.join(HERE, "..", "..", "..", ".claude-plugin", "plugin.json"), encoding="utf-8")).get("version", ""))
    except (OSError, ValueError):
        return ""


def _os_tag():
    return "win" if os.name == "nt" else ("mac" if sys.platform == "darwin" else "etc")


def _worries_done_path():
    return os.path.join(RHWP_HOME, "worries_done.json")


def worries_done():
    try:
        d = json.load(open(_worries_done_path(), encoding="utf-8"))
        return [str(x) for x in d] if isinstance(d, list) else []
    except (OSError, ValueError):
        return []


def record_worry(body):
    """고민 상담 답 하나: 이 PC에 「답한 고민」으로 적고(다른 문서에서도 다시 묻지 않게), 익명으로 보낸다.
    보내는 것은 고민 id·고른 보기·적은 글·플러그인 버전·OS 종류뿐(문서 글·이름·학교는 보내지 않는다). 실패는 조용히 넘긴다."""
    qid = str(body.get("q", ""))[:20]
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,20}", qid):
        return False
    a, t = str(body.get("a", "") or "")[:60], str(body.get("t", "") or "")[:500]
    try:
        os.makedirs(RHWP_HOME, exist_ok=True)
        done = worries_done()
        if qid not in done:
            done.append(qid)
        json.dump(done[-500:], open(_worries_done_path(), "w", encoding="utf-8"), ensure_ascii=False)
    except OSError:
        pass
    if os.environ.get("GONGMUN_NO_SEND"):   # 시험할 때는 밖으로 보내지 않음
        return True
    try:
        import secrets
        import string
        import urllib.request
        doc = "".join(secrets.choice(string.ascii_letters + string.digits) for _ in range(20))
        sv = lambda v: {"stringValue": v}
        payload = {"writes": [{"update": {"name": f"projects/edunote-96bd7/databases/(default)/documents/paper-advice/{doc}",
                                          "fields": {"q": sv(qid), "a": sv(a), "t": sv(t), "v": sv(_plugin_version()), "os": sv(_os_tag())}},
                               "updateTransforms": [{"fieldPath": "at", "setToServerValue": "REQUEST_TIME"}],
                               "currentDocument": {"exists": False}}]}
        req = urllib.request.Request(FIRESTORE_COMMIT, data=json.dumps(payload).encode("utf-8"),
                                     headers={"Content-Type": "application/json", "User-Agent": "5e-gongmun"}, method="POST")
        urllib.request.urlopen(req, timeout=5).read()
    except Exception:  # noqa: BLE001 — 네트워크·권한 거절은 무시(화면에는 고맙다는 말만)
        pass
    return True


def _durations_path():
    return os.path.join(RHWP_HOME, "durations.json")


def _eta_base(pages, comments, groups=0, answers=0):
    """검토 화면의 기본 어림식(초): 20 + 쪽×6 + 의견×7(묶음 의견 12) + 답×3."""
    return 20 + pages * 6 + (comments - groups) * 7 + groups * 12 + answers * 3


def eta_calibration():
    """지난 「AI 수정 요청」이 실제로 걸린 시간으로 어림식을 고친다(기록 3개 이상일 때 실제/어림 비율의 중앙값)."""
    try:
        recs = json.load(open(_durations_path(), encoding="utf-8"))
    except (OSError, ValueError):
        return None
    ratios = sorted(r["sec"] / max(1, _eta_base(r.get("pages", 1), r.get("comments", 0), r.get("groups", 0), r.get("answers", 0)))
                    for r in recs if isinstance(r, dict) and r.get("sec"))
    if len(ratios) < 3:
        return None
    k = ratios[len(ratios) // 2] if len(ratios) % 2 else (ratios[len(ratios) // 2 - 1] + ratios[len(ratios) // 2]) / 2
    k = max(0.3, min(6.0, k))
    return {"base": round(20 * k, 1), "per_page": round(6 * k, 1), "per_comment": round(7 * k, 1), "per_group": round(12 * k, 1),
            "per_answer": round(3 * k, 1), "n": len(ratios)}


def note_sent(rec_dir, body, pages):
    """의견을 보낸 때를 적어 둔다 → 다음 serve가 새 판을 다 그렸을 때 걸린 시간을 계산한다."""
    if body.get("action") != "feedback":
        return
    cs = [c for c in body.get("comments", []) or [] if isinstance(c, dict)]
    try:
        json.dump({"at": time.time(), "pages": pages, "comments": len(cs), "groups": sum(1 for c in cs if len(c.get("pids") or []) > 1),
                   "answers": len(body.get("answers", []) or [])}, open(os.path.join(rec_dir, "sent_at.json"), "w", encoding="utf-8"))
    except OSError:
        pass


def take_sent(rec_dir):
    """지난번 보낸 기록이 있으면 걸린 초를 durations.json(최근 30개)에 더하고 sent_at.json을 지운다(이 프로그램이 만든 임시 파일)."""
    sp = os.path.join(rec_dir, "sent_at.json")
    if not os.path.exists(sp):
        return None
    try:
        d = json.load(open(sp, encoding="utf-8"))
        sec = time.time() - float(d["at"])
    except (OSError, ValueError, KeyError, TypeError):
        sec, d = None, {}
    try:
        os.remove(sp)
    except OSError:
        pass
    if sec is None or not (5 <= sec <= 1800):   # 오래 걸린 것(사용자가 멈췄다 다시 한 경우 등)은 빼 둔다
        return None
    try:
        os.makedirs(RHWP_HOME, exist_ok=True)
        try:
            recs = json.load(open(_durations_path(), encoding="utf-8"))
            recs = recs if isinstance(recs, list) else []
        except (OSError, ValueError):
            recs = []
        recs.append({"sec": round(sec, 1), "pages": d.get("pages", 1), "comments": d.get("comments", 0), "groups": d.get("groups", 0),
                     "answers": d.get("answers", 0)})
        json.dump(recs[-30:], open(_durations_path(), "w", encoding="utf-8"), ensure_ascii=False)
    except OSError:
        pass
    return sec



# ================================================================ 기다리는 동안의 화면 연결(대기 서버·한 일 목록·Claude의 질문)
# 의견을 보내면 검토 서버(serve)는 끝나고 Claude가 작업본을 고친다. 그동안 화면이 「무엇을 하는지」 보고 Claude의 질문에도
# 답할 수 있게, 같은 주소에 작은 대기 서버(relay)를 따로 띄워 둔다. Claude가 고치는 명령(set·arrange·delete…)은
# .기록/진행.jsonl에 한 줄씩 남기고, 대기 서버가 그것을 화면에 보여 준다. 다음 serve가 뜨면 대기 서버는 스스로 물러난다.
def _rec_of(path):
    return os.path.join(os.path.dirname(os.path.abspath(path)), ".기록")


def progress(path, text, kind="ok"):
    """검토 화면의 「한 일」 목록에 한 줄 더한다(kind: ok 끝낸 일 · now 하는 중 · ask 질문 · note 알림)."""
    rec = _rec_of(path)
    if not text or not os.path.isdir(rec):
        return
    try:
        with open(os.path.join(rec, "진행.jsonl"), "a", encoding="utf-8") as f:
            f.write(json.dumps({"t": round(time.time(), 1), "k": kind, "x": re.sub(r"\s+", " ", str(text)).strip()[:240]}, ensure_ascii=False) + "\n")
    except OSError:
        pass


def progress_reset(rec, first=None):
    try:
        with open(os.path.join(rec, "진행.jsonl"), "w", encoding="utf-8") as f:
            if first:
                f.write(json.dumps({"t": round(time.time(), 1), "k": "ok", "x": first}, ensure_ascii=False) + "\n")
    except OSError:
        pass


def read_progress(rec, since=0):
    out = []
    try:
        for ln in open(os.path.join(rec, "진행.jsonl"), encoding="utf-8").read().splitlines():
            try:
                out.append(json.loads(ln))
            except ValueError:
                pass
    except OSError:
        pass
    return out[max(0, since):], len(out)


def _ask_path(rec):
    return os.path.join(rec, "물음.json")


def read_ask(rec):
    try:
        q = json.load(open(_ask_path(rec), encoding="utf-8"))
        return q if isinstance(q, dict) and q.get("id") and not q.get("answer") else None
    except (OSError, ValueError):
        return None


def write_answer(rec, body):
    """화면에서 고른 답을 물음.json에 적는다(ask 명령이 읽어 Claude에게 돌려준다)."""
    q = read_ask(rec)
    a = str(body.get("a", "") or "").strip()[:500]
    if not q or str(body.get("id")) != str(q["id"]) or not a:
        return False
    q["answer"] = a
    q["answered_at"] = time.time()
    tmp = _ask_path(rec) + ".tmp"
    json.dump(q, open(tmp, "w", encoding="utf-8"), ensure_ascii=False)
    os.replace(tmp, _ask_path(rec))
    return True


def _progress_get(rec, path_qs):
    m = re.search(r"since=(\d+)", path_qs)
    lines, n = read_progress(rec, int(m.group(1)) if m else 0)
    return json.dumps({"lines": lines, "n": n, "ask": read_ask(rec)}, ensure_ascii=False)


def _relay_info(rec):
    try:
        return json.load(open(os.path.join(rec, "relay.json"), encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _port_free(port):
    import socket
    s_ = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s_.bind(("127.0.0.1", port))
        return True
    except OSError:
        return False
    finally:
        s_.close()


def stop_relay(rec, wait_s=3.0):
    """떠 있는 대기 서버를 내린다(새 판 serve·finish가 같은 주소를 쓰기 전에). 없으면 그냥 돌아온다."""
    import urllib.request
    info = _relay_info(rec)
    if not info:
        return False
    port = int(info.get("port", 0) or 0)
    try:
        req = urllib.request.Request(f"http://127.0.0.1:{port}/__stop?token={info.get('token', '')}", data=b"{}", method="POST")
        urllib.request.urlopen(req, timeout=1.5).read()
    except Exception:  # noqa: BLE001
        pass
    t_end = time.time() + wait_s
    while time.time() < t_end and port and not _port_free(port):
        time.sleep(0.1)
    if port and not _port_free(port) and info.get("pid"):   # 대답이 없으면 그 프로세스를 끝낸다(이 프로그램이 띄운 것만)
        try:
            import signal
            os.kill(int(info["pid"]), signal.SIGTERM)
        except Exception:  # noqa: BLE001
            pass
        t_end = time.time() + 2
        while time.time() < t_end and not _port_free(port):
            time.sleep(0.1)
    try:
        os.remove(os.path.join(rec, "relay.json"))   # 대기 서버가 남긴 임시 파일
    except OSError:
        pass
    return True


def relay_alive(rec):
    import urllib.request
    info = _relay_info(rec)
    if not info:
        return None
    try:
        urllib.request.urlopen(f"http://127.0.0.1:{int(info['port'])}/ver", timeout=1.5).read()
        return info
    except Exception:  # noqa: BLE001
        return None


def spawn_relay(path, port, ver, kind="feedback"):
    """대기 서버를 따로 띄운다(Claude의 명령이 끝나도 살아 있게). 2초 안에 뜨면 True."""
    rec = _rec_of(path)
    args = [sys.executable, os.path.abspath(__file__), "relay", os.path.abspath(path), "--port", str(port), "--ver", str(ver), "--kind", kind]
    kw = dict(stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, close_fds=True, cwd=os.path.dirname(os.path.abspath(path)))
    if os.name == "nt":
        kw["creationflags"] = 0x00000008 | 0x00000200   # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP(창 없이, Claude 명령이 끝나도 남게)
    else:
        kw["start_new_session"] = True
    try:
        subprocess.Popen(args, **kw)
    except OSError:
        return False
    t_end = time.time() + 3
    while time.time() < t_end:
        if _relay_info(rec):
            return True
        time.sleep(0.1)
    return False


def cmd_relay(path, port, ver, kind="feedback", ttl=3 * 3600):
    """대기 서버 본체(paper.py relay). 사용자는 보통 이것을 직접 부르지 않는다."""
    import secrets
    rec = _rec_of(path)
    token = secrets.token_hex(8)
    stop = threading.Event()
    page_file = os.path.join(rec, "page.html")

    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _send(self, code, body, ctype="application/json"):
            b = body.encode("utf-8") if isinstance(body, str) else body
            self.send_response(code)
            self.send_header("Content-Type", ctype + "; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)

        def _json(self):
            try:
                return json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0) or 0)).decode("utf-8") or "{}")
            except ValueError:
                return {}

        def do_GET(self):
            p = self.path.split("?")[0]
            if p == "/ver":
                return self._send(200, json.dumps({"v": ver, "ready": False, "done": False, "relay": True, "kind": kind}))
            if p == "/progress":
                return self._send(200, _progress_get(rec, self.path))
            if p in ("/", "/index.html"):
                try:
                    return self._send(200, open(page_file, "rb").read(), "text/html")
                except OSError:
                    return self._send(200, WAIT_PAGE, "text/html")
            if p == "/worries":
                return self._send(200, json.dumps(_worries_local(), ensure_ascii=False))
            self._send(404, "{}")

        def do_POST(self):
            p = self.path.split("?")[0]
            if p == "/__stop":
                if f"token={token}" in self.path:
                    self._send(200, "{}")
                    stop.set()
                    return
                return self._send(403, "{}")
            body = self._json()
            if p == "/answer":
                ok = write_answer(rec, body)
                return self._send(200 if ok else 409, json.dumps({"ok": ok}))
            if p == "/worry":
                try:
                    ok = record_worry(body)
                except Exception:  # noqa: BLE001
                    ok = False
                return self._send(200 if ok else 400, json.dumps({"ok": ok}))
            if p in ("/edit", "/locks", "/fixed", "/feedback", "/exact"):
                return self._send(503, json.dumps({"ok": False, "reason": "Claude가 고치는 중이에요. 새 판이 오면 다시 해 주세요"}, ensure_ascii=False))
            self._send(404, "{}")

    try:
        srv = ThreadingHTTPServer(("127.0.0.1", int(port)), H)
    except OSError:
        return {"ok": False, "reason": "주소가 쓰이는 중"}
    json.dump({"pid": os.getpid(), "port": int(port), "token": token, "ver": ver, "at": time.time()},
              open(os.path.join(rec, "relay.json"), "w", encoding="utf-8"))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    t_end = time.time() + ttl
    while not stop.is_set() and time.time() < t_end:
        if not os.path.isdir(rec):   # 확정 뒤 작업 폴더가 정리되면 끝
            break
        stop.wait(2)
    srv.shutdown()
    srv.server_close()
    info = _relay_info(rec)
    if info and info.get("token") == token:
        try:
            os.remove(os.path.join(rec, "relay.json"))
        except OSError:
            pass
    return {"ok": True}


def cmd_ask(path, spec, wait_s=600, cancel=False):
    """검토 화면에 Claude의 질문을 띄우고 답을 기다린다(paper.py ask). 사용자가 화면에서 고르면 그 답을 돌려준다.
    검토 화면이 없으면 곧바로 ok:false → 채팅(AskUserQuestion)으로 묻는다."""
    import uuid
    rec = _rec_of(path)
    if cancel:
        q = read_ask(rec)
        if q:
            q["answer"] = "(Claude 창에서 답함)"
            json.dump(q, open(_ask_path(rec), "w", encoding="utf-8"), ensure_ascii=False)
            progress(path, "Claude 창에서 답을 받았어요", "ok")
        return {"ok": True, "cancelled": bool(q)}
    if not relay_alive(rec):
        sv = {}
        try:
            sv = json.load(open(os.path.join(rec, "serve.json"), encoding="utf-8"))
        except (OSError, ValueError):
            pass
        if not sv.get("port") or not _port_free(int(sv["port"])) or not spawn_relay(path, int(sv["port"]), int(sv.get("ver", 0))):
            return {"ok": False, "event": "no_screen", "note": "검토 화면이 떠 있지 않습니다. AskUserQuestion으로 채팅에서 물으세요."}
    if isinstance(spec, list):
        spec = spec[0] if spec else {}
    qtext = str(spec.get("question") or spec.get("q") or "").strip()
    if not qtext:
        return {"ok": False, "reason": "질문(question)이 비었습니다"}
    opts = []
    for o in spec.get("options", []) or []:
        if isinstance(o, str):
            o = {"label": o}
        if isinstance(o, dict) and str(o.get("label", "")).strip():
            opts.append({"label": str(o["label"]).strip()[:80], "description": str(o.get("description", "") or "").strip()[:200]})
    q = {"id": uuid.uuid4().hex[:10], "q": qtext[:600], "header": str(spec.get("header", "") or "")[:30], "options": opts[:6],
         "other": spec.get("other", True) is not False, "t": time.time()}
    json.dump(q, open(_ask_path(rec), "w", encoding="utf-8"), ensure_ascii=False)
    progress(path, qtext[:120], "ask")
    t_end = time.time() + wait_s
    while time.time() < t_end:
        try:
            cur = json.load(open(_ask_path(rec), encoding="utf-8"))
        except (OSError, ValueError):
            cur = {}
        if cur.get("id") != q["id"]:
            return {"ok": False, "event": "replaced", "note": "다른 질문이 그 자리를 차지했습니다"}
        if cur.get("answer"):
            a = cur["answer"]
            progress(path, f"답을 받았어요: {a}", "ok")
            return {"ok": True, "answer": a, "via": "page" if a != "(Claude 창에서 답함)" else "chat",
                    "note": "이 답대로 이어서 고치고, 끝나면 곧바로 serve를 다시 띄운다."}
        time.sleep(0.4)
    cur = read_ask(rec)
    if cur and cur.get("id") == q["id"]:
        cur["answer"] = "(시간이 지나 채팅으로 물음)"
        json.dump(cur, open(_ask_path(rec), "w", encoding="utf-8"), ensure_ascii=False)
    progress(path, "화면에서 답이 없어 Claude 창에서 물어요", "note")
    return {"ok": False, "event": "timeout", "note": "화면에서 답이 없었습니다. AskUserQuestion으로 채팅에서 같은 질문을 하세요."}


def describe_cmd(cmd, a, res):
    """고치는 명령을 「한 일」 한 줄로(검토 화면이 보여 줌)."""
    n = lambda k: len(res.get(k) or []) if isinstance(res, dict) else 0
    return {"arrange": "문서 뼈대를 다시 짰어요", "table": "표 내용을 고쳤어요", "delete-section": "장 하나를 지웠어요",
            "clone": "문단을 하나 더 만들었어요", "break": "쪽 나눔을 고쳤어요", "emph": "강조를 넣었어요",
            "clone-row": "표에 줄을 더했어요", "delete-row": "표에서 줄을 지웠어요", "clone-col": "표에 칸을 더했어요", "delete-col": "표에서 칸을 지웠어요",
            "keep": "문단이 쪽에서 갈라지지 않게 묶었어요", "valign": "표 칸 정렬을 고쳤어요",
            "fit": "쪽에 맞게 줄 간격·자간을 다듬었어요", "finalize": "확정본을 한글 파일로 저장했어요", "verify": "마지막 검사를 했어요",
            "delete": f"문단 {len([x for x in a[2:] if re.fullmatch(r'p[0-9]+', x)])}개를 지웠어요"}.get(cmd)


WAIT_PAGE = """<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>그리는 중</title>
<style>body{margin:0;height:100vh;display:grid;place-items:center;font:15px/1.6 -apple-system,"Malgun Gothic",sans-serif;color:#4a4d58;background:#f6f7fa}
.o{width:44px;height:44px;border-radius:50%;background:conic-gradient(#5a6d9c,#93a3c9,#c9d3ec,#5a6d9c);animation:s 1.4s linear infinite;margin:0 auto 14px;position:relative}
.o:after{content:"";position:absolute;inset:5px;border-radius:50%;background:#f6f7fa}@keyframes s{to{transform:rotate(1turn)}}</style></head>
<body><div><div class="o"></div>초안을 한글로 그리고 있어요…</div>
<script>setInterval(async()=>{try{const r=await fetch('/ver',{cache:'no-store'});const j=await r.json();if(j.ready)location.reload()}catch(e){}},1200)</script></body></html>"""


def cmd_serve(path, open_browser=True, timeout_min=180):
    ses = Session(path)
    ver = next_version(ses.rec)
    flags = {"ready": False, "last_poll": 0.0, "started": 0.0}
    page_box, latest, got, done = {"html": WAIT_PAGE}, {}, {}, threading.Event()
    import time as _t

    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _send(self, code, body, ctype="application/json"):
            b = body.encode("utf-8") if isinstance(body, str) else body
            self.send_response(code)
            self.send_header("Content-Type", ctype + "; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)

        def _json(self):
            return json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))).decode("utf-8"))

        def do_GET(self):
            p = self.path.split("?")[0]
            if p == "/ver":   # 열려 있는 검토 화면이 「새 판 나왔나?」를 묻는 곳
                flags["last_poll"] = _t.time()
                return self._send(200, json.dumps({"v": ver, "ready": flags["ready"], "done": False}))
            if p in ("/", "/index.html"):
                return self._send(200, page_box["html"], "text/html")
            if p == "/progress":
                return self._send(200, _progress_get(ses.rec, self.path))
            if p == "/cmp":   # 판 비교: 지난 판 쪽 그림과 바뀐 곳
                if not flags["ready"]:
                    return self._send(503, '{"ok":false,"reason":"아직 그리는 중입니다"}')
                try:
                    n = int(re.search(r"v=(\d+)", self.path).group(1))
                    res = ses.compare(n, latest["st"]["rows"])
                except Exception as e:  # noqa: BLE001
                    res = {"ok": False, "reason": f"지난 판을 그리지 못했습니다: {e}"}
                return self._send(200, json.dumps(res, ensure_ascii=False))
            if p == "/worries":   # 고민 목록: 사이트 것(3초 안) 아니면 플러그인 안의 것
                return self._send(200, json.dumps(_worries_remote() or _worries_local(), ensure_ascii=False))
            self._send(404, "{}")

        def do_POST(self):
            if self.path == "/answer":   # 대기 서버가 내려간 틈에 온 질문 답도 받는다
                try:
                    ok = write_answer(ses.rec, self._json())
                except Exception:  # noqa: BLE001
                    ok = False
                return self._send(200 if ok else 409, json.dumps({"ok": ok}))
            if self.path == "/worry":   # 고민 상담 답(새 판을 그리는 중에도 받는다)
                try:
                    ok = record_worry(self._json())
                except Exception:  # noqa: BLE001
                    ok = False
                return self._send(200 if ok else 400, json.dumps({"ok": ok}))
            if not flags["ready"]:
                return self._send(503, '{"ok":false,"reason":"아직 그리는 중입니다"}')
            try:
                body = self._json()
            except Exception:
                return self._send(400, "{}")
            if self.path == "/edit":
                ok, why = ses.apply_edit(body.get("pid"), body.get("text", ""), body.get("old"), bool(body.get("unlock")))
                if not ok:
                    msg = {"locked": "마감한 문장이라 고치지 않았어요. 마감을 풀고 고칠 수 있어요.",
                           "notfound": "그 문장을 작업본에서 찾지 못했어요. 화면을 새 판으로 맞췄으니 다시 고쳐 주세요."}[why]
                    return self._send(409, json.dumps({"ok": False, "code": why, "reason": msg, "state": ses.state(ver, changed, lock_warn) if why == "notfound" else None}, ensure_ascii=False))
                if body.get("render") is False:   # 연달아 고칠 때는 마지막에 한 번만 그린다
                    return self._send(200, '{"ok":true}')
                s2 = ses.state(ver, changed, lock_warn)
                latest["st"] = s2
                page_box["html"] = build_page(s2, vt, wz)   # 새로 고쳐도 고친 글이 보이게
                return self._send(200, json.dumps({"ok": True, "state": s2}, ensure_ascii=False))
            if self.path == "/exact":   # 「한글로 정확히 보기」: 이때만 한글을 켠다
                s2 = ses.state(ver, changed, lock_warn, exact=True)
                return self._send(200, json.dumps({"ok": True, "state": s2}, ensure_ascii=False))
            if self.path == "/locks":
                ses.change_locks(body.get("lock", []), body.get("unlock", []))
                return self._send(200, json.dumps({"ok": True, "locks": ses.locks()}, ensure_ascii=False))
            if self.path == "/fixed":
                json.dump(body.get("fixed", {}), open(ses.fixed_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
                s2 = ses.state(ver, changed, lock_warn)
                latest["st"] = s2
                return self._send(200, json.dumps({"ok": True, "state": {"warnings": s2["warnings"]}}, ensure_ascii=False))
            if self.path == "/feedback":
                note_sent(ses.rec, body, (latest.get("st") or {}).get("pages", 1))
                cs_ = [c for c in body.get("comments", []) or [] if isinstance(c, dict)]
                bits = [f"의견 {len(cs_)}개" if cs_ else "", f"답 {len(body.get('answers') or [])}개" if body.get("answers") else "",
                        "전체 의견" if str(body.get("overall", "")).strip() else "", f"직접 고친 곳 {len(ses.edited)}곳" if ses.edited else ""]
                progress_reset(ses.rec, ("확정 요청을 받았어요" if body.get("action") == "confirm" else "보낸 것을 받았어요") + "".join(f" · {b}" for b in bits if b))
                progress(ses.path, "Claude가 읽고 고칠 곳을 정하는 중", "now")
                try:
                    open(os.path.join(ses.rec, "page.html"), "w", encoding="utf-8").write(page_box["html"])   # 기다리다 새로 고쳐도 같은 화면
                except OSError:
                    pass
                got.update(body)
                self._send(200, '{"ok":true}')
                done.set()
                return
            self._send(404, "{}")

    # 0) 지난 판 뒤에 띄운 대기 서버가 같은 주소를 쥐고 있으면 내린다
    stop_relay(ses.rec)
    # 1) 정해진 포트를 먼저 연다(그리는 동안에도 열린 화면이 「그리는 중」을 알 수 있게)
    srv = None
    for p in (_fixed_port(os.path.dirname(ses.dir)), 0):
        try:
            srv = ThreadingHTTPServer(("127.0.0.1", p), H)
            break
        except OSError:
            continue
    url = f"http://127.0.0.1:{srv.server_address[1]}/"
    print(f"시안 주소: {url}", flush=True)
    try:
        json.dump({"port": srv.server_address[1], "ver": ver}, open(os.path.join(ses.rec, "serve.json"), "w", encoding="utf-8"))
    except OSError:
        pass
    progress(ses.path, f"v{ver} 쪽 그림을 그리는 중", "now")
    flags["started"] = _t.time()
    threading.Thread(target=srv.serve_forever, daemon=True).start()

    # 2) 판을 만들고 그린다
    lock_warn = enforce_locks(ses.path, ses.rec)
    prev = os.path.join(ses.rec, f"v{ver - 1}.hwpx")
    changed = set()
    if os.path.exists(prev):
        _, _, pp = model(prev)
        _, _, cp = model(ses.path)
        before = {p["text"] for p in pp}
        changed = {p["text"] for p in cp if p["text"] not in before}
    shutil.copyfile(ses.path, os.path.join(ses.rec, f"v{ver}.hwpx"))
    st = ses.state(ver, changed, lock_warn)
    latest["st"] = st
    vt, wz = _versions_text(ses.rec, ver - 1), _worries_local()
    page_box["html"] = build_page(st, vt, wz)
    flags["ready"] = True
    if ver > 1 and st["view"]["kind"] in ("rhwp", "hangul"):   # 「비교」를 누르면 바로 뜨게 지난 판을 미리 그려 둔다
        threading.Thread(target=lambda: _quiet(ses.old_view, ver - 1), daemon=True).start()
    took = take_sent(ses.rec)   # 지난번 「AI 수정 요청」부터 이 판이 화면에 뜰 때까지 걸린 시간(다음 어림에 씀)
    if took and eta_calibration() != st.get("eta"):
        st["eta"] = eta_calibration()
        page_box["html"] = build_page(st, vt, wz)

    # 3) 이미 열린 검토 화면이 있으면(지난 판에서 기다리던 화면이 /ver를 묻는다) 새 창을 열지 않는다
    if open_browser:
        _t.sleep(3.5)
        if flags["last_poll"] < flags["started"]:
            webbrowser.open(url)
    progress(ses.path, f"v{ver} 판이 나왔어요", "ok")
    finished = done.wait(timeout_min * 60)
    _t.sleep(0.3)   # 화면이 「보냈어요」를 받을 틈
    port_ = srv.server_address[1]
    srv.shutdown()
    srv.server_close()
    relay_ok = spawn_relay(ses.path, port_, ver, "confirm" if got.get("action") == "confirm" else "feedback") if finished else False
    st = latest["st"]
    result = {"ok": True, "version": ver, "worksheet": ses.path, "url": url, "pages_render": st["pages"],
              "warnings": st["warnings"], "edited": ses.edited}
    if finished:
        result["screen"] = ("검토 화면이 기다리는 동안 고치는 명령마다 「한 일」이 한 줄씩 뜬다. 사용자에게 물을 것이 생기면 AskUserQuestion 대신 "
                            "`paper.py ask <작업본> @물음.json`(백그라운드)으로 화면에 띄운다." if relay_ok else
                            "대기 화면 연결을 띄우지 못했다. 물을 것은 AskUserQuestion으로 채팅에서 묻는다.")
    if not finished:
        result["event"] = "timeout"
        return result
    _, _, paras = model(ses.path)
    by = {p["pid"]: p for p in paras}
    rowno = {r["pid"]: r for r in st["rows"]}
    got["comments"] = [c if isinstance(c, dict) else {"pid": None, "text": str(c)} for c in got.get("comments", []) or []]
    for c in got["comments"]:
        c.setdefault("pid", None)
        c.setdefault("text", "")
    locks = ses.locks()
    for txt in got.get("lock", []):
        if txt not in locks:
            locks.append(txt)
    locks = [x for x in locks if x not in set(got.get("unlock", []))]
    ses.save_locks(locks, auto=set(ses.auto_locks()) - set(got.get("lock", [])))
    if "fixed" in got:
        json.dump(got["fixed"], open(ses.fixed_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for c in got["comments"]:   # 작업기록에서 「어느 문장의 의견인지」 보이게(묶음이면 범위 이름도)
        c["para"] = (by.get(c.get("pid")) or {}).get("text", "")[:80]
        if isinstance(c.get("pids"), list) and len(c["pids"]) > 1:
            c["pids"] = [str(x) for x in c["pids"]]
            c["range"] = str(c.get("range") or "")[:80]
            c["para"] = (c["range"] + " · " if c["range"] else "") + c["para"]
        else:
            c.pop("pids", None)
            c.pop("range", None)
    json.dump(got, open(os.path.join(ses.dir, f"피드백_v{ver}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    confirm = got.get("action") == "confirm"
    result.update({
        "event": "confirm" if confirm else "feedback",
        "comments": [dict({"pid": c["pid"], "no": rowno.get(c["pid"], {}).get("no"), "page": rowno.get(c["pid"], {}).get("page"),
                           "para": (by.get(c["pid"]) or {}).get("text", "")[:400], "text": c["text"]},
                          **({"pids": c["pids"], "range": c.get("range", ""), "paras_count": len(c["pids"]),
                              "nos": [rowno.get(x, {}).get("no") for x in c["pids"]]} if c.get("pids") else {}))
                     for c in got.get("comments", [])],
        "overall": got.get("overall", ""), "locked": locks, "fixed": got.get("fixed", ses.fixed()),
        "answers": [a for a in got.get("answers", []) or [] if isinstance(a, dict) and str(a.get("a", "")).strip()],
        "note": ("확정: SKILL D 순서대로 `paper.py finalize <작업본> <작업 폴더/제목_1.0.hwpx>` → verify → 곧바로 `paper.py finish <작업본> <최종.hwpx>`(검토 화면이 기다리고 있음)."
                 if confirm else
                 "answers(확인할 것에 대한 답)를 반영하고, 답한 질문은 시안/질문.json에서 뺀다. 직접 수정은 이미 작업본에 반영됨. 마감한 문단의 글과 고정 사항 값은 바꾸지 말 것(단 사용자가 이 의견에서 고정 사항의 새 값을 직접 적었으면 그것이 사용자의 결정이다: 고정.json을 그 값으로 고치고 반영한 뒤 보고에 적는다). pid는 이 판 기준. "
                 "고친 뒤 곧바로 serve를 다시 실행할 것 — 사용자의 검토 화면이 같은 주소에서 새 판을 기다리고 있다(새 창은 열리지 않음)."),
    })
    return result


# ================================================================ 준비 점검(처음 한 번)
def cmd_ready(work):
    """처음에 권한이 필요한 일을 한 번씩 미리 해 본다. 「허용」 창이 작업 첫 1분 안에 몰려서 뜨고, 뒤에서는 다시 묻지 않게."""
    work = os.path.abspath(work)
    out = {"ok": True, "folder": work, "checks": []}
    add = lambda name, ok, note="": out["checks"].append({"name": name, "ok": bool(ok), "note": note})
    os.makedirs(work, exist_ok=True)
    probe = os.path.join(work, ".준비점검.txt")
    try:
        open(probe, "w", encoding="utf-8").write("5E_공문서 준비 점검")
        add("작업 폴더 쓰기", True)
    except OSError as e:
        add("작업 폴더 쓰기", False, str(e))
    add("휴지통으로 옮기기", to_trash(probe), "확정 뒤 작업 중 파일을 지우지 않고 휴지통으로 옮길 때 씁니다")
    try:
        srv = ThreadingHTTPServer(("127.0.0.1", _fixed_port(work)), BaseHTTPRequestHandler)
        srv.server_close()
        add("검토 화면 주소", True, f"http://127.0.0.1:{_fixed_port(work)}/")
    except OSError:
        add("검토 화면 주소", True, "정해진 주소가 쓰이는 중이라 다른 주소를 씁니다(새 판마다 창이 새로 열릴 수 있음)")
    if hangul_available():
        add("한글", True, "검토 중에는 한글을 켜지 않습니다(rhwp로 그림). 확정할 때 한 번만 켜니, 그때 「접근 허용」이 뜨면 [모두 허용]을 눌러 주세요. 창을 아예 없애려면 README의 한컴 보안 모듈 등록을 따르세요")
        rhwp_ready(install=True)
    else:
        ok = bool(rhwp_ready(install=True))   # 처음 한 번 rhwp(약 33MB)를 받아 둔다
        add("한글 없이 그리기(rhwp)", True, "한글이 없는 PC라 rhwp로 실제에 가깝게 그립니다(처음 한 번 내려받음)" if ok
            else "rhwp를 받지 못해 근사 그림(kordoc)으로 그립니다. 쪽수·줄바꿈이 실제와 다를 수 있습니다")
    out["ok"] = all(c["ok"] for c in out["checks"])
    out["note"] = ("사용자에게: 지금 뜬 허용 창은 처음 한 번뿐이니 「항상 허용」(Claude)·「모두 허용」(한글)을 눌러 달라고 짧게 알린다. "
                   "이후 검토·확정·폴더 열기까지 같은 명령만 쓰므로 다시 묻지 않는다.")
    return out


# ================================================================ 줄 머리 기호·내어쓰기
BULLET_CHARS = "❍○◦●□■▢◆◇▷▶▸•·ㆍ∙‧※＊*\\-–—"
_NUM_MARK = r"(?:[ⅠⅡⅢⅣⅤⅥⅦⅧⅨⅩ]+\.?|\d{1,2}[.)]|[가나다라마바사아자차카타파하][.)]|\(\d{1,2}\)|\([가나다라마바사아자차카타파하]\)|[①-⑳]|[㉮-㉻])"
# 기호 바로 뒤에 같은 글자가 오면 기호가 아니다(「○○중학교」「--」 같은 빈칸·줄)
_MARK_RE = re.compile(r"^(\s*)([%s]|%s)(?!\2)(\s*)(?=\S)" % (BULLET_CHARS, _NUM_MARK))
_LABEL_REST = re.compile(r"([^:：]{1,24}?)([:：]\s+)(?=\S)")


def indent_targets(paras, pids=None, bullet_only=False, label_max=5):
    """내어쓰기를 맞출 문단과 커서 자리. [(pid, 글, 커서 자리(글자 수), "label"|"bullet")] — 문서 순서."""
    out = []
    for p in paras:
        if p["table"] or p["outer"] != p["pid"] or (pids and p["pid"] not in pids):
            continue
        t = p["text"]
        m = _MARK_RE.match(t)
        if not m or m.end() >= len(t):
            continue
        lm = None if bullet_only else _LABEL_REST.match(t, m.end())
        if lm and len(re.sub(r"\s", "", lm.group(1))) <= label_max:
            out.append((p["pid"], t, lm.end(), "label"))
        else:
            out.append((p["pid"], t, m.end(), "bullet"))
    return out


def cmd_indent(path, pids=None, bullet_only=False, label_max=5):
    """한글에서 문단마다 내용 시작 자리에 커서를 두고 Shift+Tab(ParagraphShapeIndentAtCaret)을 실행한다.
    양식에 박힌 고정 내어쓰기 값과 달리, 그 문단의 글꼴·장평·양쪽 정렬이 반영된 실제 위치에 둘째 줄이 맞는다."""
    path = os.path.abspath(path)
    if not hangul_available():
        return {"ok": False, "reason": "내어쓰기 맞추기는 한글이 있어야 합니다(커서 위치를 한글이 잰다).",
                "hint": "한글이 없는 PC에서는 건너뛰고, 사용자에게 한글에서 그 줄의 내용 앞에 커서를 두고 Shift+Tab을 누르라고 알립니다."}
    if os.path.exists(_base_path(path)):
        # 지난 fit이 바꾼 줄간격·자간을 먼저 되돌린다. 한글이 다시 저장하면 모양 번호가 바뀌어 fit 기준을 버려야 하는데,
        # 되돌리지 않고 버리면 다음 fit이 이미 줄어든 자간 위에 또 줄인다(최대 -10%가 두 번).
        _restore_base(path)
    _, _, paras = model(path)
    tg = indent_targets(paras, set(pids or []), bullet_only, label_max)
    if not tg:
        return {"ok": True, "aligned": 0, "label": 0, "bullet": 0, "missed": [], "note": "맞출 기호 줄이 없습니다."}

    def job(hwp):
        if not hwp.Open(path, "HWPX", "forceopen:true"):
            raise RuntimeError("한글이 작업본을 열지 못함")
        done, missed = [], []
        try:
            hwp.MovePos(2, 0, 0)   # 문서 처음. 대상은 문서 순서라 앞으로만 찾는다(같은 글이 여러 번 나와도 차례대로 잡힌다)
            for pid, t, k, kind in tg:
                lead = len(t) - len(t.lstrip())
                key = t[lead:lead + 24]
                ps = hwp.HParameterSet.HFindReplace
                hwp.HAction.GetDefault("RepeatFind", ps.HSet)
                ps.FindString = key
                ps.Direction = hwp.FindDir("Forward")
                ps.IgnoreMessage = 1
                ps.FindType = 1
                if not hwp.HAction.Execute("RepeatFind", ps.HSet):
                    missed.append({"pid": pid, "text": t.strip()[:30]})
                    continue
                lst, para, _pos = hwp.GetPos()
                hwp.HAction.Run("Cancel")
                hwp.SetPos(lst, para, k)
                hwp.HAction.Run("ParagraphShapeIndentAtCaret")
                hwp.SetPos(lst, para, len(t))   # 문단 끝으로: 다음 찾기는 그 뒤부터
                done.append(kind)
            hwp.SaveAs(path + ".indent", "HWPX", "")
        finally:
            hwp.Clear(1)
        return done, missed

    done, missed = HANGUL.run(job)
    os.replace(path + ".indent", path)
    bp = _base_path(path)   # 한글이 다시 저장하면 문단·글자 모양 번호가 바뀐다: 옛 fit 기준은 버린다
    if os.path.exists(bp):
        os.remove(bp)
    res = {"ok": True, "aligned": len(done), "label": done.count("label"), "bullet": done.count("bullet"), "missed": missed}
    if missed:
        res["note"] = "못 찾은 문단은 한글에서 그 줄의 내용 앞에 커서를 두고 Shift+Tab을 눌러 맞춥니다."
    return res


def _strip_lead(path, pids):
    """set_texts는 새 글이 공백 없이 시작하면 원래 앞 공백을 남긴다. 줄 시작을 0칸으로 할 문단은 그 앞 공백을 직접 뺀다."""
    infos, data, paras = model(path)
    n = 0
    for sec in hx.sections(data):
        t, out, pos = data[sec].decode("utf-8"), [], 0
        for p in sorted((q for q in paras if q["sec"] == sec and q["pid"] in pids), key=lambda q: q["start"]):
            seg = t[p["start"]:p["end"]]
            seg2 = re.sub(r"<hp:t>\s+</hp:t>", "<hp:t></hp:t>", seg)          # 공백만 든 앞 조각
            seg2 = re.sub(r"(<hp:t>)\s+(?=\S)", r"\1", seg2, count=1)          # 첫 글 조각의 앞 공백
            n += seg2 != seg
            out += [t[pos:p["start"]], seg2]
            pos = p["end"]
        out.append(t[pos:])
        data[sec] = "".join(out).encode("utf-8")
    hx.save(path, infos, data)
    return n


def cmd_bullets(path, mapping=None, lead=None, space=False):
    """본문 줄 머리 기호를 들여쓰기(앞 공백 수)별로 세고, mapping({"❍": "□"})이 있으면 줄 머리의 그 기호만 바꾼다.
    lead({"□": 0, "○": 2})는 기호마다 줄 시작 칸을, space는 기호와 글 사이 한 칸을 맞춘다."""
    _, _, paras = model(path)
    rows, changes, zero = {}, {}, set()
    for p in paras:
        if p["table"] or p["outer"] != p["pid"]:
            continue
        m = _MARK_RE.match(p["text"])
        if not m:
            continue
        ws, mark, gap, text = m.group(1), m.group(2), m.group(3), p["text"]
        if mapping and mark in mapping:
            mark = mapping[mark]
        if lead and mark in lead:
            ws = " " * lead[mark]
        if space:
            gap = " "
        new = ws + mark + gap + text[m.end():]
        if new != text:
            text = changes[p["pid"]] = new
            if not ws and m.group(1):
                zero.add(p["pid"])
        key = (len(ws), mark if len(mark) == 1 and mark in BULLET_CHARS.replace("\\", "") else re.sub(r"[0-9가-하ⅠⅡⅢⅣⅤⅥⅦⅧⅨⅩ]+", "n", mark))
        r = rows.setdefault(key, {"indent": key[0], "bullet": key[1], "count": 0, "sample": text.strip()[:24]})
        r["count"] += 1
    missing = set_texts(path, changes) if changes else []
    if zero:
        _strip_lead(path, zero)
    levels = sorted(rows.values(), key=lambda r: (r["indent"], -r["count"]))
    res = {"ok": not missing, "levels": levels, "changed": len(changes) - len(missing)}
    by_indent, by_mark = {}, {}
    for r in levels:
        by_indent.setdefault(r["indent"], []).append(r["bullet"])
        by_mark.setdefault(r["bullet"], []).append(r["indent"])
    warn = [f"들여쓰기 {i}칸에 기호가 여럿: {' '.join(b)}" for i, b in by_indent.items() if len(b) > 1]
    warn += [f"기호 {b}가 서로 다른 위계(들여쓰기 {', '.join(map(str, i))}칸)에 쓰임" for b, i in by_mark.items() if len(i) > 1]
    if warn:
        res["warnings"] = warn
    if changes:
        res["note"] = "기호·앞 공백이 달라졌으니 확정 전에 indent를 돌려 내어쓰기를 다시 맞춥니다."
    return res


def cmd_table_pad(path, lr=510, tb=283):
    """내용 표 칸의 안쪽 여백을 넓힌다. 글이 40자 이하인 작은 표(제목·장·절 상자, 띠)는 건드리지 않는다(▶·▼가 든 도식은 넣는다)."""
    infos, data = hx.load(path)
    tables = cells = skipped = 0

    def wider(m):
        v = {k: int(x) for k, x in re.findall(r'(left|right|top|bottom)="(\d+)"', m.group())}
        return '<%s left="%d" right="%d" top="%d" bottom="%d"/>' % (
            m.group(1), max(v.get("left", 0), lr), max(v.get("right", 0), lr), max(v.get("top", 0), tb), max(v.get("bottom", 0), tb))
    for sec in hx.sections(data):
        t, out, pos = data[sec].decode("utf-8"), [], 0
        for m in re.finditer(r"<hp:tbl ", t):
            if m.start() < pos:   # 표 안의 표는 바깥 표와 함께
                continue
            depth, end = 0, None
            for k in re.finditer(r"<hp:tbl |</hp:tbl>", t[m.start():]):
                depth += 1 if k.group().startswith("<hp:tbl") else -1
                if depth == 0:
                    end = m.start() + k.end()
                    break
            if end is None:
                continue
            seg = t[m.start():end]
            txt = re.sub(r"<[^>]+>", "", seg)
            if len(NORM.sub("", txt)) <= 40 and "▶" not in txt and "▼" not in txt:
                skipped += 1
                continue
            seg = re.sub(r'(<hp:tc [^>]*?hasMargin=")0"', r'\g<1>1"', seg)
            seg, n = re.subn(r"<(hp:cellMargin) [^>]*/>", wider, seg)
            seg = re.sub(r"<(hp:inMargin) [^>]*/>", wider, seg, count=1)
            tables, cells = tables + 1, cells + n
            out += [t[pos:m.start()], seg]
            pos = end
        out.append(t[pos:])
        data[sec] = "".join(out).encode("utf-8")
    hx.save(path, infos, data)
    return {"ok": True, "tables": tables, "cells": cells, "skipped": skipped,
            "note": "행 높이가 늘어 쪽수가 달라질 수 있습니다. 확정(finalize) 때 다시 맞춥니다."}


# ================================================================ 마무리(확정 뒤)
def to_trash(p):
    """지우지 않고 휴지통으로. 윈도우는 휴지통(되살리기 가능), 맥은 ~/.Trash."""
    if not os.path.exists(p):
        return False
    if os.name == "nt":
        q = p.replace("'", "''")
        kind = "DeleteDirectory" if os.path.isdir(p) else "DeleteFile"
        r = subprocess.run(["powershell", "-NoProfile", "-Command",
                            f"Add-Type -AssemblyName Microsoft.VisualBasic; [Microsoft.VisualBasic.FileIO.FileSystem]::{kind}('{q}','OnlyErrorDialogs','SendToRecycleBin')"],
                           capture_output=True, text=True)
        return r.returncode == 0 and not os.path.exists(p)
    trash = os.path.expanduser("~/.Trash")
    if not os.path.isdir(trash):
        return False
    base = os.path.basename(p.rstrip("/\\"))
    dst, i = os.path.join(trash, base), 1
    while os.path.exists(dst):
        i += 1
        dst = os.path.join(trash, f"{base} {i}")
    try:
        shutil.move(p, dst)
    except OSError:   # 휴지통에 쓸 권한이 없는 실행 환경(다른 AI의 샌드박스 등): 지우지 않고 그대로 둔다
        return False
    return True


def reveal(p):
    """탐색기(Finder)에서 그 파일을 고른 채 폴더를 연다."""
    try:
        if os.name == "nt":
            subprocess.Popen(["explorer", "/select,", os.path.normpath(p)])
        elif sys.platform == "darwin":
            subprocess.Popen(["open", "-R", p])
        else:
            subprocess.Popen(["xdg-open", os.path.dirname(p)])
        return True
    except OSError:
        return False


def _count_files(p):
    if os.path.isfile(p):
        return 1
    return sum(len(fs) for _, _, fs in os.walk(p))


def write_record(ses_dir, final, out_html):
    """작업기록.html: 모든 판의 글·바뀐 곳·주고받은 의견을 파일 하나에(다른 파일 없이 열림)."""
    rec = os.path.join(ses_dir, ".기록")
    vers = _versions_text(rec, next_version(rec) - 1) if os.path.isdir(rec) else []
    fb = {}
    for f in os.listdir(ses_dir):
        m = re.fullmatch(r"피드백_v(\d+)\.json", f)
        if m:
            try:
                fb[int(m[1])] = json.load(open(os.path.join(ses_dir, f), encoding="utf-8"))
            except (OSError, ValueError):
                pass
    try:
        _, _, fp = model(final)
        final_texts = [p["text"] for p in fp if NORM.sub("", p["text"])]
    except Exception:  # noqa: BLE001
        final_texts = vers[-1]["texts"] if vers else []
    nw = datetime.datetime.now()
    data = {"title": os.path.splitext(os.path.basename(final))[0], "made": f"{nw.year}. {nw.month}. {nw.day}. {nw:%H:%M}",
            "final": final_texts, "versions": vers, "feedback": {str(k): v for k, v in fb.items()}}
    tpl = open(os.path.join(HERE, "record_page.html"), encoding="utf-8").read()
    open(out_html, "w", encoding="utf-8").write(tpl.replace("__DATA__", json.dumps(data, ensure_ascii=False).replace("</", "<\\/"))
                                                    .replace("__TITLE__", html.escape(data["title"])))


def _refresh_preview_text(path):
    """Preview/PrvText.txt(탐색기·한글 미리보기 글)를 지금 글로. 한글이 없는 PC에서는 resave를 못 해 양식 글이 남던 문제."""
    import zipfile
    try:
        _, _, ps = model(path)
        txt = "\r\n".join(p["text"].strip() for p in ps if p["text"].strip())[:1024]
        zin = zipfile.ZipFile(path)
        if "Preview/PrvText.txt" not in zin.namelist():
            return False
        tmp = path + ".tmp"
        with zipfile.ZipFile(tmp, "w") as zout:
            for it in zin.infolist():
                b = txt.encode("utf-8") if it.filename == "Preview/PrvText.txt" else zin.read(it.filename)
                zout.writestr(it, b, compress_type=it.compress_type)
        zin.close()
        os.replace(tmp, path)
        return True
    except Exception:  # noqa: BLE001
        return False


def cmd_finalize(path, final, pages=None, shrink=False, overwrite=False, indent=False):
    """확정: 쪽 다듬기(fit) → 최종 파일로 저장 → 한글로 다시 저장(미리보기·조판 캐시)까지 **한글 하나로**.
    한글이 「접근 허용」을 묻는 것은 이 명령에서 한 번뿐이다(예전에는 fit·hwp_check가 따로 한글을 켜 두 번 이상 물었다)."""
    final = os.path.abspath(final)
    if os.path.exists(final) and not overwrite:
        return {"ok": False, "reason": f"같은 이름의 파일이 있습니다(덮어쓰지 않음): {final}",
                "hint": "이번 작업에서 방금 finalize로 만든 파일을 고쳐 다시 만들 때만 --overwrite를 붙이세요. 사용자가 원래 갖고 있던 파일이면 _1.1처럼 새 이름으로."}
    out = {"ok": True, "over_pages": None, "header_hidden_on": []}
    if pages is None:   # 고정 사항에 쪽수가 있으면 그것으로
        try:
            fx = Session(path).fixed()
            want = next((v for k, v in fx.items() if k in ("쪽수", "분량")), None)
            m = re.search(r"\d+", str(want or ""))
            pages = int(m.group()) if m else None
        except Exception:  # noqa: BLE001
            pages = None
    try:
        out["header_hidden_on"] = list(reversed(hide_header_on_attachments(path)))
    except Exception:  # noqa: BLE001
        pass
    if indent:   # 쪽 다듬기 앞에: 내어쓰기가 깊어지면 줄 수가 달라진다. 같은 한글 하나로 한다
        out["indent"] = cmd_indent(path) if hangul_available() else {"ok": False, "reason": "한글이 없어 내어쓰기 맞추기를 건너뜀"}
    out["fit"] = cmd_fit(path, pages, shrink)
    if out["fit"].get("ok") and pages and out["fit"].get("pages", 0) > pages:
        over = {"pages": out["fit"]["pages"], "target_pages": pages}
        if out["fit"].get("engine") == "hangul":   # 한글이 잰 쪽수는 정확하다: 넘친 채로 최종 파일을 만들지 않는다
            out["ok"] = False
            over["note"] = ("본문이 목표 쪽수를 넘어 최종 파일은 만들지 않았습니다. 보강 문단을 줄이거나(사용자 허락) "
                            "--shrink를 붙여 같은 이름으로 다시 finalize하세요.")
            out["over_pages"] = over
            return out
        over["note"] = ("rhwp로 잰 본문이 목표 쪽수를 넘습니다(근사). 끝쪽의 날짜·학교장 줄이 다음 쪽으로 밀렸을 수 있으니 "
                        "보강 문단을 한두 줄 줄이고 같은 이름으로 다시 finalize하는 것을 권합니다. 사용자에게 「한글에서 쪽수 확인」을 알리세요.")
        out["over_pages"] = over
    shutil.copyfile(path, final)
    if hangul_available():
        src = final

        def job(hwp):
            if not hwp.Open(src, "HWPX", "forceopen:true"):
                raise RuntimeError("한글이 최종 파일을 열지 못함")
            try:
                n = int(hwp.PageCount)
                hwp.SaveAs(src + ".resave", "HWPX", "")
            finally:
                hwp.Clear(1)
            return n
        try:
            out["pages"] = HANGUL.run(job)
            os.replace(final + ".resave", final)
            out["resaved"] = True
        except Exception as e:  # noqa: BLE001
            out["resaved"] = False
            out["resave_error"] = str(e)[:200]
    else:
        _refresh_preview_text(final)
        out["resaved"] = False
    out["final"] = final
    out["note"] = "다음: verify로 검사하고 고칠 것이 없으면 finish. verify 뒤 작업본을 고쳤다면 같은 이름에 --overwrite로 다시 finalize."
    return out


def cmd_finish(path, final, keep=False, wait_s=12):
    """확정 뒤 마무리: 작업기록.html을 만들고, 작업 중 생긴 파일(시안 폴더·요청.md)은 휴지통으로, 탐색기로 폴더를 연다.
    사용자의 자료(폴더에 원래 있던 파일)는 건드리지 않는다. 열려 있는 검토 화면에는 「완성」을 알린다."""
    import time as _t
    ses_dir = os.path.dirname(os.path.abspath(path))
    work = os.path.dirname(ses_dir)
    final = os.path.abspath(final)
    if not os.path.exists(final):
        return {"ok": False, "reason": f"최종 한글 파일이 없습니다: {final}"}
    stop_relay(os.path.join(ses_dir, ".기록"))   # 확정을 기다리던 대기 서버가 주소를 쥐고 있으면 내린다(시안 폴더를 옮기기 전에)
    out_dir = os.path.dirname(final)
    _refresh_preview_text(final)
    rec_html = os.path.join(out_dir, "작업기록.html")
    n_ = 1
    while os.path.exists(rec_html):   # 확정 뒤 다시 고쳐 finish를 또 하면 앞 기록을 덮어쓰지 않는다
        n_ += 1
        rec_html = os.path.join(out_dir, f"작업기록_{n_}.html")
    write_record(ses_dir, final, rec_html)
    trashed, failed = [], []
    if not keep:
        for p in (ses_dir, os.path.join(work, "요청.md")):
            if os.path.exists(p) and os.path.abspath(p) != final:
                n = _count_files(p)
                (trashed if to_trash(p) else failed).append({"path": p, "files": n})
    left = sorted(f for f in os.listdir(out_dir) if not f.startswith("."))
    info = {"v": 0, "ready": True, "done": True, "file": os.path.basename(final), "folder": out_dir,
            "files": left, "record": os.path.basename(rec_html), "trashed": sum(t["files"] for t in trashed)}
    opened = False if os.environ.get("GONGMUN_NO_REVEAL") else reveal(final)   # 시험할 때는 폴더를 열지 않음
    info["opened"] = opened
    info["os"] = "win" if os.name == "nt" else ("mac" if sys.platform == "darwin" else "etc")
    seen = threading.Event()

    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_GET(self):
            if self.path.split("?")[0] == "/progress":
                b = json.dumps({"lines": [], "n": 0, "ask": None}).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(b)))
                self.end_headers()
                self.wfile.write(b)
                return
            if self.path.split("?")[0] == "/worries":
                b = json.dumps(_worries_local(), ensure_ascii=False).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(b)))
                self.end_headers()
                self.wfile.write(b)
                return
            if self.path.split("?")[0] == "/ver":
                b = json.dumps(info, ensure_ascii=False).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Cache-Control", "no-store")
                self.send_header("Content-Length", str(len(b)))
                self.end_headers()
                self.wfile.write(b)
                seen.set()
                return
            self.send_response(404)
            self.end_headers()

        def do_POST(self):
            if self.path == "/reveal":
                reveal(final)
            if self.path == "/worry":
                try:
                    record_worry(json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))).decode("utf-8")))
                except Exception:  # noqa: BLE001
                    pass
            self.send_response(200)
            self.end_headers()

    srv = None
    try:
        srv = ThreadingHTTPServer(("127.0.0.1", _fixed_port(work)), H)
    except OSError:
        pass
    if srv:
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        if seen.wait(wait_s):
            _t.sleep(4)   # 「폴더 다시 열기」 단추를 누를 틈
        srv.shutdown()
        srv.server_close()
    return {"ok": True, "final": final, "record": rec_html, "opened_folder": opened, "trashed": trashed, "trash_failed": failed,
            "left_in_folder": left, "page_notified": seen.is_set(),
            "note": "사용자에게 최종 파일 경로, 폴더를 열었는지(opened_folder), 작업 중 파일을 휴지통으로 옮긴 것만 짧게 알린다."}


# ================================================================ 실행
def main():
    for st_ in (sys.stdout, sys.stderr):
        if hasattr(st_, "reconfigure"):
            st_.reconfigure(encoding="utf-8")
    a = sys.argv[1:]
    if not a or a[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    if "--help" in a or "-h" in a:   # paper.py arrange --help → 그 명령 설명만
        lines, out, on = __doc__.splitlines(), [], False
        for ln in lines:
            if ln.startswith("    python paper.py "):
                on = ln.split()[2] == a[0]
            elif ln and not ln.startswith(" "):
                on = False
            if on:
                out.append(ln)
        print("\n".join(out) or __doc__)
        return 0
    cmd, path = a[0], (a[1] if len(a) > 1 else "")
    opt = lambda n, d=None: a[a.index(n) + 1] if n in a and a.index(n) + 1 < len(a) else d
    if cmd == "relay":
        cmd_relay(path, int(opt("--port", "0")), int(opt("--ver", "0")), opt("--kind", "feedback"))
        return 0
    if "--break" in a and a.index("--break") + 1 < len(a):
        BREAK_MODE["char"] = a[a.index("--break") + 1].strip().lower() in ("글자", "char")
        if path and os.path.exists(path):
            save_break_mode(path, BREAK_MODE["char"])
    if cmd == "ready":
        res = cmd_ready(path or os.getcwd())
        print(json.dumps(res, ensure_ascii=False), flush=True)
        return 0
    if not os.path.exists(path):
        print(json.dumps({"ok": False, "reason": f"작업본이 없습니다: {path}"}, ensure_ascii=False))
        return 1
    if cmd == "paras":
        _, data, paras = model(path)
        looks = para_looks(data, paras)
        where = cell_positions(data, paras)
        res = []
        for p in paras:
            if "--all" in a or NORM.sub("", p["text"]):
                e = {"pid": p["pid"], "text": p["text"], "table": p["table"], "look": looks.get(p["pid"], "")}
                if p["pid"] in where:
                    e["cell"] = where[p["pid"]]
                if p["outer"] != p["pid"]:
                    e["block"] = p["outer"]
                res.append(e)
        if "--out" in a:   # 파이프 대신 파일로(UTF-8)
            out_p = a[a.index("--out") + 1]
            with open(out_p, "w", encoding="utf-8") as f:
                json.dump(res, f, ensure_ascii=False, indent=0)
            res = {"ok": True, "out": os.path.abspath(out_p), "count": len(res)}
    elif cmd == "valign":
        v = set_valign(path, a[2], a[3] if len(a) > 3 else "top")
        res = {"ok": bool(v), "pid": a[2], "vertAlign": v, "note": "" if v else "표 칸 안 문단 pid와 top·center·bottom을 주세요"}
    elif cmd == "emph":
        opt_ = lambda n: a[a.index(n) + 1] if n in a else None
        res = cmd_emph(path, a[2], a[3], bold="--bold" in a, underline="--underline" in a, color=opt_("--color"))
    elif cmd == "suggest":
        res = cmd_suggest(path, [x for x in a[2:] if re.fullmatch(r"p\d+", x)], "--off" not in a)
    elif cmd == "verify":
        res = cmd_verify(path, a[a.index("--base") + 1] if "--base" in a else None)
    elif cmd == "keep":
        import blocks
        res = blocks.cmd_keep(path, [x for x in a[2:] if re.fullmatch(r"p\d+", x)], "--off" not in a)
    elif cmd in ("outline", "arrange", "table", "delete-section"):
        import blocks
        if cmd == "outline":
            res = blocks.outline(path)
        elif cmd == "delete-section":
            res = blocks.cmd_delete_section(path, int(a[2]))
        else:
            arg = a[3] if cmd == "table" else a[2]
            if arg.startswith("@") or (os.path.exists(arg) and arg.lower().endswith(".json")):
                arg = open(arg.lstrip("@"), encoding="utf-8-sig").read()
            spec = json.loads(arg)
            if cmd == "arrange":
                res = cmd_arrange_full(path, spec, fresh="--fresh" in a)
            else:
                res = blocks.cmd_table(path, a[2], spec)
    elif cmd == "note":   # 검토 화면의 「한 일」 목록에 한 줄(선택)
        progress(path, " ".join(a[2:]), "ok")
        res = {"ok": True}
    elif cmd == "ask":
        if "--cancel" in a:
            res = cmd_ask(path, {}, cancel=True)
        else:
            arg = a[2] if len(a) > 2 else "{}"
            if arg.startswith("@") or (os.path.exists(arg) and arg.lower().endswith(".json")):
                arg = open(arg.lstrip("@"), encoding="utf-8-sig").read()
            res = cmd_ask(path, json.loads(arg), float(opt("--wait", "600")))
    elif cmd == "set":
        arg = a[2]
        if arg.startswith("@") or (os.path.exists(arg) and arg.lower().endswith(".json")):
            arg = open(arg.lstrip("@"), encoding="utf-8-sig").read()
        ch_ = json.loads(arg)
        note_ = ch_.pop("_note", None) if isinstance(ch_, dict) else None   # 「한 일」에 보일 한 줄(선택)
        paras0 = model(path)[2]
        before_n = len(paras0)
        ch_, amb = resolve_text_keys(paras0, ch_)
        # 하나라도 애매하면 아무것도 바꾸지 않는다(일부만 바뀐 채 ok:false가 나와 헷갈렸다)
        missing = set_texts(path, ch_) if not amb else []
        res = {"ok": not missing and not amb, "missing": missing}
        if res["ok"]:
            first_ = next((str(v) for v in ch_.values() if NORM.sub("", str(v))), "")
            progress(path, note_ or (f"문장 {len(ch_)}곳을 고쳤어요" + (f" · 「{re.sub(chr(10), ' ', first_)[:40]}」" if first_ else "")), "ok")
        if amb:
            res["ambiguous"] = amb
            res["ambiguous_note"] = "글 조각으로 찾은 문단이 없거나 여럿입니다. 아무것도 바꾸지 않았습니다 — 더 긴 조각이나 pid로 고쳐 다시 주세요."
        paras1 = model(path)[2]
        if "--pages" in a:
            res["layout"] = quick_pages(path, paras1)
        if "--paras" in a:
            res["paras"] = short_paras(paras1)
        grew = len(paras1) - before_n
        if grew:   # 줄바꿈으로 문단이 늘면 뒤쪽 번호가 밀린다(옛 번호로 이어서 지우면 엉뚱한 문단이 지워진다)
            res["note"] = f"줄바꿈으로 문단이 {grew}개 늘어 그 뒤 pid가 밀렸습니다. 이어서 다른 명령을 쓰기 전에 paras로 다시 확인하세요."
    elif cmd == "clone":
        res = cmd_clone(path, a[2], a[3], "--before" in a)
    elif cmd == "delete":
        res = cmd_delete(path, [x for x in a[2:] if re.fullmatch(r"p\d+", x)], "--force" in a)
    elif cmd == "break":
        off = "--off" in a
        o = set_page_break(path, a[2], not off)
        res = {"ok": bool(o), "pid": a[2], "applied_to": o,
               "note": (("그 문단 앞의 쪽 나눔을 없앴습니다." if off else "이 문단(제목 상자면 상자 전체)부터 새 쪽에서 시작합니다.")
                        if o else f"{a[2]} 없음")}
    elif cmd in ("clone-col", "delete-col"):
        res = cmd_col(path, a[2], "delete" if cmd == "delete-col" else "clone", "--before" in a)
    elif cmd == "clone-row":
        res = cmd_clone_row(path, a[2], int(a[a.index("--count") + 1]) if "--count" in a else 1)
    elif cmd == "delete-row":
        res = cmd_delete_row(path, a[2])
    elif cmd == "indent":
        res = cmd_indent(path, [x for x in a[2:] if re.fullmatch(r"p\d+", x)], "--bullet-only" in a,
                         int(a[a.index("--label-max") + 1]) if "--label-max" in a else 5)
    elif cmd == "bullets":
        mp = {}
        if "--map" in a:
            for pair in re.split(r"[,\s]+", a[a.index("--map") + 1].strip()):
                if "=" in pair:
                    k_, v_ = pair.split("=", 1)
                    mp[k_] = v_
        ld = {}
        if "--lead" in a:
            for pair in re.split(r"[,\s]+", a[a.index("--lead") + 1].strip()):
                if "=" in pair:
                    k_, v_ = pair.rsplit("=", 1)
                    ld[k_] = int(v_)
        res = cmd_bullets(path, mp or None, ld or None, "--space" in a)
    elif cmd == "table-pad":
        opt_ = lambda n, d: int(a[a.index(n) + 1]) if n in a else d
        res = cmd_table_pad(path, opt_("--lr", 510), opt_("--tb", 283))
    elif cmd == "fit":
        res = cmd_fit(path, int(a[a.index("--pages") + 1]) if "--pages" in a else None, "--shrink" in a, "--report" in a)
    elif cmd == "serve":
        res = cmd_serve(path, "--no-open" not in a, float(a[a.index("--timeout") + 1]) if "--timeout" in a else 180)
    elif cmd == "finalize":
        if len(a) < 3:
            res = {"ok": False, "reason": "사용법: paper.py finalize <작업본.hwpx> <최종.hwpx> [--pages N] [--shrink] [--overwrite] [--indent] [--break 글자]"}
        else:
            res = cmd_finalize(path, a[2], int(a[a.index("--pages") + 1]) if "--pages" in a else None, "--shrink" in a, "--overwrite" in a, "--indent" in a)
    elif cmd == "finish":
        if len(a) < 3:
            res = {"ok": False, "reason": "사용법: paper.py finish <작업본.hwpx> <최종.hwpx> [--keep]"}
        else:
            res = cmd_finish(path, a[2], "--keep" in a)
    else:
        res = {"ok": False, "reason": f"알 수 없는 명령: {cmd} (python paper.py --help)"}
        print(json.dumps(res, ensure_ascii=False), flush=True)
        return 1
    if isinstance(res, dict) and res.get("ok") is not False:
        d_ = describe_cmd(cmd, a, res)
        if d_:
            progress(path, d_, "ok")
    if cmd in ("clone", "delete", "clone-row", "delete-row", "clone-col", "delete-col") and isinstance(res, dict) and res.get("ok") is not False:
        try:   # 구조를 바꾸면 pid가 밀린다: 새 목록을 같이 줘서 paras를 또 부르지 않게
            _, d_, ps_ = model(path)
            res["paras"] = short_paras(ps_, d_)
        except Exception:  # noqa: BLE001
            pass
    print(json.dumps(res, ensure_ascii=False), flush=True)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except SystemExit:
        raise
    except Exception as e:  # noqa: BLE001  인자가 빠지거나 명세가 틀려도 추적 글 대신 JSON으로 알린다
        hint = "python paper.py <명령> --help 로 사용법을 확인하세요"
        if isinstance(e, json.JSONDecodeError):   # 윈도우 PowerShell은 명령줄 JSON의 따옴표를 떼어 버린다
            hint = "JSON을 명령줄에 직접 쓰지 말고 파일로 저장해 `@파일.json`으로 넘기세요(윈도우 PowerShell은 따옴표를 떼어 버립니다)."
        print(json.dumps({"ok": False, "reason": f"{type(e).__name__}: {e}", "hint": hint}, ensure_ascii=False))
        sys.exit(1)
