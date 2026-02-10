# Bio-Memory Pro - 话题管理器 (Topic Manager)

## 核心概念

像微信/QQ 一样，可以有多个"聊天窗口"：
- 当前话题：正在聊的（活跃上下文）
- 历史话题：暂停的，但随时可以回去
- 话题切换：无缝跳转，不丢失历史

## 文件结构

```
memory/
├── .snapshot.md              # 当前活跃话题的快照
├── topics/                   # 话题目录
│   ├── active/              # 当前活跃话题
│   │   └── current.json     # 当前话题元数据
│   ├── archive/             # 已完成的话题
│   │   └── 2026-02-novel-writing.json
│   └── paused/              # 暂停的话题（可恢复）
│       ├── 2026-02-10-ai-learning.json
│       └── 2026-02-08-travel-plan.json
└── daily/                   # 每日日志
```

## 话题数据结构

```json
{
  "topic_id": "2026-02-10-novel-discussion",
  "name": "小说项目讨论",
  "summary": "讨论番茄小说发文和仿生记忆系统",
  "status": "active",  // active | paused | archived
  "created_at": "2026-02-09T17:00:00",
  "updated_at": "2026-02-10T07:20:00",
  "last_message": "我们要添加话题切换功能",
  "keywords": ["小说", "记忆系统", "AI"],
  "context_summary": "已完成仿生记忆系统v2.0，正在测试",
  "snapshot": {
    // 该话题的独立snapshot
    "active_projects": [...],
    "todos": [...],
    "key_facts": [...]
  },
  "message_count": 45,
  "priority": "high"
}
```

## 话题切换检测

### 自动检测话题切换

```python
def detect_topic_switch(text: str, current_topic: str) -> Optional[str]:
    """检测用户是否要切换话题"""
    
    # 明确切换指令
    switch_patterns = [
        r'(?:换个|切换|转|聊)(?:个|一下)?(?:话题|主题|事情)',
        r'(?:说|聊)(?:点|一下)?别的',
        r'(?:回到|继续)(?:之前|刚才|上次)(?:的|那个)(.+?)(?:话题|讨论)?',
        r'(?:我们来|开始)(?:讨论|聊|说)(.+?)(?:吧|怎么样)?',
    ]
    
    # 关键词跳转
    for pattern in switch_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            # 提取话题关键词
            topic_hint = match.group(1) if len(match.groups()) > 0 else None
            return topic_hint
    
    # 话题漂移检测（通过关键词变化）
    # 如果当前话题是"小说"，但用户突然开始聊"旅游"...
    
    return None
```

### 话题相似度计算

```python
def topic_similarity(text: str, topic_keywords: List[str]) -> float:
    """计算文本与话题的相似度"""
    text_words = set(jieba.cut(text.lower()))
    topic_words = set(word.lower() for word in topic_keywords)
    
    if not topic_words:
        return 0.0
    
    intersection = text_words & topic_words
    return len(intersection) / len(topic_words)
```

## 工作流程

### 场景1：开启新话题

```
用户: 我们来聊聊旅游计划吧
AI: [检测到话题切换 "旅游计划"]
    
    动作:
    1. 保存当前话题 "小说讨论" → paused/
    2. 检查是否有 "旅游计划" 历史话题
    3. 如果没有，创建新话题
    4. 加载新话题的 snapshot
    
回应: "好啊！旅游计划～之前我们聊过吗？"
      [如果是新话题]
      "想聊哪方面？目的地还是预算？"
      [如果是恢复旧话题]
      "之前聊到要去云南，继续？"
```

### 场景2：回到之前的话题

```
用户: 回到刚才的小说话题
AI: [检测到话题切换 "小说"]

    动作:
    1. 保存当前话题 → paused/
    2. 从 paused/ 找到 "小说" 话题
    3. 加载该话题的 snapshot
    4. 恢复到上次讨论的位置

回应: "好，回到小说。上次我们聊到仿生记忆系统的测试..."
      [显示该话题的关键上下文]
```

### 场景3：话题漂移（自动检测）

```
当前话题: "小说写作"

用户: 对了，说到科幻，你觉得AI以后会统治世界吗？
AI: [检测到话题漂移]
    - 当前话题关键词: ["小说", "写作", "章节"]
    - 新内容关键词: ["AI", "统治", "世界"]
    - 相似度: 0.1 (很低)
    
    动作:
    1. 提示用户: "这是切换到AI讨论了吗？还是只是随口一提？"
    2. 根据用户回应决定:
       - "是的" → 切换话题
       - "随口" → 保持当前，记录为次要信息
```

