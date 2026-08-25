// surfaceVisibility.ts — S28 T28-7: MỘT nguồn sự thật cho câu hỏi "cửa này có được thấy số liệu
// VẬN HÀNH của hệ AI không?" (model đang chạy · thời gian · chi phí USD · số token · xếp hạng
// tool-call · nút chọn model).
//
// Vì sao tách riêng, KHÔNG gộp vào `personaOf` (glossary.ts):
//   personaOf trả lời "dịch thuật ngữ nghiệp vụ cho ai" — chuyện CÂU CHỮ.
//   Hàm này trả lời "phơi hạ tầng AI cho ai" — chuyện BỀ MẶT.
// Hai câu hỏi hiện trùng đáp án (đều rẽ ở customer), nhưng gộp lại thì một ngày nào đó đổi cách
// dịch thuật ngữ sẽ vô tình bật/tắt cả bảng chi phí. Giữ 2 hàm = đổi cái nào biết cái đó.
//
// Vì sao ẩn (T28-1 P1-2): khách hàng ngân hàng KHÔNG phải người vận hành. Với họ "💰 $0.0123 ước
// tính · 🔢 48.2k token · ⚙ glm-4.6" không có nghĩa, và tệ hơn — nó gợi rằng lời tư vấn được đo
// bằng tiền token. Admin/RM là NGƯỜI VẬN HÀNH, số này là công cụ làm việc của họ → giữ nguyên.
//
// ĐÂY LÀ LỚP TRÌNH BÀY, KHÔNG PHẢI LỚP BẢO MẬT. Backend vẫn trả metrics như cũ (dispatch T28-7
// chốt: không đụng API). Ai mở DevTools vẫn thấy trong response. Muốn CẤM THẬT thì phải cắt ở
// server theo role — đó là việc backend, không phải chỗ này.
import type { UserRole } from './types';

export function showOpsTelemetry(role: UserRole): boolean {
  return role !== 'customer';
}
