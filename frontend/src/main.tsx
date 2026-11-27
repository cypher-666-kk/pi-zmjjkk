import React from 'react'
import ReactDOM from 'react-dom/client'
import { ConfigProvider, theme } from 'antd'
import zhCN from 'antd/locale/zh_CN'
import App from './App'
import './styles.css'

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <ConfigProvider
      locale={zhCN}
      theme={{
        algorithm: theme.darkAlgorithm,
        token: {
          colorPrimary: '#4f8cff',
          borderRadius: 12,
          colorBgContainer: 'rgba(18, 26, 46, 0.72)',
          colorBorder: 'rgba(120, 160, 255, 0.18)',
        },
      }}
    >
      <App />
    </ConfigProvider>
  </React.StrictMode>,
)
