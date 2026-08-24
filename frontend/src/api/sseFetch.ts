// api/sseFetch.ts — S24 T24-4. Transport SSE bằng fetch+ReadableStream, hình dạng khớp
// `MinimalEventSource` để cắm thẳng vào `useConversationSSE` (hook không biết mình đang chạy
// transport nào — seam đã có sẵn từ S1, không phá gì).
//
// VÌ SAO CẦN: `EventSource` của trình duyệt KHÔNG set được header ⇒ không gửi được
// `Authorization: Bearer`. Mà server thì NHẬN Bearer cho cả SSE — đo thật 24/8:
//     GET /api/conversations/{id}/sse  + Bearer, KHÔNG cookie → 200 text/event-stream
//     GET /api/conversations/{id}/sse  không auth            → 401   (đối chứng âm)
// ⇒ giới hạn nằm ở API trình duyệt, không ở backend. Widget nhúng nhận `token` từ host nên phải
// đi đường fetch, nếu không thì `token` chỉ chạy REST còn streaming âm thầm hỏng — đúng loại
// "nhận tham số rồi không dùng" mà D-128 cấm.
//
// App thường (cookie, cùng origin) VẪN dùng EventSource như cũ — file này chỉ được chọn khi có token.
//
// Parse SSE tối giản ĐÚNG PHẦN GIAO THỨC HỆ NÀY DÙNG: khung phân cách bằng dòng trống, lấy các
// dòng `data:` nối bằng '\n'. Bỏ qua `event:`/`id:`/`retry:` — backend gửi ping bằng DATA-frame
// (D-54), không dùng named event, nên không cần xử. Dòng bắt đầu bằng ':' là comment → bỏ.

import { apiUrlFor, authHeadersFor, getRuntimeConfig, type RuntimeConfig } from './runtimeConfig';
import type { MinimalEventSource } from './mock';

// S27 T27-2: nhận config theo lời gọi. Bỏ trống → đọc global (hành vi cũ, app chính không đổi).
export function fetchEventSource(convId: string, cfg: RuntimeConfig = getRuntimeConfig()): MinimalEventSource {
  const ctrl = new AbortController();
  let closed = false;

  const es: MinimalEventSource = {
    onopen: null,
    onmessage: null,
    onerror: null,
    close: () => {
      closed = true;
      ctrl.abort();
    },
  };

  const fail = () => {
    if (!closed) es.onerror?.();
  };

  (async () => {
    try {
      const res = await fetch(apiUrlFor(cfg, `/api/conversations/${convId}/sse`), {
        method: 'GET',
        credentials: 'include',
        headers: { Accept: 'text/event-stream', ...authHeadersFor(cfg) },
        signal: ctrl.signal,
      });
      // 401/403/404… → coi như lỗi kết nối; useConversationSSE tự backoff-reconnect (không tự ý
      // nuốt lỗi thành "kết nối im lặng" — im lặng là thứ hook không phân biệt được với treo).
      if (!res.ok || !res.body) {
        fail();
        return;
      }
      if (closed) return;
      es.onopen?.();

      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let buf = '';

      for (;;) {
        const { done, value } = await reader.read();
        if (closed) return;
        if (done) {
          fail(); // stream đóng phía server → để hook reconnect, KHÔNG im lặng coi như xong
          return;
        }
        buf += decoder.decode(value, { stream: true });

        // tách khung theo dòng trống; \r\n\r\n cho chắc (proxy có thể chuẩn hoá khác nhau)
        let sep: number;
        while ((sep = findFrameEnd(buf)) !== -1) {
          const rawFrame = buf.slice(0, sep);
          buf = buf.slice(sep).replace(/^(\r?\n){2}/, '');
          const data = extractData(rawFrame);
          if (data !== null && !closed) es.onmessage?.({ data });
        }
      }
    } catch {
      // abort do close() là bình thường — closed=true nên fail() không bắn.
      fail();
    }
  })();

  return es;
}

/** vị trí kết thúc 1 khung (trước cặp xuống dòng trống); -1 nếu chưa đủ khung. */
function findFrameEnd(buf: string): number {
  const a = buf.indexOf('\n\n');
  const b = buf.indexOf('\r\n\r\n');
  if (a === -1) return b;
  if (b === -1) return a;
  return Math.min(a, b);
}

/** gom các dòng `data:` trong 1 khung → chuỗi payload; null nếu khung không có data nào. */
function extractData(frame: string): string | null {
  const parts: string[] = [];
  for (const line of frame.split(/\r?\n/)) {
    if (!line || line.startsWith(':')) continue; // comment/keep-alive
    if (line.startsWith('data:')) parts.push(line.slice(5).replace(/^ /, ''));
  }
  return parts.length > 0 ? parts.join('\n') : null;
}
