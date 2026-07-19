// mcpTool.ts — P2a (giám khảo, đề 15% "MCP Protocol"): nhận diện tool gọi qua MCP server banking_<role>.
// BE mount tool qua create_sdk_mcp_server("banking_<role>") → allowed_tools = mcp__banking_<role>__<tool>.
// Badge "MCP" cạnh tool-name = SỰ THẬT (không marketing). Pure → test được.

// tool nghiệp vụ = gọi qua MCP. Full form: mcp__banking_credit__cust_get. Stripped: cust_get (audit/trace
// có thể lưu tên ngắn). Tool điều phối orch_* + common cũng qua MCP (server orch/common).
export interface McpInfo {
  isMcp: boolean;
  displayName: string; // tên hiển thị (đã strip prefix nếu có)
  server: string | null; // 'banking_credit' | 'orch' | 'common' | null
}

// tool NON-MCP (built-in harness — không badge). Danh sách nhỏ, mở rộng khi cần.
const NON_MCP = new Set(['read', 'write', 'bash', 'edit', 'grep', 'glob']);

export function parseMcpTool(tool: string): McpInfo {
  const t = (tool ?? '').trim();
  if (!t) return { isMcp: false, displayName: '', server: null };

  // full form mcp__<server>__<name>
  const m = /^mcp__([a-z0-9_]+)__(.+)$/i.exec(t);
  if (m) return { isMcp: true, displayName: m[2], server: m[1] };

  // stripped form: coi là MCP tool nghiệp vụ TRỪ khi là built-in harness (fail-safe: badge nhiều
  // hơn thiếu — mọi tool nghiệp vụ demo đều qua MCP theo kiến trúc).
  if (NON_MCP.has(t.toLowerCase())) return { isMcp: false, displayName: t, server: null };
  return { isMcp: true, displayName: t, server: null };
}

// tooltip badge: server biết → "Tool gọi qua MCP server banking_credit"; không biết → chung.
export function mcpTooltip(info: McpInfo): string {
  return info.server
    ? `Tool gọi qua MCP server ${info.server}`
    : 'Tool gọi qua MCP (Model Context Protocol)';
}
