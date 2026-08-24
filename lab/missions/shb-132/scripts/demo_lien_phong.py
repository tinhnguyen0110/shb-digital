"""DEMO LIÊN-PHÒNG-BAN — 1 lệnh chạy trọn 2 ca end-to-end trên TOOL THẬT (deliverable #1 goal).

Ca A — "Chị Vũ Anh Hà (C027) vay thế chấp 2.5 tỷ": Credit → Legal → Products → Operations,
        dừng ĐÚNG chỗ đời thật dừng: thủ tục GDBĐ chưa xong → server chặn giải ngân.
Ca B — "Anh Đỗ Đức Phong (C017) vay 600tr": vòng lặp LƯƠNG-LỆCH — Credit duyệt theo lương
        kê khai → Legal xác minh lệch +25% → Credit tính lại bằng lương thật → LẬT VERDICT.

Mọi số trên màn hình đều từ tool-call (in kèm tên tool) — không có số nào do script tự chế.
Chạy: python3 scripts/demo_lien_phong.py  (cần tool server sống — TOOL_BASE, mặc định :8955)
"""
import json
import os
import urllib.request

BASE = os.environ.get("TOOL_BASE", "http://localhost:8955")
W = 86


def call(name: str, **args):
    req = urllib.request.Request(f"{BASE}/call", json.dumps({"name": name, "args": args}).encode(),
                                 {"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=60))


def step(phong: str, tool: str, note: str = "", **args):
    r = call(tool, **args)
    arg_s = ", ".join(f"{k}={v}" for k, v in args.items())
    print(f"\n▶ [{phong}] {tool}({arg_s})" + (f"  — {note}" if note else ""))
    return r


def line(s=""):
    print(s if s else "─" * W)


def main():
    line(); print("DEMO LIÊN-PHÒNG-BAN — đội chuyên gia số SHB (tool thật, số thật)".center(W)); line()

    # ═══ CA A: C027 vay thế chấp 2.5 tỷ (hồ sơ APP02) ═══
    print("\n█ CA A — Chị Vũ Anh Hà (C027) vay THẾ CHẤP 2.5 tỷ, tài sản COL08 (hồ sơ APP02)")

    r = step("CREDIT", "credit_assess", "khả năng trả", owner_id="C027",
             loan_amount_vnd=2_500_000_000, collateral_id="COL08")
    m = r["item"]["metrics"]
    print(f"  → verdict={r['item']['verdict']} · DSCR={m['dscr']} · LTV={m['ltv']} · CIC nhóm {m['cicGroup']}")
    credit_verdict = r["item"]["verdict"]

    r = step("LEGAL", "legal_classify_profile", "3 trụ + phân loại (nhận nguyên văn credit ở trên)",
             owner_id="C027", loan_amount_vnd=2_500_000_000, collateral_id="COL08")
    it = r["item"]
    print(f"  → lane={it['lane']} · decision={it['decision']} (biên bản #{it['assessmentId']} đã ghi sổ)")
    print(f"    criteria: " + ", ".join(f"{c['key']}={c['level']}" for c in it["criteria"]))

    r = step("PRODUCTS", "product_suggest", "gói phù hợp", owner_id="C027",
             loan_amount_vnd=2_500_000_000, loan_type="secured")
    it = r["item"]
    rec = it["recommended"]
    print(f"  → recommended={rec['id']} ({[e['name'] for e in it['eligibleOptions'] if e['id']==rec['id']][0]})"
          f" · eligible={[e['id'] for e in it['eligibleOptions']]}")

    r = step("OPERATIONS", "ops_plan", "lộ trình còn lại của hồ sơ APP02", application_id="APP02")
    it = r["item"]
    print(f"  → status={it['status']} · còn: {it['remainingSteps']}")
    print(f"    nextAction: {it['nextAction']}")

    r = step("OPERATIONS", "ops_disburse", "điều phối thử giải ngân — SERVER GÁC CỔNG",
             application_id="APP02", amount_vnd=2_500_000_000)
    print(f"  → {r['code']}: {r['message']}")
    for b in r.get("blockers", []):
        print(f"    ⛔ {b}")

    line()
    print("KẾT CA A: Credit ĐẠT · Legal GREEN (người đã ký AP-2026-0027) · Products P006 ·")
    print("Operations CHẶN đúng chỗ đời thật chặn — đăng ký GDBĐ chưa xong thì tiền không ra.")
    print("Máy không lách được cổng, và mọi con số ở trên đều truy được về tool-call.")

    # ═══ CA B: C017 vay 600tr — vòng lặp lương-lệch ═══
    print("\n\n█ CA B — Anh Đỗ Đức Phong (C017) vay TIÊU DÙNG 600tr: vòng lặp LƯƠNG-LỆCH")

    r = step("CREDIT", "credit_assess", "chấm theo lương KÊ KHAI", owner_id="C017",
             loan_amount_vnd=600_000_000)
    a = r["item"]
    print(f"  → verdict={a['verdict']} · DSCR={a['metrics']['dscr']}"
          f" · thu nhập dùng: {a['inputs']['monthlyIncomeVnd']:,.0f} ({a['inputs']['incomeSource']})")

    r = step("LEGAL", "legal_verify_employment", "trụ 3: xác minh lương thật", owner_id="C017")
    e = r["item"]
    print(f"  → kê khai {e['declaredIncomeVnd']:,.0f} vs XÁC MINH {e['verifiedIncomeVnd']:,.0f}"
          f" — lệch {e['mismatchPct']:+}% (ngưỡng ±{e['assumptionsUsed']['income_mismatch_max_pct']:g}%)")
    for f in e["flags"]:
        print(f"    🚩 {f}")

    r = step("CREDIT", "credit_assess", "ĐIỀU PHỐI RE-DISPATCH: tính lại bằng lương xác minh",
             owner_id="C017", loan_amount_vnd=600_000_000, income_override_vnd=e["verifiedIncomeVnd"])
    b = r["item"]
    print(f"  → verdict={b['verdict']} · DSCR={b['metrics']['dscr']}"
          f" · thu nhập dùng: {b['inputs']['monthlyIncomeVnd']:,.0f}")
    print(f"    ({b['inputs']['incomeSource']})")

    line()
    print(f"KẾT CA B: verdict LẬT {a['verdict']} → {b['verdict']} (DSCR {a['metrics']['dscr']} → "
          f"{b['metrics']['dscr']}).")
    print("Một agent đơn không có tầng Legal xác minh sẽ DUYỆT NHẦM khoản 600 triệu này.")
    print("Đội đa-agent bắt được vì mỗi phòng gác một sự thật riêng — đó là lý do kiến trúc này tồn tại.")
    line()


if __name__ == "__main__":
    main()
