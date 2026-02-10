#!/bin/bash
# Bio-Memory Pro 发布脚本

echo "🚀 发布 Bio-Memory Pro 到 GitHub"
echo "================================"

# 检查 git 状态
cd ~/.openclaw/workspace/skills/bio-memory

echo "📋 当前状态:"
git status --short

echo ""
echo "🔗 添加远程仓库:"
git remote add origin https://github.com/elvis_liu/bio-memory.git 2>/dev/null || echo "远程仓库已存在"

echo ""
echo "📤 推送到 GitHub:"
git push -u origin master

echo ""
echo "✅ 发布完成！"
echo "仓库地址: https://github.com/elvis_liu/bio-memory"