## 话题管理器实现

```python
class TopicManager:
    """话题管理器 - 管理多个对话线程"""
    
    def __init__(self, memory_dir: str):
        self.memory_dir = Path(memory_dir)
        self.topics_dir = self.memory_dir / 'topics'
        self.active_dir = self.topics_dir / 'active'
        self.paused_dir = self.topics_dir / 'paused'
        self.archive_dir = self.topics_dir / 'archive'
        
        # 确保目录存在
        for d in [self.active_dir, self.paused_dir, self.archive_dir]:
            d.mkdir(parents=True, exist_ok=True)
    
    def get_current_topic(self) -> Optional[Dict]:
        """获取当前活跃话题"""
        current_file = self.active_dir / 'current.json'
        if current_file.exists():
            return json.loads(current_file.read_text())
        return None
    
    def switch_topic(self, topic_hint: str = None, force_new: bool = False) -> Dict:
        """
        切换话题
        - topic_hint: 话题关键词提示
        - force_new: 强制创建新话题
        """
        # 1. 保存当前话题
        current = self.get_current_topic()
        if current:
            self._pause_topic(current)
        
        # 2. 查找或创建话题
        if not force_new and topic_hint:
            # 尝试从历史话题中恢复
            existing = self._find_topic_by_hint(topic_hint)
            if existing:
                return self._resume_topic(existing)
        
        # 3. 创建新话题
        return self._create_new_topic(topic_hint)
    
    def _create_new_topic(self, topic_hint: str = None) -> Dict:
        """创建新话题"""
        topic_id = f"{datetime.now().strftime('%Y-%m-%d')}-{self._slugify(topic_hint or 'untitled')}"
        
        topic = {
            'topic_id': topic_id,
            'name': topic_hint or '新话题',
            'summary': '',
            'status': 'active',
            'created_at': datetime.now().isoformat(),
            'updated_at': datetime.now().isoformat(),
            'keywords': self._extract_keywords(topic_hint or ''),
            'snapshot': self._create_empty_snapshot(),
            'message_count': 0,
        }
        
        self._save_topic(topic)
        return topic
    
    def _pause_topic(self, topic: Dict):
        """暂停当前话题"""
        topic['status'] = 'paused'
        topic['updated_at'] = datetime.now().isoformat()
        
        # 保存到 paused/
        paused_file = self.paused_dir / f"{topic['topic_id']}.json"
        paused_file.write_text(json.dumps(topic, ensure_ascii=False, indent=2))
        
        # 清空 current
        current_file = self.active_dir / 'current.json'
        if current_file.exists():
            current_file.unlink()
    
    def _resume_topic(self, topic: Dict) -> Dict:
        """恢复历史话题"""
        topic['status'] = 'active'
        topic['updated_at'] = datetime.now().isoformat()
        
        self._save_topic(topic)
        return topic
    
    def _find_topic_by_hint(self, hint: str) -> Optional[Dict]:
        """根据关键词查找历史话题"""
        hint_keywords = set(self._extract_keywords(hint))
        
        best_match = None
        best_score = 0.3  # 阈值
        
        # 搜索 paused/ 和 archive/
        for directory in [self.paused_dir, self.archive_dir]:
            for topic_file in directory.glob('*.json'):
                topic = json.loads(topic_file.read_text())
                topic_keywords = set(topic.get('keywords', []))
                
                # 计算相似度
                if topic_keywords:
                    score = len(hint_keywords & topic_keywords) / len(hint_keywords | topic_keywords)
                    if score > best_score:
                        best_score = score
                        best_match = topic
        
        return best_match
    
    def list_topics(self, status: str = None) -> List[Dict]:
        """列出所有话题"""
        topics = []
        
        # 当前话题
        current = self.get_current_topic()
        if current:
            topics.append(current)
        
        # 暂停的话题
        for f in self.paused_dir.glob('*.json'):
            topics.append(json.loads(f.read_text()))
        
        # 归档的话题
        for f in self.archive_dir.glob('*.json'):
            topics.append(json.loads(f.read_text()))
        
        if status:
            topics = [t for t in topics if t['status'] == status]
        
        # 按更新时间排序
        topics.sort(key=lambda x: x.get('updated_at', ''), reverse=True)
        
        return topics
    
    def update_current_topic(self, message: str, role: str = 'user'):
        """更新当前话题"""
        topic = self.get_current_topic()
        if not topic:
            # 没有活跃话题，创建一个
            topic = self._create_new_topic()
        
        topic['message_count'] += 1
        topic['updated_at'] = datetime.now().isoformat()
        topic['last_message'] = message[:100]
        
        # 更新关键词
        new_keywords = self._extract_keywords(message)
        topic['keywords'] = list(set(topic.get('keywords', []) + new_keywords))[:10]
        
        self._save_topic(topic)
    
    def _save_topic(self, topic: Dict):
        """保存话题"""
        if topic['status'] == 'active':
            current_file = self.active_dir / 'current.json'
            current_file.write_text(json.dumps(topic, ensure_ascii=False, indent=2))
    
    def _slugify(self, text: str) -> str:
        """生成话题ID"""
        return re.sub(r'[^\w\u4e00-\u9fff]+', '-', text.lower())[:30]
    
    def _extract_keywords(self, text: str) -> List[str]:
        """提取关键词（简化版）"""
        # 实际可以用 jieba 分词
        # 这里用简单规则
        words = re.findall(r'[\u4e00-\u9fff]{2,}', text)
        return words[:5]
    
    def _create_empty_snapshot(self) -> Dict:
        """创建空的 snapshot"""
        return {
            'active_projects': [],
            'todos': [],
            'key_facts': [],
            'context': []
        }
```

