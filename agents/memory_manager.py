# agents/memory_manager.py

from datetime import datetime
from typing import List, Dict, Any, Optional
import logging

class MemoryManager:
    """
    记忆管理器
    负责管理AI玩家的长期记忆和短期记忆
    """
    
    def __init__(self, player_id: int):
        """
        初始化记忆管理器
        
        Args:
            player_id: 玩家ID
        """
        self.player_id = player_id
        self.long_term_memory: List[Dict[str, Any]] = []
        self.short_term_memory: List[str] = []
        self.importance_threshold = 0.7
        self.max_short_term_memory = 50
        self.logger = logging.getLogger(__name__)
    
    def add_memory(self, event: str, importance: float = 0.5, context: Optional[Dict[str, Any]] = None):
        """
        添加记忆，根据重要性决定存储方式
        
        Args:
            event: 记忆事件描述
            importance: 记忆重要性（0-1）
            context: 记忆上下文信息
        """
        if importance >= self.importance_threshold:
            # 添加到长期记忆
            memory_item = {
                "event": event,
                "timestamp": datetime.now(),
                "importance": importance,
                "context": context or {}
            }
            self.long_term_memory.append(memory_item)
            self.logger.debug(f"添加长期记忆: {event}")
        else:
            # 添加到短期记忆
            self.short_term_memory.append(event)
            # 限制短期记忆长度
            if len(self.short_term_memory) > self.max_short_term_memory:
                self.short_term_memory.pop(0)
            self.logger.debug(f"添加短期记忆: {event}")
    
    def get_relevant_memory(self, context: Dict[str, Any], max_items: int = 10) -> str:
        """
        根据当前上下文获取相关记忆
        
        Args:
            context: 当前上下文信息
            max_items: 最大返回记忆数量
            
        Returns:
            相关记忆的字符串描述
        """
        # 合并长期记忆和短期记忆
        all_memories = []
        
        # 处理长期记忆
        for memory in self.long_term_memory:
            relevance = self._calculate_relevance(memory, context)
            if relevance > 0.3:
                all_memories.append((relevance, memory))
        
        # 处理短期记忆
        for memory in self.short_term_memory:
            relevance = self._calculate_relevance_short_term(memory, context)
            if relevance > 0.3:
                all_memories.append((relevance, {"event": memory, "timestamp": datetime.now()}))
        
        # 按相关性排序
        all_memories.sort(key=lambda x: x[0], reverse=True)
        
        # 提取前max_items个记忆
        relevant_memories = all_memories[:max_items]
        
        # 格式化记忆
        memory_strings = []
        for _, memory in relevant_memories:
            event = memory["event"]
            timestamp = memory.get("timestamp")
            if timestamp:
                memory_strings.append(f"[{timestamp.strftime('%H:%M')}] {event}")
            else:
                memory_strings.append(event)
        
        return "\n".join(memory_strings)
    
    def _calculate_relevance(self, memory: Dict[str, Any], context: Dict[str, Any]) -> float:
        """
        计算记忆与上下文的相关性
        
        Args:
            memory: 记忆项
            context: 上下文信息
            
        Returns:
            相关性分数（0-1）
        """
        relevance = 0.0
        
        # 检查事件描述中的关键词
        event = memory["event"].lower()
        
        # 上下文关键词
        keywords = []
        if "role" in context:
            keywords.append(context["role"].lower())
        if "round" in context:
            keywords.append(f"第{context['round']}轮")
        if "team" in context:
            keywords.extend([f"玩家{player_id}" for player_id in context["team"]])
        if "leader_id" in context:
            keywords.append(f"队长{context['leader_id']}")
        
        # 计算关键词匹配
        for keyword in keywords:
            if keyword in event:
                relevance += 0.2
        
        # 考虑记忆的重要性
        relevance += memory.get("importance", 0.5) * 0.3
        
        # 考虑时间因素（越近的记忆越相关）
        if "timestamp" in memory:
            time_diff = (datetime.now() - memory["timestamp"]).total_seconds() / 3600
            time_factor = max(0, 1 - time_diff / 24)  # 24小时内的记忆更相关
            relevance += time_factor * 0.2
        
        return min(relevance, 1.0)
    
    def _calculate_relevance_short_term(self, memory: str, context: Dict[str, Any]) -> float:
        """
        计算短期记忆与上下文的相关性
        
        Args:
            memory: 短期记忆
            context: 上下文信息
            
        Returns:
            相关性分数（0-1）
        """
        relevance = 0.0
        event = memory.lower()
        
        # 上下文关键词
        keywords = []
        if "role" in context:
            keywords.append(context["role"].lower())
        if "round" in context:
            keywords.append(f"第{context['round']}轮")
        if "team" in context:
            keywords.extend([f"玩家{player_id}" for player_id in context["team"]])
        if "leader_id" in context:
            keywords.append(f"队长{context['leader_id']}")
        
        # 计算关键词匹配
        for keyword in keywords:
            if keyword in event:
                relevance += 0.3
        
        return min(relevance, 1.0)
    
    def compress_memory(self):
        """
        压缩记忆，减少长期记忆的数量
        """
        # 按重要性排序
        self.long_term_memory.sort(key=lambda x: x["importance"], reverse=True)
        
        # 保留前50个最重要的记忆
        if len(self.long_term_memory) > 50:
            removed_count = len(self.long_term_memory) - 50
            self.long_term_memory = self.long_term_memory[:50]
            self.logger.debug(f"压缩长期记忆，移除{removed_count}个记忆")
    
    def get_memory_summary(self) -> str:
        """
        获取记忆摘要
        
        Returns:
            记忆摘要字符串
        """
        # 按时间排序长期记忆
        sorted_memories = sorted(self.long_term_memory, key=lambda x: x["timestamp"])
        
        # 提取关键事件
        key_events = []
        for memory in sorted_memories:
            if memory["importance"] > 0.8:
                key_events.append(memory["event"])
        
        if key_events:
            return "关键记忆：" + "；".join(key_events[:5])
        else:
            return "无关键记忆"
    
    def add_decision_memory(self, decision: str, outcome: str, impact: float = 0.7):
        """
        添加决策记忆
        
        Args:
            decision: 决策内容
            outcome: 决策结果
            impact: 决策影响程度
        """
        event = f"决策：{decision}，结果：{outcome}"
        self.add_memory(event, impact)
    
    def add_observation_memory(self, observation: str, importance: float = 0.5):
        """
        添加观察记忆
        
        Args:
            observation: 观察内容
            importance: 观察重要性
        """
        event = f"观察：{observation}"
        self.add_memory(event, importance)
