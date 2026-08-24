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
import { normalizeApiBase, setRuntimeConfig, resetRuntimeConfig } from '../api/runtimeConfig';
import { EmbedChat, type EmbedTheme } from './EmbedChat';
import './embed.css';

export type { EmbedTheme };

const VALID_THEMES: readonly EmbedTheme[] = ['light', 'dark', 'auto'];

export interface MountOptions {
  /** CSS selector hoặc phần tử DOM để gắn widget. */
  el: string | HTMLElement;
  /** Gốc backend. Bỏ trống = cùng origin (khuyến nghị phase 1 — BE chưa có CORS). */
  apiBase?: string;
  /** JWT do host cấp. Bỏ trống = dùng cookie phiên; widget tự hiện form OTP nếu chưa đăng nhập. */
  token?: string;
  /** Tiêu đề hiển thị trên đầu widget. */
  title?: string;
  /**
   * S25: gắn vào ca CÓ SẴN thay vì mở ca mới. Ca không tồn tại / không đủ quyền → widget hiện lỗi
   * NÊU RÕ mã ca (host cấu hình sai thì phải thấy, không được nuốt).
   * Bỏ trống → widget tự khôi phục ca gần nhất từ localStorage (TTL 30'), hết hạn thì mở ca mới.
   */
  convId?: string;
  /** S25: 'auto' (mặc định) theo máy người xem · 'light'/'dark' ép cứng theo trang host. */
  theme?: EmbedTheme;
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

// Sổ instance đang sống. Dùng Map (KHÔNG WeakMap) vì guard cần ĐẾM và ĐỌC cấu hình đang chạy —
// WeakMap không duyệt được. Đổi lại: host quên `unmount()` thì node bị giữ tham chiếu; chấp nhận
// có chủ ý, vì mất cảnh báo xung đột cấu hình nguy hơn nhiều (xem comment guard bên dưới).
interface Instance {
  root: Root;
  apiBase: string;
  token: string | null;
}
const instances = new Map<HTMLElement, Instance>();

export function mount(opts: MountOptions): MountHandle {
  if (!opts || !opts.el) throw new Error('[ShbAssistant] mount() cần ít nhất { el }.');
  const host = resolveEl(opts.el);

  // theme lạ → NÉM, không im lặng rơi về 'auto'. Host gõ nhầm 'Dark'/'sáng' mà widget vẫn chạy
  // theo máy thì họ tưởng đã ép được theme, đến lúc máy khách đổi màu mới lòi ra (D-128: tham số
  // nhận vào phải dùng thật hoặc báo lỗi).
  if (opts.theme !== undefined && !VALID_THEMES.includes(opts.theme)) {
    throw new Error(`[ShbAssistant] theme="${String(opts.theme)}" không hợp lệ. Chỉ nhận: ${VALID_THEMES.join(' | ')}.`);
  }

  const wantApiBase = normalizeApiBase(opts.apiBase ?? '');
  const wantToken = opts.token ?? null;

  // GUARD ĐA-INSTANCE (S25). `apiBase`/`token` hiện là cấu hình DÙNG CHUNG cả trang: mount sau ghi
  // đè mount trước ⇒ widget cũ âm thầm bắn request sang backend/danh tính của widget mới. Widget
  // vẫn hiện, vẫn gõ được — hỏng mà trông bình thường, đúng loại nguy nhất (D-128).
  // Nhiều instance CÙNG cấu hình thì vô hại → cho chạy. KHÁC cấu hình → chết TO ngay tại mount.
  // (Muốn mỗi widget một backend/danh tính = per-root config, phase 3.)
  //
  // ⚠️ GUARD PHẢI CHẠY TRƯỚC KHI ĐỘNG VÀO BẤT CỨ THỨ GÌ. Bản đầu gỡ instance-tại-chỗ trước rồi mới
  // kiểm → lời gọi mount BỊ TỪ CHỐI vẫn kịp phá widget đang chạy ở node đó (đo được: còn 2 instance
  // thay vì 3). Ném lỗi là đúng; ném lỗi mà vẫn để lại đống đổ nát thì không — mount hỏng phải để
  // trang y nguyên như trước khi gọi.
  // Instance NGAY TẠI `host` không tính vào xung đột: đó là thay-thế-tại-chỗ, không phải thêm cái mới.
  for (const [el, inst] of instances) {
    if (el === host) continue;
    if (inst.apiBase !== wantApiBase || inst.token !== wantToken) {
      throw new Error(
        `[ShbAssistant] trang này đang có widget chạy với cấu hình khác ` +
        `(apiBase="${inst.apiBase || '(cùng origin)'}", token=${inst.token ? 'có' : 'không'}). ` +
        `Phase 2a dùng CHUNG một apiBase/token cho cả trang — nhiều widget phải cùng cấu hình. ` +
        `Gỡ widget cũ bằng unmount() trước, hoặc dùng cùng apiBase/token.`,
      );
    }
  }

  // Qua guard rồi mới thay thế instance cũ tại chính node này.
  const existingHere = instances.get(host);
  if (existingHere) {
    existingHere.root.unmount();
    instances.delete(host);
  }

  setRuntimeConfig({ apiBase: wantApiBase, token: wantToken });

  const root = createRoot(host);
  instances.set(host, { root, apiBase: wantApiBase, token: wantToken });
  root.render(
    createElement(StrictMode, null, createElement(EmbedChat, {
      title: opts.title,
      hasToken: Boolean(opts.token),
      convId: opts.convId,
      theme: opts.theme ?? 'auto',
    })),
  );

  return {
    unmount: () => {
      root.unmount();
      instances.delete(host);
      // CHỈ dọn cấu hình khi gỡ instance CUỐI CÙNG. Trước đây reset vô điều kiện ⇒ gỡ 1 widget là
      // xoá apiBase/token của những widget CÒN SỐNG trên trang (chúng lặng lẽ rơi về cùng-origin,
      // mất token) — cùng họ bug với xung đột cấu hình ở mount.
      if (instances.size === 0) resetRuntimeConfig();
    },
  };
}

// CỐ Ý chỉ export `mount` (+ kiểu). KHÔNG default-export, KHÔNG re-export object `ShbAssistant`:
// build iife lấy TOÀN BỘ namespace module làm biến toàn cục, nên trộn named+default sẽ đẻ ra
// `ShbAssistant.default` / `ShbAssistant.ShbAssistant` lởm khởm cạnh `ShbAssistant.mount`.
// Giữ đúng một lối vào = đúng hợp đồng dispatch `ShbAssistant.mount({...})`, không có lối phụ
// để người nhúng gọi nhầm.
