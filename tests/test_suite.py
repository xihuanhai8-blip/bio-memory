#!/usr/bin/env python3
"""
Bio-Memory Pro - 完整测试套件
"""

import sys
import os
import tempfile
import shutil
from pathlib import Path

# 添加脚本路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))

from smart_snapshot import SmartSnapshotEngine
from proactive_memory import ProactiveMemoryAssistant

class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    END = '\033[0m'

def print_header(text):
    print(f"\n{Colors.BLUE}{'='*60}{Colors.END}")
    print(f"{Colors.BLUE}{text}{Colors.END}")
    print(f"{Colors.BLUE}{'='*60}{Colors.END}")

def print_pass(text):
    print(f"{Colors.GREEN}✓ {text}{Colors.END}")

def print_fail(text):
    print(f"{Colors.RED}✗ {text}{Colors.END}")

def print_info(text):
    print(f"{Colors.YELLOW}ℹ {text}{Colors.END}")

class TestBioMemoryPro:
    def __init__(self):
        self.temp_dir = tempfile.mkdtemp()
        self.engine = SmartSnapshotEngine(self.temp_dir)
        self.assistant = ProactiveMemoryAssistant(self.temp_dir)
        self.passed = 0
        self.failed = 0
    
    def cleanup(self):
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def assert_true(self, condition, message):
        if condition:
            print_pass(message)
            self.passed += 1
        else:
            print_fail(message)
            self.failed += 1
    
    def assert_equal(self, actual, expected, message):
        if actual == expected:
            print_pass(f"{message} (got: {actual})")
            self.passed += 1
        else:
            print_fail(f"{message} - expected: {expected}, got: {actual}")
            self.failed += 1
    
    # ========== 测试 1: 智能检测 ==========
    
    def test_detect_new_project(self):
        print_header("测试 1: 新项目检测")
        
        test_cases = [
            ("我要开始写个新小说，叫《代码觉醒》", "写个新小说，叫《代码觉醒》"),
            ("准备做个短视频项目", "做个短视频项目"),
            ("启动AI学习项目", "AI学习项目"),
            ("开个新博客吧", "新博客"),
            ("写个科幻小说", "个科幻小说"),
        ]
        
        for text, expected_name in test_cases:
            result = self.engine.detect_new_project(text)
            self.assert_true(
                result is not None and result.get('type') == 'new_project',
                f"检测: '{text[:20]}...'"
            )
            if result:
                print_info(f"  识别为: {result.get('name', 'N/A')}")
    
    def test_detect_todo(self):
        print_header("测试 2: 待办检测")
        
        test_cases = [
            "记得明天要开会",
            "TODO: 完成报告",
            "别忘了提交代码",
            "明天要交作业",
            "需要准备演讲稿",
        ]
        
        for text in test_cases:
            result = self.engine.detect_todo(text)
            self.assert_true(
                result is not None and result.get('type') == 'todo',
                f"检测: '{text[:20]}...'"
            )
    
    def test_detect_preference(self):
        print_header("测试 3: 偏好检测")
        
        test_cases = [
            ("我喜欢科幻题材", "喜欢科幻题材"),
            ("我讨厌等待", "讨厌等待"),
            ("咖啡比较适合我", "咖啡比较适合我"),
            ("我对AI感兴趣", "对AI感兴趣"),
        ]
        
        for text, expected in test_cases:
            result = self.engine.detect_preference(text)
            self.assert_true(
                result is not None and result.get('type') == 'preference',
                f"检测: '{text}'"
            )
    
    def test_detect_decision(self):
        print_header("测试 4: 决定检测")
        
        test_cases = [
            "决定用第一人称写",
            "确定下周发布",
            "方案是用Python",
            "就选这个方案了",
        ]
        
        for text in test_cases:
            result = self.engine.detect_decision(text)
            self.assert_true(
                result is not None and result.get('type') == 'decision',
                f"检测: '{text}'"
            )
    
    def test_detect_contact(self):
        print_header("测试 5: 联系人检测")
        
        test_cases = [
            ("我表妹叫小红", "表妹", "小红"),
            ("我的朋友叫张三", "朋友", "张三"),
        ]
        
        for text, expected_rel, expected_name in test_cases:
            result = self.engine.detect_contact(text)
            self.assert_true(
                result is not None and result.get('type') == 'contact',
                f"检测: '{text}'"
            )
    
    # ========== 测试 2: 置信度计算 ==========
    
    def test_confidence_high(self):
        print_header("测试 6: 高置信度场景")
        
        high_confidence_cases = [
            "我要开始写个新小说，叫《代码觉醒》",  # 强信号词+详细描述
            "我特别喜欢科幻题材",  # 强烈情感
            "明天要交报告，记得提醒我",  # 明确时间+动作
            "决定用第一人称写了",  # 确定性词汇
        ]
        
        for text in high_confidence_cases:
            result = self.assistant.process_message(text)
            self.assert_true(
                result.get('confidence', 0) >= 0.7,
                f"'{text[:25]}...' 置信度 {result.get('confidence', 0):.2f} >= 0.7"
            )
            print_info(f"  置信度: {result.get('confidence', 0):.2f}, 动作: {result.get('action')}")
    
    def test_confidence_low(self):
        print_header("测试 7: 低置信度场景")
        
        low_confidence_cases = [
            "写个小说？",  # 疑问
            "可能喜欢吧",  # 不确定
            "也许明天做",  # 条件语气
        ]
        
        for text in low_confidence_cases:
            result = self.assistant.process_message(text)
            self.assert_true(
                result.get('confidence', 1) < 0.6,
                f"'{text}' 置信度 {result.get('confidence', 0):.2f} < 0.6"
            )
            print_info(f"  置信度: {result.get('confidence', 0):.2f}, 动作: {result.get('action')}")
    
    # ========== 测试 3: Snapshot 管理 ==========
    
    def test_snapshot_update(self):
        print_header("测试 8: Snapshot 更新")
        
        # 初始状态
        snapshot = self.engine.load_snapshot()
        self.assert_equal(len(snapshot.get('active_projects', [])), 0, "初始无项目")
        
        # 添加项目
        findings = [
            {'type': 'new_project', 'name': '测试项目', 'timestamp': '2026-01-01'}
        ]
        updates = self.engine.update_with_findings(findings)
        
        self.assert_true(len(updates) > 0, "更新成功")
        
        # 验证
        snapshot = self.engine.load_snapshot()
        self.assert_equal(
            len(snapshot.get('active_projects', [])), 
            1, 
            "添加后有一个项目"
        )
    
    def test_snapshot_no_duplicate(self):
        print_header("测试 9: 防重复")
        
        # 第一次添加
        findings = [{'type': 'new_project', 'name': '唯一项目', 'timestamp': '2026-01-01'}]
        self.engine.update_with_findings(findings)
        
        # 第二次添加相同项目
        updates = self.engine.update_with_findings(findings)
        
        self.assert_true(len(updates) == 0, "重复项目未添加")
        
        snapshot = self.engine.load_snapshot()
        self.assert_equal(
            len(snapshot.get('active_projects', [])),
            1,
            "仍然只有一个项目"
        )
    
    # ========== 测试 4: 响应生成 ==========
    
    def test_response_generation(self):
        print_header("测试 10: 响应生成")
        
        # 高置信度 - 自动记录
        result = self.assistant.process_message("我要开始写小说《觉醒》")
        self.assert_true(
            result.get('action') == 'auto_record',
            "高置信度 -> auto_record"
        )
        self.assert_true(
            result.get('response') is not None,
            "有自然回应"
        )
        print_info(f"  AI回应: {result.get('response')}")
        
        # 低置信度 - 询问
        result = self.assistant.process_message("写个小说？")
        self.assert_true(
            result.get('action') == 'ask',
            "低置信度 -> ask"
        )
        print_info(f"  AI回应: {result.get('response')}")
    
    # ========== 测试 5: 边界情况 ==========
    
    def test_edge_cases(self):
        print_header("测试 11: 边界情况")
        
        edge_cases = [
            "",  # 空字符串
            "a",  # 太短
            "你好",  # 无关键信息
            "12345",  # 纯数字
        ]
        
        for text in edge_cases:
            result = self.assistant.process_message(text)
            self.assert_true(
                result.get('action') == 'ignore',
                f"'{text}' 无关键信息 -> ignore"
            )
    
    # ========== 运行所有测试 ==========
    
    def run_all(self):
        print_header("Bio-Memory Pro 测试套件")
        print(f"临时目录: {self.temp_dir}\n")
        
        try:
            # 智能检测测试
            self.test_detect_new_project()
            self.test_detect_todo()
            self.test_detect_preference()
            self.test_detect_decision()
            self.test_detect_contact()
            
            # 置信度测试
            self.test_confidence_high()
            self.test_confidence_low()
            
            # Snapshot 测试
            self.test_snapshot_update()
            self.test_snapshot_no_duplicate()
            
            # 响应测试
            self.test_response_generation()
            
            # 边界测试
            self.test_edge_cases()
            
        finally:
            self.cleanup()
        
        # 测试报告
        print_header("测试报告")
        total = self.passed + self.failed
        print(f"总计: {total} 个测试")
        print_pass(f"通过: {self.passed}")
        if self.failed > 0:
            print_fail(f"失败: {self.failed}")
        
        success_rate = (self.passed / total * 100) if total > 0 else 0
        print(f"\n成功率: {success_rate:.1f}%")
        
        return self.failed == 0


if __name__ == '__main__':
    tester = TestBioMemoryPro()
    success = tester.run_all()
    sys.exit(0 if success else 1)
