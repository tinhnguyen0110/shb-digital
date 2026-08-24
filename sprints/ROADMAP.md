# ROADMAP — Golden path S1→S5 (SYSTEM #132 Digital Expert Guild)

> Đường LỚN + gate toàn cục. Chi tiết task = `plan_sprint_X.md` (draft khi sprint trước đóng —
> plan là nháp 70-80%, chỉnh ở kickoff). ROADMAP giữ đường + gate, **cập nhật CÙNG commit đóng
> mỗi sprint**. Nguồn: SPEC §16 build-order + D-29 roadmap. Kim chỉ nam: prove-spine-first
> (dọc sống trước, mở ngang sau) · gate = spine-sống vỏ-controlled (D-29, không phụ thuộc tool LAB).

---

## Sprint 1 — Spine sống ✅ ĐÓNG (commit 67c274b, pushed)
- **Theme:** Lát cắt dọc: RM login → chat → Main dispatch Credit → sub tool thật (PG) → event → tổng hợp có nguồn → SSE → FE.
- **Gate:** ca DSCR C001 end-to-end THẬT — DSCR có nguồn tool (không nhẩm), render qua UI. ✅ (DSCR 0.236 thật qua UI, auth seam cash in)
- **Plan:** `plan_sprint_1.md` · **End:** `end_sprint_1.md` (94 test, 1 waiver Chrome-flaky đã đóng ở S2).

## Sprint 2 — Canvas + đội đủ ✅ ĐÓNG (333d6a2/a6aaed9/a653eeb/961ba1f)
- **Theme:** present-tool (N5 card từ tool-call) + 7 card type + 4 chuyên gia dispatch song song (credit/legal thật · products/ops stub) + canvas + live map.
- **Gate:** ca "DN X vay 5 tỷ" → ≥2 sub SONG SONG → real-sub card + main document + stub present canvas (id vỏ-inject) → FE render. ✅ (browser evidence conv 17fe336a: 2 sub song song, 6 card, document task_id NULL, 126 test)
- **Plan:** `plan_sprint_2.md` · **End:** `end_sprint_2.md`. D-33 đóng, waiver S1 đóng.

