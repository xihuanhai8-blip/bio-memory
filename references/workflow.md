# 仿生记忆系统 - 工作流程

## 快速开始

### 第一步：初始化

```bash
# 创建记忆目录结构和初始snapshot
python3 ~/.openclaw/workspace/skills/bio-memory/scripts/update-snapshot.py --init
```

输出：
```
✅ 记忆系统已初始化于: /Users/mac/.openclaw/workspace/memory
目录结构:
  - /Users/mac/.openclaw/workspace/memory/active
  - /Users/mac/.openclaw/workspace/memory/people
  - /Users/mac/.openclaw/workspace/memory/archive
  - /Users/mac/.openclaw/workspace/memory/daily
```

### 第二步：日常使用

#### 场景1：简单问候
```
用户: 你好
AI: [瞬时模式] 不读文件 → 直接回答
```

#### 场景2：继续之前的工作
```
用户: 继续写小说
AI: [标准模式] 读 .snapshot.md → 知道在写什么 → 继续
```

#### 场景3：查找具体信息
```
用户: [deep] 第三章主角说了什么？
AI: [深度模式] 读 snapshot → 定位 chapters/03.md → 查找内容
```

#### 场景4：记住重要信息
```
用户: [remember] 我喜欢科幻题材
AI: 立即更新 .snapshot.md → 加入"重要事实"部分
```

### 第三步：定期整理

```bash
# 更新snapshot（总结最近对话）
python3 ~/.openclaw/workspace/skills/bio-memory/scripts/update-snapshot.py

# 搜索记忆
python3 ~/.openclaw/workspace/skills/bio-memory/scripts/memory-search.py "小说"
```

## 完整工作流程图

```
用户发送消息
    │
    ▼
┌─────────────────────────────────────┐
│ 1. 解析轨道标记                      │
│    ├─ [quick]/[q] → 瞬时模式        │
│    ├─ [deep]/[d]  → 深度模式        │
│    └─ 无标记      → 启发式判断      │
└─────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────┐
│ 2. 加载记忆（根据轨道）              │
│    瞬时: 不读文件                   │
│    标准: 读 .snapshot.md            │
│    深度: 读 snapshot + 相关文件     │
└─────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────┐
│ 3. 生成回答                          │
│    （大模型处理）                    │
└─────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────┐
│ 4. 更新记忆（可选）                  │
│    ├─ 用户说"记住" → 立即更新       │
│    ├─ 对话结束     → 自动更新       │
│    └─ 定时任务     → 批量更新       │
└─────────────────────────────────────┘
```

## 各轨道详细流程

### 瞬时模式 (Instant Mode)

```
用户: [q] 你好
    │
    ▼
检测标记 [q] → 瞬时模式
    │
    ▼
不读取任何文件
    │
    ▼
使用当前对话上下文
    │
    ▼
生成回答: "嘿，聪老大！在呢 🐕"
    │
    ▼
完成（不更新snapshot）
```

**适用场景**：
- 打招呼、问候
- 简单问答
- 不需要背景知识的问题

**Token消耗**：最低（只算当前对话）

### 标准模式 (Standard Mode)

```
用户: 继续写小说
    │
    ▼
无标记 → 启发式判断
    │
    ▼
问题复杂度: 中 → 标准模式
    │
    ▼
读取 ~/.openclaw/workspace/memory/.snapshot.md
    │
    ▼
提取关键信息:
  - 当前项目: 小说《代码觉醒》
  - 进度: 第5章
  - 待办: 等用户确认发布方案
    │
    ▼
生成回答: "好的，我们继续写《代码觉醒》第5章..."
    │
    ▼
对话结束 → 更新snapshot
```

**适用场景**：
- 继续之前的工作
- 需要知道"当前在做什么"
- 大多数日常任务

**Token消耗**：中等（snapshot 约500 tokens）

### 深度模式 (Deep Mode)

```
用户: [d] 第三章的具体设定是什么？
    │
    ▼
检测标记 [d] → 深度模式
    │
    ▼
读取 .snapshot.md
    │
    ▼
从snapshot获取文件索引:
  - 章节详情: active/novel/chapters/03.md
    │
    ▼
读取 active/novel/chapters/03.md
    │
    ▼
提取相关信息
    │
    ▼
生成回答: "第三章中主角XXX做了YYY..."
    │
    ▼
对话结束 → 更新snapshot
```

