#!/usr/bin/env python3
"""
Bio-Memory Pro - 智能 Snapshot 引擎 v2.1
修复重复记录问题，增加智能去重
"""

import json
import re
import os
import hashlib
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Tuple, Optional, Set

class SmartSnapshotEngine:
    """智能 Snapshot 引擎 - 自动检测和更新记忆（带智能去重）"""
    
    def __init__(self, memory_dir: str = None):
        if memory_dir is None:
            self.memory_dir = Path.home() / '.openclaw' / 'workspace' / 'memory'
        else:
            self.memory_dir = Path(memory_dir)
        
        self.snapshot_file = self.memory_dir / '.snapshot.md'
        self.daily_dir = self.memory_dir / 'daily'
        
        # 确保目录存在
        self.memory_dir.mkdir(parents=True, exist_ok=True)
        self.daily_dir.mkdir(parents=True, exist_ok=True)
        
        # 初始化 snapshot
        if not self.snapshot_file.exists():
            self._init_snapshot()
    
    def _init_snapshot(self):
        """初始化干净的 snapshot"""
        snapshot = self._create_default_snapshot()
        self.save_snapshot(snapshot)
    
    def _create_default_snapshot(self) -> Dict:
        """创建默认 snapshot"""
        return {
            'updated_at': datetime.now().isoformat(),
            'version': '2.1',
            'active_projects': [],
            'key_context': [],
            'todos': [],
            'important_facts': [
                {'content': '用户: 聪老大', 'added_at': datetime.now().isoformat(), 'hash': self._hash('用户: 聪老大')},
            ],
            'file_index': {},
        }
    
    def _hash(self, text: str) -> str:
        """生成内容的唯一哈希，用于去重"""
        return hashlib.md5(text.lower().strip().encode()).hexdigest()[:12]
    
    # ========== 智能检测规则（v2.1 改进版）==========
    
    def detect_new_project(self, text: str) -> Optional[Dict]:
        """检测新项目启动（改进版）"""
        patterns = [
            (r'我要开始(.+?)(?:了|吧)?[。！]?$', '开始'),
            (r'准备(?:做|写|弄|搞)(.+?)[。！]?', '准备'),
            (r'启动(.+?)项目', '启动'),
            (r'开个新(.+?)(?:吧)?[。！]?', '创建'),
            (r'写个(.+?)(?:小说|文章|脚本|故事)', '写作'),
            (r'做(.+?)(?:项目|东西|任务)', '制作'),
            (r'想学(.+?)(?:技术|语言|框架)?', '学习'),
        ]
        
        for pattern, action_type in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                project_name = match.group(1).strip()
                # 清理常见词汇
                project_name = re.sub(r'^(一个|一下|这个|那个|些|点)', '', project_name)
                project_name = re.sub(r'^(个|些)$', '', project_name)
                
                if len(project_name) > 1 and not project_name.startswith('('):
                    return {
                        'type': 'new_project',
                        'name': project_name,
                        'action_type': action_type,
                        'hash': self._hash(project_name),
                        'timestamp': datetime.now().isoformat()
                    }
        return None
    
    def detect_todo(self, text: str) -> Optional[Dict]:
        """检测待办事项（改进版 - 更好去重）"""
        # 提取核心内容（去掉"记得"、"别忘了"等前缀）
        core_content = text
        prefixes = ['记得', '别忘了', '记得要', '记得帮我', 'todo:', '待办:', 'TODO:', '待办：', 'TODO：']
        for prefix in prefixes:
            if text.lower().startswith(prefix.lower()):
                core_content = text[len(prefix):].strip()
                break
        
        # 检查是否包含时间词
        time_words = ['明天', '后天', '下周', '周末', '周一', '周二', '周三', '周四', '周五', '今天', '今晚', '月底', '月初']
        has_time = any(w in text for w in time_words)
        
        # 检查是否包含动作词
        action_words = ['交', '发', '写', '做', '准备', '完成', '提交', '处理', '开会', '提醒']
        has_action = any(w in text for w in action_words)
        
        # 如果包含时间或动作，且内容有意义
        if (has_time or has_action) and len(core_content) > 3:
            # 清理内容
            clean_content = re.sub(r'^[：:\s]+', '', core_content)
            clean_content = re.sub(r'[。！]$', '', clean_content)
            
            return {
                'type': 'todo',
                'content': clean_content[:100],
                'raw_text': text,
                'hash': self._hash(clean_content),
                'timestamp': datetime.now().isoformat(),
                'done': False
            }
        
        return None
    
    def detect_preference(self, text: str) -> Optional[Dict]:
        """检测用户偏好（改进版）"""
        # 强偏好词
        strong_patterns = [
            (r'我特别(喜欢|爱|讨厌|反感)(.+?)(?:[。！]|$)', '强烈'),
            (r'我(绝对|一定|必须|坚决)(?:要|不要)?(.+?)(?:[。！]|$)', '强烈'),
        ]
        
        # 普通偏好词
        normal_patterns = [
            (r'我(喜欢|爱|偏好|习惯|讨厌|不喜欢|反感)(.+?)(?:[。！]|$)', '普通'),
            (r'(.+?)比较适合我', '适合'),
            (r'我对(.+?)感兴趣', '兴趣'),
        ]
        
        for pattern, pref_type in strong_patterns + normal_patterns:
            match = re.search(pattern, text)
            if match:
                groups = match.groups()
                if len(groups) >= 2:
                    pref_text = groups[-1].strip()  # 取最后一个组
                    verb = groups[0] if len(groups) > 1 else '喜欢'
                else:
                    pref_text = groups[0].strip()
                    verb = '喜欢'
                
                # 清理
                pref_text = re.sub(r'^(是|的|了|个|种|些)$', '', pref_text)
                
                if len(pref_text) > 1:
                    full_pref = f"{verb}{pref_text}"
                    return {
                        'type': 'preference',
                        'content': full_pref,
                        'pref_type': pref_type,
                        'hash': self._hash(full_pref),
                        'timestamp': datetime.now().isoformat()
                    }
        
        return None
    
    def detect_decision(self, text: str) -> Optional[Dict]:
        """检测重要决定（改进版）"""
        patterns = [
            (r'(?:决定|确定|定下来|说好了|定了)(?:要)?[:：]?(.+?)(?:[。！]|$)', '决定'),
            (r'(?:方案|计划)(?:是|定为)[:：]?(.+?)(?:[。！]|$)', '方案'),
            (r'就(?:按|用|选)(.+?)(?:吧|了|的)?[。！]?$', '选择'),
            (r'(?:最终|最后)(?:决定|选择)(.+?)(?:[。！]|$)', '最终决定'),
            (r'(?:确定|说定)(.+?)(?:[。！]|$)', '确定'),
        ]
        
        for pattern, decision_type in patterns:
            match = re.search(pattern, text)
            if match:
                decision = match.group(1).strip()
                decision = re.sub(r'^[是了用的个]', '', decision)
                
                if len(decision) > 1:
                    return {
                        'type': 'decision',
                        'content': decision[:150],
                        'decision_type': decision_type,
                        'hash': self._hash(decision),
                        'timestamp': datetime.now().isoformat()
                    }
        
        return None
    
    def analyze_message(self, text: str) -> List[Dict]:
        """分析单条消息，提取所有关键信息（改进版）"""
        findings = []
        
        detectors = [
            self.detect_new_project,
            self.detect_todo,
            self.detect_preference,
            self.detect_decision,
        ]
        
        for detector in detectors:
            result = detector(text)
            if result:
                findings.append(result)
        
        return findings
    
    # ========== Snapshot 管理（v2.1 带智能去重）==========
    
    def load_snapshot(self) -> Dict:
        """加载当前 snapshot"""
        if not self.snapshot_file.exists():
            return self._create_default_snapshot()
        
        try:
            content = self.snapshot_file.read_text(encoding='utf-8')
            return self._parse_snapshot(content)
        except Exception as e:
            print(f"解析 snapshot 失败: {e}")
            return self._create_default_snapshot()
    
    def _parse_snapshot(self, content: str) -> Dict:
        """解析 snapshot markdown（改进版）"""
        snapshot = self._create_default_snapshot()
        
        # 提取更新时间
        match = re.search(r'更新时间[:：]\s*(.+?)(?:\n|$)', content)
        if match:
            snapshot['updated_at'] = match.group(1).strip()
        
        # 提取活跃项目（带去重）
        seen_projects = set()
        for line in content.split('\n'):
            match = re.search(r'-\s*(.+?)[:：]\s*(.+?)(?:\n|$)', line)
            if match and '项目' not in line and '初始化' not in line and '暂无' not in line:
                name = match.group(1).strip()
                status = match.group(2).strip()
                h = self._hash(name)
                if h not in seen_projects and len(name) > 1:
                    seen_projects.add(h)
                    snapshot['active_projects'].append({
                        'name': name,
                        'status': status,
                        'hash': h,
                        'added_at': datetime.now().isoformat()
                    })
        
        # 提取待办（带去重）
        seen_todos = set()
        for match in re.finditer(r'-\s*\[([ x])\]\s*(.+?)(?:\n|$)', content):
            done = match.group(1) == 'x'
            todo_text = match.group(2).strip()
            h = self._hash(todo_text)
            if h not in seen_todos and len(todo_text) > 1 and '暂无' not in todo_text:
                seen_todos.add(h)
                snapshot['todos'].append({
                    'content': todo_text,
                    'done': done,
                    'hash': h,
                    'added_at': datetime.now().isoformat()
                })
        
        # 提取重要事实（带去重）
        seen_facts = set()
        for line in content.split('\n'):
            if line.startswith('- ') and '用户:' in line and '聪老大' in line:
                # 跳过默认用户记录
                continue
            match = re.search(r'-\s*(.+?)(?:\n|$)', line)
            if match:
                fact = match.group(1).strip()
                h = self._hash(fact)
                if h not in seen_facts and len(fact) > 1 and '暂无' not in fact:
                    seen_facts.add(h)
                    snapshot['important_facts'].append({
                        'content': fact,
                        'hash': h,
                        'added_at': datetime.now().isoformat()
                    })
        
        return snapshot
    
    def save_snapshot(self, snapshot: Dict):
        """保存 snapshot 为 markdown（v2.1 改进格式）"""
        now = datetime.now().strftime('%Y-%m-%d %H:%M')
        
        # 去重并限制数量
        active_projects = self._deduplicate_list(snapshot.get('active_projects', []), 'hash')[-8:]
        todos = self._deduplicate_list([t for t in snapshot.get('todos', []) if not t.get('done', False)], 'hash')[-10:]
        facts = self._deduplicate_list(snapshot.get('important_facts', []), 'hash')[-15:]
        
        content = f"""# 记忆快照 v2.1
更新时间: {now}
版本: 2.1

## 当前活跃项目 ({len(active_projects)}个)
"""
        if active_projects:
            for p in active_projects:
                content += f"- {p['name']}: {p.get('status', '进行中')}\n"
        else:
            content += "- 暂无活跃项目\n"
        
        content += f"""
## 待办提醒 ({len(todos)}个待完成)
"""
        if todos:
            for t in todos:
                content += f"- [ ] {t['content']}\n"
        else:
            content += "- [ ] 暂无待办\n"
        
        content += f"""
## 重要事实 ({len(facts)}条)
- 用户: 聪老大 (长期有效)
"""
        for f in facts:
            # 跳过用户记录，避免重复
            if '用户:' not in f['content']:
                content += f"- {f['content']}\n"
        
        content += f"""
## 文件索引
- 记忆系统: workspace/skills/bio-memory/
- Snapshot: memory/.snapshot.md
"""
        
        self.snapshot_file.write_text(content, encoding='utf-8')
    
    def _deduplicate_list(self, items: List[Dict], key: str = 'hash') -> List[Dict]:
        """根据 key 去重列表，保留最新的"""
        seen = set()
        result = []
        # 倒序遍历，这样后面的（新的）会保留
        for item in reversed(items):
            k = item.get(key, self._hash(str(item)))
            if k not in seen:
                seen.add(k)
                result.append(item)
        # 再倒回来
        return list(reversed(result))
    
    def update_with_findings(self, findings: List[Dict]) -> List[str]:
        """根据检测结果更新 snapshot（v2.1 带智能去重）"""
        if not findings:
            return []
        
        snapshot = self.load_snapshot()
        updates = []
        
        for finding in findings:
            ftype = finding.get('type')
            item_hash = finding.get('hash', self._hash(str(finding)))
            
            if ftype == 'new_project':
                # 检查是否已存在（按 hash）
                exists = any(p.get('hash') == item_hash for p in snapshot['active_projects'])
                if not exists:
                    snapshot['active_projects'].append({
                        'name': finding['name'],
                        'status': '新启动',
                        'hash': item_hash,
                        'added_at': finding['timestamp']
                    })
                    updates.append(f"新项目: {finding['name']}")
            
            elif ftype == 'todo':
                # 检查是否已存在
                exists = any(t.get('hash') == item_hash for t in snapshot['todos'])
                if not exists:
                    snapshot['todos'].append({
                        'content': finding['content'],
                        'done': False,
                        'hash': item_hash,
                        'added_at': finding['timestamp']
                    })
                    updates.append(f"新待办: {finding['content'][:30]}...")
            
            elif ftype == 'preference':
                # 检查是否已存在
                exists = any(f.get('hash') == item_hash for f in snapshot['important_facts'])
                if not exists:
                    snapshot['important_facts'].append({
                        'content': f"偏好: {finding['content']}",
                        'hash': item_hash,
                        'added_at': finding['timestamp']
                    })
                    updates.append(f"新偏好: {finding['content'][:30]}...")
            
            elif ftype == 'decision':
                # 决定放到 key_context
                exists = any(c.get('content') == f"决定: {finding['content']}" 
                           for c in snapshot['key_context'])
                if not exists:
                    snapshot['key_context'].append({
                        'content': f"决定: {finding['content']}",
                        'hash': item_hash,
                        'added_at': finding['timestamp']
                    })
                    updates.append(f"新决定: {finding['content'][:30]}...")
        
        # 更新时间
        snapshot['updated_at'] = datetime.now().isoformat()
        snapshot['version'] = '2.1'
        
        # 保存（自动去重）
        self.save_snapshot(snapshot)
        
        return updates


# ========== 快捷函数 ==========

def analyze_and_update(text: str, memory_dir: str = None) -> List[str]:
    """分析文本并更新 snapshot，返回更新摘要"""
    engine = SmartSnapshotEngine(memory_dir)
    findings = engine.analyze_message(text)
    return engine.update_with_findings(findings)


if __name__ == '__main__':
    # 测试
    test_messages = [
        "我要开始写个新小说，叫《代码觉醒》",
        "记得明天要开会",
        "我喜欢科幻题材",
        "决定用第一人称写",
        "准备做个短视频项目",
    ]
    
    engine = SmartSnapshotEngine()
    print("测试 Bio-Memory Pro v2.1\n")
    
    for msg in test_messages:
        print(f"输入: {msg}")
        findings = engine.analyze_message(msg)
        if findings:
            for f in findings:
                print(f"  → {f['type']}: {f.get('name') or f.get('content', '')[:30]}")
        updates = engine.update_with_findings(findings)
        if updates:
            print(f"  ✓ 更新: {updates}")
        print()
