---
name: webhook-bridge
description: |
  HookFlow - Webhook 智能路由桥接器。接收任何 Webhook，智能转发到 Telegram、Discord、Slack、钉钉、企业微信等多个渠道。
  支持路由规则、消息模板、签名验证、速率限制。可本地运行或一键部署到 Vercel/Railway/Docker。
compatibility: Python 3.8+, FastAPI
metadata:
  author: Any x
  version: "1.0.0"
  clawdbot:
    emoji: 🔗
    homepage: "https://github.com/xay2116371-ctrl/hookflow"
    requires:
      env:
        - TELEGRAM_BOT_TOKEN (optional)
        - DISCORD_WEBHOOK_URL (optional)
        - SLACK_WEBHOOK_URL (optional)
        - DINGTALK_WEBHOOK_URL (optional)
        - WECHAT_WORK_WEBHOOK_URL (optional)
---

# HookFlow - Webhook 智能路由桥接器

接收任何 Webhook，智能转发到多个通知渠道。

## 快速开始

### 1. 安装依赖

```bash
cd ~/.openclaw/workspace/skills/webhook-bridge
pip install -r requirements.txt
```

### 2. 配置渠道

```bash
cp .env.example .env
# 编辑 .env 填入你的 bot token / webhook url
```

### 3. 启动服务

```bash
python src/main.py
```

访问 http://localhost:8000

## 使用示例

### 基础用法

```bash
# 发送到所有已配置的渠道
curl -X POST http://localhost:8000/hook \
  -H "Content-Type: application/json" \
  -d '{"event": "test", "message": "Hello HookFlow!"}'

# 发送到指定渠道
curl -X POST http://localhost:8000/hook/telegram,discord \
  -H "Content-Type: application/json" \
  -d '{"message": "双渠道通知"}'
```

### 智能路由

创建 `routes.json` 定义路由规则：

```json
{
  "routes": [
    {
      "name": "紧急告警",
      "condition": {"field": "severity", "operator": "equals", "value": "critical"},
      "targets": ["telegram", "discord", "dingtalk"],
      "template": "🚨 {{message}}"
    },
    {
      "name": "默认",
      "condition": {"field": "*", "operator": "match_all"},
      "targets": ["discord"],
      "template": "📬 {{event}}: {{message}}"
    }
  ]
}
```

### GitHub Webhook

```bash
# 在 GitHub 仓库设置 Webhook:
# Payload URL: http://your-server:8000/hook/github
# Secret: your_secret (可选，用于签名验证)
```

### Stripe Webhook

```bash
# 在 Stripe Dashboard 添加 endpoint:
# URL: http://your-server:8000/hook/stripe
```

## API 端点

| 端点 | 方法 | 描述 |
|------|------|------|
| `/hook` | POST | 接收 Webhook，智能路由 |
| `/hook/{channels}` | POST | 发送到指定渠道 |
| `/hook/github` | POST | GitHub Webhook (带签名验证) |
| `/hook/stripe` | POST | Stripe Webhook (带签名验证) |
| `/health` | GET | 健康检查 |
| `/stats` | GET | 统计信息 |
| `/logs` | GET | 请求日志 |

## 部署

### Docker

```bash
docker build -t hookflow .
docker run -p 8000:8000 --env-file .env hookflow
```

### Vercel

```bash
vercel deploy
```

### Railway

一键部署：https://railway.app/new/template/hookflow

## 支持渠道

- ✅ Telegram
- ✅ Discord
- ✅ Slack
- ✅ 钉钉
- ✅ 企业微信
- ✅ 自定义 Webhook

## 功能特性

- 🎯 多路转发
- 🔀 智能路由
- 📝 消息模板
- 🔐 签名验证
- 📊 请求日志
- ⏱️ 速率限制
- 🔄 自动重试

## 相关链接

- [GitHub](https://github.com/xay2116371-ctrl/hookflow)
- [完整文档](README.md)
