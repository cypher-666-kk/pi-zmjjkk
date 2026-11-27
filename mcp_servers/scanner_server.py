"""MCP 服务：把扫描能力暴露给 pi 智能体"""
import json
import sys
from pathlib import Path

from fastmcp import FastMCP

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from scanner import scan  # noqa: E402

mcp = FastMCP("vuln-scanner")


@mcp.tool()
async def scan_target(target: str) -> str:
    """扫描指定 URL 的常见 Web 安全问题，返回 JSON 字符串。仅用于已授权目标。"""
    return json.dumps(await scan(target), ensure_ascii=False)


if __name__ == "__main__":
    mcp.run()
