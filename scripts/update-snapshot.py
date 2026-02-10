#!/usr/bin/env python3
"""
仿生记忆系统 - Snapshot更新脚本
自动总结对话内容，生成/更新 .snapshot.md
"""

import json
import sys
import re
from datetime import datetime
from pathlib import Path

# 默认提示词模板
SUMMARY_PROMPT = """请分析以下对话记录，提取关键信息并生成记忆快照。

需要包含：
1. 当前活跃项目（名称 + 状态/进度）
2. 关键上下文（重要决定、事实、约定）
3. 待办提醒（未完成的任务）
4. 重要事实（用户偏好、系统限制等长期信息）
5. 文件索引（相关文件的路径，方便后续检索）

格式要求：
- 使用Markdown格式
- 简洁明了，500-1000 tokens
- 更新时间为当前时间

对话记录：
"""

def parse_session(session_data):
    """解析会话数据，提取关键对话"""
    messages = []
    for entry in session_data:
        if entry.get('role') in ['user', 'assistant']:
            content = entry.get('content', '')
            if content and len(content) > 5:  # 过滤太短的
                messages.append(f"{entry['role']}: {content[:500]}")  # 截断太长
    return '\n'.join(messages[-20:])  # 只取最近20条

def generate_snapshot(session_text):
    """生成snapshot内容（简单规则版，不依赖大模型）"""
    now = datetime.now().strftime('%Y-%m-%d %H:%M')
    
    # 提取项目关键词
    projects = []
    if '小说' in session_text or 'novel' in session_text.lower():
        projects.append('小说项目')
    if '视频' in session_text or '抖音' in session_text:
        projects.append('短视频创作')
    if 'AI' in session_text or '学习' in session_text:
        projects.append('AI学习')
    
    # 提取待办（简单匹配）
    todos = []
    todo_patterns = [
        r'待办[:：]\s*(.+)',
        r'TODO[:：]\s*(.+)',
        r'记住[:：]\s*(.+)',
    ]
    for pattern in todo_patterns:
        matches = re.findall(pattern, session_text, re.IGNORECASE)
        todos.extend(matches)
    
    # 生成内容
    snapshot = f"""# 记忆快照
更新时间: {now}

## 当前活跃项目
"""
    if projects:
        for p in projects:
            snapshot += f"- {p}\n"
    else:
        snapshot += "- 暂无明确活跃项目\n"
    
    snapshot += f"""
## 关键上下文
- 最近对话涉及: {', '.join(projects) if projects else '一般性对话'}
- 使用仿生记忆系统管理上下文

## 待办提醒
"""
    if todos:
        for t in todos:
            snapshot += f"- [ ] {t}\n"
    else:
        snapshot += "- [ ] 无明确待办\n"
    
    snapshot += """
## 重要事实
- 用户: 聪老大
- 系统: 使用仿生记忆三层轨道
- 注意: 避免长时间运行导致卡死

## 文件索引
- 记忆系统: workspace/skills/bio-memory/
- 日常日志: memory/daily/
- 活跃项目: memory/active/
"""
    return snapshot

def update_snapshot(session_file=None, output_file=None):
    """主函数：更新snapshot"""
    
    # 默认路径
    if output_file is None:
        output_file = Path.home() / '.openclaw' / 'workspace' / 'memory' / '.snapshot.md'
    else:
        output_file = Path(output_file)
    
    # 确保目录存在
    output_file.parent.mkdir(parents=True, exist_ok=True)
    
    # 读取会话数据
    session_text = ""
    if session_file and Path(session_file).exists():
        try:
            with open(session_file, 'r') as f:
                data = json.load(f)
                session_text = parse_session(data)
        except:
            pass
    
    # 生成snapshot
    snapshot = generate_snapshot(session_text)
    
    # 写入文件
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(snapshot)
    
    print(f"✅ Snapshot已更新: {output_file}")
    return output_file

def init_memory_system():
    """初始化记忆系统目录结构"""
    base = Path.home() / '.openclaw' / 'workspace' / 'memory'
    
    dirs = [
        base / 'active',
        base / 'people',
        base / 'archive',
        base / 'daily',
    ]
    
    for d in dirs:
        d.mkdir(parents=True, exist_ok=True)
    
    # 创建初始snapshot
    snapshot_file = base / '.snapshot.md'
    if not snapshot_file.exists():
        initial = f"""# 记忆快照
更新时间: {datetime.now().strftime('%Y-%m-%d %H:%M')}

## 当前活跃项目
- 初始化中...

## 关键上下文
- 仿生记忆系统刚初始化
- 等待第一次对话积累上下文

## 待办提醒
- [ ] 开始积累记忆

## 重要事实
- 用户: 聪老大
- 系统: 仿生记忆三层轨道

## 文件索引
- 记忆系统: workspace/skills/bio-memory/
"""
        with open(snapshot_file, 'w', encoding='utf-8') as f:
            f.write(initial)
    
    print(f"✅ 记忆系统已初始化于: {base}")
    print("目录结构:")
    for d in dirs:
        print(f"  - {d}")

if __name__ == '__main__':
    import argparse
    
    parser = argparse.ArgumentParser(description='仿生记忆系统 - Snapshot管理')
    parser.add_argument('--init', action='store_true', help='初始化记忆系统')
    parser.add_argument('--session-file', help='会话记录文件路径')
    parser.add_argument('--output', '-o', help='输出文件路径')
    
    args = parser.parse_args()
    
    if args.init:
        init_memory_system()
    else:
        update_snapshot(args.session_file, args.output)
