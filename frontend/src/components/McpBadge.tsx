// McpBadge.tsx — P2a: badge "MCP" nhỏ cạnh tool-name (trace/audit) khi tool gọi qua MCP server.
// displayName = tên đã strip. Trả badge + tên; non-MCP → chỉ tên (không badge).
import { parseMcpTool, mcpTooltip } from '../lib/mcpTool';
import './McpBadge.css';

export function McpToolName({ tool, className }: { tool: string; className?: string }) {
  const info = parseMcpTool(tool);
  return (
    <span className="mcptool">
      <code className={className}>{info.displayName}</code>
      {info.isMcp && (
        <span className="mcptool__badge" title={mcpTooltip(info)} data-testid="mcp-badge">MCP</span>
      )}
    </span>
  );
}
