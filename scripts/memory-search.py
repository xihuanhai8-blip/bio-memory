#!/usr/bin/env python3
"""
仿生记忆系统 - 智能搜索脚本
根据关键词智能检索相关记忆文件
"""

import json
import sys
import re
from pathlib import Path
from difflib import SequenceMatcher

def similarity(a, b):
    """计算字符串相似度"""
    return SequenceMatcher(None, a.lower(), b.lower()).ratio()

def search_memory(query, memory_dir=None, top_k=3):
    """
    搜索记忆文件，返回最相关的结果
    
    简单实现：基于关键词匹配 + 文件路径匹配
    未来可以扩展为向量搜索
    """
    
    if memory_dir is None:
        memory_dir = Path.home() / '.openclaw' / 'workspace' / 'memory'
    else:
        memory_dir = Path(memory_dir)
    
    results = []
    
    # 搜索所有.md文件
    md_files = list(memory_dir.rglob('*.md'))
    
    # 过滤掉 .snapshot.md（它已经被单独处理）
    md_files = [f for f in md_files if f.name != '.snapshot.md']
    
    for file_path in md_files:
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # 计算相关分数
            score = 0
            
            # 1. 文件名匹配
            filename_score = similarity(query, file_path.stem)
            score += filename_score * 0.3
            
            # 2. 内容关键词匹配
            query_words = set(query.lower().split())
            content_words = set(content.lower().split())
            
            matches = query_words & content_words
            if matches:
                score += len(matches) / len(query_words) * 0.5
            
            # 3. 标题匹配（# 开头）
            headers = re.findall(r'^#+\s*(.+)$', content, re.MULTILINE)
            for header in headers:
                if any(word in header.lower() for word in query_words):
                    score += 0.2
            
            if score > 0.1:  # 阈值
                # 提取相关片段
                snippet = extract_snippet(content, query)
                
                results.append({
                    'file': str(file_path.relative_to(memory_dir)),
                    'score': score,
                    'snippet': snippet[:300]  # 限制长度
                })
                
        except Exception as e:
            continue
    
    # 排序并返回top_k
    results.sort(key=lambda x: x['score'], reverse=True)
    return results[:top_k]

def extract_snippet(content, query, context=100):
    """提取包含关键词的片段"""
    query_lower = query.lower()
    content_lower = content.lower()
    
    # 找第一个匹配位置
    pos = content_lower.find(query_lower)
    if pos == -1:
        # 尝试找任意一个词
        for word in query_lower.split():
            pos = content_lower.find(word)
            if pos != -1:
                break
    
    if pos == -1:
        return content[:200]  # 返回开头
    
    # 提取上下文
    start = max(0, pos - context)
    end = min(len(content), pos + len(query) + context)
    
    snippet = content[start:end]
    
    # 添加省略号
    if start > 0:
        snippet = '...' + snippet
    if end < len(content):
        snippet = snippet + '...'
    
    return snippet

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description='搜索记忆文件')
    parser.add_argument('query', help='搜索关键词')
    parser.add_argument('--memory-dir', help='记忆目录路径')
    parser.add_argument('-n', '--top-k', type=int, default=3, help='返回结果数量')
    parser.add_argument('--json', action='store_true', help='JSON格式输出')
    
    args = parser.parse_args()
    
    results = search_memory(args.query, args.memory_dir, args.top_k)
    
    if args.json:
        print(json.dumps(results, ensure_ascii=False, indent=2))
    else:
        print(f"🔍 搜索: '{args.query}'\n")
        if results:
            for i, r in enumerate(results, 1):
                print(f"{i}. {r['file']} (相关度: {r['score']:.2f})")
                print(f"   {r['snippet'][:200]}...")
                print()
        else:
            print("未找到相关记忆")

if __name__ == '__main__':
    main()
