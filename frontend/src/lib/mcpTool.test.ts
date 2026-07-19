// mcpTool.test.ts — P2a: parseMcpTool (full/stripped/non-mcp) + tooltip.
import { describe, it, expect } from 'vitest';
import { parseMcpTool, mcpTooltip } from './mcpTool';

describe('parseMcpTool', () => {
  it('full form mcp__banking_credit__cust_get → isMcp, strip name, server', () => {
    const r = parseMcpTool('mcp__banking_credit__cust_get');
    expect(r).toEqual({ isMcp: true, displayName: 'cust_get', server: 'banking_credit' });
  });
  it('orch server: mcp__orch__orch_dispatch', () => {
    expect(parseMcpTool('mcp__orch__orch_dispatch').server).toBe('orch');
  });
  it('stripped form (credit_assess) → coi MCP nghiệp vụ (fail-safe badge)', () => {
    expect(parseMcpTool('credit_assess')).toEqual({ isMcp: true, displayName: 'credit_assess', server: null });
  });
  it('built-in harness (read/bash) → KHÔNG MCP (không badge)', () => {
    expect(parseMcpTool('read').isMcp).toBe(false);
    expect(parseMcpTool('bash').isMcp).toBe(false);
  });
  it('rỗng → không MCP', () => {
    expect(parseMcpTool('').isMcp).toBe(false);
  });
});

describe('mcpTooltip', () => {
  it('có server → nêu tên server', () => {
    expect(mcpTooltip({ isMcp: true, displayName: 'x', server: 'banking_credit' })).toMatch(/banking_credit/);
  });
  it('không server → chung', () => {
    expect(mcpTooltip({ isMcp: true, displayName: 'x', server: null })).toMatch(/Model Context Protocol/);
  });
});
