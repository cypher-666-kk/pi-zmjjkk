# Pi-Sentinel · 洞见哨兵

> 基于 **pi 智能体** 的 Web 漏洞扫描助手：对话式发起扫描，自动完成信息收集、配置检查与风险分级，并一键生成 Markdown 报告。

![Python](https://img.shields.io/badge/Python-3.10%2B-3776ab?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-18-61dafb?logo=react&logoColor=white)
![TypeScript](https://img.shields.io/badge/TypeScript-5.7-3178c6?logo=typescript&logoColor=white)
![License](https://img.shields.io/badge/license-MIT-green)

---

## 一、项目简介

`Pi-Sentinel` 是一个面向 **授权安全测试** 的轻量级 Web 漏扫智能体。

它把「扫描」与「报告」封装成两个 **MCP（Model Context Protocol）工具**，挂载到 pi 智能体上：

- 用户说一句「帮我看看 http://127.0.0.1:8899 有什么问题」
- pi 自动调用 `scan_target` 完成扫描
- 再调用 `generate_vuln_report` 输出结构化报告

同时提供一套 **图形化控制台**（React + Ant Design），不需要命令行也能完成：
输入地址 → 查看统计 → 浏览分级漏洞 → 导出报告。

---

## 二、功能特性

### 扫描能力

| 检测项 | 说明 | 风险等级 |
|---|---|---|
| 安全响应头 | CSP / X-Frame-Options / HSTS / X-Content-Type-Options / Referrer-Policy | medium ~ info |
| 敏感路径 | `/admin`、`/.git/config`、`/.env`、`/backup.zip`、`/phpinfo.php`、`/robots.txt` | high ~ info |
| 信息泄露 | `Server` 头版本号、页面标题、`X-Powered-By` | low ~ info |
| Cookie 安全 | 缺少 `HttpOnly` / `Secure` | medium ~ low |
| HTTP 方法 | 是否启用 `TRACE` | low |
| 目录浏览 | 是否开启目录索引 | medium |

### 智能体能力

- **MCP 工具化**：`scan_target`、`generate_vuln_report`
- **技能编排**：`.pi/skills/vuln-workflow/SKILL.md` 定义「扫描 → 分析 → 出报告」流程
- **人设约束**：`security_expert_prompt.md` 强制「不提供破坏性代码」「必须说明原理」

### 前端能力

- 暗色科技风界面，玻璃拟态卡片 + 渐变光晕
- 四级统计（严重 / 高危 / 中危 / 低危 / 信息）
- 漏洞表格：按等级筛选、按严重程度排序
- 一键生成 Markdown 报告，支持预览、复制、下载

---

## 三、系统架构

```
┌──────────────────────────────┐
│  React 控制台（由后端托管）     │
│  扫描表单 / 统计 / 表格 / 报告  │
└──────────────┬───────────────┘
               │ REST: /api/scan, /api/report
┌──────────────▼───────────────┐
│  FastAPI 后端 backend/main.py │
└──────────────┬───────────────┘
               │ import
┌──────────────▼───────────────┐
│  scanner.py（唯一扫描实现）    │
└───────┬──────────────┬────────┘
        │              │
┌───────▼──────┐ ┌─────▼──────────────┐
│ MCP scanner  │ │ MCP report-writer  │
└───────┬──────┘ └─────┬──────────────┘
        └──────┬───────┘
        ┌──────▼──────┐
        │  pi 智能体   │
        └─────────────┘
```

**设计要点**：扫描逻辑只有一份（`scanner.py`），MCP 与 Web API 共用，避免两套实现不一致。

---

## 四、目录结构

```
pitest/
├── .pi/                          # pi 智能体配置
│   ├── mcp.json                  # MCP 服务注册
│   └── skills/vuln-workflow/     # 扫描-报告 编排技能
├── backend/
│   └── main.py                   # FastAPI 入口（API + 静态托管）
├── mcp_servers/
│   ├── scanner_server.py         # MCP: vuln-scanner
│   └── report_server.py          # MCP: report-writer
├── demo/
│   └── target.py                 # 本地演示靶场（故意不安全）
├── frontend/                     # React 控制台
│   ├── src/App.tsx               # 主页面
│   ├── src/api.ts                # 接口封装
│   ├── src/styles.css            # 主题样式
│   └── public/logo.svg           # Logo
├── scanner.py                    # 扫描核心
├── reports/                      # 报告输出
├── security_expert_prompt.md     # 智能体人设
├── .gitignore
├── LICENSE
└── README.md
```

---

## 五、快速开始

### 环境要求

| 依赖 | 版本 |
|---|---|
| Python | ≥ 3.10 |
| Node.js | ≥ 18（仅构建前端时需要） |
| npm | ≥ 9 |

### 1. 安装后端依赖

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install fastapi uvicorn httpx fastmcp
```

### 2. 构建前端

```bash
cd frontend
npm install
npm run build                    # 产物输出到 frontend/dist
```

> 前端也可以开发模式运行：`npm run dev`（已配置 `/api` 代理到 8000）。

### 3. 启动

```bash
# 终端 A：演示靶场
python demo/target.py            # http://127.0.0.1:8899

# 终端 B：主服务
python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000
```

浏览器打开 <http://127.0.0.1:8000>，输入 `http://127.0.0.1:8899`，点「开始扫描」。

---

## 六、接入 pi 智能体

`.pi/mcp.json` 已注册两个 MCP 服务：

```json
{
  "mcpServers": {
    "vuln-scanner":  { "command": "python", "args": ["mcp_servers/scanner_server.py"] },
    "report-writer": { "command": "python", "args": ["mcp_servers/report_server.py"] }
  }
}
```

> 路径为相对路径，请在 **项目根目录** 启动 pi。

对话示例：

```
你：帮我扫描 http://127.0.0.1:8899，并生成报告
pi：（调用 mcp_vuln-scanner_scan_target）→ 分析 →（调用 mcp_report-writer_generate_vuln_report）
```

---

## 七、MCP 工具说明

| 工具 | 所属服务 | 参数 | 返回 |
|---|---|---|---|
| `scan_target` | vuln-scanner | `target: str` | JSON 字符串（同 `/api/scan`） |
| `generate_vuln_report` | report-writer | `scan_data: dict` | `{status, path, count, summary}` |

---

## 八、REST API

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/api/health` | 健康检查 |
| POST | `/api/scan` | 扫描目标 |
| POST | `/api/report` | 由扫描结果生成 Markdown |

```bash
curl -X POST http://127.0.0.1:8000/api/scan \
  -H "Content-Type: application/json" \
  -d '{"target":"http://127.0.0.1:8899"}'
```

响应示例（节选）：

```json
{
  "target": "http://127.0.0.1:8899/",
  "scan_time": "2026-11-25T20:11:55",
  "duration_ms": 404,
  "count": 8,
  "info": { "status": 200, "server": "DemoServer/1.0", "title": "Demo Target" },
  "findings": [
    {
      "name": "管理后台暴露",
      "severity": "high",
      "description": "http://127.0.0.1:8899/admin 返回 200，长度 89 字节",
      "component": "http://127.0.0.1:8899/admin",
      "remediation": "对后台鉴权或限制来源 IP"
    }
  ]
}
```

---

## 九、验证与测试

项目自带一个 **故意不安全** 的演示靶场 `demo/target.py`：缺少全部安全响应头，`/admin` 直接返回 200。

```bash
python demo/target.py
python -m uvicorn backend.main:app --port 8000
```

扫描 `http://127.0.0.1:8899`，**预期 8 条结果**：

- 5 条「缺少安全响应头」
- 1 条「管理后台暴露」
- 1 条「Server 头泄露版本号」
- 1 条「robots.txt 可访问」

---

## 十、常见问题

**Q1：`ModuleNotFoundError: No module named 'fastmcp'`**
A：虚拟环境没激活。执行 `source .venv/bin/activate`（Windows 用 `.venv\Scripts\activate`）。

**Q2：打开 8000 端口是白屏 / 404**
A：前端还没构建。执行 `cd frontend && npm run build`。

**Q3：`/api/scan` 返回 422**
A：`target` 必须是完整 URL，带 `http://` 或 `https://`。

**Q4：pi 里看不到工具**
A：确认在项目根目录启动 pi，并且手动运行 `python mcp_servers/scanner_server.py` 不报错。

**Q5：扫描很慢或超时**
A：单请求超时 8 秒；目标不可达时返回 `error` 字段，不会阻塞。

---

## 十一、安全与合规

> **本项目仅用于已获授权的安全测试与教学演示。**

- 所有检测均为 **非破坏性被动探测**：只发送 GET / OPTIONS，不写入、不爆破、不利用
- 使用者必须确保对扫描目标拥有合法授权
- 作者不对任何未授权使用造成的后果负责
- 建议仅在本地靶场（DVWA、Pikachu、vulhub）或自有资产上使用

---

## 十二、路线图

- [ ] 端口扫描（需授权确认）
- [ ] 指纹识别与 CVE 匹配
- [ ] 扫描历史与任务持久化
- [ ] PDF 报告导出

---

## 十三、许可证

[MIT](./LICENSE)
