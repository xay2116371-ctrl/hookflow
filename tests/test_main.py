"""
HookFlow 测试用例
"""

import pytest
import json
from httpx import AsyncClient

# 测试客户端
@pytest.fixture
async def client():
    from src.main import app
    async with AsyncClient(app=app, base_url='http://test') as ac:
        yield ac

class TestHealth:
    """健康检查测试"""
    
    @pytest.mark.asyncio
    async def test_health(self, client):
        response = await client.get('/health')
        assert response.status_code == 200
        data = response.json()
        assert data['status'] == 'healthy'
        assert 'uptime' in data

class TestRoot:
    """首页测试"""
    
    @pytest.mark.asyncio
    async def test_root(self, client):
        response = await client.get('/')
        assert response.status_code == 200
        data = response.json()
        assert data['name'] == 'HookFlow'
        assert 'endpoints' in data

class TestWebhook:
    """Webhook 接收测试"""
    
    @pytest.mark.asyncio
    async def test_receive_hook(self, client):
        payload = {
            'event': 'test.event',
            'message': 'Test message'
        }
        response = await client.post('/hook', json=payload)
        assert response.status_code == 200
        data = response.json()
        assert 'status' in data
    
    @pytest.mark.asyncio
    async def test_receive_hook_with_channels(self, client):
        payload = {
            'event': 'test.event',
            'message': 'Test message',
            'channels': ['telegram', 'discord']
        }
        response = await client.post('/hook', json=payload)
        assert response.status_code == 200
    
    @pytest.mark.asyncio
    async def test_receive_hook_url_channels(self, client):
        payload = {
            'event': 'test.event',
            'message': 'Test message'
        }
        response = await client.post('/hook/telegram,discord', json=payload)
        assert response.status_code == 200

class TestRouting:
    """路由引擎测试"""
    
    def test_match_equals(self):
        from src.main import route_engine
        
        condition = {'field': 'severity', 'operator': 'equals', 'value': 'critical'}
        payload = {'severity': 'critical'}
        assert route_engine.match_condition(condition, payload) == True
        
        payload = {'severity': 'warning'}
        assert route_engine.match_condition(condition, payload) == False
    
    def test_match_contains(self):
        from src.main import route_engine
        
        condition = {'field': 'message', 'operator': 'contains', 'value': 'error'}
        payload = {'message': 'This is an error message'}
        assert route_engine.match_condition(condition, payload) == True
    
    def test_match_starts_with(self):
        from src.main import route_engine
        
        condition = {'field': 'event', 'operator': 'starts_with', 'value': 'deploy'}
        payload = {'event': 'deploy.success'}
        assert route_engine.match_condition(condition, payload) == True
        
        payload = {'event': 'test.deploy'}
        assert route_engine.match_condition(condition, payload) == False
    
    def test_match_all(self):
        from src.main import route_engine
        
        condition = {'field': '*', 'operator': 'match_all'}
        payload = {'anything': 'value'}
        assert route_engine.match_condition(condition, payload) == True

class TestTemplate:
    """模板渲染测试"""
    
    def test_render_simple(self):
        from src.main import render_template
        
        template = '{{event}}: {{message}}'
        payload = {'event': 'test', 'message': 'hello'}
        result = render_template(template, payload)
        assert result == 'test: hello'
    
    def test_render_field(self):
        from src.main import render_template
        
        template = 'User {{field.username}} logged in'
        payload = {'username': 'john'}
        result = render_template(template, payload)
        assert 'john' in result
    
    def test_render_payload(self):
        from src.main import render_template
        
        template = '{{payload}}'
        payload = {'key': 'value'}
        result = render_template(template, payload)
        assert 'key' in result
        assert 'value' in result

class TestSignature:
    """签名验证测试"""
    
    def test_github_signature(self):
        from src.main import verify_github_signature
        import hmac
        import hashlib
        
        secret = 'test_secret'
        payload = b'{"test": "data"}'
        
        # 生成正确的签名
        expected = 'sha256=' + hmac.new(
            secret.encode(),
            payload,
            hashlib.sha256
        ).hexdigest()
        
        # 临时设置 secret
        from src.main import config
        original = config.github_secret
        config.github_secret = secret
        
        assert verify_github_signature(payload, expected) == True
        assert verify_github_signature(payload, 'sha256=wrong') == False
        
        # 恢复
        config.github_secret = original

if __name__ == '__main__':
    pytest.main([__file__, '-v'])
