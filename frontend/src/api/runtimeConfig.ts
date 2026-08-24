// api/runtimeConfig.ts — S24 T24-4 (Embed SDK phase 1). Cấu hình RUNTIME cho widget nhúng:
// `apiBase` (backend ở đâu) + `token` (JWT do host cấp). App thường KHÔNG gọi setRuntimeConfig →
// giữ nguyên hành vi cũ 100%: apiBase='' (đường tương đối, vite proxy /api → :8888) + không gắn
// header Authorization (dựa cookie `shb_token` như trước).
//
// ⚠️ GIỚI HẠN THẬT, ĐO NGÀY 24/8 — KHÔNG được che:
//   Backend HIỆN KHÔNG CÓ CORS (`grep -rn "CORSMiddleware|allow_origins" backend/app/` → rỗng;
//   `OPTIONS /api/me` với Origin lạ → 405; GET với Origin lạ → 200 nhưng KHÔNG có
//   Access-Control-Allow-Origin). ⇒ apiBase trỏ sang ORIGIN KHÁC thì TRÌNH DUYỆT CHẶN, không phải
//   lỗi code. Vì vậy `isCrossOrigin()` tồn tại để widget báo LỖI RÕ RÀNG thay vì chết câm —
//   người nhúng phải biết ngay vì sao, đừng bắt họ ngồi đoán (bài học D-128: cấm để nhánh hỏng
//   trông giống trạng thái bình thường).
//   Bỏ giới hạn này = thêm CORS ở BE (việc của backend, đã báo blocker cho team-lead).
//
// Token thì server nhận THẬT, kể cả SSE (đo 24/8: `GET .../sse` + Bearer, KHÔNG cookie → 200
// text/event-stream; không auth → 401). Giới hạn nằm ở API `EventSource` của trình duyệt (không
// set được header) — nên khi có token, transport SSE chuyển sang fetch+ReadableStream (sseFetch.ts).

export interface RuntimeConfig {
  /** Gốc backend, vd 'https://bank.example.com'. '' = cùng origin (đường tương đối). */
  apiBase: string;
  /** JWT host cấp. null = dựa cookie phiên (luồng OTP/Google hiện có). */
  token: string | null;
}

const DEFAULT_CONFIG: RuntimeConfig = { apiBase: '', token: null };

let current: RuntimeConfig = { ...DEFAULT_CONFIG };

/** Chuẩn hoá: bỏ '/' cuối để ghép path không sinh '//'. Export để guard đa-instance so sánh
 *  cấu hình bằng ĐÚNG dạng đã chuẩn hoá — 'https://x.test' và 'https://x.test/' là MỘT. */
export function normalizeApiBase(base: string): string {
  return normalizeBase(base);
}

function normalizeBase(base: string): string {
  const trimmed = (base ?? '').trim();
  if (!trimmed) return '';
  return trimmed.replace(/\/+$/, '');
}

export function setRuntimeConfig(next: Partial<RuntimeConfig>): void {
  current = {
    apiBase: next.apiBase !== undefined ? normalizeBase(next.apiBase) : current.apiBase,
    token: next.token !== undefined ? (next.token || null) : current.token,
  };
}

export function getRuntimeConfig(): RuntimeConfig {
  return { ...current };
}

/** Dùng trong test + unmount widget — trả về mặc định của app thường. */
export function resetRuntimeConfig(): void {
  current = { ...DEFAULT_CONFIG };
}

/** Ghép path API ('/api/...') với apiBase. apiBase rỗng → giữ nguyên đường tương đối (hành vi cũ). */
export function apiUrl(path: string): string {
  return current.apiBase ? `${current.apiBase}${path}` : path;
}

/** Header auth — RỖNG khi không có token (app thường dùng cookie, không đổi gì). */
export function authHeaders(): Record<string, string> {
  return current.token ? { Authorization: `Bearer ${current.token}` } : {};
}

/**
 * apiBase có trỏ sang origin KHÁC origin trang hiện tại không?
 * true ⇒ trình duyệt sẽ chặn vì BE chưa có CORS → widget phải báo lỗi rõ, KHÔNG thử rồi chết câm.
 * apiBase rỗng (cùng origin) → false. apiBase rác/không parse được → false (để lỗi thật nổi ở
 * tầng fetch, đừng đoán thay người dùng).
 */
export function isCrossOrigin(): boolean {
  if (!current.apiBase) return false;
  if (typeof window === 'undefined' || !window.location) return false;
  try {
    return new URL(current.apiBase, window.location.href).origin !== window.location.origin;
  } catch {
    return false;
  }
}
