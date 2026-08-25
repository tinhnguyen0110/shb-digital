// test/setup.ts — vitest global setup (vite.config.ts → test.setupFiles). Nạp jest-dom
// matchers (toBeInTheDocument…) cho @testing-library/react.
import '@testing-library/jest-dom/vitest';
import { afterEach } from 'vitest';
import { cleanup } from '@testing-library/react';

// afterEach(cleanup) TƯỜNG MINH — unmount DOM giữa MỌI test bất kể file. RTL auto-cleanup ngầm
// (dựa globals:true) không đảm bảo trigger đúng thời điểm khi nhiều FILE test share worker vitest
// → DOM tồn dư giữa file làm getByText match trúng phần tử của render trước (tester bắt flaky theo
// thứ tự file). Đăng ký tường minh chặn triệt để, không phụ thuộc auto-cleanup ngầm.
afterEach(cleanup);

// S28 T28-7 — DỌN BÁO ĐỘNG GIẢ: jsdom KHÔNG cài `Element.prototype.scrollIntoView` (nó chỉ là
// no-op layout, jsdom không có layout). Code sản phẩm gọi hàm này trong requestAnimationFrame
// (Canvas auto-scroll tới card mới, Workspace cuộn cuối khung chat) → vitest bắt được như
// "Unhandled Error" NGOÀI test, làm suite in `Errors N` và exit 1 DÙ 100% test pass — tester đã
// báo nhiễu này. Đây là KHUYẾT CỦA MÔI TRƯỜNG chứ không phải lỗi code: trên Chrome thật hàm có
// sẵn (đã verify tay). Vá thành no-op để tín hiệu đỏ chỉ còn nghĩa "có lỗi thật".
// ⚠️ Chỉ được vá thứ trình duyệt thật CHẮC CHẮN có. Đừng dùng chỗ này để bịt lỗi sản phẩm.
if (typeof Element !== 'undefined' && typeof Element.prototype.scrollIntoView !== 'function') {
  Element.prototype.scrollIntoView = function scrollIntoViewNoop() { /* jsdom: no layout */ };
}
