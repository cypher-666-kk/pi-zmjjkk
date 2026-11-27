export type Finding = {
  name: string
  severity: 'critical' | 'high' | 'medium' | 'low' | 'info'
  description: string
  component: string
  remediation: string
}

export type ScanResult = {
  target: string
  scan_time: string
  duration_ms: number
  findings: Finding[]
  count: number
  info: {
    final_url?: string
    status?: number
    server?: string
    title?: string
    content_length?: number
  }
  error?: string
}

async function post<T>(url: string, body: unknown): Promise<T> {
  const resp = await fetch(url, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
  const data = await resp.json().catch(() => ({}))
  if (!resp.ok) throw new Error((data as any)?.detail ?? `请求失败 ${resp.status}`)
  return data as T
}

export const scanTarget = (target: string) => post<ScanResult>('/api/scan', { target })

export const generateReport = (data: ScanResult) =>
  post<{ path: string; markdown: string }>('/api/report', { data })
