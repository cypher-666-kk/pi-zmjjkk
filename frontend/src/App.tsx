import { useMemo, useState } from 'react'
import {
  Alert, Button, Card, Col, Descriptions, Empty, Input, Modal, Row,
  Segmented, Space, Spin, Statistic, Table, Tag, Typography, message,
} from 'antd'
import { generateReport, scanTarget, type Finding, type ScanResult } from './api'

const { Title, Text, Paragraph } = Typography

const SEV: Record<string, { label: string; color: string }> = {
  critical: { label: '严重', color: '#ff4d4f' },
  high: { label: '高危', color: '#ff7a45' },
  medium: { label: '中危', color: '#faad14' },
  low: { label: '低危', color: '#40a9ff' },
  info: { label: '信息', color: '#8c8c8c' },
}

const SAMPLES = ['http://127.0.0.1:8899', 'http://127.0.0.1:8000/api/health']

export default function App() {
  const [target, setTarget] = useState('http://127.0.0.1:8899')
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState<ScanResult | null>(null)
  const [filter, setFilter] = useState('all')
  const [report, setReport] = useState<{ markdown: string; path: string } | null>(null)
  const [open, setOpen] = useState(false)

  const run = async () => {
    if (!/^https?:\/\//.test(target)) {
      message.warning('请输入完整 URL，例如 http://127.0.0.1:8899')
      return
    }
    setLoading(true)
    setResult(null)
    try {
      const data = await scanTarget(target)
      setResult(data)
      setFilter('all')
      if (data.error) message.error(data.error)
      else message.success(`扫描完成，发现 ${data.count} 个问题`)
    } catch (e: any) {
      message.error(e?.message ?? '扫描失败')
    } finally {
      setLoading(false)
    }
  }

  const counts = useMemo(() => {
    const c: Record<string, number> = { critical: 0, high: 0, medium: 0, low: 0, info: 0 }
    result?.findings.forEach((f) => { c[f.severity] = (c[f.severity] ?? 0) + 1 })
    return c
  }, [result])

  const rows = useMemo(() => {
    if (!result) return []
    return filter === 'all' ? result.findings : result.findings.filter((f) => f.severity === filter)
  }, [result, filter])

  const makeReport = async () => {
    if (!result) return
    try {
      setReport(await generateReport(result))
      setOpen(true)
    } catch (e: any) {
      message.error(e?.message ?? '生成报告失败')
    }
  }

  const download = () => {
    if (!report) return
    const blob = new Blob([report.markdown], { type: 'text/markdown;charset=utf-8' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = 'vuln-report.md'
    a.click()
    URL.revokeObjectURL(url)
  }

  const columns = [
    {
      title: '等级', dataIndex: 'severity', width: 96,
      filters: Object.keys(SEV).map((k) => ({ text: SEV[k].label, value: k })),
      onFilter: (v: any, r: Finding) => r.severity === v,
      render: (s: string) => (
        <Tag color={SEV[s]?.color} style={{ fontWeight: 600, borderRadius: 6 }}>
          {SEV[s]?.label ?? s}
        </Tag>
      ),
    },
    { title: '问题', dataIndex: 'name', width: 240 },
    { title: '位置', dataIndex: 'component', width: 260, ellipsis: true },
    { title: '说明', dataIndex: 'description' },
    { title: '修复建议', dataIndex: 'remediation', width: 240 },
  ]

  return (
    <div className="page">
      <div className="glow glow-a" />
      <div className="glow glow-b" />

      <header className="hero">
        <img src="/logo.svg" alt="logo" className="logo" />
        <div>
          <Title level={1} className="brand">Pi-Sentinel · 洞见哨兵</Title>
          <Paragraph className="sub">
            基于 pi 智能体的 Web 漏扫助手 —— 信息收集、配置检查、风险分级一键完成
          </Paragraph>
        </div>
      </header>

      <Card className="glass">
        <Space.Compact style={{ width: '100%' }}>
          <Input size="large" value={target} onChange={(e) => setTarget(e.target.value)}
            onPressEnter={run} placeholder="http://127.0.0.1:8899（仅扫描已获授权的目标）" />
          <Button size="large" type="primary" loading={loading} onClick={run}>开始扫描</Button>
        </Space.Compact>
        <div className="samples">
          <Text type="secondary">示例：</Text>
          {SAMPLES.map((s) => (
            <Tag key={s} className="sample" onClick={() => setTarget(s)}>{s}</Tag>
          ))}
          <Text type="secondary" style={{ marginLeft: 'auto' }}>
            先运行 python demo/target.py 启动演示靶场
          </Text>
        </div>
      </Card>

      {loading && (
        <Card className="glass" style={{ marginTop: 16 }}>
          <Spin tip="正在扫描…"><div style={{ height: 60 }} /></Spin>
        </Card>
      )}

      {result?.error && (
        <Alert style={{ marginTop: 16 }} type="error" showIcon
          message="扫描失败" description={result.error} />
      )}

      {result && !result.error && (
        <>
          <Row gutter={16} style={{ marginTop: 16 }}>
            <Col xs={12} md={6}><Card className="glass stat"><Statistic title="问题总数" value={result.count} /></Card></Col>
            <Col xs={12} md={6}><Card className="glass stat"><Statistic title="高危 / 严重" value={(counts.high ?? 0) + (counts.critical ?? 0)} valueStyle={{ color: '#ff7a45' }} /></Card></Col>
            <Col xs={12} md={6}><Card className="glass stat"><Statistic title="中危" value={counts.medium} valueStyle={{ color: '#faad14' }} /></Card></Col>
            <Col xs={12} md={6}><Card className="glass stat"><Statistic title="耗时" value={result.duration_ms} suffix="ms" /></Card></Col>
          </Row>

          <Card className="glass" style={{ marginTop: 16 }} title="目标信息"
            extra={<Button onClick={makeReport}>生成报告</Button>}>
            <Descriptions column={{ xs: 1, md: 3 }} size="small">
              <Descriptions.Item label="目标">{result.info.final_url ?? result.target}</Descriptions.Item>
              <Descriptions.Item label="状态码">{result.info.status ?? '-'}</Descriptions.Item>
              <Descriptions.Item label="Server">{result.info.server || '-'}</Descriptions.Item>
              <Descriptions.Item label="标题" span={3}>{result.info.title || '-'}</Descriptions.Item>
              <Descriptions.Item label="扫描时间" span={3}>{result.scan_time}</Descriptions.Item>
            </Descriptions>
          </Card>

          <Card className="glass" style={{ marginTop: 16 }} title={`漏洞列表（${rows.length}）`}
            extra={
              <Segmented value={filter} onChange={(v) => setFilter(v as string)}
                options={[
                  { label: '全部', value: 'all' },
                  { label: `严重 ${counts.critical}`, value: 'critical' },
                  { label: `高危 ${counts.high}`, value: 'high' },
                  { label: `中危 ${counts.medium}`, value: 'medium' },
                  { label: `低危 ${counts.low}`, value: 'low' },
                  { label: `信息 ${counts.info}`, value: 'info' },
                ]} />
            }>
            {rows.length === 0 ? <Empty description="没有该等级的条目" /> : (
              <Table rowKey={(r, i) => `${r.name}-${i}`} dataSource={rows}
                columns={columns as any} pagination={false} size="middle" scroll={{ x: 1100 }} />
            )}
          </Card>
        </>
      )}

      <Modal open={open} onCancel={() => setOpen(false)} width={860}
        title="Markdown 报告预览"
        footer={[
          <Button key="c" onClick={() => { navigator.clipboard.writeText(report?.markdown ?? ''); message.success('已复制') }}>复制</Button>,
          <Button key="d" type="primary" onClick={download}>下载 .md</Button>,
        ]}>
        <pre className="report-pre">{report?.markdown}</pre>
      </Modal>

      <footer className="foot">Pi-Sentinel v1.0 · 仅用于已获授权目标的安全测试</footer>
    </div>
  )
}
