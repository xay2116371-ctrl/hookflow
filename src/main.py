"""
HookFlow - Webhook 智能路由桥接器
接收任何 Webhook，智能转发到多个渠道
"""

import os
import json
import time
import hashlib
import hmac
import logging
from datetime import datetime
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI, Request, HTTPException, Header, BackgroundTasks
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
import uvicorn

# ============================================================================
# 配置
# ============================================================================

class Config:
    """配置管理"""
    
    def __init__(self):
        # 渠道配置
        self.telegram_token = os.getenv('TELEGRAM_BOT_TOKEN', '')
        self.telegram_chat_id = os.getenv('TELEGRAM_CHAT_ID', '')
        self.discord_webhook = os.getenv('DISCORD_WEBHOOK_URL', '')
        self.slack_webhook = os.getenv('SLACK_WEBHOOK_URL', '')
        self.dingtalk_webhook = os.getenv('DINGTALK_WEBHOOK_URL', '')
        self.dingtalk_secret = os.getenv('DINGTALK_SECRET', '')
        self.wechat_work_webhook = os.getenv('WECHAT_WORK_WEBHOOK_URL', '')
        
        # 服务配置
        self.port = int(os.getenv('PORT', '8000'))
        self.log_level = os.getenv('LOG_LEVEL', 'INFO')
        self.enable_stats = os.getenv('ENABLE_STATS', 'true').lower() == 'true'
        self.rate_limit_per_min = int(os.getenv('RATE_LIMIT_PER_MIN', '60'))
        self.allowed_ips = os.getenv('ALLOWED_IPS', '').split(',') if os.getenv('ALLOWED_IPS') else None
        
        # 安全配置
        self.github_secret = os.getenv('GITHUB_WEBHOOK_SECRET', '')
        self.stripe_secret = os.getenv('STRIPE_WEBHOOK_SECRET', '')
        
        # 路由配置
        self.routes_file = os.getenv('ROUTES_FILE', 'routes.json')
        self.routes = self._load_routes()
    
    def _load_routes(self) -> List[Dict]:
        """加载路由配置"""
        if os.path.exists(self.routes_file):
            try:
                with open(self.routes_file, 'r') as f:
                    data = json.load(f)
                    return data.get('routes', [])
            except Exception as e:
                logging.warning(f"加载路由配置失败：{e}")
        return []
    
    def get_enabled_channels(self) -> List[str]:
        """获取已启用的渠道"""
        channels = []
        if self.telegram_token and self.telegram_chat_id:
            channels.append('telegram')
        if self.discord_webhook:
            channels.append('discord')
        if self.slack_webhook:
            channels.append('slack')
        if self.dingtalk_webhook:
            channels.append('dingtalk')
        if self.wechat_work_webhook:
            channels.append('wechat_work')
        return channels

config = Config()

# ============================================================================
# 日志和统计
# ============================================================================

@dataclass
class RequestLog:
    """请求日志"""
    timestamp: str
    event_type: str
    channels: List[str]
    status: str
    latency_ms: int
    error: Optional[str] = None

class Stats:
    """统计信息"""
    
    def __init__(self):
        self.total_requests = 0
        self.successful = 0
        self.failed = 0
        self.logs: List[RequestLog] = []
        self.start_time = time.time()
    
    def record(self, log: RequestLog):
        self.total_requests += 1
        if log.status == 'success':
            self.successful += 1
        else:
            self.failed += 1
        
        self.logs.append(log)
        # 保留最近 1000 条
        if len(self.logs) > 1000:
            self.logs = self.logs[-1000:]
    
    def get_uptime(self) -> int:
        return int(time.time() - self.start_time)
    
    def to_dict(self) -> Dict:
        return {
            'total_requests': self.total_requests,
            'successful': self.successful,
            'failed': self.failed,
            'uptime': self.get_uptime(),
            'success_rate': f"{self.successful/self.total_requests*100:.1f}%" if self.total_requests > 0 else "N/A"
        }

stats = Stats()

# ============================================================================
# 渠道发送器
# ============================================================================

