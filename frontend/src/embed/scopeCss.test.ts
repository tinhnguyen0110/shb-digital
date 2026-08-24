// scopeCss.test.ts — S24 T24-4, khoá fix FAIL của tester: CSS widget KHÔNG được rò ra trang host.
// Lỗi gốc lọt vì nó chỉ lộ ở ARTIFACT BUILD, mà artifact build thì không test nào soi — nên logic
// scope tách hẳn ra đây để test trực tiếp, không phải build xong mới biết.

import { describe, it, expect } from 'vitest';
import { scopeCss } from './scopeCss';

describe('scopeCss — selector trần phải bị bọc vào .shb-embed', () => {
  it('bọc đúng 2 selector tester bắt được (.composer, .msg-bubble)', () => {
    const out = scopeCss('.composer{flex:none}.msg-bubble{white-space:pre-wrap}');
    expect(out).toBe('.shb-embed .composer{flex:none}.shb-embed .msg-bubble{white-space:pre-wrap}');
    // không được còn selector trần nào ở đầu rule
    expect(out.startsWith('.composer')).toBe(false);
  });

  it('danh sách selector ngăn bởi dấu phẩy → bọc TỪNG cái, không chỉ cái đầu', () => {
    expect(scopeCss('.md h1, .md h2{margin:0}')).toBe('.shb-embed .md h1,.shb-embed .md h2{margin:0}');
  });

  it('selector con/pseudo/thuộc tính vẫn bọc đúng', () => {
    expect(scopeCss('.md > *:first-child{margin-top:0}')).toBe('.shb-embed .md > *:first-child{margin-top:0}');
    expect(scopeCss('.composer__input::placeholder{color:red}')).toBe('.shb-embed .composer__input::placeholder{color:red}');
  });

  it('ĐÃ scope rồi thì KHÔNG bọc nữa (tránh .shb-embed .shb-embed — sẽ mất luôn phần tử gốc)', () => {
    expect(scopeCss('.shb-embed{display:flex}')).toBe('.shb-embed{display:flex}');
    expect(scopeCss('.shb-embed *{box-sizing:border-box}')).toBe('.shb-embed *{box-sizing:border-box}');
    expect(scopeCss('.shb-embed__head{padding:0}')).toBe('.shb-embed .shb-embed__head{padding:0}'); // class KHÁC → vẫn bọc
  });

  it('@media → bọc selector BÊN TRONG, giữ nguyên at-rule', () => {
    const out = scopeCss('@media (prefers-color-scheme: dark){.composer{color:#fff}}');
    expect(out).toBe('@media (prefers-color-scheme: dark){.shb-embed .composer{color:#fff}}');
  });

  it('@keyframes → TUYỆT ĐỐI không bọc from/to/% (bọc vào là hỏng animation)', () => {
    const out = scopeCss('@keyframes spin{from{transform:rotate(0)}to{transform:rotate(360deg)}}');
    expect(out).toBe('@keyframes spin{from{transform:rotate(0)}to{transform:rotate(360deg)}}');
    expect(out).not.toContain('.shb-embed from');
  });

  it('@font-face giữ nguyên (không có selector để bọc)', () => {
    const css = '@font-face{font-family:X;src:url(a.woff2)}';
    expect(scopeCss(css)).toBe(css);
  });

  it(':root → đổi thành scope, KHÔNG đặt biến lên document của host', () => {
    expect(scopeCss(':root{--acc:red}')).toBe('.shb-embed{--acc:red}');
  });

  it('dấu phẩy nằm trong :is()/[attr] KHÔNG bị cắt nhầm thành 2 selector', () => {
    expect(scopeCss('.a:is(.b,.c){color:red}')).toBe('.shb-embed .a:is(.b,.c){color:red}');
    expect(scopeCss('[data-x=","]{color:red}')).toBe('.shb-embed [data-x=","]{color:red}');
  });

  it('comment giữ nguyên, không làm lệch parser', () => {
    expect(scopeCss('/* ghi chú */.composer{flex:none}')).toBe('/* ghi chú */.shb-embed .composer{flex:none}');
  });

  it('CSS rỗng → trả rỗng, không nổ', () => {
    expect(scopeCss('')).toBe('');
  });
});
