"""Pi-Sentinel Web 后端：REST API + 前端静态托管"""
import datetime
import sys
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, HttpUrl

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from scanner import scan  # noqa: E402

app = FastAPI(title="Pi-Sentinel API", version="1.0.0")
app.add_middleware(
    CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"]
)

SEV_CN = {"critical": "严重", "high": "高危", "medium": "中危",
          "low": "低危", "info": "信息"}


class ScanIn(BaseModel):
    target: HttpUrl


class ReportIn(BaseModel):
    data: dict


def render_markdown(data: dict) -> str:
    findings = data.get("findings") or []
    info = data.get("info") or {}
    counts = {}
    for f in findings:
        counts[f.get("severity", "info")] = counts.get(f.get("severity", "info"), 0) + 1

    lines = [
        "# 漏扫报告 · Pi-Sentinel", "",
        f"- **目标**：{data.get('target')}",
        f"- **状态码**：{info.get('status', 'N/A')}",
        f"- **Server**：{info.get('server') or 'N/A'}",
        f"- **标题**：{info.get('title') or 'N/A'}",
        f"- **扫描时间**：{data.get('scan_time')}",
        f"- **耗时**：{data.get('duration_ms', 0)} ms",
        f"- **问题总数**：{len(findings)}", "",
        "## 风险统计", "",
        "| 等级 | 数量 |", "| --- | --- |",
    ]
    for sev in ["critical", "high", "medium", "low", "info"]:
        if counts.get(sev):
            lines.append(f"| {SEV_CN[sev]} | {counts[sev]} |")

    lines += ["", "## 漏洞详情", ""]
    if not findings:
        lines.append("未发现明显问题。")
    for i, f in enumerate(findings, 1):
        lines += [
            f"### {i}. {f.get('name')}", "",
            f"- **等级**：{SEV_CN.get(f.get('severity'), f.get('severity'))}",
            f"- **位置**：{f.get('component')}",
            f"- **描述**：{f.get('description')}",
            f"- **修复建议**：{f.get('remediation')}", "",
        ]
    lines.append("> 本报告由 Pi-Sentinel 自动生成，仅用于已获授权目标的安全评估。")
    return "\n".join(lines)


@app.get("/api/health")
def health():
    return {"status": "ok", "service": "pi-sentinel"}


@app.post("/api/scan")
async def api_scan(body: ScanIn):
    return await scan(str(body.target))


@app.post("/api/report")
async def api_report(body: ReportIn):
    md = render_markdown(body.data)
    out = ROOT / "reports"
    out.mkdir(exist_ok=True)
    name = f"report-{datetime.datetime.now():%Y%m%d-%H%M%S}.md"
    path = out / name
    path.write_text(md, encoding="utf-8")
    return {"path": str(path), "markdown": md}


DIST = ROOT / "frontend" / "dist"
if DIST.exists():
    app.mount("/", StaticFiles(directory=str(DIST), html=True), name="ui")
