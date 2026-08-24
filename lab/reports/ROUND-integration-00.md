# ROUND-integration-00 — mở phase cuối (19/7 ~2h): Planner + Integration

## ①PLANNER — chưng skill từ orchestrator-rig (đúng kế hoạch CLAUDE.md: train SAU CÙNG,
nguyên liệu = nghi thức em đã sống khi điều phối 4 con):
Nguồn chưng: (a) chuỗi 7-bước mentor + thứ tự route Credit→Legal→Products→Ops đã dùng suốt
teacher-forcing; (b) luật phong-bì-nguyên-văn (mọi con đều có luật "dùng nguyên kết quả phòng
trước"); (c) nghi thức hòa giải lệch-lương (Legal báo → re-dispatch Credit + income_override);
(d) ranh phanh (planner không gọi tool nghiệp vụ, không phán verdict/lane, cổng người thì dừng);
(e) disclosure khách (wiki ung-xu-disclosure — đón hướng app).
Sản phẩm: skills/planner/SKILL.md — prod dùng làm ruột nghiệp-vụ của MAIN_SKILL.

## ②QĐ-I-1 [TOOL, additive — thi hành QĐ-L6 đã treo từ ROUND-legal-00]:
credit_assess += income_override_vnd (None mặc định — không truyền thì hành vi y cũ, key Credit
an toàn; truyền >0 → thay monthly_income, ghi rõ vào inputs + assumptionsUsed). Regression bắt
buộc: 3 ca biên y nguyên khi không truyền. Smoke: C017 declared 20tr vs override 16tr (verified).

## Kế tiếp (tick sau): demo-1-lệnh ca liên-phòng APP02 + vòng lặp C017 · thiết kế bảng
single-vs-multi (cùng bộ câu, 1-agent-gộp vs planner+4-specialist, đo verdict/căn-cứ/lộ-thông-tin).

## KẾT QUẢ tick 1 (19/7 ~2h30):
- ①Planner SKILL.md v0 chưng xong (skills/planner/ — 7 luật, mỗi luật có gốc án thật 4 con;
  route theo bản-chất-câu; 3 chuỗi mẫu đã sống; disclosure khách đón hướng app).
- ②income_override_vnd vào credit_assess (additive): regression 3 ca biên Y NGUYÊN ✓ ·
  validate isfinite/>0 ✓ · inputs.incomeSource ghi rõ nguồn lương ✓.
- **Ca demo LẬT VERDICT chốt: C017 vay 600tr** — declared 20tr → DSCR 1.401 eligible;
  Legal xác minh 16tr → override → DSCR 1.121 INELIGIBLE. Đắt vì multi-agent ĐỔI KẾT LUẬN
  (single-agent không có Legal xác minh sẽ duyệt nhầm 600tr — đây chính là số cho bảng
  single-vs-multi).
