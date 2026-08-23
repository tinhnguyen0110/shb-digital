// glossary.test.ts — T-glossary (D-71): fallback an toàn (khoá lạ → nguyên bản), persona-aware.
import { describe, it, expect } from 'vitest';
import {
  personaOf, fieldLabel, toolLabel, statusLabel, statusExplain,
  termLabel, termExplain, findTerm, isBareTerm,
} from './glossary';

describe('personaOf', () => {
  it('customer → persona customer', () => { expect(personaOf('customer')).toBe('customer'); });
  it('user (RM) → persona bank', () => { expect(personaOf('user')).toBe('bank'); });
  it('admin → persona bank', () => { expect(personaOf('admin')).toBe('bank'); });
});

describe('fieldLabel — khoá field, dịch cho cả 2 cửa', () => {
  it('khoá biết → nhãn Việt', () => {
    expect(fieldLabel('application_id')).toBe('Mã hồ sơ');
    expect(fieldLabel('amount_vnd')).toBe('Số tiền (VND)');
    expect(fieldLabel('owner_id')).toBe('Mã khách hàng');
  });
  it('KHOÁ LẠ → fallback nguyên bản, KHÔNG nuốt', () => {
    expect(fieldLabel('some_future_field_xyz')).toBe('some_future_field_xyz');
  });
});

describe('toolLabel — tên tool, dịch cho cả 2 cửa (pill nguồn)', () => {
  it('tool biết → nhãn Việt', () => {
    expect(toolLabel('cust_get')).toBe('Tra hồ sơ khách hàng');
    expect(toolLabel('credit_assess')).toBe('Thẩm định tín dụng');
    expect(toolLabel('ops_disburse')).toBe('Giải ngân');
  });
  it('TOOL LẠ (role/tool mới thêm bất cứ lúc nào — CONTRACT §3) → fallback raw', () => {
    expect(toolLabel('brand_new_tool_v9')).toBe('brand_new_tool_v9');
  });
});

describe('statusLabel/statusExplain — persona-aware, 3 nhánh', () => {
  it('persona bank → LUÔN giữ raw (RM muốn thấy thuật ngữ gốc)', () => {
    expect(statusLabel('eligible', 'bank')).toBe('eligible');
    expect(statusLabel('yellow', 'bank')).toBe('yellow');
  });
  it('persona customer + khoá biết → dịch (case-insensitive)', () => {
    expect(statusLabel('eligible', 'customer')).toBe('Đủ điều kiện');
    expect(statusLabel('YELLOW', 'customer')).toBe('Cần cán bộ xem lại');
    expect(statusLabel('needs_info', 'customer')).toBe('Cần bổ sung thông tin');
  });
  it('persona customer + KHOÁ LẠ → fallback nguyên bản', () => {
    expect(statusLabel('some_new_enum_value', 'customer')).toBe('some_new_enum_value');
  });
  it('statusExplain: khoá biết → text giải thích; khoá lạ → undefined (không bịa)', () => {
    expect(statusExplain('eligible')).toMatch(/tiêu chí thẩm định/);
    expect(statusExplain('unknown_xyz')).toBeUndefined();
  });
});

describe('findTerm/isBareTerm/termLabel/termExplain — thuật ngữ nghiệp vụ (DSCR/LTV/CIC/GDBĐ/TSĐB)', () => {
  it('findTerm: khớp nguyên từ trong tên chỉ tiêu', () => {
    expect(findTerm('DSCR')).toBe('DSCR');
    expect(findTerm('DSCR (Debt Service Coverage Ratio)')).toBe('DSCR');
    expect(findTerm('LTV')).toBe('LTV');
    expect(findTerm('Không liên quan gì')).toBeNull();
  });
  it('findTerm: KHÔNG khớp nhầm giữa từ khác (word-boundary)', () => {
    expect(findTerm('ABCDSCRXYZ')).toBeNull(); // DSCR dính giữa chữ khác → không khớp
  });
  it('isBareTerm: tên CHỈ chứa thuật ngữ trần → true; tên có câu chữ khác → false', () => {
    expect(isBareTerm('DSCR', 'DSCR')).toBe(true);
    expect(isBareTerm('DSCR (Khả năng trả nợ)', 'DSCR')).toBe(true);
    expect(isBareTerm('DSCR vượt xa ngưỡng yêu cầu', 'DSCR')).toBe(false); // câu tự soạn → giữ nguyên
  });
  it('termLabel: bank giữ raw, customer dịch; termExplain có text cho bank hover', () => {
    expect(termLabel('DSCR', 'bank')).toBe('DSCR');
    expect(termLabel('DSCR', 'customer')).toBe('Khả năng trả nợ');
    expect(termExplain('DSCR')).toMatch(/thu nhập tháng/);
  });
  it('termLabel: KHOÁ LẠ (persona customer) → fallback nguyên bản', () => {
    expect(termLabel('XYZ_RATIO', 'customer')).toBe('XYZ_RATIO');
  });
});