**适用场景**：
- 查找具体信息
- 引用历史内容
- 复杂的、需要详细背景的任务

**Token消耗**：按需（snapshot + 相关文件片段）

## Snapshot 更新流程

### 自动更新（对话结束）

```python
def on_conversation_end():
    # 1. 总结对话关键信息
    summary = extract_key_info(conversation_history)
    
    # 2. 读取现有snapshot
    old_snapshot = read('.snapshot.md')
    
    # 3. 合并更新
    new_snapshot = merge(old_snapshot, summary)
    
    # 4. 写入文件
    write('.snapshot.md', new_snapshot)
```

### 手动更新（用户触发）

```
用户: 记住这个，我喜欢咖啡
    │
    ▼
AI: 好的，我记住了
    │
    ▼
立即执行:
  1. 读取 .snapshot.md
  2. 在"重要事实"部分添加: "- 用户喜欢咖啡"
  3. 更新时间戳
  4. 写回文件
    │
    ▼
完成
```

## 文件管理流程

### 项目生命周期

```
新项目开始
    │
    ▼
在 active/ 下创建项目目录
    │
    ▼
添加项目文件（outline.md, notes.md等）
    │
    ▼
更新 .snapshot.md（添加活跃项目）
    │
    ▼
日常使用（标准/深度模式访问）
    │
    ▼
项目完成
    │
    ▼
移动到 archive/ 目录
    │
    ▼
更新 .snapshot.md（移除该项目）
```

### 每日日志

```
每天开始
    │
    ▼
创建 memory/daily/YYYY-MM-DD.md
    │
    ▼
记录当天的关键对话和决定
    │
    ▼
定期（每周/每月）整理到 archive/
```

## 故障处理流程

### 问题：AI感觉"断片了"

```
症状: AI不记得之前说过的事
    │
    ▼
诊断: 检查 .snapshot.md 的更新时间
    │
    ▼
如果太旧 (>1天):
    ├─ 手动更新: python3 scripts/update-snapshot.py
    └─ 或说: "更新记忆"
    │
    ▼
如果snapshot内容不对:
    ├─ 检查文件内容是否准确
    └─ 必要时手动编辑
```

### 问题：搜索不到信息

```
症状: 明明知道有，但搜不到
    │
    ▼
检查1: 文件是否在正确的目录？
    ├─ active/ 下是活跃项目
    ├─ archive/ 是归档
    └─ people/ 是人物
    │
    ▼
检查2: snapshot中的文件索引是否更新？
    └─ 运行 update-snapshot.py 刷新
    │
    ▼
检查3: 关键词是否匹配？
    └─ 尝试不同的搜索词
```

### 问题：系统变慢

```
症状: 响应时间变长
    │
    ▼
诊断1: 检查 .snapshot.md 大小
    └─ 如果 > 1000 tokens，需要精简
    │
    ▼
诊断2: 检查 active/ 目录项目数量
    └─ 如果 > 5个活跃项目，归档部分项目
    │
    ▼
诊断3: 检查 daily/ 日志数量
    └─ 归档旧日志，只保留最近30天
```

## 最佳实践清单

### 对AI

- [ ] 每次对话先检查轨道标记
- [ ] 标准模式足够时，不要进入深度模式
- [ ] 对话结束主动更新snapshot
- [ ] 不确定时问用户是否需要加载某部分记忆

### 对用户

- [ ] 简单问题不加标记，让AI自动判断
- [ ] 需要查历史时主动标记 `[d]`
- [ ] 重要信息说"记住这个"
- [ ] 定期归档完成的项目
- [ ] 系统变慢时检查并整理 memory/ 目录

## 命令速查

```bash
# 初始化系统
python3 scripts/update-snapshot.py --init

# 更新snapshot
python3 scripts/update-snapshot.py

# 搜索记忆
python3 scripts/memory-search.py "关键词"

# JSON格式输出
python3 scripts/memory-search.py "关键词" --json
```

## 用户指令速查

| 指令 | 效果 |
|------|------|
| `[quick]` / `[q]` | 强制瞬时模式 |
| `[std]` / `[s]` | 强制标准模式 |
| `[deep]` / `[d]` | 强制深度模式 |
| `[remember] XXX` | 记住XXX |
| "更新记忆" | 手动触发snapshot更新 |
| "搜索 XXX" | 在记忆中搜索XXX |