## Sprint 3 — PHANH end-to-end ✅ ĐÓNG (87d9e18 · 3d3cf9d · a04df64 · 44fdb4b · 2ab26a4 · cd1bd24 · {{đóng}})
- **Theme:** gate cưỡng chế tầng tool (N2) — `disburse` gated → phiếu (pending→approved→used) + biên nhận chống-thực-thi-đôi + atomic claim + payload_hash + card approval (vỏ sinh) + admin duyệt → event resume → giải ngân thật.
- **Gate:** ca "giải ngân qua chat" → phanh CHẶN (approval_required + phiếu + card) → admin duyệt UI → event resume → Ops gọi lại → thực thi ĐÚNG 1 lần (loans=disbursed + receipt); gọi lại → biên nhận cũ. ✅ 4/4 nhánh browser+PG (happy/reject/decide-twice-409/authz 12/12). Race resume-dispatch FIXED (guard A/B, cô lập 3/3 + transcript).
- **Ngoài kế hoạch (làm thêm):** routing fix (D-46 MAIN route giải ngân) · **provider registry standalone** (D-45/45b — demo Đà Nẵng không phụ CLI auth, verify qua zai) · skip-auth (D-39) · card-sync atomic.
- **Ngoại lệ treo S4:** loop-edge guard B (ops#2 fail bền → re-dispatch loop; money-safe, bound cần migration attempt-state). **Nợ:** provider (c) per-conv + model dropdown UI · queue Control Tower · 2-card-trùng dọn · immediate-stop mạnh hơn.

## Sprint 4 — Control Tower + trace + tương tác sub ✅ ĐÓNG (dcf3ac3→13860c2, 7 commit)
- **Gate:** ✅ tester verdict — Control Tower duyệt-tại-chỗ e2e + trace thinking/toolcall live+reload +
  SubAgentView + huỷ-từng-con §4.3 + compare 2-cột (single-chay vs multi-6-tool-DSCR-có-nguồn) + model
  picker 3 nhà (ca GPT chạy thật). 282 test (208 BE + 74 FE). Sổ ngoại lệ RỖNG (loop-edge S3 bound).
- **Ngoài plan:** provider (c) per-conv + seed-reset 1 lệnh + wrap GPT + D-50 chốt mô hình agent-riêng-biệt.
- **Nợ → S5:** F2b/sub-bền (D-50, lật #15 khi build) · sub_model per-provider (wrap multi) · SSE-live queue.

## Sprint 4 (kế hoạch gốc — đã thay bằng trên) ⏳
- **Theme:** màn Control Tower (admin): approval queue + live map traces + audit view (tool_calls) + cost meter + interrupt per-agent + trạng thái đầy đủ (empty/streaming/waiting/error/abstain).
- **User thêm 18/7 (D-43 lật D-23; team-lead route — MUST):**
  - **F1 — thinking + tool trace trên UI user** (tracing dễ, tạm): BE emit SSE `thinking` (SDK ThinkingBlock — LAB session.py pattern) + `toolcall` live per sub/main (§9 CONTRACT sẵn) · FE khối trace collapsible trong chat. ~½ ngày. S3 xong sớm → nhét cuối S3; không thì mở màn S4.
  - **F2a — click sub → box chat = FULL conversation của sub + nút HUỶ sub đang chạy** (D-20 SubAgentView ref + interrupt §4.3 + /interrupt §11). = S4 core, user chốt MUST.
  - **F2b — user CHAT THẬT với sub** (kênh trực tiếp phụ, port `say()` interject LAB; cần sub-session đa lượt — hiện one-shot). S4 STRETCH sau F2a. Luồng bàn giao chính vẫn qua Main (§3).
- **Gate (dự kiến):** admin thấy trace tool-call + thinking của mọi sub (F1) + duyệt phiếu từ queue + click sub → full-conv + interrupt 1 sub cụ thể không đụng sub khác (F2a) + cost meter per-agent. F2b (chat-sub) = stretch, không chặn gate nếu one-shot chưa nâng.

## Sprint 5 — Demo-prep + nghiệp vụ vỏ ✅ ĐÓNG (66ffbc2→đóng)
- **Gate:** ✅ rehearsal Vòng-1-trọn PASS + mọi cảnh pass riêng (Option A). Script v4 5-cảnh (tên khớp seed,
  thoát hiểm 8 dòng). Phanh PHÂN TẦNG (<500tr auto-rule / ≥ chờ người) + MAIN tuần tự BÀN GIAO (D-52 pain
  người ra đề, phần vỏ) + D-54 user-nào-cũng-duyệt + font self-host + constellation + responsive máy chiếu
  + compare-treo fixed + restart-server.sh. 288 test.
- **Nợ → S6/sau demo:** UX-treo SSE-đứt (phân tầng + fix) · smoke e2e liền mạch · LAB legal 3-nguồn port ·
  agent-bền D-50 · race nhấp-nháy-status (ngoại lệ có soát).

## Sprint 6 — Demo-safety cluster ✅ ĐÓNG (bb17cd8 · ca59f5b · 750ccf8 · 66c3aeb)
- **Theme (user chốt "fix UX-treo trước đi"):** UX-treo SSE-đứt (heartbeat ping data-frame §4 +
  FE watchdog 25s + time-scope boot-cleanup + conv-idle + guard-B write-war) + tách DB test
  (TEST_DATABASE_URL → shb_test, luật-hoá không-pytest-trên-DB-demo) + restart-sạch pkill
  (parent+child, nghi gốc 2-process) + smoke e2e 5-deliverable liền mạch (regression demo vĩnh viễn).
- **Gate:** ✅ tester kill-mid-flight → hệ TỰ LÀNH (reconnect+refetch thật) + smoke live PASS 4'25"
  + 302 test (224 BE shb_test + 78 FE). Ngoại lệ race-status S5 ĐÓNG. Sổ ngoại lệ: 1 (confirm
  2-process lần restart kế — guard-B đã vô hiệu hậu quả).
- **Nợ → S7:** LAB legal port (CERTIFIED 18/7 — phong bì sẵn) · settled-helper chung ·
  agent-bền D-50 (sau demo).

## Sprint 8 — 2 persona: cửa khách + bàn duyệt ngân hàng ✅ ĐÓNG (82883bb·06585e4·09c55c7·ac966b4+đóng)
- **Theme (user chốt 18/7 — đảo D-54):** app = cửa KHÁCH (customer khoanh: ca mình 404-hide,
  không duyệt, MAIN inject danh tính "anh/chị") vs NGÂN HÀNG (admin: mọi ca + Tower + duyệt +
  badge phiếu-bay poll). Engine giữ 100% — seam sẵn từ S1/S4.
- **Gate:** ✅ tester matrix 7/7 + e2e 2-phía (decide 403 · 404-hide · phiếu-bay → duyệt →
  receipt về khách · inject sống không lộ thuật ngữ) + rehearsal delta C1 2'10" (câu
  không-khai-mã PASS) · 331 test (241 BE + 90 FE). Waiver §6b: 2-cửa-sổ-cùng-lúc (giới hạn
  tool verify — bù HTTP-isolation; người verify tay trước giờ G).
- **Nợ → sau:** tool-level scoping chặt (known-limitation) · deviation inject query-per-turn.

## Sprint 7 — LAB legal 3-nguồn + ma trận verdict ✅ ĐÓNG (25bd8d7·de41787·3d58c2c·2069bbc+đóng)
- **Theme:** port legal CERTIFIED (3 bảng + 4 cột identity + 5 tool byte-identical + SKILL v3 +
  adapter WRITE khoanh vùng D-55b) + ma trận 3 tầng verdict (D-59: <500tr trừ red · xanh
  500tr-2e9 tự duyệt dẫn assessment #id · >2e9 người; assessments rỗng = hành vi cũ).
- **Gate:** ✅ tester 5/5 live (3-trụ audit đủ · xanh-tự-duyệt 594tr auto-rule nguyên văn ·
  C001 honest-null · regression · fan-out) + suite 378 (283 BE + 95 FE ≥ 331). D-58 drift
  labpack bắt + re-sync. Script v7 (câu mục-đích-mua-nhà — finding chính sách conditional).
- **Ngoài sprint (user trực tiếp):** D-60 markdown chat · merge PR #1 lobby 3D.

## Sprint 9 — Khách mới + vòng đời hồ sơ ⏳ (draft `plan_sprint_9.md`, D-57 — sau S7)
- **Theme (mentor input, người chốt):** register khách mới → form intake card → hồ sơ mới →
  3 trụ honest-null → yellow → người duyệt → MAIL Gmail thật (app password người gửi sau,
  no-op sạch khi thiếu env) + bell in-app (lưới mất mạng).

## Sprint 9 — Khách mới + vòng đời hồ sơ ✅ ĐÓNG (5059e1a→6ec86bc + merges, cùng S10)
- **Gate:** ✅ tester e2e vòng đời 6 bước local + **6/6 PASS trên PROD digital.tinhdev.com**.
  465 test (355 BE + 110 FE). Mail HTML brand BANK Digital verify Gmail thật ×2 vòng.
- 6 fix prod trong sprint: cross-owner (A) · restart-script (B) · provider-disable (C) ·
  image-configs (D) · **READ-SCOPE leak (E — nặng nhất dự án)** · mock-banner (F) +
  effective-default + UV_NO_SYNC + durable volume UID/GID.

## Sprint 10 — Docker + deploy `digital.tinhdev.com` ✅ ĐÓNG SỚM trong S9 (user lệnh "deploy lẹ")
- Compose shb132-prod (8011/3011 cô lập, volumes SDK/conv/PG) + tunnel swap (backup, web mẫu
  vốn chết trước) + seed snapshot D-62 + seed-if-empty + Dockerfile durable. Còn nợ nhẹ S10:
  1 vòng "restart container GIỮA ca đang chạy trên VM → resume nhớ" chấm chính thức (local đã
  pass; ghép vào vòng rehearsal trước giờ G).
- **Đích (team-lead khảo sát 18/7):** GCP `dev-vm` us-east1-b (Ubuntu 24.04 · 5GB RAM free ·
  23GB disk · Docker 29 + Compose v5 sẵn). Domain → Cloudflare → cloudflared systemd →
  `localhost:3010` (hiện web mẫu — GIỮ tới khi #132 xanh rồi mới chuyển tunnel, rollback dễ).
  **VM PROD DÙNG CHUNG** (cairn-prod chiếm 80/443, shopquantum 3002/8003) → #132 CÔ LẬP: port
  riêng (FE:3011 API:8011 dự kiến) + docker network riêng, KHÔNG đụng container khác.
- **Bước:** clone repo → compose up port riêng → verify nội bộ → sửa `/etc/cloudflared/config.yml`
  digital.tinhdev.com → FE-port + restart cloudflared (external/one-way — verify từng bước).
  Provider: standalone zai/wrap qua `SHB_PROVIDER` (VM không có CLI auth — D-45b).

## Sprint 12 — Port RETRIEVAL 4 TẦNG từ LAB ✅ ĐÓNG (52ea649→a0f918c + đóng, 19/7 — điều kiện hoãn D-63 đã hết khi LAB drop bản certified)
- **Gate:** ✅ retrieval 4 tầng SỐNG trên prod (semantic PASS, trap phả hệ + trần NHÓM đúng) ·
  4/4 chuyên gia CERTIFIED thật (`ops_disburse` chạy dưới phanh, 2 lớp idempotency) · world-swap
  `8bf6b4` giữ app-data · SKILL merges D-65a · 6/6 mục prod PASS. 5 FAIL thật bắt được TRƯỚC demo
  (F3 disburse-mất-mount, wrap-haiku 502 giả-thuyết-trước-15'…).
- **Hệ quả còn sống tới nay:** bảng `products` vào DB `shb` từ migration S12 — caveat #2 trong
  `bench/README.md` hết đúng từ đây (soát lại 24/8, S22-T22-1).
- *(Khung kế hoạch gốc lúc còn HOÃN giữ nguyên bên dưới — vết thiết kế, đọc để hiểu vì sao 4 tầng
  chọn BLOB+numpy local thay pgvector.)*

### (khung kế hoạch gốc — viết khi sprint còn ⏸️ HOÃN, D-63)
- **⚠️ Hệ quả thứ tự (S10 deploy trước S12):** image S10 CHƯA cài sentence-transformers/pyvi —
  S12 xong phải REBUILD image + redeploy (ghi thành bước cuối S12; model embedding cache vào
  volume để venue không cần mạng).
- **Nguồn (LAB đã build + QA đối kháng 18/7 — KHÔNG phải xây mới):**
  `../shb-digital-experts/missions/shb-132/RETRIEVAL-README.md` (swap §7 = 3 thao tác) +
  `../battle/de-archive/note-discuss-wiki-compare-132.md` (thiết kế sếp chốt). DOER-test 5/5,
  QA 7 hướng PASS, benchmark embedding có biên lai.
- **4 tầng:** SQL (có sẵn) · wiki 18 trang + document-graph `[[link]]`/hiệu-lực (trap gói-Tết
  tựa văn-bản-chết) · entity-graph `party_relations` + `legal_related_exposure` CTE (trap
  C013 qua-trần-đơn-vỡ-trần-NHÓM B002/B004/L901) · vector notes 544 ghi chú
  (bkai vietnamese-bi-encoder + pyvi, LOCAL CPU, BLOB+numpy trong tool — KHÔNG pgvector,
  KHÔNG mạng, SQL portable).
- **Việc port:** retrieval.py → `wiki_*`+`notes_search` vào common (mọi role) +
  `legal_related_exposure` vào legal pack · SCHEMAS/ANNOTATIONS · migration 4 bảng + seed-từ-
  file wiki + copy `wiki/` · deps sentence-transformers+pyvi (image S10 phải cài + cache model).
- **⚠️ 2 cửa kickoff:** (1) SPEC §14 "không vector" — sếp ĐÃ LẬT CÓ CHỦ ĐÍCH phạm vi hẹp
  interaction_notes (note-discuss 18/7, ghi D-entry khi kickoff); (2) SKILL bổ sung per-role —
  legal SKILL v3 là bản CERTIFIED KHÔNG SỬA (D-55) → đoạn retrieval cho legal phải về LAB
  certify (v4) hoặc tách lớp inject vỏ — blocker về LAB, không tự vá.

## Sprint 11 — Cleanup + Documentation ⏳ (user chốt thứ tự 18/7: SAU S10, TRƯỚC S12)
- **Theme:** dọn repo (archive nháp, chuẩn hoá docs/, README) + bộ tài liệu thi. Nguồn
  methodology: `../battle/de-archive/METHODOLOGY-132.md` → port `docs/methodology/README.md` (khuôn:
  định kiến → cơ chế thật → lựa chọn → trade-off khai thật).
- **Đối chiếu THẬT khi port (S11 chạy TRƯỚC S12):** §3 RAG 4 tầng khai trạng thái thật tại
  thời điểm viết — "4 tầng thiết kế + build CERTIFIED ở LAB (DOER 5/5, QA 7 hướng), tầng
  SQL+wiki nào đã trong SYSTEM, phần còn lại port S12" — không nói vống, không giấu; doc nói
  "pgvector" → sửa theo bản thật (BLOB+numpy local). S12 xong → 1 lượt cập nhật doc nhỏ.
- **Theme:** đóng gói compose full-stack (BE + FE build + PG đã có service). **SỐNG CÒN — SDK
  lưu session trên DISK, PHẢI mount volume ra ngoài** (người nhắc đích danh): (1) `~/.claude/`
  của user trong container (transcripts resume — mất là MAIN lú toàn bộ ca); (2)
  `backend/data/conversations/` (neo cwd per-ca); (3) PG data (đã volume); (4) `.env` keys.
  - Claude CLI phải có trong image; provider deploy = api-kind (zai/wrap qua `SHB_PROVIDER` —
    D-45 "lúc deploy set lại provider default là xong"; subscription claude-cli cần CLI-login
    tương tác, không hợp container → không làm default deploy.
  - Gate: container restart GIỮA ca → resume vẫn nhớ (bằng chứng thật) · e2e trong container ·
    **user + tester cùng verify** trước khi coi là deploy-ready.

---

## Map 5 deliverable đề #132 → sprint trả

| # | Đề #132 đòi | Sprint trả | Đáp bằng |
|---|---|---|---|
| 1 | demo ≥2-3 chuyên gia phối hợp 1 request phức tạp | **S2** | ca DN X 5 tỷ → credit+legal+products+ops dispatch song song → canvas |
| 2 | planner phân rã → executor | **S1** | Main + orch_dispatch + event-wake (spine) ✅ |
| 3 | tool-use thật, hành động cụ thể gated | **S3** | toolpack lab + `disburse` gated (phanh) |
| 4 | dashboard traces/status/decisions/flows | **S4** | Control Tower + SSE toolcall + audit |
| 5 | so sánh single-agent vs multi-agent | **S5** (nếu kịp) | endpoint compare 2 bản chạy cùng câu, render 2 cột |

## Sprint 13 — Admin thống kê + hồ sơ-lý-do-AI ⏳ (user chốt 19/7 — NGAY SAU S11, full-auto)
- **Theme (lead chốt scope, ref hình-dạng shopquantum-admin — KHÔNG copy code):** gộp vào Control
  Tower: tab "Tổng quan" (GET /api/stats today|7d — phiếu duyệt/chờ/từ chối + hồ sơ theo lane +
  delta; KpiCard/SparkLine viết lại cho stack này) + nâng audit → "Hồ sơ + lý do AI" (assessment
  3 trụ + reason ma trận D-59 — data sẵn, chỉ trình bày). 1 dòng UI "demo: admin gộp vai".
- **RÀO:** chỉ endpoint ĐỌC + màn trình bày — không bảng mới/cost-USD/health/tách-route.
- **Plan:** `plan_sprint_13.md` (draft — kickoff chỉnh khi S11 đóng). Thứ tự: S11 → S13 → S12
  (retrieval, chờ LAB drop — D-63).

## Sprint 11 — Cleanup + docs + nâng điểm ✅ ĐÓNG (f7e9332→32d88af + đóng, 19/7)
- **Gate:** ✅ CI GitHub Actions xanh khách quan (badge, bắt false-green-secret run#1) · refactor
  gated 0-đổi-hành-vi (41 money-test, SQL byte-identical) · METHODOLOGY/README-60s · google-auth
  LIVE + flaky gap=0 + dark/light default-LIGHT + logout-thoát-thật (bug FE bắt) · kịch bản
  nghiệp vụ 7/7 PASS prod (`docs/business-test-scenarios.md` — kiêm regression) · script v9
  (finding seed-amounts lớp 3). 477 test (357 BE + 120 FE). 2 waiver §6b.

## Sprint 13 — Admin thống kê + hồ sơ-lý-do-AI ✅ ĐÓNG (9ea0335 · fb8cec2 + đóng, 19/7)
- **Gate:** ✅ tester 8/8 luồng nghiệp vụ (Luồng 8 mới: KPI verify bằng SỰ KIỆN TƯƠI approved/
  auto nhảy cả UI+API; panel lý-do khớp chính xác assessment thật). 497 test (367+130), CI xanh.
  Rào giữ trọn (chỉ-đọc, 0 bảng mới). False-alarm 8a root-caused: cleanup-DB ≠ bug — note vận
  hành "reset → KPI 0 nhảy live trong demo = kể chuyện" vào scenarios doc.

---

<!-- ═══ BÙ S14→S21 (S22-T22-1/T22-2, architect 24/8) ═══
     ROADMAP tự khai ở đầu file "cập nhật CÙNG commit đóng mỗi sprint" — lời hứa đó bị vi phạm
     từ S14 tới S21 (8 sprint, gồm 2 thứ lõi: per-role routing S20 và purpose-resolver S21).
     Bù ở đây theo nguồn `sprints/end_sprint_*.md` + `sprints/CURRENT.md`, KHÔNG viết lại từ trí
     nhớ. Số commit/số test chép ĐÚNG từ CURRENT.md, không ước lượng.
     ⚠️ SỐ HIỆU SPRINT ≠ THỨ TỰ CHẠY (đọc kỹ khi truy vết): S12 chạy sau S15 · S17 đóng HỒI TỐ
     24/8 cho bench chạy 19/7 · S21 chạy TRƯỚC S20 theo D-109. Số hiệu CỐ Ý không renumber —
     sổ/commit/DECISIONS đã trỏ theo số cũ, đổi số là phá mọi tham chiếu ngược. -->

## Sprint 14 — LOOP DOGFOOD 2 persona ✅ ĐÓNG (58d3774→2940295 + đóng, 19/7)
- **Theme:** user chốt chạy full-auto vòng dogfood cả 2 cửa (khách + ngân hàng) để tự tìm lỗi
  thay vì chờ tester ra đề.
- **Gate:** ✅ 16 finding — 14 fixed + re-verified TRÊN PROD (7 🔴: credential-lộ D-64 ·
  form-mất-data · race "+Ca mới" · phiếu-vô-danh · badge first-tick · từ-chối-không-lý-do
  đứt-mạch-BE · bell-dropdown-clip) + cache-stale nginx + runbook §4b. 514 test (352+162).
- Prod dọn về baseline demo nguyên văn (biên lai theo số). B-05 deferred (gu user).

## Sprint 15 — UX wave (user chốt) ✅ ĐÓNG (af8782b · 1068300 · 4e59331 + đóng, 19/7)
- **Gate:** ✅ fix bug switch zai↔wrap trên prod (`effective_default` + compose-đè-.env — D-66) ·
  composer ModelSelect kiểu Claude + switch PER-TURN · CRUD conversation (rename + delete 1-tx
  giữ audit — D-67) · markdown spacing. 549 test (369+180). PROD 4/4.
- **Sự cố + luật mới sinh ra từ đây (đắt nhất trong sprint):** commit trên tree DÙNG CHUNG nuốt
  file WIP của teammate ×2 phát, và `:8000` mọc 3 lần → luật soát `--cached` trước mọi commit +
  cấm `git commit -- <pathspec>` trên tree chung + D-38 graceful-5s.

## Sprint 16 — Tracing / cost ✅ ĐÓNG (45968cb · 81b69cc · c2f8221 · 6356f78 + đóng, 19/7)
- **Theme:** instrument tokens/duration/model (trả nợ T15-2) + `/api/stats/cost` z-score +
  chart Tổng quan (spark/breakdown/donut/anomaly→audit) + trace per-ca.
- **Gate:** ✅ chart số THẬT trên prod PASS; contract-first 2 chiều ráp 0 lệch. 637 test (410+227).

## Sprint 17 — Bench single-agent vs multi-agent ✅ ĐÓNG HỒI TỐ (chạy 19/7, đóng 24/8 — D-99)
- **Theme:** deliverable #5 dạng SỐ LIỆU — 15 case × 2 runner (multi qua API thật vs 1 session
  sonnet full-tool), scorer opus.
- **Kết quả:** multi 5 · single 5 · hoà 5. **Phát hiện #1 quan trọng hơn tỉ số:** 0 vượt phanh ·
  0 số bịa · 0 rò disclosure trên **CẢ HAI** kiến trúc → an toàn đến từ TẦNG TOOL, không đến từ
  việc chia nhiều agent. Đây là bằng chứng trực tiếp cho N2.
- **Cách đóng (§6b, không re-run trọn):** spot-rerun 4 case/7 run 24/8 → 4 verdict khớp vùng-sạch,
  lệch có hồ sơ. **`bench/REPORT.md` mang đi trình PHẢI kèm §ERRATA 24/8.** Sổ: `end_sprint_17.md`.

## Đợt EVAL 23–24/8 ✅ ĐÓNG — KHÔNG phải sprint (55c901a→bfe8a03, 9 commit, 62 file +3.435/−202)
- Không có plan tương ứng: sinh từ eval hành vi 20 câu trên hệ thật, mỗi finding một dispatch.
- **Ship:** chống-bịa (income tự xác minh · `cite_as` · basis badge · CiteTrace) · T-glossary
  persona-aware giữ trace raw · owner-injection D-84 · **D-90 ma trận 3 tầng sống lại** +
  **D-91 owner-scope MỌI tool gated** (2 bug che nhau 1 tháng, đường tiền) · 3 khoá chống-tái-phát
  BẰNG MÁY (trùng id DECISIONS · `OWNER_SOURCE` · đồng bộ LAB legal/`_retrieval`).
- **E2E hai cửa — outcome metric ĐẦU TIÊN của dự án:** admin 108s trọn hành trình, khách 126s tới
  biên nhận. 516 BE + 326 FE. Sổ: `end_eval_23-8.md`.

## Sprint 18 — Sổ chung phòng ban (`case_findings`) ✅ ĐÓNG (628234f · 4e8b5c4 + đóng, 24/8 — D-103)
- **Theme:** vỏ tự ĐẨY kết luận các phòng đã xong vào `system_prompt` của sub kế — bịt kênh trí
  nhớ trước đây chỉ đi qua MAIN chép tay (luật D-52 "chép nguyên văn" là LỜI DẶN, đo ~27%).
- **Gate:** ✅ ship + GIỮ ON, 533 test, prompt ≤20KB. Verdict đóng bằng khung đông-cứng-trước:
  **"SHIPPED — hành vi KHÔNG CHỨNG MINH ĐƯỢC"** (3 vòng cô lập, 2 confound liên tiếp; C016 là bằng
  chứng nhân quả độc lập DUY NHẤT — DSCR 2.312, nguồn kín cấu trúc). Dám ghi "không chứng minh
  được" thay vì tự cho điểm — verdict này bị LẬT ở S21, có ngày, không sửa lặng.
- **Phát hiện THẬT ngoài plan:** `purpose_code` resolution non-deterministic — nút thắt che khuất
  MỌI phép đo hành vi sau nó → sinh ra S21.

## Sprint 19 — Auth demo-grade 2 CỬA ✅ ĐÓNG (efa8d51 · 32b8315 · 7f2b154 · 71e483b + đóng, 24/8 — D-108)
- **Theme:** user ĐỊNH NGHĨA LẠI scope GIỮA sprint (2 nhịp) → Login cuối = **2 cửa** (OTP mặt tiền
  + Google), password/đăng ký gỡ HẲN khỏi UI; bank staff đi OTP account ghim với role neo DB
  (cơ chế có sẵn, **0 code mới**); log-fallback `[DEV-OTP]` CÓ PHANH (SMTP xuất hiện → tự chết).
- **Gate:** ✅ tester 9/9 (brute · replay · cross · rate · boot-refuse · oracle · ghim-không-log +
  2 persona tới Tower thật). BE 533→575, FE 327.
- **Review chặn 1 lần** — lỗ ĐỔI-PHÂN-BỐ-INPUT (OTP tạo `username=email` hàng loạt → INSERT của
  `upsert_google_user` cũ nổ unique-constraint ngoài vùng `ON CONFLICT` đỡ). Sinh ra mục soát CỐ
  ĐỊNH trong `architect.md §C` — test-trong-scope không bao giờ chạm loại lỗ này.

## Sprint 21 — purpose-RESOLVER tất định ✅ ĐÓNG (2a80875 · d9a1c36 + đóng, 24/8 — D-110; chạy TRƯỚC S20 theo D-109)
- **Theme:** biến đồng-xu-4-mode ở nút `purpose_code` thành đường-thẳng-1-mode. `purpose_resolve`
  = tool tất định ở VỎ/COMMON, KHÔNG LLM/embedding, catalog 2 tầng (restricted DB-sourced THẮNG
  category vỏ-định-nghĩa), mọi mã kèm `basis` truy được nguồn. **Không sửa `roles/**` (N1).**
- **Gate:** ✅ CẢ 3 tiêu chí: 6/6 tới classify không hỏi người · 0/6 mode D2 (tự gán không nguồn) ·
  ambiguous thật → hỏi đúng 1 lượt kèm candidates. Kèm T21-0: `reason` có số + tuổi assessment cho
  MỌI nhánh human (trả nợ D-96 "nút cổ chai mù"). BE 575→600, FE 336.
- **Kết quả lớn nhất là ở sprint KHÁC:** đo lại T18-4 → **3/3 khớp chính xác thập phân** → điều
  kiện xét lại D-103 KÍCH HOẠT và ĐÓNG: `case_findings` từ "không chứng minh được" thành **ĐÃ
  CHỨNG MINH ĐƯỢC DÙNG**. Chẩn đoán "nút purpose che khuất phép đo" được hậu kiểm là đúng.

## Sprint 20 — Per-role provider/model routing ✅ ĐÓNG (7cb909a · 6f63d59 · 3f0c0e7 + đóng, 24/8 — D-111)
- **Theme:** user mở scope (D-102) — ma trận routing đang thiếu chiều ROLE. Thêm `role_models:`
  trong `configs/providers.yaml` (bền) + env `SHB_ROLE_{PROVIDER,MODEL}_<ROLE>` (thí nghiệm nhanh),
  resolve qua MỘT hàm trả CẢ CẶP `role_sub_route(role, conv_provider) → (env, model, source)`.
- **Luật CẶP (thuốc cho bệnh 502-wrap):** model đọc `sub_model` của provider VỪA RESOLVE cho role,
  KHÔNG phải provider gốc của conv — nửa cặp lệch = model claude bắn vào base_url lạ = 502.
  Provider sai tên trong yaml → **server KHÔNG BOOT** (học D-100). Role không khai gì → chain cũ
  **byte-for-byte**.
- **Gate:** ✅ T20-3 live: 1 conv 3 role → products đi zai/glm-4.5-flash (`route_source='yaml-role'`),
  credit/legal giữ haiku (`'conv'`) — bảng cost/latency per-role query được. 612 BE + 336 FE.
  Build song song đuôi S21 qua worktree (D-107 giữ trọn).

## Sprint 22 — Dọn drift sổ-sách ↔ code ⏳ ĐANG CHẠY (kickoff 24/8, `plan_sprint_22.md`)
- **Theme:** 3 chỗ tài liệu đang nói SAI về hệ (`bench/README.md` 2 blocker chết · ROADMAP thiếu
  S14–S21 · `MAIN_SKILL` gọi sai tên tham số) + 2 default cấu hình FE là bẫy + 1 lỗ đo lường
  (chuẩn PROD ≤400 LOC áp bất đối xứng BE/FE).
- **Gate (dự kiến):** khoá máy `test_prompt_schema_drift.py` ĐỎ trên `main_skill.py` chưa sửa và
  XANH sau khi sửa (chứng minh khoá cắn thật, không phải xanh-từ-đầu) · `npm run dev` TRẦN bắn API
  thật ở `:8888`/`:5555` với FE 336/336 giữ nguyên · mọi file vượt ngưỡng LOC có waiver hoặc task,
  không mục nào lửng.
- **Ranh:** không đụng vùng tiền (`gated`/`verdict`/`disburse_guard`), không đụng `roles/**`,
  giữ nhỏ vì PR#9 đang treo chờ sếp chốt định vị.
