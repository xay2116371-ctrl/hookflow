#!/bin/bash
# HookFlow 推送脚本
# 如果自动推送失败，运行此脚本手动推送

set -e

echo "🚀 HookFlow 推送到 GitHub..."

cd "$(dirname "$0")"

# 检查远程仓库是否存在
echo "📡 检查仓库..."
if curl -s -o /dev/null -w "%{http_code}" -f https://github.com/xay2116371-ctrl/hookflow 2>/dev/null; then
    echo "✅ 仓库已存在"
else
    echo "⚠️ 仓库不存在，请先在浏览器创建："
    echo "   https://github.com/new"
    echo ""
    echo "   Repository name: hookflow"
    echo "   Description: 🔗 HookFlow - Webhook 智能路由桥接器"
    echo "   Public: ✓"
    echo ""
    read -p "创建完成后按回车继续..."
fi

# 推送
echo "📤 推送到 GitHub..."
git remote remove origin 2>/dev/null || true
git remote add origin https://github.com/xay2116371-ctrl/hookflow.git
git branch -M main
git push -u origin main

echo ""
echo "✅ 推送成功！"
echo "🔗 查看仓库：https://github.com/xay2116371-ctrl/hookflow"
