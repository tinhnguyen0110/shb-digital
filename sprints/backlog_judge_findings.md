# Backlog từ giám khảo giả lập vòng 1 (19/7) — sếp chốt "làm sau"

Nguồn: agent judge-sim chấm local (báo cáo đầy đủ trong session architect 19/7).
Điểm: ấn tượng 7 · dễ dùng 6 · minh bạch 8.5 · tin cậy 7 · khớp đề 6.

## Đang làm (sếp chốt 19/7: "cái nào rẻ thuộc FE thì xử giờ, không đụng BE") — dispatch POLISH-2
2. **Nhãn MCP trên UI** — đề chấm 15% MCP; đã verify thật (`create_sdk_mcp_server`, `mcp__banking_<role>__*`) → dán badge là trung thực. FE ~1h.
3. **"operations" → "Vận hành"** (sót nhãn tiếng Anh, đề H1 đòi nhất quán tiếng Việt).
4. **Ẩn reasoning/luật nội bộ trong "Diễn tiến đội" với vai customer** (rò "LUẬT CỨNG của skill/luật 9" nếu khách bấm mở) — filter tầng render FE, fail-closed.

## Chưa làm — chờ lệnh sếp
1. **Dọn conv rác trên prod** (account demo lộ tên "BENCH TRAP-*" = lộ đề adversarial; admin ~40 conv lẫn rác) — giữ 4 ca demo CA1-4. Đụng prod → cần sếp gật.
5. **Bancassurance (I1 của đề) không có** — phương án rẻ: wiki page sản phẩm bảo hiểm (Products trả lời từ tri thức, không tool mới) HOẶC chuẩn bị câu trả lời miệng cho giám khảo.
6. **Công thức DSCR doanh nghiệp** = doanh thu/12 làm thu nhập (ra 72.67) — sếp soát chuẩn nghiệp vụ.
7. **SLA 67–179s vs đề ≤15s** — chuẩn bị lời giải thích (đội chuyên gia + trace thật ≠ chatbot); cân nhắc progress/ETA.
8. **Giờ chấm thật = bản BUILD tĩnh**, không dev-server (judge dính 1 cú Vite HMR crash khi FE đang code).

Ghi chú: judge tự rút finding "ô chat không gõ được" (lỗi automation phía nó, không phải bug).