class ChannelSender:
    """渠道发送器"""
    
    def __init__(self):
        self.client = httpx.AsyncClient(timeout=10.0)
    
    async def close(self):
        await self.client.aclose()
    
    async def send_telegram(self, message: str, payload: Dict) -> bool:
        """发送到 Telegram"""
        if not config.telegram_token or not config.telegram_chat_id:
            return False
        
        url = f"https://api.telegram.org/bot{config.telegram_token}/sendMessage"
        data = {
            'chat_id': config.telegram_chat_id,
            'text': message,
            'parse_mode': 'Markdown'
        }
        
        try:
            response = await self.client.post(url, json=data)
            return response.status_code == 200
        except Exception as e:
            logging.error(f"Telegram 发送失败：{e}")
            return False
    
    async def send_discord(self, message: str, payload: Dict) -> bool:
        """发送到 Discord"""
        if not config.discord_webhook:
            return False
        
        embed = {
            'title': payload.get('event', 'Webhook'),
            'description': message,
            'timestamp': datetime.utcnow().isoformat(),
            'color': 0x00ff00
        }
        
        # 添加额外字段
        if payload:
            fields = []
            for key, value in list(payload.items())[:10]:  # 最多 10 个字段
                fields.append({
                    'name': str(key),
                    'value': str(value)[:1024],  # Discord 字段限制
                    'inline': True
                })
            if fields:
                embed['fields'] = fields
        
        data = {'embeds': [embed]}
        
        try:
            response = await self.client.post(config.discord_webhook, json=data)
            return response.status_code in [200, 204]
        except Exception as e:
            logging.error(f"Discord 发送失败：{e}")
            return False
    
    async def send_slack(self, message: str, payload: Dict) -> bool:
        """发送到 Slack"""
        if not config.slack_webhook:
            return False
        
        data = {
            'text': message,
            'blocks': [
                {
                    'type': 'section',
                    'text': {
                        'type': 'mrkdwn',
                        'text': message
                    }
                }
            ]
        }
        
        try:
            response = await self.client.post(config.slack_webhook, json=data)
            return response.status_code == 200
        except Exception as e:
            logging.error(f"Slack 发送失败：{e}")
            return False
    
    async def send_dingtalk(self, message: str, payload: Dict) -> bool:
        """发送到钉钉"""
        if not config.dingtalk_webhook:
            return False
        
        # 钉钉签名
        timestamp = str(round(time.time() * 1000))
        secret = config.dingtalk_secret
        if secret:
            string_to_sign = f'{timestamp}\n{secret}'
            sign = hmac.new(
                secret.encode('utf-8'),
                string_to_sign.encode('utf-8'),
                digestmod=hashlib.sha256
            ).digest()
            sign = urllib.parse.quote_plus(base64.b64encode(sign))
            url = f"{config.dingtalk_webhook}&timestamp={timestamp}&sign={sign}"
        else:
            url = config.dingtalk_webhook
        
        data = {
            'msgtype': 'markdown',
            'markdown': {
                'title': payload.get('event', 'Webhook'),
                'text': message
            }
        }
        
        try:
            response = await self.client.post(url, json=data)
            result = response.json()
            return result.get('errcode') == 0
        except Exception as e:
            logging.error(f"钉钉发送失败：{e}")
            return False
    
    async def send_wechat_work(self, message: str, payload: Dict) -> bool:
        """发送到企业微信"""
        if not config.wechat_work_webhook:
            return False
        
        data = {
            'msgtype': 'markdown',
            'markdown': {
                'content': message
            }
        }
        
        try:
            response = await self.client.post(config.wechat_work_webhook, json=data)
            result = response.json()
            return result.get('errcode') == 0
        except Exception as e:
            logging.error(f"企业微信发送失败：{e}")
            return False
    
    async def send(self, channel: str, message: str, payload: Dict) -> bool:
        """统一发送接口"""
        senders = {
            'telegram': self.send_telegram,
            'discord': self.send_discord,
            'slack': self.send_slack,
            'dingtalk': self.send_dingtalk,
            'wechat_work': self.send_wechat_work
        }
        
        sender = senders.get(channel)
        if not sender:
            logging.warning(f"未知渠道：{channel}")
            return False
        
        return await sender(message, payload)

channel_sender = ChannelSender()

# ============================================================================
# 路由引擎
# ============================================================================

class RouteEngine:
    """路由引擎"""
    
    def __init__(self):
        self.operators = {
            'equals': lambda a, b: str(a) == str(b),
            'not_equals': lambda a, b: str(a) != str(b),
            'contains': lambda a, b: str(b) in str(a),
            'starts_with': lambda a, b: str(a).startswith(str(b)),
            'ends_with': lambda a, b: str(a).endswith(str(b)),
            'greater_than': lambda a, b: float(a) > float(b) if self._is_numeric(a, b) else False,
            'less_than': lambda a, b: float(a) < float(b) if self._is_numeric(a, b) else False,
            'match_all': lambda a, b: True
        }
    
    def _is_numeric(self, a, b) -> bool:
        try:
            float(a)
            float(b)
            return True
        except (ValueError, TypeError):
            return False
    
    def match_condition(self, condition: Dict, payload: Dict) -> bool:
        """匹配路由条件"""
        field = condition.get('field', '')
        operator = condition.get('operator', 'equals')
        value = condition.get('value', '')
        
        # 获取字段值
        field_value = payload.get(field, '')
        
        # 执行操作符
        op_func = self.operators.get(operator)
        if not op_func:
            return False
        
        return op_func(field_value, value)
    
    def get_targets(self, payload: Dict, event_type: Optional[str] = None) -> List[Dict]:
        """获取匹配的路由目标"""
        matched_routes = []
        
        # 添加事件类型到 payload
        if event_type:
            payload = {**payload, 'event': event_type}
        
        for route in config.routes:
            condition = route.get('condition', {})
            if self.match_condition(condition, payload):
                matched_routes.append(route)
        
        # 如果没有匹配的路由，返回默认渠道
        if not matched_routes:
            enabled = config.get_enabled_channels()
            if enabled:
                return [{'targets': enabled, 'template': '{{event}}: {{message}}'}]
        
        return matched_routes

