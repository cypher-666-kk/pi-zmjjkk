from fastmcp import FastMCP
import json
import datetime

mcp = FastMCP("report-writer")

@mcp.tool()
def generate_vuln_report(
    scan_data: dict,
    format: str = "markdown",
    output_path: str = "./vuln-report.md"
):
    findings = scan_data.get("findings", [])
    target = scan_data.get("target", "未知目标")
    scan_time = scan_data.get("scan_time", datetime.datetime.now().isoformat())

    severity_count = {}
    for f in findings:
        sev = f.get("severity", "unknown").lower()
        severity_count[sev] = severity_count.get(sev, 0) + 1

    lines = [
        f"# 漏洞扫描报告",
        f"",
        f"**扫描目标**：{target}",
        f"**生成时间**：{datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        f"**扫描时间**：{scan_time}",
        f"",
        f"## 扫描概况",
        f"",
        f"- 发现漏洞总数：**{len(findings)}**",
    ]
    for sev in ["critical", "high", "medium", "low", "info"]:
        if sev in severity_count:
            lines.append(f"- {sev.upper()}：{severity_count[sev]}")
    lines.append("")
    lines.append("## 漏洞详情")
    lines.append("")

    for i, f in enumerate(findings, 1):
        lines.append(f"### {i}. {f.get('name', '未命名漏洞')}")
        lines.append(f"- **严重程度**：{f.get('severity', 'N/A')}")
        lines.append(f"- **描述**：{f.get('description', '无')}")
        lines.append(f"- **受影响组件**：{f.get('component', '未指定')}")
        remediation = f.get("remediation", "")
        if remediation:
            lines.append(f"- **修复建议**：{remediation}")
        else:
            lines.append(f"- **修复建议**：*待补充*")
        lines.append("")

    content = "\n".join(lines)

    with open(output_path, "w", encoding="utf-8") as fp:
        fp.write(content)

    return {
        "status": "ok",
        "path": output_path,
        "summary": f"已生成报告，共 {len(findings)} 条漏洞，保存至 {output_path}"
    }

if __name__ == "__main__":
    mcp.run()