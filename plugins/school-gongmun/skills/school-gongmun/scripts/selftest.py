"""자기 점검: 맥·윈도우에서 같은 순서로 초안 → 검토용 그림 → 확정 → 마무리를 돌려 걸린 시간과 통과 여부를 JSON으로 낸다.
사람 손 없이 돈다(검토 화면은 띄우지 않는다). 윈도우에서 한글이 있으면 확정(finalize)에서만 한글을 한 번 켠다.

    python selftest.py [--keep-dir]      결과 JSON 한 줄. 임시 폴더는 끝나면 지운다(--keep-dir이면 남김)
"""
import json
import os
import shutil
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ["GONGMUN_NO_REVEAL"] = "1"


def main():
    for st_ in (sys.stdout, sys.stderr):
        if hasattr(st_, "reconfigure"):
            st_.reconfigure(encoding="utf-8")
    import paper as P
    import blocks
    import forms
    steps, fails = [], []
    work = tempfile.mkdtemp(prefix="gongmun-selftest-")
    ses = os.path.join(work, "시안")
    t_all = time.time()

    def step(name, fn):
        t0 = time.time()
        try:
            r = fn()
            ok = not (isinstance(r, dict) and r.get("ok") is False)
        except Exception as e:  # noqa: BLE001
            r, ok = {"error": f"{type(e).__name__}: {e}"[:300]}, False
        steps.append({"step": name, "ok": ok, "sec": round(time.time() - t0, 2)})
        if not ok:
            fails.append({"step": name, "detail": r})
        return r

    try:
        forms.FOLDER = work
        os.makedirs(ses, exist_ok=True)
        tpl = os.path.join(os.path.dirname(HERE), "templates", "계획안.hwpx")
        doc = os.path.join(ses, "작업본.hwpx")
        step("양식 복사", lambda: shutil.copyfile(tpl, doc) and {"ok": True})
        json.dump({"쪽수": "1쪽"}, open(os.path.join(ses, "고정.json"), "w", encoding="utf-8"), ensure_ascii=False)
        ol = step("outline", lambda: blocks.outline(doc))
        bl = ol.get("blocks", []) if isinstance(ol, dict) else []
        texts = [b["pid"] for b in bl if str(b.get("kind", "")).startswith("글")]
        first = bl[0]["pid"] if bl else "p1"
        plan = {"blocks": [first] + [{"from": texts[0], "text": "○○중학교 ○○부"}] +
                [{"from": texts[min(1, len(texts) - 1)], "text": " ❍ 자기 점검으로 넣은 목적 문장"},
                 {"from": texts[min(1, len(texts) - 1)], "text": " ❍ 보강한 기대 효과 문장", "suggest": True}],
                "drop_other_sections": True,
                "attachments": [{"title": "참가 신청서", "parts": ["아래 칸을 채워 주세요.",
                                                               {"table": {"rows": [["학년", "반", "이름"], ["○○", "○○", "○○"]]}}]}]}
        ar = step("arrange(초안 한 번에)", lambda: P.cmd_arrange_full(doc, plan))
        if isinstance(ar, dict) and ar.get("ok"):
            if not ar.get("paras"):
                fails.append({"step": "arrange", "detail": "paras 목록이 결과에 없음"})
            if not (ar.get("layout") or {}).get("body_pages"):
                fails.append({"step": "arrange", "detail": f"layout 없음: {ar.get('layout')}"})
            if not ar.get("suggested"):
                fails.append({"step": "arrange", "detail": "suggest 표시가 안 됨"})
        paras = P.model(doc)[2]
        ch, amb = P.resolve_text_keys(paras, {"자기 점검으로 넣은": " ❍ 글 조각으로 찾아 바꾼 문장"})
        step("set(글 조각으로 찾기)", lambda: {"ok": not amb and not P.set_texts(doc, ch)})
        qp = step("rhwp 쪽수", lambda: P.quick_pages(doc))
        if isinstance(qp, dict) and qp.get("body_pages") != 1:
            fails.append({"step": "rhwp 쪽수", "detail": f"본문 1쪽이어야 함: {qp}"})
        sv = step("검토 그림(serve가 쓰는 것)", lambda: {"ok": True, "kind": P.Session(doc).state(1, set(), [])["view"]["kind"]})
        final = os.path.join(work, "자기점검_1.0.hwpx")
        fz = step("finalize(확정)", lambda: P.cmd_finalize(doc, final))
        step("finalize 덮어쓰기 거절", lambda: {"ok": P.cmd_finalize(doc, final).get("ok") is False})
        fn = step("finish(마무리)", lambda: P.cmd_finish(doc, final, keep=True, wait_s=1))
        if isinstance(fn, dict) and fn.get("ok") and not os.path.exists(os.path.join(work, "작업기록.html")):
            fails.append({"step": "finish", "detail": "작업기록.html 없음"})
        info = {"hangul": P.hangul_available(), "rhwp": bool(P.rhwp_ready(install=False)),
                "view_kind": (sv or {}).get("kind"), "fit_engine": ((fz or {}).get("fit") or {}).get("engine"),
                "final_pages": (fz or {}).get("pages"), "resaved": (fz or {}).get("resaved")}
    finally:
        if "--keep-dir" not in sys.argv:
            shutil.rmtree(work, ignore_errors=True)
    out = {"ok": not fails, "os": sys.platform, "total_sec": round(time.time() - t_all, 1), "info": info,
           "steps": steps, "fails": fails, "dir": work if "--keep-dir" in sys.argv else None}
    print(json.dumps(out, ensure_ascii=False))
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(main())
