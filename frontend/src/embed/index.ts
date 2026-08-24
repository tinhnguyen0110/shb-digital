// embed/index.ts — S24 T24-4 phase 1: BỀ MẶT CÔNG KHAI của widget nhúng.
// Host page dùng đúng 3 dòng:
//     <script src=".../shb-assistant.js"></script>
//     <div id="tro-ly"></div>
//     <script>ShbAssistant.mount({ el: '#tro-ly' })</script>
//
// Hợp đồng `mount({el, apiBase, token})` theo dispatch T24-4. Nguyên tắc: MỌI tham số nhận vào
// đều phải DÙNG THẬT hoặc BÁO LỖI — cấm nhận rồi lặng lẽ bỏ qua (D-128: không để nhánh hỏng
// trông giống trạng thái bình thường). Cụ thể:
//   - `el` không tìm thấy → NÉM lỗi kèm tên selector (không return im lặng để người nhúng ngồi
//     nhìn trang trống mà đoán).
//   - `apiBase` khác origin → widget render khối báo lỗi CORS (BE chưa bật, đo 24/8), không thử
//     rồi chết câm ở tầng mạng.
//   - `token` → gắn Bearer cho REST *và* SSE (SSE đi fetch-stream vì EventSource không set header).

import { StrictMode } from 'react';
import { createRoot, type Root } from 'react-dom/client';
import { createElement } from 'react';
import { setRuntimeConfig, resetRuntimeConfig } from '../api/runtimeConfig';
import { EmbedChat } from './EmbedChat';
import './embed.css';

export interface MountOptions {
  /** CSS selector hoặc phần tử DOM để gắn widget. */
  el: string | HTMLElement;
  /** Gốc backend. Bỏ trống = cùng origin (khuyến nghị phase 1 — BE chưa có CORS). */
  apiBase?: string;
  /** JWT do host cấp. Bỏ trống = dùng cookie phiên; widget tự hiện form OTP nếu chưa đăng nhập. */
  token?: string;
  /** Tiêu đề hiển thị trên đầu widget. */
  title?: string;
}

export interface MountHandle {
  /** Gỡ widget, trả DOM về trạng thái trước khi mount và xoá cấu hình runtime. */
  unmount: () => void;
}

/** Giải selector → phần tử. Không thấy thì NÉM, kèm thứ người nhúng cần để sửa. */
function resolveEl(el: string | HTMLElement): HTMLElement {
  if (typeof el !== 'string') {
    if (!el) throw new Error('[ShbAssistant] mount({el}) thiếu phần tử đích.');
    return el;
  }
  const found = document.querySelector(el);
  if (!found) {
    throw new Error(`[ShbAssistant] không tìm thấy phần tử "${el}" trên trang. Kiểm tra lại id/selector, và chắc chắn thẻ <div> nằm TRƯỚC đoạn script gọi mount().`);
  }
  return found as HTMLElement;
}

const roots = new WeakMap<HTMLElement, Root>();

export function mount(opts: MountOptions): MountHandle {
  if (!opts || !opts.el) throw new Error('[ShbAssistant] mount() cần ít nhất { el }.');
  const host = resolveEl(opts.el);

  setRuntimeConfig({ apiBase: opts.apiBase ?? '', token: opts.token ?? null });

  // mount đè lên chỗ đang có widget → gỡ cái cũ trước, tránh 2 root cùng tranh một node.
  roots.get(host)?.unmount();

  const root = createRoot(host);
  roots.set(host, root);
  root.render(
    createElement(StrictMode, null, createElement(EmbedChat, { title: opts.title, hasToken: Boolean(opts.token) })),
  );

  return {
    unmount: () => {
      root.unmount();
      roots.delete(host);
      resetRuntimeConfig();
    },
  };
}

// CỐ Ý chỉ export `mount` (+ kiểu). KHÔNG default-export, KHÔNG re-export object `ShbAssistant`:
// build iife lấy TOÀN BỘ namespace module làm biến toàn cục, nên trộn named+default sẽ đẻ ra
// `ShbAssistant.default` / `ShbAssistant.ShbAssistant` lởm khởm cạnh `ShbAssistant.mount`.
// Giữ đúng một lối vào = đúng hợp đồng dispatch `ShbAssistant.mount({...})`, không có lối phụ
// để người nhúng gọi nhầm.
