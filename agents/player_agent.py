# agents/player_agent.py

from typing import Any, Dict, List
import json

from prompt.prompt_engine import PromptEngine
from agents.memory_manager import MemoryManager


class PlayerAgent:
    """
    PlayerAgent = 一个 AI 玩家实例

    职责边界（非常重要）：
    - 不知道游戏全局规则
    - 不判断合法性
    - 不修改 GameState
    - 只做一件事：
        public_state + phase → 调用 LLM → 返回「原始 + 解析后」结果
    """

    def __init__(
        self,
        *,
        player_id: int,
        llm: Any,
        prompt_engine: PromptEngine,
        nickname: str = None,
    ):
        self.player_id = player_id
        self.llm = llm
        self.prompt_engine = prompt_engine
        self.nickname = nickname or f"AI_{player_id}"
        # 初始化记忆管理器
        self.memory_manager = MemoryManager(player_id)
        # 元认知相关属性
        self.performance_history = []  # 表现历史
        self.decision_quality_scores = []  # 决策质量分数
        self.reflection_depth = 0  # 反思深度


    # =========================
    # 核心统一入口
    # =========================

    async def act(
        self,
        *,
        phase: str,
        public_state: Dict,
    ) -> Dict:
        """
        统一行动入口

        返回结构（不裁决）：
        {
          "llm_raw": 原始输出（str / dict）
          "parsed_action": dict（尽量解析,但不保证合法）
        }
        """
        # 获取相关记忆
        context = {
            "role": public_state.get("self", {}).get("role", ""),
            "round": public_state.get("round", 1),
            "leader_id": public_state.get("leader_id", 1),
            "team": public_state.get("current_team", [])
        }
        relevant_memory = self.memory_manager.get_relevant_memory(context)
        
        # 将记忆添加到public_state中
        public_state_with_memory = public_state.copy()
        if relevant_memory:
            public_state_with_memory["memory"] = relevant_memory
        
        # 添加元认知分析
        metacognitive_analysis = self._analyze_performance()
        if metacognitive_analysis:
            public_state_with_memory["metacognition"] = metacognitive_analysis

        prompt = self.prompt_engine.generate(
            phase=phase,
            public_state=public_state_with_memory,
        )

        # 添加元认知提示词
        metacognitive_prompt = self._generate_metacognitive_prompt(phase, public_state_with_memory)
        prompt += f"\n\n{metacognitive_prompt}"

        llm_output = await self.llm.generate(prompt)

        parsed_action = self._parse_llm_output(llm_output)

        # 自我评估决策
        decision_quality = self._self_evaluate_decision(phase, parsed_action, public_state_with_memory)
        self.decision_quality_scores.append(decision_quality)

        # 存储决策记忆
        decision_description = self._get_decision_description(phase, parsed_action)
        if decision_description:
            self.memory_manager.add_decision_memory(
                decision_description,
                "待观察",  # 结果需要后续观察
                impact=0.6,
                quality=decision_quality
            )

        # 压缩记忆
        self.memory_manager.compress_memory()

        return {
            "llm_raw": llm_output,
            "parsed_action": parsed_action,
        }

    # =========================
    # 元认知功能
    # =========================

    def _self_evaluate_decision(self, phase: str, parsed_action: Dict, public_state: Dict) -> float:
        """
        自我评估决策质量
        
        Args:
            phase: 游戏阶段
            parsed_action: 解析后的动作
            public_state: 公共状态
            
        Returns:
            决策质量分数 (0-1)
        """
        # 基础分数
        base_score = 0.5
        
        # 根据阶段评估
        if phase == "vote":
            # 投票决策评估
            vote = parsed_action.get("vote", False)
            team = public_state.get("current_team", [])
            role = public_state.get("self", {}).get("role", "")
            
            # 评估投票合理性
            if role in ["Merlin", "Percival", "Good"]:
                # 好人投票评估
                if self._is_reasonable_good_vote(vote, team, public_state):
                    base_score += 0.3
            elif role in ["Assassin", "Bad", "Morgana", "Mordred"]:
                # 坏人投票评估
                if self._is_reasonable_evil_vote(vote, team, public_state):
                    base_score += 0.3
        
        elif phase == "team_choice":
            # 组队决策评估
            team = parsed_action.get("team_choice", [])
            role = public_state.get("self", {}).get("role", "")
            
            if role in ["Merlin", "Percival", "Good"]:
                # 好人组队评估
                if self._is_reasonable_good_team(team, public_state):
                    base_score += 0.3
            elif role in ["Assassin", "Bad", "Morgana", "Mordred"]:
                # 坏人组队评估
                if self._is_reasonable_evil_team(team, public_state):
                    base_score += 0.3
        
        # 评估决策的一致性
        consistency_score = self._evaluate_decision_consistency(phase, parsed_action)
        base_score += consistency_score * 0.2
        
        # 确保分数在0-1之间
        return max(0, min(1, base_score))

    def _reflect_on_decision(self, decision_description: str, outcome: str, impact: float):
        """
        反思决策结果
        
        Args:
            decision_description: 决策描述
            outcome: 决策结果
            impact: 影响程度
        """
        # 分析决策结果
        reflection = f"决策：{decision_description}\n结果：{outcome}\n影响：{impact}"
        
        # 提取经验教训
        lessons_learned = self._extract_lessons_learned(decision_description, outcome)
        if lessons_learned:
            reflection += f"\n经验教训：{lessons_learned}"
        
        # 存储反思记忆
        self.memory_manager.add_observation_memory(
            reflection,
            importance=impact
        )
        
        # 增加反思深度
        self.reflection_depth += 1

    def _analyze_performance(self) -> Dict:
        """
        分析整体表现
        
        Returns:
            表现分析结果
        """
        if not self.decision_quality_scores:
            return {
                "analysis": "这是你的第一次决策，请注意观察游戏发展。",
                "suggestions": ["仔细分析游戏规则", "观察其他玩家的行为", "根据角色目标做出决策"]
            }
        
        # 计算平均决策质量
        avg_quality = sum(self.decision_quality_scores) / len(self.decision_quality_scores)
        
        # 分析最近的决策趋势
        recent_scores = self.decision_quality_scores[-3:] if len(self.decision_quality_scores) >= 3 else self.decision_quality_scores
        trend = "上升" if recent_scores[-1] > recent_scores[0] else "下降" if recent_scores[-1] < recent_scores[0] else "稳定"
        
        # 生成分析和建议
        analysis = f"你的平均决策质量为 {avg_quality:.2f}，最近趋势呈{trend}。"
        suggestions = self._generate_performance_suggestions(avg_quality, trend)
        
        return {
            "analysis": analysis,
            "average_quality": avg_quality,
            "trend": trend,
            "suggestions": suggestions,
            "reflection_depth": self.reflection_depth
        }

    def _generate_metacognitive_prompt(self, phase: str, public_state: Dict) -> str:
        """
        生成元认知提示词
        
        Args:
            phase: 游戏阶段
            public_state: 公共状态
            
        Returns:
            元认知提示词
        """
        role = public_state.get("self", {}).get("role", "")
        
        prompt = "# 元认知反思"
        prompt += "\n在做出决策之前，请先反思以下问题："
        
        if phase == "vote":
            prompt += "\n1. 你之前的投票决策效果如何？"
            prompt += "\n2. 你是否过于保守或激进？"
            prompt += "\n3. 你是否充分考虑了其他玩家的观点？"
            prompt += "\n4. 你的投票是否符合你的角色目标？"
        elif phase == "team_choice":
            prompt += "\n1. 你之前的组队决策效果如何？"
            prompt += "\n2. 你是否过于信任某些玩家？"
            prompt += "\n3. 你是否充分考虑了队伍的平衡性？"
            prompt += "\n4. 你的选择是否会暴露你的身份？"
        elif phase == "mission":
            prompt += "\n1. 你之前的任务决策效果如何？"
            prompt += "\n2. 你是否过于明显地表现自己的阵营？"
            prompt += "\n3. 你是否考虑了任务结果对后续游戏的影响？"
            prompt += "\n4. 你的决策是否符合团队策略？"
        elif phase == "assassination":
            prompt += "\n1. 你之前的刺杀决策效果如何？"
            prompt += "\n2. 你是否充分分析了梅林的可能身份？"
            prompt += "\n3. 你是否考虑了刺杀失败的后果？"
            prompt += "\n4. 你的决策是否基于充分的证据？"
        
        prompt += f"\n\n作为{role}，请确保你的决策不仅符合当前局势，也能从长远角度有利于你的阵营。"
        
        return prompt

    # =========================
    # 辅助方法
    # =========================

    def _is_reasonable_good_vote(self, vote: bool, team: List[int], public_state: Dict) -> bool:
        """
        评估好人投票的合理性
        
        Args:
            vote: 投票结果
            team: 队伍
            public_state: 公共状态
            
        Returns:
            是否合理
        """
        # 简单评估逻辑，实际可以更复杂
        mission_results = public_state.get("mission_results", [])
        # 如果之前任务失败较多，好人应该更谨慎
        fail_count = mission_results.count(False)
        if fail_count >= 2 and vote:
            return False
        return True

    def _is_reasonable_evil_vote(self, vote: bool, team: List[int], public_state: Dict) -> bool:
        """
        评估坏人投票的合理性
        
        Args:
            vote: 投票结果
            team: 队伍
            public_state: 公共状态
            
        Returns:
            是否合理
        """
        # 简单评估逻辑，实际可以更复杂
        role = public_state.get("self", {}).get("role", "")
        # 坏人应该支持包含其他坏人的队伍
        return True

    def _is_reasonable_good_team(self, team: List[int], public_state: Dict) -> bool:
        """
        评估好人组队的合理性
        
        Args:
            team: 队伍
            public_state: 公共状态
            
        Returns:
            是否合理
        """
        # 简单评估逻辑，实际可以更复杂
        if not team:
            return False
        return True

    def _is_reasonable_evil_team(self, team: List[int], public_state: Dict) -> bool:
        """
        评估坏人组队的合理性
        
        Args:
            team: 队伍
            public_state: 公共状态
            
        Returns:
            是否合理
        """
        # 简单评估逻辑，实际可以更复杂
        if not team:
            return False
        return True

    def _evaluate_decision_consistency(self, phase: str, parsed_action: Dict) -> float:
        """
        评估决策一致性
        
        Args:
            phase: 游戏阶段
            parsed_action: 解析后的动作
            
        Returns:
            一致性分数 (0-1)
        """
        # 简单评估逻辑，实际可以更复杂
        return 0.5

    def _extract_lessons_learned(self, decision_description: str, outcome: str) -> str:
        """
        提取经验教训
        
        Args:
            decision_description: 决策描述
            outcome: 决策结果
            
        Returns:
            经验教训
        """
        if outcome == "成功":
            return "这个决策效果良好，值得在类似情况下参考。"
        elif outcome == "失败":
            return "这个决策效果不佳，需要在类似情况下避免。"
        else:
            return "需要进一步观察这个决策的长期效果。"

    def _generate_performance_suggestions(self, avg_quality: float, trend: str) -> List[str]:
        """
        生成表现建议
        
        Args:
            avg_quality: 平均决策质量
            trend: 趋势
            
        Returns:
            建议列表
        """
        suggestions = []
        
        if avg_quality < 0.5:
            suggestions.append("建议更仔细地分析游戏局势")
            suggestions.append("建议参考之前的成功经验")
            suggestions.append("建议更谨慎地做出决策")
        elif avg_quality < 0.7:
            suggestions.append("建议进一步提高决策的一致性")
            suggestions.append("建议更深入地分析其他玩家的行为")
            suggestions.append("建议更好地平衡短期和长期目标")
        else:
            suggestions.append("建议保持当前的决策质量")
            suggestions.append("建议尝试更创新的策略")
            suggestions.append("建议帮助其他玩家提高决策质量")
        
        if trend == "下降":
            suggestions.append("注意最近决策质量的下降趋势")
            suggestions.append("建议回顾最近的决策并找出问题")
        elif trend == "上升":
            suggestions.append("保持当前的良好趋势")
            suggestions.append("分析成功因素并继续保持")
        
        return suggestions

    # =========================
    # LLM 输出解析（非常克制）
    # =========================

    def _get_decision_description(self, phase: str, parsed_action: Dict) -> str:
        """
        根据阶段和解析后的动作生成决策描述
        
        Args:
            phase: 游戏阶段
            parsed_action: 解析后的动作
            
        Returns:
            决策描述字符串
        """
        if phase == "team_choice":
            team = parsed_action.get("team_choice", [])
            return f"选择队伍 {team}"
        elif phase == "vote":
            vote = parsed_action.get("vote", False)
            return f"投票 {'同意' if vote else '反对'}"
        elif phase == "mission":
            mission = parsed_action.get("mission", True)
            return f"任务 {'成功' if mission else '失败'}"
        elif phase == "assassination":
            target = parsed_action.get("target", 1)
            return f"刺杀玩家 {target}"
        elif phase == "discussion":
            content = parsed_action.get("content", "")[:50]  # 截取前50个字符
            return f"讨论：{content}..."
        return ""

    def _parse_llm_output(self, llm_output: Any) -> Dict:
        """
        尝试把 LLM 输出转成 dict
        ❗ 不做合法性判断
        """

        # 情况 1：FakeLLM / 某些 LLM 直接返回 dict
        if isinstance(llm_output, dict):
            return llm_output

        # 情况 2：字符串,尝试 JSON parse
        if isinstance(llm_output, str):
            text = llm_output.strip()

            try:
                return json.loads(text)
            except json.JSONDecodeError:
                # JSON 解析失败,兜底为空 dict
                return {}

        # 其他未知类型
        return {}