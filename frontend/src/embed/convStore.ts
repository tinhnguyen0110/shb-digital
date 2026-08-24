// embed/convStore.ts — S25 T25-4(3): nhớ ca đang mở qua reload, để khách F5 không mất mạch.
//
// Vì sao tách file: localStorage là thứ NÉM ĐƯỢC (chế độ riêng tư, trình duyệt chặn site data,
// iframe bị chặn storage) — nhét thẳng vào component thì mỗi chỗ đọc/ghi phải try/catch riêng,
// sót một chỗ là widget chết trên trang của khách. Gom về 1 chỗ + test trực tiếp.
//
// Khoá THEO apiBase: một trang host có thể nhúng 2 widget trỏ 2 backend khác nhau (vd staging +
// prod); dùng chung khoá thì ca của backend này lại được gắn vào backend kia → 404 khó hiểu.
//
// TTL 30' theo plan: "khách idle 30' thì thôi". Mốc TTL đếm từ LẦN CHẠM CUỐI (mỗi lần gửi câu hỏi
// là chạm lại), không phải từ lúc tạo ca — nếu đếm từ lúc tạo thì đang trò chuyện dở 31 phút cũng
// bị cắt, đúng thứ tính năng này sinh ra để tránh.

const PREFIX = 'shb-embed:conv:';
export const CONV_TTL_MS = 30 * 60 * 1000;

interface Entry {
  convId: string;
  ts: number;
}

function keyFor(apiBase: string): string {
  return `${PREFIX}${apiBase || 'same-origin'}`;
}

/** localStorage có thể ném NGAY Ở BƯỚC TRUY CẬP (không chỉ lúc gọi hàm) → bọc cả việc lấy object. */
function storage(): Storage | null {
  try {
    if (typeof window === 'undefined') return null;
    return window.localStorage ?? null;
  } catch {
    return null;
  }
}

/** Đọc ca đã lưu. Hết hạn / hỏng / không đọc được → null (mở ca mới, KHÔNG phải lỗi để báo khách). */
export function loadConvId(apiBase: string, now: number = Date.now()): string | null {
  const s = storage();
  if (!s) return null;
  try {
    const raw = s.getItem(keyFor(apiBase));
    if (!raw) return null;
    const parsed = JSON.parse(raw) as Partial<Entry>;
    if (!parsed || typeof parsed.convId !== 'string' || typeof parsed.ts !== 'number') return null;
    if (!parsed.convId) return null;
    if (now - parsed.ts > CONV_TTL_MS) {
      s.removeItem(keyFor(apiBase)); // hết hạn thì dọn luôn, đừng để rác nằm mãi
      return null;
    }
    return parsed.convId;
  } catch {
    return null; // JSON hỏng / quota / bị chặn — im lặng mở ca mới là hành vi ĐÚNG ở đây
  }
}

/** Ghi/gia hạn ca đang mở. Ghi hỏng thì thôi — mất trí nhớ reload, KHÔNG được làm hỏng cuộc trò chuyện. */
export function saveConvId(apiBase: string, convId: string, now: number = Date.now()): void {
  const s = storage();
  if (!s || !convId) return;
  try {
    s.setItem(keyFor(apiBase), JSON.stringify({ convId, ts: now } satisfies Entry));
  } catch {
    // quota đầy / private mode — bỏ qua có chủ ý
  }
}

/** Quên ca (ca chết, hoặc host chủ động unmount sạch). */
export function clearConvId(apiBase: string): void {
  const s = storage();
  if (!s) return;
  try {
    s.removeItem(keyFor(apiBase));
  } catch {
    // bỏ qua
  }
}
