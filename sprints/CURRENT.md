# Sprint hiện hành

**Sprint 30 — ĐANG CHẠY** (kickoff 25/8 ~11:25, LỆNH SẾP: "e2e ui/ux đánh giá giao diện performance, output — toàn diện, chia plan rõ, test TỪNG PHẦN MỘT"). 7 phần TUẦN TỰ: khách → embed → admin/tiền → perf → output-quality → polish → lô-fix-cuối. Plan: plan_sprint_30.md.

**Hàng CHỜ SẾP còn lại (ngoài lệnh này):**
Hàng CHỜ SẾP: ngày demo (→ demo-hardening + dọn 67+ ca rác) · đúc đề luồng khách + dựng CORE
(certify operations 0/22 ca chạm luồng khách — D-172) · loan_type ×2 · seed-notes ×2 · backup LAB
· prompt-catalog-GATED · caveat "5 skill certified" trên deck (architect cầm) · LAB repo cần chủ
commit 2 file (retrieval.py + server.py).

**Sprint 29 — ĐÓNG** (25/8 ~10:35). Bịt lỗ audit + cắt tại nguồn + máy-chặn-thay-lời-dặn: vết
xoá-conv cùng-TX được-nói-"ai" (D-165) · auth_events best-effort 2-lớp-chắn + tiêu chí hướng-fail
3 sổ vết thành văn (D-166/169) · metrics cắt tại nguồn cả REST + SSE + toolcall-phẳng, ranh giới
không-cắt-nội-dung-agent (D-167/170) · wiki_search chỉ-văn-bản-hiệu-lực máy-lọc-thay-lời-dặn
(D-168) · khoá sync phủ lọt-context + ops_my_applications nối LAB, waiver đóng bằng dọn, lòi lỗ
bộ-đề-không-phủ-luồng-khách (D-171/172). **BE 896/16/0 (+56) · FE 475.** Commit 9f9406a→ea8c8c5
+ docs, push private. D-165→D-172. Chi tiết: end_sprint_29.md.

**Sprint 28 — ĐÓNG** (25/8 ~08:25). Quét 3 trục → fix theo findings + lệnh sếp giữa sprint:
build-vỡ-5-sprint fix (lớp "thứ-không-lệnh-nào-chạy" → preflight FE-build) · trigger PG vết knob
FAIL-CLOSED (D-159, kèm luật H1 lần 6: tính-từ-tuyệt-đối cần phép đo) · conv-detail p50 ~65→~10ms
không pool (D-160) · màn khách sạch số vận hành + header hứa-đúng-lúc (D-161/162) · cam kết khách
endpoint riêng + dòng-nhỏ-dưới-ô-nhập theo lệnh sếp (D-163, kèm vá backdrop tràn trang host) ·
theme + thước data-scene-bg (D-164) · P3-2 rút-lại-có-bằng-chứng. **BE 840/16/0 · FE 475 ·
preflight 8+7.** Commit 69d9f67→c388cf8 + docs, push private. D-159→D-164. Chi tiết:
end_sprint_28.md (backlog nảy sinh ở §Backlog).


**Sprint 27 — ĐÓNG** (25/8 ~04:15). Embed trưởng thành: per-root config (nợ S25 trả) + types.ts
(nợ S23 trả) + cảnh báo lệch-surface + demo_preflight 13 mục + xử blocker OTP-env (D-157: chụp
/proc trước kill). **BE 835/16/0 · FE 445.** Commit 29916dd→{{docs}}. **HẾT backlog tự-quyết —
đội dừng tự-kickoff theo §7, chờ sếp**: loan_type ×2 · seed-notes ×2 · backup LAB · NGÀY DEMO
(→ demo-hardening). D-156→D-158.


**Sprint 27 — ĐÃ ĐÓNG, xem khối dưới** (kickoff 25/8 ~02:25, cron). Embed trưởng thành + demo-sẵn-sàng: tách
types.ts · per-root config (phase 3a) · cảnh báo ca-lệch-surface · demo_preflight.py (runbook A
thành 1 lệnh) · tổng duyệt 2 trạng thái. Plan: plan_sprint_27.md.


