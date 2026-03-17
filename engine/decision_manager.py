# engine/decision_manager.py
from typing import Dict, Any, List, Optional, Tuple
from agents.player_agent import PlayerAgent
from prompt.prompt_engine import PromptEngine
from config.logging_config import LoggingConfig
from engine.game_state import GameState

# 导入错误处理模块
from utils.error_handler import DecisionError, handle_error
# 导入任务池
from utils.task_pool import get_task_pool
# 导入插件管理器
from plugins.plugin_manager import PluginManager

class DecisionManager:
    """
    AI决策管理器
    专门负责处理AI决策逻辑
    """
    def __init__(self, agents: List[PlayerAgent], prompt_engine: PromptEngine, plugin_manager: Optional[PluginManager] = None):
        """
        初始化决策管理器
        
        Args:
            agents: 玩家代理列表
            prompt_engine: 提示词引擎
            plugin_manager: 插件管理器
        """
        self.agents = agents
        self.prompt_engine = prompt_engine
        self.plugin_manager = plugin_manager
        self.logger = LoggingConfig.get_logger(__name__)
        # 获取任务池实例
        self.task_pool = get_task_pool()
    
    @handle_error(exception_classes=(Exception,), default_return=([1], {"team_choice": [1], "reason": "默认选择"}))
    async def select_team(self, state: GameState, leader_id: int) -> Tuple[List[int], Dict[str, Any]]:
        """
        队长选择出征队伍
        
        Args:
            state: 游戏状态
            leader_id: 队长ID
            
        Returns:
            Tuple[List[int], Dict[str, Any]]: 队伍和原始选择结果
        """
        leader = self.agents[leader_id - 1]
        # 生成队伍选择的 prompt
        prompt = self.prompt_engine.generate_team_prompt(state, leader_id)
        # 直接调用 LLM 生成响应
        team_raw = await leader.llm.generate(prompt)
        
        # 解析队伍选择结果
        team = self._parse_team_selection(team_raw, state, leader_id)
        
        # 打印队长选择队员的理由
        self.logger.info(f"出征队伍：{team}")
        if isinstance(team_raw, dict) and 'reason' in team_raw:
            self.logger.info(f"队长 {leader_id} 的选择理由：{team_raw['reason']}")
        else:
            self.logger.info(f"队长 {leader_id} 的选择理由：{team_raw}")
        
        return team, team_raw
    
    @handle_error(exception_classes=(Exception,), default_return=({1: True}, {1: {"vote": True, "reason": "默认投票"}}))
    async def vote(self, state: GameState, team: List[int], discussion_history: str = "") -> Tuple[Dict[int, bool], Dict[int, Any]]:
        """
        所有玩家投票
        
        Args:
            state: 游戏状态
            team: 出征队伍
            discussion_history: 讨论历史
            
        Returns:
            Tuple[Dict[int, bool], Dict[int, Any]]: 投票结果和原始投票结果
        """
        # 准备并行任务
        async def generate_vote(agent):
            # 生成投票的 prompt
            prompt = self.prompt_engine.generate_vote_prompt(state, team, agent.player_id, discussion_history)
            # 通过任务池调用 LLM
            return agent.player_id, await self.task_pool.submit(agent.llm.generate(prompt))
        
        # 并行执行所有LLM调用
        tasks = [generate_vote(agent) for agent in self.agents]
        results = await self.task_pool.map(tasks)
        
        # 整理结果
        vote_raw = {}
        for player_id, result in results:
            vote_raw[player_id] = result

        # 解析投票结果
        votes = self._parse_votes(vote_raw, state, team)
        
        agree_count = sum(votes.values())
        self.logger.info(f"投票结果：{votes}（同意 {agree_count} 票）")
        
        # 打印每个玩家的投票理由
        for pid in vote_raw:
            if isinstance(vote_raw[pid], dict) and 'reason' in vote_raw[pid]:
                self.logger.info(f"玩家 {pid} 的投票理由：{vote_raw[pid]['reason']}")
        
        # 将投票结果添加到vote_history中
        state.vote_history.append(votes)

        return votes, vote_raw
    
    @handle_error(exception_classes=(Exception,), default_return=(True, {1: {"success": True, "reason": "默认任务结果"}}))
    async def execute_mission(self, state: GameState, team: List[int]) -> Tuple[bool, Dict[int, Any]]:
        """
        执行任务,获取任务结果
        
        Args:
            state: 游戏状态
            team: 出征队伍
            
        Returns:
            Tuple[bool, Dict[int, Any]]: 任务结果和原始任务结果
        """
        # 准备并行任务
        async def execute_task(pid):
            # 获取玩家的agent
            agent = self.agents[pid - 1]
            # 生成任务执行的提示词
            prompt = self.prompt_engine.generate_mission_prompt(state, pid, team)
            # 通过任务池调用大模型生成响应
            result = await self.task_pool.submit(agent.llm.generate(prompt))
            # 解析结果
            success = self._parse_mission_result(result)
            # 提取任务执行理由
            reason = ""
            if isinstance(result, dict) and 'reason' in result:
                reason = result['reason']
            return pid, {"success": success, "reason": reason}
        
        # 并行执行所有LLM调用
        tasks = [execute_task(pid) for pid in team]
        results = await self.task_pool.map(tasks)
        
        # 整理结果
        mission_raw = {}
        for pid, result in results:
            mission_raw[pid] = result
        
        # 判定任务结果
        mission_success = self._determine_mission_result(mission_raw, state)
        
        # 打印任务详情
        self.logger.info("任务详情：")
        for pid, result in mission_raw.items():
            success = result.get("success", True)
            reason = result.get("reason", "无理由")
            self.logger.info(f"玩家 {pid}：{'成功' if success else '失败'} - {reason}")
        
        self.logger.info("任务成功" if mission_success else "任务失败")
        
        return mission_success, mission_raw
    
    @handle_error(exception_classes=(Exception,), default_return=(1, {"target": 1, "reason": "默认刺杀"}))
    async def assassinate(self, state: GameState, assassin_id: int) -> Tuple[int, Dict[str, Any]]:
        """
        刺客选择刺杀对象
        
        Args:
            state: 游戏状态
            assassin_id: 刺客ID
            
        Returns:
            Tuple[int, Dict[str, Any]]: 刺杀目标和原始刺杀结果
        """
        # 刺客选择刺杀对象
        assassin_agent = self.agents[assassin_id - 1]
        # 生成刺杀的 prompt
        prompt = self.prompt_engine.generate_assassination_prompt(state, assassin_id)
        # 直接调用 LLM 生成响应
        result = await assassin_agent.llm.generate(prompt)
        # 从结果中提取 target
        target_player = self._parse_assassination_target(result, len(self.agents))
        
        # 打印刺客刺杀的理由
        if isinstance(result, dict) and 'reason' in result:
            self.logger.info(f"刺客 {assassin_id} 的刺杀理由：{result['reason']}")
        else:
            self.logger.info(f"刺客 {assassin_id} 的刺杀理由：{result}")
        
        return target_player, result
    
    def _parse_team_selection(self, team_raw: Any, state: GameState, leader_id: int) -> List[int]:
        """
        解析队伍选择结果
        
        Args:
            team_raw: 原始队伍选择结果
            state: 游戏状态
            leader_id: 队长ID
            
        Returns:
            List[int]: 解析后的队伍
        """
        from engine.reducer import Reducer
        reducer = Reducer()
        return reducer.resolve_team(
            raw=team_raw,
            state=state,
            leader_id=leader_id
        )
    
    def _parse_votes(self, vote_raw: Dict[int, Any], state: GameState, team: List[int]) -> Dict[int, bool]:
        """
        解析投票结果
        
        Args:
            vote_raw: 原始投票结果
            state: 游戏状态
            team: 出征队伍
            
        Returns:
            Dict[int, bool]: 解析后的投票结果
        """
        from engine.reducer import Reducer
        reducer = Reducer()
        return reducer.resolve_votes(
            raw=vote_raw,
            state=state,
            team=team
        )
    
    def _parse_mission_result(self, result: Any) -> bool:
        """
        解析任务执行结果
        
        Args:
            result: LLM生成的任务执行结果
            
        Returns:
            bool: 任务是否成功
        """
        if isinstance(result, dict):
            # 检查 action 字段（根据 schema.json 的要求）
            if "action" in result:
                action = result["action"]
                if action == "fail":
                    return False
                elif action == "success":
                    return True
            # 兼容旧格式,检查 success 字段
            elif "success" in result:
                return bool(result["success"])
        # 默认返回成功（好人行为）
        return True
    
    def _determine_mission_result(self, mission_raw: Dict[int, Any], state: GameState) -> bool:
        """
        判定任务结果
        
        Args:
            mission_raw: 原始任务结果
            state: 游戏状态
            
        Returns:
            bool: 任务是否成功
        """
        from engine.reducer import Reducer
        reducer = Reducer()
        return reducer.resolve_mission(
            raw=mission_raw,
            state=state,
            team=list(mission_raw.keys())
        )
    
    def _parse_assassination_target(self, result: Any, max_players: int) -> int:
        """
        解析刺杀目标
        
        Args:
            result: LLM生成的刺杀结果
            max_players: 最大玩家数
            
        Returns:
            int: 刺杀目标
        """
        target_player = 1
        if isinstance(result, dict):
            if "target" in result:
                target = result["target"]
                try:
                    target_player = int(target)
                except (ValueError, TypeError):
                    pass
        # 确保目标玩家编号在有效范围内
        target_player = min(max(target_player, 1), max_players)
        return target_player
