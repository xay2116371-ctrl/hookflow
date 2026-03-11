# HookFlow

**Webhook 智能路由桥接器** —— 接收任何 Webhook，智能转发到多个渠道。

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![Deploy](https://img.shields.io/badge/deploy-docker-blue)](https://www.docker.com/)

---

## 🚀 一句话介绍

HookFlow 是一个轻量级 Webhook 路由服务，帮你把 GitHub、Stripe、Stripe、Grafana 等任何服务的 webhook 通知，智能转发到 Telegram、Discord、Slack、钉钉、企业微信等多个渠道。

**无需服务器**，本地运行或一键部署到 Vercel/Railway/Render。

---

## ✨ 功能亮点

| 功能 | 描述 |
|------|------|
| 🎯 **多路转发** | 一个 webhook 同时发送到多个渠道 |
| 🔀 **智能路由** | 根据事件类型/内容自动选择目标渠道 |
| 📝 **消息模板** | 自定义每个渠道的消息格式 |
| 🔐 **签名验证** | 支持 GitHub/Stripe 等签名验证 |
| 📊 **请求日志** | 完整的 webhook 接收/转发日志 |
| ⏱️ **延迟发送** | 支持延迟/定时发送 |
| 🔄 **重试机制** | 发送失败自动重试 |
| 🛡️ **速率限制** | 防止被目标 API 限流 |

---

## 📦 技术栈

- **Runtime:** Python 3.8+ / FastAPI
- **Deployment:** Docker / Vercel / Railway / 本地
- **Storage:** SQLite (可选) / 内存
- **Integrations:** Telegram, Discord, Slack, 钉钉，企业微信，Webhook

---

## 🚀 快速开始

### 方式一：本地运行

```bash
# 克隆项目
git clone https://github.com/xay2116371-ctrl/hookflow.git
cd hookflow

# 安装依赖
pip install -r requirements.txt

# 配置环境变量
cp .env.example .env
# 编辑 .env 填入你的 bot token

# 启动服务
python src/main.py

# 访问 http://localhost:8000
```

### 方式二：Docker

```bash
docker run -d \
  -p 8000:8000 \
  -e TELEGRAM_BOT_TOKEN=your_token \
  -e DISCORD_WEBHOOK_URL=your_webhook \
  --name hookflow \
  xay2116371-ctrl/hookflow:latest
```

### 方式三：Vercel 一键部署

[![Deploy with Vercel](https://vercel.com/button)](https://vercel.com/new/clone?repository-url=https://github.com/xay2116371-ctrl/hookflow)

---

## 📖 使用指南

### 1. 配置渠道

在 `.env` 或环境变量中配置：

```bash
# Telegram
TELEGRAM_BOT_TOKEN=123456:ABC-DEF1234ghIkl-zyx57W2v1u123ew11
TELEGRAM_CHAT_ID=-1001234567890

# Discord
DISCORD_WEBHOOK_URL=https://discord.com/api/webhooks/xxx/xxx

# Slack
SLACK_WEBHOOK_URL=https://hooks.slack.com/services/xxx/xxx/xxx

# 钉钉
DINGTALK_WEBHOOK_URL=https://oapi.dingtalk.com/robot/send?access_token=xxx
DINGTALK_SECRET=xxx

# 企业微信
WECHAT_WORK_WEBHOOK_URL=https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=xxx
```

### 2. 发送 Webhook

**基础用法 - 转发到所有渠道：**

```bash
curl -X POST http://localhost:8000/hook \
  -H "Content-Type: application/json" \
  -d '{"event": "deploy.success", "message": "部署成功！"}'
```

**指定渠道：**

```bash
# 只发送到 Telegram
curl -X POST http://localhost:8000/hook/telegram \
  -H "Content-Type: application/json" \
  -d '{"message": "Telegram 专属通知"}'

# 发送到多个渠道
curl -X POST http://localhost:8000/hook/telegram,discord \
  -H "Content-Type: application/json" \
  -d '{"message": "双渠道通知"}'
```

**带路由规则：**

```bash
# 根据事件类型自动路由
curl -X POST http://localhost:8000/hook \
  -H "Content-Type: application/json" \
  -H "X-Event-Type: alert.critical" \
  -d '{"severity": "critical", "message": "服务器 CPU 95%!"}'
```

### 3. 路由配置

创建 `routes.json` 定义智能路由规则：

```json
{
  "routes": [
    {
      "name": "紧急告警",
      "condition": {
        "field": "severity",
        "operator": "equals",
        "value": "critical"
      },
      "targets": ["telegram", "discord", "dingtalk"],
      "template": "🚨 紧急告警：{{message}}"
    },
    {
      "name": "部署通知",
      "condition": {
        "field": "event",
        "operator": "starts_with",
        "value": "deploy"
      },
      "targets": ["slack"],
      "template": "🚀 {{event}}: {{message}}"
    },
    {
      "name": "默认路由",
      "condition": {
        "field": "*",
        "operator": "match_all"
      },
      "targets": ["discord"],
      "template": "📬 {{event}}: {{message}}"
    }
  ]
}
```

---

## 🔌 集成示例

### GitHub Webhooks

```bash
# 在 GitHub 仓库设置中添加 webhook:
# Payload URL: https://your-domain.com/hook/github
# Content type: application/json
# Secret: your_secret

# HookFlow 会自动验证签名并转发
```

### Stripe Webhooks

```bash
# 在 Stripe Dashboard 添加 endpoint:
# URL: https://your-domain.com/hook/stripe
# Events: payment_intent.succeeded, charge.failed, etc.
```

### Grafana Alerts

```bash
# 在 Grafana Alerting 中添加 contact point:
# URL: https://your-domain.com/hook/grafana
# Method: POST
```

### 自定义脚本

```python
# Python
import requests

requests.post('http://localhost:8000/hook', json={
    'event': 'user.signup',
    'user_id': 12345,
    'email': 'user@example.com'
})
```

```javascript
// Node.js
fetch('http://localhost:8000/hook', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({ event: 'order.completed', order_id: 'ORD-123' })
});
```

```bash
# Bash / CI/CD
curl -X POST http://localhost:8000/hook \
  -d '{"event": "ci.success", "branch": "main"}'
```

---

## 📊 API 参考

### Endpoints

| Method | Endpoint | 描述 |
|--------|----------|------|
| POST | `/hook` | 转发到所有渠道 |
| POST | `/hook/{channels}` | 转发到指定渠道 (逗号分隔) |
| POST | `/hook/github` | GitHub webhook (带签名验证) |
| POST | `/hook/stripe` | Stripe webhook (带签名验证) |
| GET | `/health` | 健康检查 |
| GET | `/logs` | 查看请求日志 |
| GET | `/stats` | 统计信息 |

### 请求头

| Header | 描述 |
|--------|------|
| `X-Event-Type` | 事件类型 (用于路由) |
| `X-Target-Channels` | 目标渠道 (覆盖 URL) |
| `X-GitHub-Signature` | GitHub 签名 |
| `X-GitHub-Signature-256` | GitHub SHA256 签名 |
| `Stripe-Signature` | Stripe 签名 |

---

## 🔧 高级配置

### 环境变量

| 变量 | 必填 | 描述 |
|------|------|------|
| `TELEGRAM_BOT_TOKEN` | 否 | Telegram Bot Token |
| `TELEGRAM_CHAT_ID` | 否 | Telegram Chat ID |
| `DISCORD_WEBHOOK_URL` | 否 | Discord Webhook URL |
| `SLACK_WEBHOOK_URL` | 否 | Slack Webhook URL |
| `DINGTALK_WEBHOOK_URL` | 否 | 钉钉 Webhook URL |
| `DINGTALK_SECRET` | 否 | 钉钉签名密钥 |
| `WECHAT_WORK_WEBHOOK_URL` | 否 | 企业微信 Webhook URL |
| `PORT` | 否 | 服务端口 (默认 8000) |
| `LOG_LEVEL` | 否 | 日志级别 (默认 INFO) |
| `ENABLE_STATS` | 否 | 启用统计 (默认 true) |
| `RATE_LIMIT_PER_MIN` | 否 | 每分钟请求限制 (默认 60) |

### 消息模板变量

| 变量 | 描述 |
|------|------|
| `{{event}}` | 事件类型 |
| `{{message}}` | 消息内容 |
| `{{timestamp}}` | 时间戳 |
| `{{payload}}` | 完整 JSON (格式化) |
| `{{field.xxx}}` | 自定义字段 |

---

## 🛡️ 安全

### Webhook 签名验证

**GitHub:**
```bash
# HookFlow 自动验证 X-GitHub-Signature-256
# 确保在 GitHub 设置相同的 secret
```

**Stripe:**
```bash
# HookFlow 自动验证 Stripe-Signature
# 需要设置 STRIPE_WEBHOOK_SECRET 环境变量
```

### 速率限制

默认每分钟 60 请求，可通过 `RATE_LIMIT_PER_MIN` 调整。

### IP 白名单

```bash
# 设置 ALLOWED_IPS 限制来源 IP
ALLOWED_IPS=1.2.3.4,5.6.7.8
```

---

## 📈 监控

### 健康检查

```bash
curl http://localhost:8000/health
# {"status": "healthy", "uptime": 3600}
```

### 统计信息

```bash
curl http://localhost:8000/stats
# {"total_requests": 1000, "successful": 980, "failed": 20}
```

### 日志

```bash
curl http://localhost:8000/logs?limit=50
```

---

## 🧪 测试

```bash
# 运行测试
pytest tests/

# 测试特定渠道
pytest tests/test_telegram.py
pytest tests/test_discord.py

# 测试路由
pytest tests/test_routing.py
```

---

## 🤝 贡献

欢迎提交 Issue 和 Pull Request！

```bash
# Fork 项目
git fork https://github.com/xay2116371-ctrl/hookflow

# 创建分支
git checkout -b feature/your-feature

# 提交
git commit -m "feat: add your feature"

# 推送
git push origin feature/your-feature
```

---

## 📄 许可证

MIT License

---

## 🔗 相关链接

- [GitHub](https://github.com/xay2116371-ctrl/hookflow)
- [问题反馈](https://github.com/xay2116371-ctrl/hookflow/issues)
- [部署教程](https://github.com/xay2116371-ctrl/hookflow/wiki/Deployment)

---

**Made with ❤️ by Any x**
