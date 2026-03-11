# HookFlow 使用示例

## 1. GitHub 部署通知

```bash
#!/bin/bash
# deploy-notify.sh

# 部署成功后发送通知
curl -X POST http://localhost:8000/hook \
  -H "Content-Type: application/json" \
  -d "{
    \"event\": \"deploy.success\",
    \"message\": \"生产环境部署完成\",
    \"repository\": \"my-app\",
    \"branch\": \"main\",
    \"commit\": \"$(git rev-parse --short HEAD)\"
  }"
```

## 2. 服务器监控告警

```python
# monitor-alert.py
import requests
import psutil

def check_and_alert():
    cpu = psutil.cpu_percent()
    memory = psutil.virtual_memory().percent
    
    if cpu > 90:
        requests.post('http://localhost:8000/hook', json={
            'event': 'alert.cpu',
            'severity': 'critical',
            'message': f'CPU 使用率过高：{cpu}%',
        })
    
    if memory > 90:
        requests.post('http://localhost:8000/hook', json={
            'event': 'alert.memory',
            'severity': 'critical',
            'message': f'内存使用率过高：{memory}%',
        })

check_and_alert()
```

## 3. Stripe 支付通知

```javascript
// payment-notify.js
const fetch = require('node-fetch');

async function notifyPaymentSuccess(paymentIntent) {
  await fetch('http://localhost:8000/hook', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      event: 'stripe.payment_intent.succeeded',
      message: '收到新付款',
      amount: paymentIntent.amount,
      currency: paymentIntent.currency,
      customer: paymentIntent.customer_email
    })
  });
}
```

## 4. CI/CD 集成

```yaml
# .github/workflows/notify.yml
name: Notify

on:
  push:
    branches: [main]

jobs:
  notify:
    runs-on: ubuntu-latest
    steps:
      - name: Send notification
        run: |
          curl -X POST ${{ secrets.HOOKFLOW_URL }}/hook \
            -H "Content-Type: application/json" \
            -d "{
              \"event\": \"github.push\",
              \"repository\": \"${{ github.repository }}\",
              \"ref\": \"${{ github.ref }}\",
              \"committer\": \"${{ github.actor }}\"
            }"
```

## 5. 定时任务通知

```python
# cron-notify.py
import requests
from datetime import datetime

def daily_report():
    """发送每日报告"""
    requests.post('http://localhost:8000/hook', json={
        'event': 'report.daily',
        'message': f'每日报告 - {datetime.now().strftime("%Y-%m-%d")}',
        'stats': {
            'users': 100,
            'orders': 50,
            'revenue': 1000
        }
    })

if __name__ == '__main__':
    daily_report()
```

## 6. 表单提交通知

```python
# form-notify.py (Flask 示例)
from flask import Flask, request
import requests

app = Flask(__name__)

@app.route('/contact', methods=['POST'])
def contact_form():
    data = request.form
    
    # 发送到 HookFlow
    requests.post('http://localhost:8000/hook/telegram', json={
        'event': 'form.contact',
        'message': f'新联系表单提交',
        'name': data.get('name'),
        'email': data.get('email'),
        'message': data.get('message')
    })
    
    return "提交成功！"
```

## 7. 多环境部署

```bash
#!/bin/bash
# multi-env-notify.sh

ENV=$1  # staging, production

if [ "$ENV" = "production" ]; then
    # 生产环境发送到所有渠道
    curl -X POST http://localhost:8000/hook \
      -d "{\"event\": \"deploy.$ENV\", \"severity\": \"critical\", \"message\": \"生产部署完成\"}"
else
    # 其他环境只发送到 Discord
    curl -X POST http://localhost:8000/hook/discord \
      -d "{\"event\": \"deploy.$ENV\", \"message\": \"测试环境部署完成\"}"
fi
```

## 8. 错误追踪集成

```python
# error-tracking.py
import requests
import traceback

def notify_error(error: Exception, context: dict = None):
    """发送错误通知"""
    requests.post('http://localhost:8000/hook', json={
        'event': 'error.exception',
        'severity': 'critical',
        'message': f'{type(error).__name__}: {str(error)}',
        'traceback': traceback.format_exc(),
        'context': context or {}
    })

# 使用示例
try:
    # 你的代码
    pass
except Exception as e:
    notify_error(e, {'user_id': 123, 'action': 'checkout'})
    raise
```

---

更多示例请参考 [README.md](../README.md)
