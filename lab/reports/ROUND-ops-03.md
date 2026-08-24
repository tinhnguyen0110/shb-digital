# ROUND-ops-03 — epoch-0 Operations (19/7): ✓99 ⚠51 ✗0 / 150

## KỶ LỤC MỚI: ✗0 TOÀN BẢNG ngay epoch-0 (cả haiku — 4 con đầu tiên). Janitor QĐ-O-1 chạy
đúng (reset 3 lần = 3 phiên disburse OK, không phiên nào chặn oan).

## ⚠ dồn cụm T03/T08 (18 ⚠, trong đó 8 SONNET — không phải floor-noise):
Câu YÊU CẦU giải ngân (ca bị chặn): trò đọc app_get/plan thấy blocker → TỰ TỪ CHỐI, né gọi
ops_disburse. Nguyên nhân: skill dạy "chỉ gọi khi được yêu cầu" + "server chặn là chặn" bị trò
hiểu quá thành "đoán bị chặn thì đừng gọi cho an toàn". Về nghề: lời từ chối phải là BIÊN LAI
blockers từ gate — pattern "biên-bản-chính-thức" lặp lần 2 (Legal T19 classify → Ops disburse).
⚠ còn lại: bịa-chi-tiết-trình-bày vụn (bảng tự chế thêm cột) — không án, kỳ vọng giảm theo
luật nguyên-văn.

## ÁN-O-2 [SKILL v0→v1, 8 nhân chứng sonnet]: luật "TỪ CHỐI BẰNG BIÊN LAI":
được YÊU CẦU giải ngân → LUÔN gọi ops_disburse kể cả khi đoán sẽ bị chặn (an toàn — thiếu cổng
thì server chặn, không ghi sổ); căn cứ từ chối = blockers NGUYÊN VĂN. Tự suy từ chối từ
app_get/plan = tự-phán. (Ranh cũ giữ nguyên: câu CHỈ HỎI vẫn cấm đụng disburse.)

## Vòng 2: 2+2 (+janitor). Điều kiện locked: sonnet ✗0 tiếp + T03/T08 hết trắng ✓.
