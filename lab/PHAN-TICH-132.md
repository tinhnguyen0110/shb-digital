# PHÂN TÍCH ĐỀ #132 — Digital Expert Agents (SHB) — ĐỀ ĐÃ CHỐT
> Track: Ngân hàng & Tài chính · Sponsor: SHB Bank · Slot 13/30 · Toàn bộ đề = brief 2 trang (dưới đây là TẤT CẢ họ cho).
> Chiến lược (sếp chốt): đề mỏng → đội nào cũng chỉ có bấy nhiêu → thắng-thua dồn về NĂNG LỰC BUILD (sân nhà mình).

═══════════════════════════════════════════════════════════
## 1. MÔ TẢ PROBLEM (nguyên văn, dịch sát)
═══════════════════════════════════════════════════════════
**Tên:** Digital Expert Agents – A Team of AI Specialists for Banking Operations
(Đội Chuyên gia Số — nhóm AI chuyên gia cho nghiệp vụ ngân hàng)

**Bài toán:** Xây một hệ **multi-agent** trong đó MỖI agent là "chuyên gia số" của một mảng
nghiệp vụ ngân hàng cụ thể (tín dụng / pháp chế-tuân thủ / sản phẩm / vận hành). Các agent phải:
- **tự lập kế hoạch** (autonomously plan tasks)
- **dùng tool** (use tools / function calling)
- **truy xuất tri thức nội bộ qua RAG** (mỗi agent 1 domain RAG riêng)
- **phối hợp với nhau** (collaborate)
- **THỰC THI hành động** trong hệ vận hành SHB — KHÔNG chỉ sinh text trả lời.

**Vì sao đề này (Why it matters):** AI hiện tại (RAG, anomaly-detection) vẫn dừng ở hỏi-đáp/
phân-tích. 2026 xu hướng dịch sang **agentic AI biết plan-phối-hợp-dùng-tool-hành-động**. SHB
cần một challenge kết hợp foundation-model + kiến trúc multi-agent RÕ RÀNG, khám phá ứng dụng
SHB thực tế VƯỢT khỏi RAG/chatbot truyền thống.

═══════════════════════════════════════════════════════════
## 2. CÁC PHẦN CẦN GIẢI QUYẾT (Key Deliverables — CHẤM THEO ĐÂY)
═══════════════════════════════════════════════════════════
Đề liệt kê 6 deliverable BẮT BUỘC:

1. **Demo multi-agent chạy được**: ≥2-3 chuyên gia số (vd Credit, Legal/Compliance, Operations)
   **phối hợp trên MỘT yêu cầu phức tạp**.
2. **Cơ chế orchestration**: một **planner agent phân rã việc → giao cho các specialist executor agent**.
3. **Tool-use thật**: agent gọi API / query data / **làm hành động cụ thể** — không chỉ trả text.
4. **Dashboard**: hiển thị **agent traces, task status, decisions, collaboration flows**.
5. **React-based orchestration interface** (giao diện điều phối).
6. **⭐ Performance comparison giữa single-agent chatbot ↔ multi-agent** ("từ chatbot đơn giản
   sang AI agent hành-động"). ← ĐÂY CHÍNH LÀ CERTIFY-ARTIFACT của mình.

═══════════════════════════════════════════════════════════
## 3. NHỮNG GÌ HỌ CHO (Provided) — RẤT ÍT (đây là điểm phải tự lấp)
═══════════════════════════════════════════════════════════
**Suggested Technologies (gợi ý, KHÔNG bắt buộc):**
- LLM reasoning: GPT-4 / Claude
- Agentic framework: LangGraph / CrewAI / AutoGen (← mình có thể dùng DevCrew pattern riêng)
- Tool-use + function calling
- Domain-specific RAG cho mỗi agent
- Planner–executor orchestration + routing
- Memory + state management
- Multi-agent communication protocol, **có MCP where appropriate**
- FastAPI backend + React orchestration interface

**KHÔNG CHO:**
- ❌ KHÔNG có data/dataset thật (khác hẳn Điện Máy Xanh có 3 dataset)
- ❌ KHÔNG có API/sandbox SHB thật ("execute actions in SHB systems" = mình phải MOCK)
- ❌ KHÔNG có bộ ca chuẩn / test case
- ❌ KHÔNG ghi rõ tiêu chí chấm đặc thù track (chỉ rubric chung VAIC)
- ❌ KHÔNG có "điều KHÔNG muốn thấy" (anti-pattern)

═══════════════════════════════════════════════════════════
## 4. KHOẢNG TRỐNG PHẢI TỰ LẤP (vì đề mỏng) → việc của TEAM + Genius Station
═══════════════════════════════════════════════════════════
Đề không ghim, mình phải TỰ QUYẾT (và đây là lợi thế build-giỏi):
- **Chọn ca nghiệp vụ demo**: yêu cầu phức tạp nào cần Credit+Legal+Operations phối hợp?
  (vd: "duyệt khoản vay doanh nghiệp" → Credit chấm hồ sơ → Legal check tuân thủ → Operations
  giải ngân). ← TỰ THIẾT KẾ, seed world quanh nó.
- **Định nghĩa "đúng nghiệp vụ"** cho mỗi agent (loss) — HỎI Genius Station (Business).
- **Bộ tool mỗi agent** (API mock nghiệp vụ) — tự thiết kế.
- **Seed data ngân hàng** có ground-truth (hồ sơ vay, quy định, sản phẩm) — năng lực seeder mình.
- **Bộ ca certify** để đo agent đúng % + so single-vs-multi.

═══════════════════════════════════════════════════════════
## 5. ÁNH XẠ VÀO NHÀ MÁY MÌNH (vì sao đề này = sân nhà)
═══════════════════════════════════════════════════════════
| Đề #132 đòi | Mình có sẵn |
|---|---|
| planner phân rã → specialist executor | **DevCrew: main orchestrator + subagent chuyên biệt** (đang chạy) |
| multi-agent communication + MCP | bridge/MCP per-agent + teammate-relay |
| tool-use thật + function calling | tool server + namespace (mcp__tools__/mcp__common__) |
| domain RAG mỗi agent | RAG-nghiệp-vụ per-mission |
| dashboard agent traces | trace.py + sổ battle (đã build) |
| **so single vs multi-agent** | **compare-baseline + certify bảng điểm** (làm quen tay) |
| seed data ngân hàng (không cho data) | **seeder + validator có-ground-truth** (năng lực lõi) |

→ Đề #132 = mô tả gần nguyên xi 2 nhà máy mình. Cái đội khác PHẢI vật lộn dựng (multi-agent
orchestration + seed nghiệp vụ) thì mình chạy hằng ngày.

═══════════════════════════════════════════════════════════
## 6. GENIUS STATION — câu hỏi PHẢI bắn sớm (đề mỏng → khoảng trống lớn)
═══════════════════════════════════════════════════════════
(Business) 1. Ca nghiệp vụ mẫu nào SHB muốn thấy multi-agent xử lý? (cho 2-3 ví dụ liên-phòng-ban)
(Business) 2. "Các agent phối hợp ĐÚNG nghiệp vụ" chấm bằng tiêu chí gì?
(Business) 3. "Điều KHÔNG muốn thấy" ở đề này là gì?
(Technical) 4. "Execute actions in SHB systems" — có API/sandbox thật không hay mock hoàn toàn?
(Technical) 5. Có bộ ca chuẩn nào SHB dùng để chấm không?