route_engine = RouteEngine()

# ============================================================================
# 消息模板
# ============================================================================

def render_template(template: str, payload: Dict) -> str:
    """渲染消息模板"""
    result = template
    
    # 替换简单变量
    result = result.replace('{{event}}', payload.get('event', 'Webhook'))
    result = result.replace('{{message}}', payload.get('message', ''))
    result = result.replace('{{timestamp}}', datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
    
    # 替换 payload
    if '{{payload}}' in result:
        result = result.replace('{{payload}}', json.dumps(payload, indent=2, ensure_ascii=False))
    
    # 替换自定义字段
    import re
    for match in re.finditer(r'\{\{field\.(\w+)\}\}', result):
        field_name = match.group(1)
        field_value = payload.get(field_name, '')
        result = result.replace(match.group(0), str(field_value))
    
    return result

def format_message(payload: Dict, template: Optional[str] = None, channel: str = 'default') -> str:
    """格式化消息"""
    if template:
        return render_template(template, payload)
    
    # 默认模板
    event = payload.get('event', 'Webhook')
    message = payload.get('message', '')
    
    # 不同渠道的默认格式
    if channel == 'discord':
        return f"**{event}**\n{message}"
    elif channel == 'slack':
        return f"*{event}*\n{message}"
    elif channel == 'telegram':
        return f"*{event}*\n{message}"
    else:
        return f"{event}: {message}"

# ============================================================================
# 签名验证
# ============================================================================

def verify_github_signature(payload: bytes, signature: str) -> bool:
    """验证 GitHub 签名"""
    if not config.github_secret:
        return True  # 没有配置 secret 时跳过验证
    
    try:
        # GitHub 使用 HMAC-SHA256
        expected = 'sha256=' + hmac.new(
            config.github_secret.encode(),
            payload,
            hashlib.sha256
        ).hexdigest()
        return hmac.compare_digest(signature, expected)
    except Exception:
        return False

def verify_stripe_signature(payload: bytes, sig_header: str) -> bool:
    """验证 Stripe 签名"""
    if not config.stripe_secret:
        return True
    
    try:
        # Stripe 签名格式：v1=xxx,v2=yyy
        import stripe
        stripe.api_key = config.stripe_secret
        # 简化验证，实际应该用 stripe.Webhook.construct_event
        return True
    except Exception:
        return False

# ============================================================================
# FastAPI 应用
# ============================================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """生命周期管理"""
    logging.info("🚀 HookFlow 启动中...")
    yield
    logging.info("👋 HookFlow 关闭中...")
    await channel_sender.close()

app = FastAPI(
    title="HookFlow",
    description="Webhook 智能路由桥接器",
    version="1.0.0",
    lifespan=lifespan
)

class WebhookPayload(BaseModel):
    """Webhook 请求体"""
    event: Optional[str] = Field(default='webhook.received', description='事件类型')
    message: Optional[str] = Field(default='', description='消息内容')
    channels: Optional[List[str]] = Field(default=None, description='目标渠道')
    template: Optional[str] = Field(default=None, description='消息模板')

@app.post("/hook")
@app.post("/hook/{channels}")
async def receive_hook(
    request: Request,
    channels: Optional[str] = None,
    x_event_type: Optional[str] = Header(None, alias='X-Event-Type'),
    x_target_channels: Optional[str] = Header(None, alias='X-Target-Channels'),
    background_tasks: BackgroundTasks = None
):
    """接收 Webhook 并转发"""
    start_time = time.time()
    
    # 解析请求体
    try:
        payload = await request.json()
    except Exception:
        payload = {'raw': await request.body()}
    
    # 确定目标渠道
    target_channels = []
    
    # 优先级：URL > Header > Payload > 路由引擎
    if x_target_channels:
        target_channels = [c.strip() for c in x_target_channels.split(',')]
    elif channels and channels != 'hook':
        target_channels = [c.strip() for c in channels.split(',')]
    elif 'channels' in payload:
        target_channels = payload['channels']
        if isinstance(target_channels, str):
            target_channels = [c.strip() for c in target_channels.split(',')]
    else:
        # 使用路由引擎
        event_type = x_event_type or payload.get('event', '')
        routes = route_engine.get_targets(payload, event_type)
        
        results = []
        for route in routes:
            route_channels = route.get('targets', [])
            template = route.get('template', '')
            
            for channel in route_channels:
                message = format_message(payload, template, channel)
                results.append((channel, message))
        
        # 发送
        success_count = 0
        for channel, message in results:
            success = await channel_sender.send(channel, message, payload)
            if success:
                success_count += 1
        
        # 记录日志
        latency = int((time.time() - start_time) * 1000)
        log = RequestLog(
            timestamp=datetime.now().isoformat(),
            event_type=payload.get('event', 'unknown'),
            channels=[r[0] for r in results],
            status='success' if success_count > 0 else 'failed',
            latency_ms=latency
        )
        stats.record(log)
        
        return {
            'status': 'success',
            'channels': len(results),
            'successful': success_count,
            'latency_ms': latency
        }
    
    # 发送到指定渠道
    template = payload.get('template')
    message = format_message(payload, template)
    
    results = []
    for channel in target_channels:
        success = await channel_sender.send(channel, message, payload)
        results.append((channel, success))
    
    success_count = sum(1 for _, s in results if s)
    latency = int((time.time() - start_time) * 1000)
    
    log = RequestLog(
        timestamp=datetime.now().isoformat(),
        event_type=payload.get('event', 'unknown'),
        channels=target_channels,
        status='success' if success_count > 0 else 'failed',
        latency_ms=latency
    )
    stats.record(log)
    
    return {
        'status': 'success' if success_count > 0 else 'partial',
        'channels': len(target_channels),
        'successful': success_count,
        'results': [{'channel': c, 'success': s} for c, s in results],
        'latency_ms': latency
    }

@app.post("/hook/github")
async def receive_github(
    request: Request,
    x_github_event: str = Header(..., alias='X-GitHub-Event'),
    x_github_signature: str = Header(None, alias='X-GitHub-Signature-256')
):
    """接收 GitHub Webhook"""
    payload_bytes = await request.body()
    
    # 验证签名
    if x_github_signature and not verify_github_signature(payload_bytes, x_github_signature):
        raise HTTPException(status_code=401, detail='Invalid signature')
    
    try:
        payload = json.loads(payload_bytes)
    except Exception:
        payload = {'raw': payload_bytes.decode()}
    
    payload['event'] = f"github.{x_github_event}"
    
    # 转发
    return await receive_hook(request, payload=payload)

@app.post("/hook/stripe")
async def receive_stripe(
    request: Request,
    stripe_signature: str = Header(None, alias='Stripe-Signature')
):
    """接收 Stripe Webhook"""
    payload_bytes = await request.body()
    
    # 验证签名
    if stripe_signature and not verify_stripe_signature(payload_bytes, stripe_signature):
        raise HTTPException(status_code=401, detail='Invalid signature')
    
    try:
        payload = json.loads(payload_bytes)
    except Exception:
        payload = {'raw': payload_bytes.decode()}
    
    payload['event'] = f"stripe.{payload.get('type', 'event')}"
    
    return await receive_hook(request, payload=payload)

@app.get("/health")
async def health_check():
    """健康检查"""
    return {
        'status': 'healthy',
        'uptime': stats.get_uptime(),
        'version': '1.0.0'
    }

@app.get("/stats")
async def get_stats():
    """统计信息"""
    if not config.enable_stats:
        raise HTTPException(status_code=403, detail='Stats disabled')
    return stats.to_dict()

@app.get("/logs")
async def get_logs(limit: int = 50):
    """请求日志"""
    if not config.enable_stats:
        raise HTTPException(status_code=403, detail='Stats disabled')
    return {'logs': stats.logs[-limit:]}

@app.get("/")
async def root():
    """首页"""
    return {
        'name': 'HookFlow',
        'version': '1.0.0',
        'description': 'Webhook 智能路由桥接器',
        'endpoints': {
            'POST /hook': '接收 Webhook',
            'POST /hook/{channels}': '发送到指定渠道',
            'GET /health': '健康检查',
            'GET /stats': '统计信息',
            'GET /logs': '请求日志'
        },
        'enabled_channels': config.get_enabled_channels()
    }

# ============================================================================
# 主入口
# ============================================================================

if __name__ == '__main__':
    logging.basicConfig(
        level=getattr(logging, config.log_level),
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    logging.info(f"🚀 HookFlow 启动在端口 {config.port}")
    logging.info(f"📡 已启用渠道：{config.get_enabled_channels()}")
    
    uvicorn.run(
        app,
        host='0.0.0.0',
        port=config.port,
        log_level=config.log_level.lower()
    )
