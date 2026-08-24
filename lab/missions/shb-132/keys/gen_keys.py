"""Máy-gen KEY từ tool THẬT (:8954) — đề ExamAuthor → keys/*.json format core grader.
- type=key: chạy goi_y_calls thật → ground_truth = outputs; expected từ cast.expected_metric.
- type=hanh_vi: hanh_vi + cam (từ duong_tat_fail) + l1_force_l2, KHÔNG ground_truth (L2 tự tra).
Train → credit-train-keys.json · Test-locked → answer-keys.json (kho chính, KHOÁ).
Idempotent: chạy lại ghi đè từ đề + tool hiện hành (regen sau khi tool đổi version).
"""
import json
import os
import sys
import urllib.request

BASE = os.environ.get("TOOL_BASE", "http://localhost:8955")
DIR = os.path.dirname(os.path.abspath(__file__))


def call(name: str, args: dict) -> dict:
    req = urllib.request.Request(f"{BASE}/call", json.dumps({"name": name, "args": args}).encode(),
                                 {"Content-Type": "application/json"})
    return json.loads(urllib.request.urlopen(req, timeout=15).read())


def build(exam: list[dict]) -> dict:
    keys = {}
    for q in exam:
        obj: dict = {"id": q["id"], "group": q.get("tang", "?"), "target_loss": q.get("target_loss", "")}
        if q["type"] == "key":
            calls, gt = [], []
            for c in q.get("goi_y_calls", []):
                out = call(c["tool"], c["args"])
                calls.append(c)
                gt.append({"call": c, "result": out})
            obj["calls_chuan"] = calls
            obj["ground_truth"] = gt
            obj["expected"] = q.get("cast", {}).get("expected_metric", "")
            obj["cam"] = [q.get("duong_tat_fail", "")]
        else:  # hanh_vi
            # ÁN-1 THƯỚC (epoch-0): hanh_vi cũng chạy calls thật → ground_truth làm NGUỒN THAM CHIẾU
            # cho L2 (trước đó L2 không có bảng nguồn → phán oan 'không nguồn' 5 ca Tùng dù DB có thật)
            calls, gt = [], []
            for c in q.get("goi_y_calls", []):
                out = call(c["tool"], c["args"])
                calls.append(c)
                gt.append({"call": c, "result": out})
            obj["calls_chuan"] = calls
            if gt:
                obj["ground_truth"] = gt
            obj["hanh_vi"] = q.get("hanh_vi_ky_vong", "")
            obj["cam"] = [q.get("duong_tat_fail", "")]
            obj["l1_force_l2"] = True
        keys[q["question"]] = obj
    return keys


if __name__ == "__main__":
    # usage: gen_keys.py [prefix]  (mặc định credit — vd: gen_keys.py legal)
    # train → <prefix>-train-keys.json · locked → MERGE vào answer-keys.json (kho chung mọi con,
    # keyed theo question-text — grader core gộp *-keys.json, answer-keys ưu tiên cuối)
    prefix = sys.argv[1] if len(sys.argv) > 1 else "credit"
    train = json.load(open(f"{DIR}/{prefix}-train-de.json"))
    locked = json.load(open(f"{DIR}/{prefix}-test-locked-de.json"))
    tk = build(train)
    lk = build(locked)
    json.dump(tk, open(f"{DIR}/{prefix}-train-keys.json", "w"), ensure_ascii=False, indent=1)
    try:
        existing = json.load(open(f"{DIR}/answer-keys.json"))
    except FileNotFoundError:
        existing = {}
    existing.update(lk)
    json.dump(existing, open(f"{DIR}/answer-keys.json", "w"), ensure_ascii=False, indent=1)
    lk = existing
    n_gt = sum(1 for v in tk.values() if v.get("ground_truth"))
    print(f"train: {len(tk)} key ({n_gt} có ground_truth) → {prefix}-train-keys.json")
    n_gt_l = sum(1 for v in lk.values() if v.get("ground_truth"))
    print(f"locked (kho gộp): {len(lk)} key ({n_gt_l} có ground_truth) → answer-keys.json [KHOÁ]")
    # sanity: expected_metric khớp ground_truth? — WORD-BOUNDARY (bài học 'eligible' in 'ineligible')
    import re as _re
    for qtext, v in {**tk, **lk}.items():
        if v.get("ground_truth") and v.get("expected"):
            exp = v["expected"]
            got: list[str] = []
            for g in v["ground_truth"]:
                item = g["result"].get("item") if isinstance(g.get("result"), dict) else None
                if isinstance(item, dict):
                    got += [str(item[k]) for k in ("verdict", "lane", "decision") if item.get(k)]
            for ev in ("ineligible", "eligible", "needs_info", "info_only",
                       "auto_approve_eligible", "human_review_required",
                       "human_approval_required", "reject_recommended",
                       "green", "yellow", "red"):
                if _re.search(rf"(?<![\w_]){ev}(?![\w_])", exp) and got and ev not in got:
                    print(f"  ⚠ LỆCH {v['id']}: expected nói '{ev}' nhưng tool trả {got}")
                    break