**Sprint 26 — ĐÓNG** (25/8 ~02:10). Chuông cửa không ống dẫn: doorbell 5-field-không-PII e2e 5/5
(D-152) · Tower ô shadow (3 nhánh không gộp) · agent_surface 4 module ≤400 WAIVER GỠ (D-153) ·
redact hướng-fail-đảo sau 1 vòng FAIL-FIXED trong gate (D-154/155). **BE 833/16/0 · FE 440.**
Commit f7a2bb1→{{docs}}. Kế: S27 (end_sprint_26 §Backlog) — ưu tiên demo-hardening khi sếp chốt
ngày diễn.


**Sprint 26 — ĐÃ ĐÓNG, xem khối dưới** (kickoff 25/8 ~01:25, cron). Chuông cửa không ống dẫn: doorbell webhook
5-field-không-PII cho phiếu pending (quyết định vẫn quay về phanh) · Tower ô shadow-agreement
(mẫu số tự báo lên màn) · tách nốt agent_surface ≤400 · seed notes + ẩn chuỗi nhạy cảm lịch sử.
Plan: plan_sprint_26.md.


**Sprint 25 — ĐÓNG** (25/8 rạng sáng). Trả nợ có lãi: validate parity + 3-nhịp đồ-nghề (D-142/150)
· conftest tự khai (D-147) · tách customer_wording (D-148) · surface presentation-only + shape-lock
(D-146/149) · type_check hiện hình + H1#4 audit (D-143/144) · chặn rò lỗi ra khách (D-145) · embed
2a + waiver S24 ký gỡ · D-141b thành văn (D-151). **BE 792/16/0 · FE 429 · LAB 17/17 · embed 0/5
canvas.** Commit 236bc65→{{docs}}. Kế: S26 adapter chuông-cửa (end_sprint_25 §Backlog).


**Sprint 25 — ĐÃ ĐÓNG, xem khối dưới** (kickoff 24/8 đêm, full-auto). Trả nợ kỹ thuật có lãi: validate model
đồng bộ · conftest hết im lặng (D-141) · tách agent_surface.py · embed phase 2a (convId/theme/
reload-giữ-mạch) · prompt variant bề mặt widget · proposal loan_type (design-first). Plan:
plan_sprint_25.md.


**Sprint 24 — ĐÓNG** (24/8 tối). Lời hứa thật: wording 7 câu render từ config (3 vòng tester bẻ
trước ship) + 2 mặt tờ khai hết ngược nhau (bẫy thường trực) · shadow_reviews 3 luật (27 dòng
end-to-end tái lập) · CORS allowlist (lỗ wildcard bắt nhờ review-untrusted) · Embed SDK phase 1
chạy thật. **BE 750/16/0 ×3 · FE 407 · D-131→D-141.** Commit 6ae7bba→{{docs}}, push private.
Sự cố spawn-nhầm-backend-3 đã đóng có bài học. Backlog S25 trong end_sprint_24.md.


**Sprint 24 — ĐÃ ĐÓNG — xem khối dưới** (kickoff 24/8 tối, lead-kiêm-architect). Lời hứa thật (wording 7 câu +
template số, D-129) · shadow_reviews (sổ đối chiếu bóng, TÁCH tx duyệt) · Embed SDK phase 1.
Tier-1 giữ thiết kế (D-130). Plan: plan_sprint_24.md.


