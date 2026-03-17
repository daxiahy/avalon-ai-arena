# agents/discussion_manager.py

import asyncio
import logging
import re
from typing import List, Dict, Any, Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from agents.player_agent import PlayerAgent
    from engine.game_state import GameState

class DiscussionManager:
    """
    讨论管理器
    负责管理讨论过程,包括发言顺序、时间控制和异常情况处理
    """
    
    def __init__(self, agents: List['PlayerAgent']):
        """
        初始化讨论管理器
        
        Args:
            agents: 所有玩家代理列表
        """
        self.agents = agents
        self.num_players = len(agents)
        self.logger = logging.getLogger(__name__)
        self.default_speech_time_limit = 30  # 默认发言时间限制（秒）
        self.max_discussion_depth = 2  # 最大讨论深度
    
    async def manage_discussion(self, state: 'GameState', team: List[int]) -> str:
        """
        管理讨论过程
        
        Args:
            state: 游戏状态
            team: 出征队伍
            
        Returns:
            讨论记录
        """
        self.logger.info("\n=== 讨论阶段 ===")
        
        try:
            # 确定发言顺序
            speaking_order = self._determine_speaking_order(state)
            
            # 收集所有玩家的发言
            discussion_records = []
            
            # 统一讨论阶段，每个玩家发言一次
            self.logger.info("\n--- 自由讨论 ---")
            for player_id in speaking_order:
                try:
                    speech = await self._collect_speech(state, player_id, team)
                    if speech:
                        discussion_records.append(f"玩家 {player_id}：{speech}")
                        self.logger.info(f"玩家 {player_id}：{speech}")
                    else:
                        self.logger.warning(f"玩家 {player_id} 未提供有效的发言")
                except Exception as e:
                    self.logger.error(f"收集玩家 {player_id} 发言时出错：{e}")
                    discussion_records.append(f"玩家 {player_id}：我认为这个队伍值得考虑")
            
            # 整理讨论记录
            discussion_history = "\n".join(discussion_records)
            
            # 生成结构化讨论总结
            structured_summary = self._generate_structured_summary(discussion_records)
            if structured_summary:
                discussion_history += f"\n\n=== 讨论总结 ===\n{structured_summary}"
            
            self.logger.info("\n讨论结束")
            return discussion_history
        except Exception as e:
            self.logger.error(f"管理讨论过程时出错：{e}")
            return "讨论过程中出现错误"
    
    async def _collect_speech(self, state: 'GameState', player_id: int, team: List[int]) -> str:
        """
        收集单个玩家的发言
        
        Args:
            state: 游戏状态
            player_id: 玩家 ID
            team: 出征队伍
            
        Returns:
            玩家发言内容
        """
        # 找到对应的代理
        agent = None
        try:
            for a in self.agents:
                if a.player_id == player_id:
                    agent = a
                    break
        except Exception as e:
            self.logger.error(f"查找玩家 {player_id} 代理时出错：{e}")
            return "我认为这个队伍值得考虑"
        
        if not agent:
            self.logger.error(f"未找到玩家 {player_id} 的代理")
            return "我认为这个队伍值得考虑"
        
        try:
            # 生成讨论 prompt
            try:
                from prompt.prompt_engine import PromptEngine
                prompt_engine = PromptEngine()
                prompt = prompt_engine.generate_discussion_prompt(state, player_id, team)
            except Exception as e:
                self.logger.error(f"生成讨论 prompt 时出错：{e}")
                return "我认为这个队伍值得考虑"
            
            # 设置发言时间限制
            try:
                # 使用 asyncio.wait_for 设置超时
                speech = await asyncio.wait_for(
                    agent.llm.generate(prompt),
                    timeout=self.default_speech_time_limit
                )
            except asyncio.TimeoutError:
                self.logger.error(f"玩家 {player_id} 发言超时")
                return "我认为这个队伍值得考虑"
            except Exception as e:
                self.logger.error(f"调用 LLM 生成发言时出错：{e}")
                return "我认为这个队伍值得考虑"
            
            # 处理发言内容,确保正确提取发言文本
            if isinstance(speech, dict):
                # 检查是否有 'content' 键
                if 'content' in speech:
                    content = speech['content']
                # 检查是否有 'result' 键
                elif 'result' in speech:
                    content = speech['result']
                else:
                    # 尝试直接转换为字符串
                    content = str(speech)
            elif isinstance(speech, str):
                content = speech
            else:
                # 兜底处理
                content = str(speech)
            
            # 清理发言内容
            content = content.strip()
            
            # 确保发言内容不为空
            if not content:
                return "我认为这个队伍值得考虑"
            
            return content
        except Exception as e:
            self.logger.error(f"收集玩家 {player_id} 发言时出错：{e}")
            return "我认为这个队伍值得考虑"
    
    def _determine_speaking_order(self, state: 'GameState') -> List[int]:
        """
        确定发言顺序
        
        Args:
            state: 游戏状态
            
        Returns:
            发言顺序列表
        """
        try:
            # 默认发言顺序：队长先发言,然后按玩家 ID 顺序
            speaking_order = [state.leader_id]
            
            # 添加其他玩家
            for agent in self.agents:
                player_id = agent.player_id
                if player_id != state.leader_id:
                    speaking_order.append(player_id)
            
            return speaking_order
        except Exception as e:
            self.logger.error(f"确定发言顺序时出错：{e}")
            #  fallback: 返回所有玩家 ID 按顺序
            return [agent.player_id for agent in self.agents]
    

    
    def _generate_structured_summary(self, discussion_records: List[str]) -> str:
        """
        生成结构化的讨论总结
        
        Args:
            discussion_records: 讨论记录
            
        Returns:
            结构化的讨论总结
        """
        if not discussion_records:
            return ""
        
        # 分析讨论内容
        analysis = self._analyze_discussion_content(discussion_records)
        
        # 构建结构化总结
        summary = "# 讨论分析\n"
        
        # 支持和反对的分析
        if analysis.get("support_count", 0) > 0:
            summary += f"## 支持观点\n"
            for player, reason in analysis.get("support_reasons", {}).items():
                summary += f"- {player}：{reason}\n"
        
        if analysis.get("oppose_count", 0) > 0:
            summary += f"\n## 反对观点\n"
            for player, reason in analysis.get("oppose_reasons", {}).items():
                summary += f"- {player}：{reason}\n"
        
        # 关键问题分析
        if analysis.get("key_issues"):
            summary += f"\n## 关键问题\n"
            for issue in analysis.get("key_issues", []):
                summary += f"- {issue}\n"
        
        # 潜在风险
        if analysis.get("potential_risks"):
            summary += f"\n## 潜在风险\n"
            for risk in analysis.get("potential_risks", []):
                summary += f"- {risk}\n"
        
        # 讨论深度评估
        summary += f"\n## 讨论评估\n"
        summary += f"- 讨论深度：{analysis.get('depth_score', 0)}/5\n"
        summary += f"- 逻辑推理：{analysis.get('reasoning_score', 0)}/5\n"
        summary += f"- 信息完整性：{analysis.get('info_score', 0)}/5\n"
        
        return summary
    
    def _analyze_discussion_content(self, discussion_records: List[str]) -> Dict[str, Any]:
        """
        分析讨论内容
        
        Args:
            discussion_records: 讨论记录
            
        Returns:
            分析结果
        """
        analysis = {
            "support_count": 0,
            "oppose_count": 0,
            "support_reasons": {},
            "oppose_reasons": {},
            "key_issues": [],
            "potential_risks": [],
            "depth_score": 0,
            "reasoning_score": 0,
            "info_score": 0
        }
        
        # 支持和反对的关键词
        support_keywords = ["支持", "同意", "可行", "好", "合理", "赞成", "通过", "可以"]
        oppose_keywords = ["反对", "不同意", "不行", "不好", "不合理", "不赞成", "否决", "有问题"]
        risk_keywords = ["风险", "问题", "担忧", "怀疑", "可能", "如果", "失败", "坏人"]
        reasoning_keywords = ["因为", "所以", "如果", "可能", "应该", "分析", "推理", "认为", "建议"]
        
        # 分析每条发言
        for record in discussion_records:
            if "：" in record:
                parts = record.split("：", 1)
                if len(parts) == 2:
                    player = parts[0].strip()
                    content = parts[1].strip()
                    
                    # 检查支持/反对
                    has_support = any(keyword in content for keyword in support_keywords)
                    has_oppose = any(keyword in content for keyword in oppose_keywords)
                    
                    if has_support:
                        analysis["support_count"] += 1
                        analysis["support_reasons"][player] = content
                    elif has_oppose:
                        analysis["oppose_count"] += 1
                        analysis["oppose_reasons"][player] = content
                    
                    # 检查风险
                    if any(keyword in content for keyword in risk_keywords):
                        analysis["potential_risks"].append(f"{player} 提到的风险：{content}")
                    
                    # 检查推理
                    has_reasoning = any(keyword in content for keyword in reasoning_keywords)
                    if has_reasoning:
                        analysis["reasoning_score"] += 1
        
        # 计算讨论深度
        analysis["depth_score"] = min(5, len(analysis["key_issues"]) + len(analysis["potential_risks"]))
        analysis["reasoning_score"] = min(5, analysis["reasoning_score"])
        analysis["info_score"] = min(5, len(discussion_records))
        
        # 提取关键问题
        for record in discussion_records:
            if "问题" in record or "分析" in record or "认为" in record:
                analysis["key_issues"].append(record)
        
        # 限制关键问题数量
        analysis["key_issues"] = analysis["key_issues"][:5]
        analysis["potential_risks"] = analysis["potential_risks"][:5]
        
        return analysis
    
    def format_discussion_history(self, discussion_records: List[str]) -> str:
        """
        格式化讨论历史
        
        Args:
            discussion_records: 讨论记录列表
            
        Returns:
            格式化后的讨论历史
        """
        return "\n".join(discussion_records)
    
    def compress_discussion_history(self, discussion_history: str, max_length: int = 500) -> str:
        """
        压缩讨论历史,确保不超出模型上下文窗口
        
        Args:
            discussion_history: 讨论历史
            max_length: 最大长度
            
        Returns:
            压缩后的讨论历史
        """
        if not discussion_history:
            return ""
        
        if len(discussion_history) <= max_length:
            return discussion_history
        
        # 按行分割
        lines = discussion_history.split('\n')
        # 过滤空行
        lines = [line for line in lines if line.strip()]
        
        compressed_lines = []
        current_length = 0
        
        # 保留最新的发言
        for line in reversed(lines):
            line_length = len(line) + 1  # 加 1 是为了换行符
            if current_length + line_length <= max_length:
                compressed_lines.insert(0, line)
                current_length += line_length
            else:
                break
        
        # 添加省略提示
        if len(compressed_lines) < len(lines):
            compressed_lines.insert(0, "[之前的讨论已省略]")
        
        return "\n".join(compressed_lines)
    
    def summarize_discussion_history(self, discussion_history: str, max_length: int = 300) -> str:
        """
        总结讨论历史,提取关键信息
        
        Args:
            discussion_history: 讨论历史
            max_length: 最大长度
            
        Returns:
            总结后的讨论历史
        """
        if not discussion_history:
            return ""
        
        if len(discussion_history) <= max_length:
            return discussion_history
        
        # 按行分割
        lines = discussion_history.split('\n')
        # 过滤空行
        lines = [line for line in lines if line.strip()]
        
        # 提取关键信息：每个玩家的主要观点
        player_opinions = {}
        for line in lines:
            if "：" in line:
                parts = line.split("：", 1)
                if len(parts) == 2:
                    player_info = parts[0].strip()
                    opinion = parts[1].strip()
                    # 提取玩家ID信息（支持两种格式：带角色和不带角色）
                    player_match = re.search(r'玩家 (\d+)', player_info)
                    if player_match:
                        player_id = player_match.group(1)
                        if player_id not in player_opinions:
                            player_opinions[player_id] = {"opinions": []}
                        # 只保留每个玩家的最新观点
                        player_opinions[player_id]["opinions"] = [opinion]
        
        # 构建总结
        summary_lines = []
        for player_id, info in player_opinions.items():
            opinions = info["opinions"]
            if opinions:
                summary_lines.append(f"玩家 {player_id}：{opinions[-1]}")
        
        # 压缩总结
        summary = "\n".join(summary_lines)
        if len(summary) > max_length:
            # 如果总结仍然过长,保留最新的几个发言
            summary_lines = summary_lines[-3:]
            summary = "\n".join(summary_lines)
            if len(summary) > max_length:
                # 进一步压缩
                summary = summary[:max_length-3] + "..."
        
        return summary
