// embed/scopeCss.ts — S24 T24-4 (fix FAIL của tester 24/8). Bọc MỌI selector trong CSS của widget
// vào trong `.shb-embed` trước khi tiêm vào trang host.
//
// VÌ SAO CẦN: widget tái dùng `Composer.tsx`/`MessageBubble.tsx`, mà 2 file đó kéo theo
// `Composer.css`/`MessageBubble.css` — CSS của APP, viết selector TRẦN (`.composer`, `.msg-bubble`,
// `.md p`…). Plugin gom CSS rồi tiêm `<style>` vào `document.head` của trang HOST ⇒ mấy rule trần
// đó **đè lên style trang người ta**. Tester đo được: host có phần tử `.msg-bubble` bị ăn
// `white-space:pre-wrap`, `.composer` bị ăn `flex:none`.
//
// KHÔNG sửa `Composer.css`/`MessageBubble.css` — đó là file của app chính, sửa là đụng cả app để
// chữa lỗi của riêng đường nhúng. Scope lúc BUILD widget là đúng chỗ: app thường không đổi một ly.
//
// Tách khỏi `vite.embed.config.ts` để TEST TRỰC TIẾP được bằng vitest — lỗi này lọt lần đầu vì
// nó chỉ lộ ở artifact build, mà artifact build thì không có test nào soi.

const AT_RULES_KEEP_BODY = new Set(['keyframes', 'font-face', 'charset', 'import', 'namespace', 'page', 'counter-style', 'property']);

/**
 * Thêm tiền tố `scope` cho mọi selector. Giữ nguyên:
 *  - thân @keyframes (from/to/50% — prefix vào là hỏng animation)
 *  - @font-face/@import/@charset…
 *  - selector ĐÃ nằm trong scope rồi (tránh `.shb-embed .shb-embed`)
 * Xuyên qua @media/@supports/@layer/@container để scope selector BÊN TRONG.
 */
export function scopeCss(css: string, scope = '.shb-embed'): string {
  return scopeBlock(css, scope);
}

function scopeBlock(css: string, scope: string): string {
  let out = '';
  let i = 0;

  while (i < css.length) {
    // bỏ qua khoảng trắng đầu, giữ nguyên vào output
    const wsStart = i;
    while (i < css.length && /\s/.test(css[i])) i += 1;
    out += css.slice(wsStart, i);
    if (i >= css.length) break;

    // comment — copy nguyên
    if (css.startsWith('/*', i)) {
      const end = css.indexOf('*/', i + 2);
      const stop = end === -1 ? css.length : end + 2;
      out += css.slice(i, stop);
      i = stop;
      continue;
    }

    // đọc prelude tới '{' hoặc ';' (at-rule không thân, vd @import ...;)
    let depth = 0;
    let j = i;
    while (j < css.length) {
      const ch = css[j];
      if (ch === '(') depth += 1;
      else if (ch === ')') depth -= 1;
      else if (ch === '"' || ch === "'") { j = skipString(css, j); continue; }
      else if (depth === 0 && (ch === '{' || ch === ';')) break;
      j += 1;
    }

    if (j >= css.length) { out += css.slice(i); break; }

    const prelude = css.slice(i, j).trim();

    if (css[j] === ';') { // at-rule không thân
      out += `${prelude};`;
      i = j + 1;
      continue;
    }

    const bodyStart = j + 1;
    const bodyEnd = findBlockEnd(css, bodyStart);
    const body = css.slice(bodyStart, bodyEnd);

    if (prelude.startsWith('@')) {
      const name = prelude.slice(1).split(/[\s(]/, 1)[0].replace(/^-\w+-/, '').toLowerCase();
      const newBody = AT_RULES_KEEP_BODY.has(name) ? body : scopeBlock(body, scope);
      out += `${prelude}{${newBody}}`;
    } else {
      out += `${scopeSelectorList(prelude, scope)}{${body}}`;
    }

    i = bodyEnd + 1; // bỏ qua '}'
  }

  return out;
}

function skipString(css: string, start: number): number {
  const quote = css[start];
  let k = start + 1;
  while (k < css.length) {
    if (css[k] === '\\') { k += 2; continue; }
    if (css[k] === quote) return k + 1;
    k += 1;
  }
  return k;
}

function findBlockEnd(css: string, start: number): number {
  let depth = 1;
  let k = start;
  while (k < css.length) {
    const ch = css[k];
    if (ch === '"' || ch === "'") { k = skipString(css, k); continue; }
    if (css.startsWith('/*', k)) { const e = css.indexOf('*/', k + 2); k = e === -1 ? css.length : e + 2; continue; }
    if (ch === '{') depth += 1;
    else if (ch === '}') { depth -= 1; if (depth === 0) return k; }
    k += 1;
  }
  return css.length;
}

/** Tách danh sách selector theo dấu phẩy TOP-LEVEL (không cắt trong :is(...), [attr=","]…). */
function splitSelectors(list: string): string[] {
  const parts: string[] = [];
  let depth = 0;
  let buf = '';
  for (let k = 0; k < list.length; k += 1) {
    const ch = list[k];
    if (ch === '"' || ch === "'") { const end = skipString(list, k); buf += list.slice(k, end); k = end - 1; continue; }
    if (ch === '(' || ch === '[') depth += 1;
    else if (ch === ')' || ch === ']') depth -= 1;
    if (ch === ',' && depth === 0) { parts.push(buf); buf = ''; continue; }
    buf += ch;
  }
  parts.push(buf);
  return parts;
}

function scopeSelectorList(list: string, scope: string): string {
  return splitSelectors(list)
    .map((sel) => scopeOne(sel.trim(), scope))
    .filter(Boolean)
    .join(',');
}

function scopeOne(sel: string, scope: string): string {
  if (!sel) return '';
  // `:root` giữ biến CSS — trong widget thì gốc chính là `.shb-embed`, không phải <html> của host
  // (tiêm `:root` vào trang người ta = đặt biến toàn cục lên document của họ).
  if (sel === ':root' || sel.startsWith(':root')) return scope + sel.slice(':root'.length);
  if (isAlreadyScoped(sel, scope)) return sel;
  return `${scope} ${sel}`;
}

/**
 * `.shb-embed` / `.shb-embed *` / `.shb-embed:hover` → ĐÃ scope, giữ nguyên.
 * `.shb-embed__head` → KHÁC class (ký tự sau là `_`, vẫn thuộc tên class) → phải thêm tiền tố.
 */
function isAlreadyScoped(sel: string, scope: string): boolean {
  if (!sel.startsWith(scope)) return false;
  const next = sel[scope.length];
  return next === undefined || !/[\w-]/.test(next);
}
