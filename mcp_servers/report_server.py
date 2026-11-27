"""MCP 服务：把扫描结果渲染成 Markdown 报告"""
import json
import sys
from pathlib import Path

from fastmcp import FastMCP

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from backend.main import render_markdown  # noqa: E402

mcp = FastMCP("report-writer")


@mcp.tool()
def generate_vuln_report(scan_data: dict) -> str:
    """根据扫描结果生成 Markdown 报告，返回文件路径与概要。"""
    md = render_markdown(scan_data)
    out = ROOT / "reports"
    out.mkdir(exist_ok=True)
    name = "vuln-report.md"
    path = out / name
    path.write_text(md, encoding="utf-8")
    return json.dumps(
        {"status": "ok", "path": str(path),
         "count": len(scan_data.get("findings") or []),
         "summary": f"已生成报告，共 {len(scan_data.get('findings') or [])} 条问题"},
        ensure_ascii=False,
    )


if __name__ == "__main__":
    mcp.run()
