# core/ — bộ máy train + khớp nối chung (dùng cho mọi mission)

> Luật kiểm-soát-build: code trong core/ KẾT TỦA từ nhu cầu phiên scaffold — mảnh nào
> lặp 2-3 lần mới đóng băng thành file ở đây; mỗi file trace được về nhu cầu đã lộ.
> KHÔNG viết trước. Trần kích thước tham chiếu: SkillOpt core ~5.6k dòng (trainer 1 file,
> gate 1 file) — vượt trần này = dấu hiệu over-engineering, dừng lại hỏi lead.

Hiện có:
- `CONTRACT.md` — phần BẤT BIẾN của bộ máy train + 8 điểm rẽ 👤 (quyết ở phiên scaffold).

Sẽ kết tủa (thứ tự dự kiến, hình dạng mọc từ phiên):
- **factory MCP** — CÙNG API cho lab và SYSTEM (pattern lab DevCrew: promote/RÁP = copy +
  swap import, không viết lại). Ưu tiên viết SỚM vì là khớp nối RÁP; mẫu đối chiếu:
  DevCrew `lab/core/factory.py` + FastMCP đăng-ký-động (craft/01 mẫu 2).
- trainer (1 file) · gate (1 file) · schema sổ (1 file) · interviewer runner.
