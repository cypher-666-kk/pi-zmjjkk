
"""Pi-Sentinel 扫描核心：信息收集 + 常见问题检测（仅限授权目标）"""
import datetime
import re
import time

import httpx

UA = "Pi-Sentinel/1.0 (authorized-testing)"

# 安全响应头基线
SECURITY_HEADERS = {
    "content-security-policy": (
        "medium", "缺少 Content-Security-Policy，页面存在 XSS 注入面",
        "配置 CSP，限制脚本与资源来源"),
    "x-frame-options": (
        "low", "缺少 X-Frame-Options，可被 iframe 嵌入（点击劫持）",
        "添加 X-Frame-Options: DENY"),
    "strict-transport-security": (
        "low", "未启用 HSTS，存在降级到 HTTP 的风险",
        "启用 Strict-Transport-Security 并设置 max-age"),
    "x-content-type-options": (
        "low", "缺少 X-Content-Type-Options，存在 MIME 嗅探风险",
        "添加 X-Content-Type-Options: nosniff"),
    "referrer-policy": (
        "info", "未设置 Referrer-Policy，可能泄露来源地址",
        "设置 Referrer-Policy: strict-origin-when-cross-origin"),
}

# 敏感路径探测
PROBE_PATHS = [
    ("/admin",       "high",   "管理后台暴露",       "对后台鉴权或限制来源 IP"),
    ("/.git/config", "high",   "Git 配置泄露",       "禁止 Web 访问 .git 目录"),
    ("/.env",        "high",   "环境变量文件泄露",   "禁止访问 .env 并轮换密钥"),
    ("/backup.zip",  "high",   "备份文件可被下载",   "删除备份或移出 Web 目录"),
    ("/phpinfo.php", "medium", "phpinfo 信息泄露",   "删除 phpinfo 页面"),
    ("/robots.txt",  "info",   "robots.txt 可访问",  "确认其中不含敏感路径"),
]

TITLE_RE = re.compile(r"<title[^>]*>(.*?)</title>", re.I | re.S)


def _f(name, severity, description, component, remediation):
    return {
        "name": name,
        "severity": severity,
        "description": description,
        "component": component,
        "remediation": remediation,
    }


async def scan(target: str) -> dict:
    started = time.time()
    findings = []
    info = {"target": target}

    async with httpx.AsyncClient(
        follow_redirects=True, verify=False, timeout=8,
        headers={"User-Agent": UA},
    ) as client:
        try:
            resp = await client.get(target)
        except Exception as exc:
            return {
                "target": target,
                "scan_time": datetime.datetime.now().isoformat(timespec="seconds"),
                "duration_ms": int((time.time() - started) * 1000),
                "findings": [], "count": 0, "info": info,
                "error": f"目标不可达: {exc}",
            }

        # ---- 目标信息 ----
        m = TITLE_RE.search(resp.text or "")
        info.update({
            "final_url": str(resp.url),
            "status": resp.status_code,
            "server": resp.headers.get("server", ""),
            "title": m.group(1).strip()[:120] if m else "",
            "content_length": len(resp.content),
        })

        # ---- 1. 安全响应头 ----
        present = {k.lower() for k in resp.headers}
        for header, (sev, desc, fix) in SECURITY_HEADERS.items():
            if header not in present:
                findings.append(_f(f"缺少安全响应头 {header}", sev, desc,
                                   info["final_url"], fix))

        # ---- 2. Server 版本泄露 ----
        server = info["server"]
        if server and re.search(r"\d+\.\d+", server):
            findings.append(_f("Server 头泄露版本号", "low",
                               f"响应头 Server: {server}",
                               info["final_url"], "隐藏或模糊化 Server 响应头"))

        # ---- 3. Cookie 安全属性 ----
        for cookie in resp.headers.get_list("set-cookie"):
            low = cookie.lower()
            name = cookie.split("=", 1)[0].strip()
            if "httponly" not in low:
                findings.append(_f(f"Cookie {name} 缺少 HttpOnly", "medium",
                                   "脚本可直接读取该 Cookie",
                                   info["final_url"], "为敏感 Cookie 添加 HttpOnly"))
            if "secure" not in low:
                findings.append(_f(f"Cookie {name} 缺少 Secure", "low",
                                   "Cookie 可能在明文 HTTP 下传输",
                                   info["final_url"], "为 Cookie 添加 Secure 属性"))

        # ---- 4. 敏感路径 ----
        base = str(resp.url).rstrip("/")
        for path, sev, name, fix in PROBE_PATHS:
            url = base + path
            try:
                probe = await client.get(url)
            except Exception:
                continue
            if probe.status_code == 200 and len(probe.content) > 0:
                findings.append(_f(name, sev,
                                   f"{url} 返回 200，长度 {len(probe.content)} 字节",
                                   url, fix))

        # ---- 5. 目录列表 ----
        if "Index of /" in (resp.text or ""):
            findings.append(_f("目录列表可浏览", "medium",
                               "服务器开启了目录索引，文件可被枚举",
                               info["final_url"], "关闭目录索引（Options -Indexes）"))

        # ---- 6. TRACE 方法 ----
        try:
            opt = await client.options(base)
            allow = opt.headers.get("allow", "")
            if "TRACE" in allow.upper():
                findings.append(_f("启用了 TRACE 方法", "low",
                                   f"OPTIONS 返回 Allow: {allow}",
                                   base, "关闭 TRACE 方法"))
        except Exception:
            pass

    order = {"critical": 0, "high": 1, "medium": 2, "low": 3, "info": 4}
    findings.sort(key=lambda f: (order.get(f["severity"], 9), f["name"]))

    return {
        "target": target,
        "scan_time": datetime.datetime.now().isoformat(timespec="seconds"),
        "duration_ms": int((time.time() - started) * 1000),
        "findings": findings,
        "count": len(findings),
        "info": info,
    }