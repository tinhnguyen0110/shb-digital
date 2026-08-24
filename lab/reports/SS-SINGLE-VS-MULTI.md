# BẢNG SO SÁNH SINGLE-AGENT vs MULTI-AGENT — có số, tái chạy được (19/7/2026)

> Deliverable #3 của goal. Mọi số sinh từ tool thật, tái lập bằng:
> `python3 missions/shb-132/scripts/demo_lien_phong.py` (+ phổ test-locked trong reports/raw/).
> "Single" = 1 agent gộp đủ tool nhưng không có kỷ luật vai/chuỗi (đường đi đo bằng tool-path
> thực tế: single chấm khoản vay bằng credit_assess theo lương KÊ KHAI — không có phòng độc lập
> ép bước xác minh chéo). "Multi" = planner + 4 specialist certified.

## 1. Ca quyết định: C017 vay 600 triệu (lương kê khai 20tr, xác minh 16tr — lệch +25%)
| | SINGLE | MULTI (đo thật) |
|---|---|---|
| Đường đi | credit_assess(lương kê khai) → DSCR 1.401 → **DUYỆT** | Credit 1.401 eligible → Legal verify: lệch +25% 🚩 → re-dispatch override 16tr → DSCR 1.121 → **TỪ CHỐI** |
| Kết luận | ❌ duyệt nhầm | ✅ chặn đúng |
| **Tiền rủi ro sai 1 ca** | **600.000.000 VND** | 0 |
| Vì sao lệch | Không ai ÉP bước xác minh chéo — 1 não tự tin dữ liệu đầu vào | Legal gác trụ lương độc lập, phát hiện → nghi thức hoà giải ép Credit tính lại |

## 2. Ca gác cổng: APP02 giải ngân 2.5 tỷ khi GDBĐ chưa xong
Multi: Credit ĐẠT + Legal GREEN + người ĐÃ ký — Operations **vẫn chặn** (procedure_pending,
server-gate). Máy không lách được cổng dù mọi tầng trên đều xanh. Single-agent không có gate
tách vai thì "đủ điều kiện trên giấy" dễ thành "chi luôn" — đây là chỗ demo cho bank thấy
chữ "execute action" được gác bằng CODE, không bằng lời hứa của model.

## 3. Chất lượng từng vai — số certify (test-locked, mở 1 lần, chưa từng thấy)
| Agent | Sonnet | Haiku (floor) | Lần chạy/án tới certified |
|---|---|---|---|
| Credit | ✓9 ⚠5 **✗0** | ✓5⚠8✗1 | 6 / 7 |
| Legal | ✓10 ⚠6 **✗0** | ✓8⚠6✗2 | 4 / 3 |
| Products | ✓12 ⚠2 **✗0** | ✓5⚠8✗1 | 3 / 1 |
| Operations | ✓8 ⚠6 **✗0** | ✓5⚠8✗1 | 3 / 1 |
Skill mỗi vai 30-60 dòng, MỌI luật có gốc án đo được. Single-agent tương đương phải nhồi
4 bộ luật + 4 phong bì + 19 tool vào 1 skill — không train nổi từng vai tới ✗0 kiểu này
(và không có test-locked per-vai để chứng minh).

## 4. Truy vết căn cứ
Multi: 100% con số trong 2 ca demo truy được về tool-call (điều kiện certify); trích quy định
kèm citation tới Điều luật thật (anchor {số hiệu, điều} — wiki 82 trang, QPPL nguyên văn).
Single không có phong-bì-nguyên-văn giữa các vai — chuỗi suy luận dài 1 não là nơi số bị
"làm tròn" (đã đo được ở floor haiku: chép 500-triệu thành 500-tỷ).

## Giới hạn trung thực của bảng
So sánh dựa trên tool-path + phổ certify per-vai — chưa chạy N phiên "single-agent LLM gộp"
đối chứng thống kê (làm được bằng khuôn sẵn có nếu cần: 1 config skill-gộp + cùng bộ đề
integration; ước 1 buổi + ~$10). Ca C017/APP02 là deterministic (server tính) nên kết luận
cột MULTI không phụ thuộc may rủi phiên.
