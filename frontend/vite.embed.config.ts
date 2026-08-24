/// <reference types="vite/client" />
// vite.embed.config.ts — S24 T24-4. Build RIÊNG cho widget nhúng, KHÔNG đụng build app thường
// (`npm run build` giữ nguyên `vite.config.ts`). Ra ĐÚNG 1 FILE JS như dispatch yêu cầu.
//
// Vì sao cần plugin nhỏ ở dưới: vite lib-mode tách CSS ra `style.css` riêng — thành 2 file, mà
// hợp đồng nhúng là "1 thẻ <script>". Có thể thêm dep `vite-plugin-css-injected-by-js`, nhưng
// thêm phụ thuộc cho ~15 dòng việc là không đáng → tự nhét CSS vào bundle lúc generateBundle.
//
// React KHÔNG externalize: host page là trang bất kỳ, không thể giả định họ có sẵn React —
// nên bundle kèm luôn. Đổi lại file to hơn; đó là đánh đổi ĐÚNG cho widget nhúng.

import { defineConfig, type Plugin } from 'vite';
import react from '@vitejs/plugin-react';
import { resolve } from 'node:path';
import { scopeCss } from './src/embed/scopeCss';

/** Gom CSS mà lib-mode tách ra, nhét ngược vào JS dưới dạng <style> tự chèn → còn đúng 1 file. */
function inlineCssPlugin(): Plugin {
  return {
    name: 'shb-inline-css',
    apply: 'build',
    enforce: 'post',
    generateBundle(_options, bundle) {
      let css = '';
      for (const [file, chunk] of Object.entries(bundle)) {
        if (chunk.type === 'asset' && file.endsWith('.css')) {
          css += typeof chunk.source === 'string' ? chunk.source : Buffer.from(chunk.source).toString('utf8');
          delete bundle[file]; // bỏ file CSS rời — nội dung đã chuyển vào JS
        }
      }
      if (!css) return;
      // BẮT BUỘC scope trước khi tiêm: CSS gom ở đây gồm cả `Composer.css`/`MessageBubble.css` của
      // APP — selector TRẦN (`.composer`, `.msg-bubble`, `.md p`). Tiêm thẳng vào <head> trang host
      // là đè style của người ta (tester bắt được 24/8: host có `.msg-bubble` bị ăn pre-wrap).
      css = scopeCss(css, '.shb-embed');
      for (const chunk of Object.values(bundle)) {
        if (chunk.type === 'chunk' && chunk.isEntry) {
          // chèn 1 lần, guard theo data-attr để mount nhiều widget không nhân bản <style>.
          const injector =
            `(function(){try{if(typeof document==='undefined')return;` +
            `if(document.querySelector('style[data-shb-embed]'))return;` +
            `var s=document.createElement('style');s.setAttribute('data-shb-embed','');` +
            `s.textContent=${JSON.stringify(css)};document.head.appendChild(s);}catch(e){}})();\n`;
          chunk.code = injector + chunk.code;
        }
      }
    },
  };
}

export default defineConfig({
  plugins: [react(), inlineCssPlugin()],
  define: {
    // lib-mode không tự thay NODE_ENV → React sẽ chạy bản dev (chậm + cảnh báo) trên trang host.
    'process.env.NODE_ENV': JSON.stringify('production'),
  },
  // publicDir mặc định copy cả `public/` (favicon, fonts, icons) vào output — với bản dist của
  // widget thì đó là rác: hợp đồng nhúng là ĐÚNG 1 file JS, thừa file khiến người nhúng tưởng
  // phải deploy kèm. Tắt hẳn.
  publicDir: false,
  build: {
    // Đổ vào `public/embed/` (KHÔNG phải dist-embed) có lý do đo-được: vite dev phục vụ file trong
    // `public/` NGUYÊN XI, còn file ngoài đó thì nó transform (pretty-print + sourcemap inline —
    // đo 24/8: 383KB trên đĩa hoá 1.6MB khi serve). Nếu trang demo nạp bản đã transform thì tao
    // đang thử một artifact KHÁC với thứ đem giao — đúng lỗi "phép đo đúng, đối tượng sai".
    // Thư mục này gitignore, sinh lại bằng `npm run build:embed`.
    outDir: 'public/embed',
    emptyOutDir: true,
    cssCodeSplit: false,
    lib: {
      entry: resolve(__dirname, 'src/embed/index.ts'),
      name: 'ShbAssistant', // biến toàn cục trên host page
      formats: ['iife'],
      fileName: () => 'shb-assistant.js',
    },
  },
});