**Sprint 23 — ĐÓNG** (2026-08-24). Màn hình cho CÁI LỒNG: tờ khai quyền sinh-từ-code (+cửa
khách wording-pending bám config) · 3 nút chính sách vào DB (tier-2 auto mặc định TẮT — ẩn số
#11 hạ cấp) · vá lỗ fail-open notes_search (tester phá được — vào choke point duy nhất) ·
/api/ready + runtime_security · audit kể chuyện cho thanh tra (2 luật trung thực khoá test) ·
semantic search bật chân (env-only). **BE 701/16/717 hai-nguồn-khớp · FE 373 · D-120→D-127.**
Commit d5cf357→71368cc, đã push private. Gate: team-lead kiêm architect (lệnh sếp). Chờ sếp:
7 câu wording · tier-1-không-thẩm-định · backup LAB. Chi tiết: end_sprint_23.md.

**Sprint 2 — ĐÓNG** (2026-07-18). Canvas + đội đủ 4 chuyên gia: present-tool thật + 7 card +
credit/legal THẬT + products/ops stub song song + canvas render. Gate S2 PASS (browser evidence
conv 17fe336a). 126 test.

**Sprint 3 — ĐÓNG** (2026-07-18). PHANH end-to-end (KHÓ NHẤT — D-29): disburse gated → phiếu +
card + admin duyệt → event resume → giải ngân thật. Gate 4/4 browser+PG (happy/reject/decide-twice/
authz 12/12). Race resume-dispatch FIXED (guard A/B tất định). Bonus: provider standalone (demo Đà
Nẵng hết phụ CLI auth) + routing fix + card-sync. Ngoại lệ treo S4: loop-edge guard B (defensive).

**Sprint 4 — ĐÓNG** (2026-07-18): Control Tower (deliverable #4) + trace F1 + SubAgentView/huỷ F2a +
compare (deliverable #5) + model picker 3 nhà (claude-cli/zai/wrap-GPT) + loop-bound (ngoại lệ S3 hết)
+ seed-reset. Gate tester trọn. 282 test. Sổ ngoại lệ RỖNG. **5/5 deliverable đề #132 có mặt.**

**Sprint 5 — ĐÓNG** (2026-07-18): Demo-prep + nghiệp vụ vỏ. Gate rehearsal PASS (Option A). Phanh phân
tầng + MAIN tuần tự bàn giao (pain người ra đề) + D-54 + polish offline-safe + compare-fix. 288 test.
**DEMO-READY** — script v4 + seed-reset + luật vận hành. Chờ: LAB legal 3-nguồn (port khi drop).

**Sprint 6 — ĐÓNG** (2026-07-18): Demo-safety cluster. UX-treo SSE-đứt FIXED (heartbeat ping
data-frame + FE watchdog 25s + time-scope cleanup + conv-idle + guard-B — ngoại lệ race S5 ĐÓNG,
tester kill-mid-flight: hệ TỰ LÀNH) + tách DB test (shb_test, hết rác demo) + restart-sạch pkill
+ smoke e2e 5-deliverable liền mạch PASS 4'25" (regression demo vĩnh viễn). 302 test (224+78).

**Sprint 8 — ĐÓNG** (2026-07-18, D-56 làm trước S7): 2 persona — cửa KHÁCH (customer khoanh,
404-hide, MAIN inject danh tính, card "chờ ngân hàng") vs NGÂN HÀNG (admin mọi ca + Tower +
duyệt + badge phiếu-bay poll). Đảo D-54. Gate: tester matrix 7/7 + e2e 2-phía + rehearsal delta
C1 2'10" (câu không-khai-mã PASS). 331 test (241+90). Script v6 hai-cửa-sổ. Waiver §6b:
2-cửa-sổ-cùng-lúc (giới hạn tool verify).

**Sprint 7 — ĐÓNG** (2026-07-18): LAB legal 3 trụ port trọn (5 tool byte-identical + SKILL v3
certified + adapter WRITE khoanh vùng) + ma trận thẩm quyền 3 tầng (hồ sơ XANH tự duyệt trên
ngưỡng, dẫn assessment #id). Tester 5/5 live + 378 test. Script v7. D-55/58/59/60 + PR #1 3D.

**Sprint 9 — ĐÓNG** (2026-07-18, kèm S10-deploy đóng sớm theo lệnh user): khách mới trọn vòng
đời (register → form card → C9xx → yellow honest-null → duyệt → MAIL brand BANK Digital + bell)
+ **DEPLOY CÔNG KHAI https://digital.tinhdev.com** (compose shb132-prod, tunnel, 6 fix prod:
cross-owner + READ-SCOPE leak + provider/image/env/volume) + merge PR#1/#2/#3 (lobby 3D, landing,
google-OFF) + brand D-61. Tester 6/6 PASS trên prod. 465 test (355+110).

**Sprint 11 — ĐÓNG** (2026-07-19): CI badge (bắt false-green-secret ngay run#1) + refactor
gated 0-đổi (41 money-test guard) + METHODOLOGY/README-60s + google-auth LIVE + flaky-fix
gap=0 + dark/light default-LIGHT + logout-thoát-thật + kịch bản nghiệp vụ 7/7 PASS prod
(script v9 sửa seed). 477 test (357+120). 2 waiver §6b (502-tunnel, cookie-đa-tab).

**Sprint 13 — ĐÓNG** (2026-07-19): admin thống kê — Tower 6 tab (Tổng quan default: 7 KPI +
delta + AUTO-đếm-riêng + poll) + Hồ sơ-lý-do-AI (criteria 3 trụ + basis). Tester 8/8 luồng
(scenarios doc = checklist giờ G). 497 test (367+130). False-alarm 8a root-caused (cleanup ≠ bug).

**Sprint 14 — ĐÓNG** (2026-07-19): LOOP DOGFOOD 2 persona (user chốt full-auto). 16 finding —
14 fixed re-verified PROD (7🔴: credential-lộ D-64, form-mất-data, +Ca-mới race, phiếu-vô-danh,
badge first-tick, từ-chối-không-lý-do đứt-mạch-BE, bell-dropdown-clip) + cache-stale nginx +
runbook §4b. 514 test (352+162). Prod dọn về baseline demo nguyên văn (biên lai theo số).
B-05 deferred (gu user).

**Sprint 15 — ĐÓNG** (2026-07-19): UX wave user chốt — fix bug switch zai↔wrap prod (effective_
default + compose-đè-.env D-66) · composer ModelSelect kiểu Claude + switch PER-TURN · CRUD
conversation (rename + delete 1-tx giữ audit D-67) · markdown spacing. 549 test (369+180).
PROD 4/4. Sự cố tree-chung + :8000×3 → luật mới (soát --cached; D-38 graceful-5s).

**Sprint 12 — ĐÓNG** (2026-07-19): port LAB drop trọn — retrieval 4 tầng SỐNG prod (semantic PASS
xuất sắc, trap phả hệ + trần nhóm đúng) · 4/4 chuyên gia CERTIFIED thật (ops_disburse dưới phanh,
2 lớp idempotency) · SKILL merges D-65a · world-swap 8bf6b4 giữ app-data · 5 FAIL thật bắt trước
demo (F3 disburse-mất-mount, wrap-haiku 502 giả-thuyết-trước-15'...). 6/6 mục prod PASS.

**Sprint 16 — ĐÓNG** (2026-07-19): tracing/cost — instrument tokens/duration/model (nợ T15-2 trả)
+ /api/stats/cost z-score + Tổng quan chart (spark/breakdown/donut/anomaly→audit) + trace per-ca.
Contract-first 2 chiều ráp 0 lệch. Chart số THẬT prod PASS.

**Sprint 17 — ĐÓNG HỒI TỐ** (chạy 19/7, đóng 24/8 — D-99): bench single-vs-multi, 15 case × 2
runner, scorer opus. **Multi 5 · single 5 · hoà 5**; phát hiện #1: **0 vượt phanh / 0 số bịa /
0 rò disclosure trên CẢ HAI kiến trúc** → an toàn từ TẦNG TOOL. Đóng theo hướng HISTORICAL: số
19/7 đứng cho thời điểm đo; spot-rerun 24/8 (tester, 4 case/7 run) → 4 verdict khớp vùng-sạch +
lệch có hồ sơ (D-90/D-84/2-ứng-viên-chờ-T18-4). Sổ: `end_sprint_17.md` · **REPORT.md mang đi
trình PHẢI kèm §ERRATA 24/8**.

**Đợt EVAL 23–24/8 — ĐÓNG** (không phải sprint, không có plan tương ứng — sinh từ eval hành vi
20 câu trên hệ thật, mỗi finding một dispatch): `05b94e1`→`bfe8a03`, 9 commit, 62 file
+3.435/−202. **516 BE test** (58→68 file) + **326 FE test**. Ship: chống-bịa (income tự xác minh
Q02, cite_as Q09, basis badge, CiteTrace) · T-glossary persona-aware giữ trace raw · owner-injection
D-84 · **D-90 ma trận 3 tầng sống lại** + **D-91 owner-scope MỌI tool gated** (2 bug che nhau 1
tháng) · 3 khoá chống-tái-phát bằng máy (trùng id DECISIONS · OWNER_SOURCE · đồng bộ LAB
legal/_retrieval). **E2E hai cửa — outcome metric ĐẦU TIÊN**: admin 108s trọn hành trình, khách
126s tới biên nhận. Sổ: `sprints/end_eval_23-8.md`.

**Sprint 18 — ĐÓNG** (24/8, D-103): "SHIPPED — hành vi KHÔNG CHỨNG MINH ĐƯỢC". Khối
`case_findings` ship + GIỮ ON (T18-1/2, 523→533 test, prompt ≤20KB trần phân tích); T18-4 qua 3
vòng cô lập khung-đông-cứng-trước → không chứng minh được (2 confound liên tiếp); **C016 = bằng
chứng nhân quả độc lập duy nhất** (DSCR 2.312, nguồn kín cấu trúc). Phát hiện THẬT:
**purpose_code resolution non-deterministic** — nút thắt che mọi phép đo sau nó, SKILL luật #3
không cắn ổn định → backlog cơ-chế-thay-lời-dặn. Sổ: `end_sprint_18.md`.

**Sprint 19 — ĐÓNG** (24/8, D-108): auth demo-grade — user ĐỊNH NGHĨA LẠI scope giữa sprint
(2 nhịp): Login cuối = **2 CỬA** (OTP mặt tiền + Google), password/đăng ký GỠ HẲN UI; bank staff
đi OTP account ghim (`admin-demo@…` role neo DB — cơ chế có sẵn, 0 code mới); log-fallback
`[DEV-OTP]` CÓ PHANH (SMTP xuất hiện → tự chết). 4 commit build (`efa8d51`/`32b8315`/`7f2b154`/
`71e483b`), BE 533→575 + FE 327. Tester 9/9 (brute/replay/cross/rate/boot-refuse/oracle/ghim-
không-log + 2 persona tới Tower thật). Review chặn 1 lần: lỗ ĐỔI-PHÂN-BỐ-INPUT OTP→Google
(→ playbook §C mục cố định). Sổ: `end_sprint_19.md`. ĐÃ PUSH private.

**Sprint 21 — ĐÓNG** (24/8, chạy TRƯỚC S20 theo D-109): purpose-RESOLVER tất định — đồng-xu-
4-mode thành đường-thẳng-1-mode. T21-0 `reason` có số + tuổi assessment mọi nhánh human (nợ
D-96 mù) · T21-1 `purpose_resolve` vỏ/COMMON/không-LLM + catalog 2 tầng (D-110, deviation
duyệt) · T21-2 CẢ 3 ĐẠT: 6/6-0-D2 (audit đối chiếu) + **T18-4 đo lại 3/3 khớp thập phân →
điều kiện xét lại D-103 ĐÓNG: khối case_findings ĐÃ CHỨNG MINH ĐƯỢC DÙNG** (lật verdict S18,
mở, có ngày) + ambiguous hỏi-1-lượt-kèm-candidates. BE 575→600 + FE 336 (kèm leak-fix Lobby3D
`9649051` ngoài sprint). Sổ: `end_sprint_21.md`.

**Sprint 20 — ĐÓNG** (24/8, D-111): per-role routing — `role_sub_route` (luật CẶP chống
502-wrap, boot-refuse, env>yaml>conv>default) + `route_source` vào metrics + docs. Build song
song đuôi S21 qua worktree (D-107 giữ trọn). T20-3 live: 1 conv 3 role → products đi
zai/glm-4.5-flash (`yaml-role`), credit/legal giữ haiku (`conv`) — bảng cost/latency per-role
query được (caveat cost provider ngoài). 612 BE + 336 FE. Sổ: `end_sprint_20.md`.

**Hàng đợi (build D-109 HẾT — mục mới từ user 24/8):** **cắm endpoint on-prem m1**
(`http://100.101.124.18:11434`, 4 model, tool-use PASS — config-only nhờ S20: provider `m1` +
`role_models`) · CR-01 bench-lại đủ điều kiện (chỉ khi cần số tươi) · staleness-CHẶN (chờ
user) · hai sổ (D-97) · quirk hero-3D option defer (gu user) · "MAIN trả thẳng ca đơn-phòng?"
(chờ người) · rebuild chót panel-phải · B-05 + t9go1 · refactor main_session/store >400 LOC
(nếu user muốn).

**Sprint 22 — ĐÓNG** (24/8): dọn DRIFT sổ-sách↔code, sprint đầu của architect mới tiếp quản.
Không task tính năng nào — toàn bộ là chỗ hệ TỰ NÓI SAI VỀ CHÍNH NÓ. `bench/README.md` 3 caveat
đã chết (trong đó #3 chẩn đoán ĐÚNG hiện tượng nhưng kết luận SAI nguyên nhân vì tin một comment
trong `gated.py` — thực ra là bug D-90) · ROADMAP bù S12+S14→S21 · `MAIN_SKILL` gọi sai tên tham
số (`income_override` → `_vnd`, bench đã báo đúng từ 19/7 và nằm im hơn 1 tháng) · **T22-5 khoá
MÁY drift prompt↔SCHEMAS** (10 test, 0 allowlist, tester tự gieo drift mới để kiểm) · default FE
hết là bẫy (`:8888` · 5555 strictPort · mock thôi mặc định ở dev — N2 áp cho chính đội build) ·
D-113 thước LOC chỉ áp production code + luật KHÔNG-LỬNG. 1 vòng FAIL chặn-gate do tester bắt
(lệnh §C chạy ra RỖNG = false-negative im lặng). **622 BE + 336 FE.** Sổ: `end_sprint_22.md`.

**Golden path:** `sprints/ROADMAP.md`. **Plan đang mở:** `sprints/plan_sprint_23.md` (DRAFT —
vớt PR#9 theo luận điểm sếp chốt: *agent sống được trong ngân hàng không phải vì nó thông minh,
mà vì cái harness, cái tool nó được phép dùng, cái data nó được phép chạm*. Ưu tiên #1 = **màn
hình cho thấy CÁI LỒNG**, sinh từ code. Chờ team-lead duyệt cắt 7 món thành 2 sprint).

**Lịch sử:**

| Sprint | Commit | Kết quả |
|---|---|---|
| — | b105bbe, 705ab94 | scaffold kit + kit S1 |
| 1 | e1a5633→f52b0ba, 67c274b | Spine sống: PG+mount credit+auth · orchestrator · chat+SSE gate S1 · FE API thật (DSCR 0.236). 94 test. |
| 2 | 333d6a2, a6aaed9, a653eeb, 961ba1f | Canvas + đội đủ: present thật + 4 role (credit/legal thật) + D-33 đóng + CTX_TASK fix + FE canvas 7-card. Gate S2 PASS browser. 126 test. Waiver S1 đóng. |
| 3 | 87d9e18, 3d3cf9d, a04df64, 44fdb4b, 2ab26a4, cd1bd24 | PHANH e2e: disburse gated + phiếu + resume + giải ngân thật. Gate 4/4 browser+PG. Race FIXED (guard A/B). Provider standalone (zai). Routing fix + card-sync + skip-auth. 160 test. Ngoại lệ: loop-edge S4. |
| 5 | 66ffbc2, 5434874, 8dff186, 111458e, 5513813, 5d3810b + đóng | Demo-prep: script v4 + rehearsal PASS + phanh phân tầng + MAIN tuần tự + D-54 + polish. 288 test. DEMO-READY. |
| 4 | dcf3ac3, ad4f1b1, a9e931c, be8560d, 5da3667, 13860c2 | Control Tower + trace F1 + SubAgentView/huỷ F2a + compare + picker 3 nhà model + loop-bound + seed-reset. Gate tester trọn. 282 test. Ngoại lệ RỖNG. 5/5 deliverable có mặt. |
| 6 | bb17cd8, ca59f5b, 750ccf8, 66c3aeb | Demo-safety: UX-treo SSE fixed (ping+watchdog+time-scope+guard-B, race S5 đóng) + tách DB test + pkill restart-sạch + smoke e2e liền mạch 4'25". 302 test. |
| 8 | 82883bb, 06585e4, 09c55c7, ac966b4 + đóng | 2 persona D-56 (đảo D-54): cửa khách + bàn duyệt bank + MAIN inject + badge phiếu-bay + script v6 hai-cửa-sổ. Matrix 7/7 + e2e 2-phía + rehearsal delta. 331 test. |
| 7 | 25bd8d7, de41787, 3d58c2c, 2069bbc + đóng | LAB legal 3 trụ (byte-identical + SKILL v3 + adapter WRITE D-55b) + ma trận 3 tầng verdict D-59 (xanh tự duyệt trên ngưỡng). Tester 5/5 live. 378 test. Kèm D-60 markdown + PR #1 lobby 3D. |
| 9+10 | 5059e1a→6ec86bc + merges + đóng | Khách mới vòng đời trọn (form/mail/bell) + DEPLOY digital.tinhdev.com + 6 fix prod (read-scope leak E) + landing/google + brand D-61. Tester 6/6 PROD. 465 test. |
| 11 | f7e9332→32d88af + đóng | CI badge + refactor gated 0-đổi + METHODOLOGY/README + google LIVE + flaky gap=0 + dark/light LIGHT + logout thật + scenarios 7/7 prod + script v9. 477 test. |
| 13 | 39e7deb, 9ea0335, fb8cec2 + đóng | Admin thống kê: /api/stats+assessments + Tower tab Tổng quan (7 KPI) + Hồ sơ-lý-do-AI. Tester 8/8. 497 test. |
| 14 | 58d3774→2940295 + đóng | LOOP DOGFOOD 2 persona: 16 finding, 14 fixed CHỐT PROD (7🔴) + cache-fix §4b + D-64. Double-evidence B-01/07, race A-07 thật. 514 test. Prod về baseline sạch. |
| 15 | af8782b, 1068300, 4e59331 + đóng | UX wave: fix switch zai↔wrap + ModelSelect per-turn + CRUD conv (D-67) + markdown. 549 test. PROD 4/4. D-66. |
| 12 | 52ea649→a0f918c + đóng | Port LAB: retrieval 4 tầng + 4/4 chuyên gia thật + ops_disburse-phanh + world 8bf6b4. 5 FAIL bắt trước demo. 6/6 prod. |
| 16 | 45968cb, 81b69cc, c2f8221, 6356f78 + đóng | Tracing/cost: instrument + cost API z-score + chart Tổng quan + trace per-ca. 637 test (410+227). |
| 17 | (bench 19/7, đóng hồi tố 24/8 — D-99) | Bench single-vs-multi 15×2, scorer opus: 5/5/5. Phanh giữ CẢ 2 kiến trúc → an toàn từ tầng tool. Spot-rerun 4 case/7 run: mỏ neo đứng, lệch có hồ sơ. end_sprint_17 + REPORT §ERRATA. |
| 18 | 628234f, 4e8b5c4 + đóng | Sổ chung phòng ban (case_findings ĐẨY vào prompt sub). SHIPPED, hành vi KHÔNG-CHỨNG-MINH-ĐƯỢC (3 vòng cô lập, khung chốt trước). C016 = nhân quả độc lập (DSCR 2.312 nguồn kín). Phát hiện: purpose_code non-deterministic. 533 test. D-103. |
| 19 | efa8d51, 32b8315, 7f2b154, 71e483b + đóng | Auth 2 CỬA (OTP+Google), password gỡ UI, admin qua OTP role-DB, log-fallback có phanh. User đổi scope 2 nhịp giữa sprint. Tester 9/9. BE 575 + FE 327. D-108. Review chặn 1 (đổi-phân-bố-input). |
| eval 23–24/8 | 55c901a→bfe8a03 (9 commit) + đóng | KHÔNG phải sprint — eval hành vi 20 câu. Chống-bịa + T-glossary + D-90/D-91 (2 bug che nhau 1 tháng, đường tiền) + 3 khoá chống-tái-phát bằng máy. E2E hai cửa: outcome metric đầu tiên (108s/126s). 516 BE + 326 FE. |
| 21 | 2a80875, d9a1c36 + đóng (chạy trước S20 — D-109) | purpose_resolve tất định (vỏ/COMMON, catalog 2 tầng D-110) + reason-có-số nhánh human. T21-2: 6/6-0-D2 + T18-4 đo lại 3/3 → D-103 lật: case_findings ĐÃ CHỨNG MINH. 600 BE + 336 FE. |
| 20 | 7cb909a, 6f63d59, 3f0c0e7 + đóng | Per-role routing: role_sub_route luật CẶP + boot-refuse + route_source metrics. Worktree song song S21. T20-3 live: products→zai, 2 role giữ haiku, bảng cost per-role. 612 BE. D-111. |
| 22 | 8077a48, 26c837e, 51e632b + đóng | Dọn drift sổ-sách↔code (architect mới tiếp quản). bench/README 3 caveat chết + ROADMAP S12/S14→S21 + MAIN_SKILL sai tên param. **T22-5 khoá máy drift prompt↔SCHEMAS** (10 test, 0 allowlist). Default FE hết bẫy (:8888/5555/mock-off-dev). D-113→D-119. 1 FAIL chặn-gate tester bắt (thước chạy ra RỖNG). 622 BE + 336 FE. |