## 使用示例

```python
# 初始化
manager = TopicManager('~/.openclaw/workspace/memory')

# 当前在聊 "小说"
manager.update_current_topic("我们要添加话题切换功能", 'user')

# 用户切换话题
user_input = "我们来聊聊旅游计划吧"
topic_hint = detect_topic_switch(user_input)

if topic_hint:
    # 切换话题
    new_topic = manager.switch_topic(topic_hint)
    print(f"切换到话题: {new_topic['name']}")
    
    # AI回应
    if new_topic['message_count'] > 0:
        print(f"之前聊到: {new_topic['last_message']}")
    else:
        print("新话题！想聊哪方面？")

# 列出所有话题
all_topics = manager.list_topics()
print(f"你有 {len(all_topics)} 个话题:")
for t in all_topics:
    status_icon = "🔥" if t['status'] == 'active' else "⏸️" if t['status'] == 'paused' else "📦"
    print(f"{status_icon} {t['name']} ({t['message_count']}条消息)")
```

## 与 Bio-Memory Pro 集成

```python
class BioMemoryPro:
    def __init__(self):
        self.topic_manager = TopicManager()
        self.snapshot_engine = SmartSnapshotEngine()
        self.proactive_assistant = ProactiveMemoryAssistant()
    
    def process_message(self, text: str) -> Dict:
        # 1. 检测话题切换
        topic_hint = self._detect_topic_switch(text)
        
        if topic_hint:
            # 切换话题
            self.topic_manager.switch_topic(topic_hint)
            return {
                'action': 'topic_switch',
                'topic': topic_hint,
                'response': self._generate_topic_switch_response(topic_hint)
            }
        
        # 2. 正常处理（在话题内）
        # ... 原有逻辑
        
        # 3. 更新话题
        self.topic_manager.update_current_topic(text, 'user')
    
    def _generate_topic_switch_response(self, topic_hint: str) -> str:
        """生成话题切换的自然回应"""
        # 查找历史
        existing = self.topic_manager._find_topic_by_hint(topic_hint)
        
        if existing:
            return f"好，回到{topic_hint}。上次我们聊到{existing['last_message'][:30]}..."
        else:
            return f"好啊！{topic_hint}～具体想聊什么？"
```

## 用户界面

### 显式切换
```
用户: [话题:旅游] 我想去云南
用户: [topic:novel] 回到小说
用户: [new] 开始新话题
```

### 自然语言
```
用户: 换个话题，聊聊旅游
用户: 回到刚才的小说
用户: 聊点别的
```

### AI 提示
```
AI: 检测到你在聊新话题（旅游），要切换吗？
    [是，切换] [不是，继续当前话题]
```

## 优点

1. **清晰分离**：不同话题的记忆不混淆
2. **随时恢复**：可以回到任何之前的话题
3. **不丢失历史**：所有话题都保存，随时可查
4. **智能切换**：自动检测，也可以手动控制
5. **自然体验**：像聊天软件一样 intuitive
