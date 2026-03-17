# engine/game_engine.py
from typing import List, Dict, Any, TYPE_CHECKING
import asyncio
from datetime import datetime
import json

from engine.game_state import GameState
from dispatcher.dispatcher import Dispatcher
from agents.discussion_manager import DiscussionManager
from prompt.prompt_engine import PromptEngine
from config.logging_config import LoggingConfig

if TYPE_CHECKING:
    from agents.player_agent import PlayerAgent

# 导入新模块
from engine.state_manager import StateManager
from engine.decision_manager import DecisionManager
from engine.rule_engine import RuleEngine
from engine.storage_manager import StorageManager

# 导入插件系统
from plugins.plugin_manager import PluginManager

class GameEngine:
    def __init__(self, agents: List['PlayerAgent']):
        self.agents = agents
        self.num_players = len(agents)
        # 初始化各管理器
        self.state_manager = StateManager(num_players=self.num_players)
        # 初始化插件管理器
        self.plugin_manager = PluginManager()
        # 加载插件
        self.plugin_manager.load_plugins()
        # 初始化提示词引擎
        self.prompt_engine = PromptEngine(plugin_manager=self.plugin_manager)
        # 初始化决策管理器
        self.decision_manager = DecisionManager(agents=agents, prompt_engine=self.prompt_engine, plugin_manager=self.plugin_manager)
        # 初始化其他管理器
        self.rule_engine = RuleEngine()
        self.storage_manager = StorageManager()
        # 初始化讨论管理器
        self.discussion_manager = DiscussionManager(agents)
        # 更新所有agents的prompt_engine属性
        for agent in agents:
            agent.prompt_engine = self.prompt_engine
        # 获取日志记录器
        self.logger = LoggingConfig.get_logger(__name__)
        # 获取游戏状态
        self.state = self.state_manager.get_state()
        # 游戏时间
        self.game_start_time = datetime.now()
        self.game_end_time = None


    async def start_game(self):
        """
        开始游戏
        """
        self.logger.info("游戏开始")
        self.logger.info(f"玩家人数：{self.num_players}")
        
        # 打印所有玩家的角色信息
        self.logger.info("\n角色分配：")
        for agent in self.agents:
            player_id = agent.player_id
            role = self.state.roles.get(player_id)
            nickname = agent.nickname
            self.logger.info(f"玩家 {player_id}：{role} (昵称：{nickname})")
        
        # 调用插件的on_game_start方法
        self.plugin_manager.on_game_start(self.state)

        # 获取最大轮数配置
        max_rounds = self.rule_engine.get_max_rounds()
        
        for _ in range(max_rounds):  # 最多max_rounds轮
            if self.state.game_over:
                break
            await self.run_round()
        # 如果蓝方成功3次,游戏结束,刺客选择刺杀梅林
        if self.state.blue_score == 3:
            await self.assassination_phase()

        await self.end_game()

    async def generate_game_summary(self, game_id: int, winner: str):
        """
        生成游戏总结
        
        Args:
            game_id: 游戏ID
            winner: 获胜方
            
        Returns:
            Dict[str, Any]: 游戏总结数据
        """
        try:
            # 构建游戏总结的提示词
            prompt = self._generate_summary_prompt(winner)
            
            # 使用第一个AI玩家的LLM来生成总结
            if self.agents:
                llm = self.agents[0].llm
                summary_raw = await llm.generate(prompt)
                
                # 解析总结结果
                summary = self._parse_summary_result(summary_raw, winner)
                
                # 保存总结到数据库
                llm_model = getattr(llm, 'model', 'default')
                self.storage_manager.save_game_summary(game_id, summary, llm_model)
                
                # 记录日志
                self.logger.info("\n=== 游戏总结 ===")
                self.logger.info(f"获胜方：{winner}")
                self.logger.info(f"总结生成：成功")
                self.logger.info(f"总结内容：{summary['summary']}")
                
                return summary
        except Exception as e:
            self.logger.error(f"生成游戏总结失败：{e}")
            # 生成默认总结
            # 根据获胜方生成正确的总结文本
            if winner == "蓝方（好人）":
                summary_text = f"蓝方以 {self.state.blue_score}:{self.state.red_score} 的比分获胜，游戏过程中团队配合默契，关键决策正确。"
            elif winner == "红方（坏人）":
                summary_text = f"红方以 {self.state.red_score}:{self.state.blue_score} 的比分获胜，游戏过程中策略运用得当，成功阻止了蓝方的任务。"
            else:
                summary_text = f"游戏以 {self.state.blue_score}:{self.state.red_score} 的比分结束，{winner} 获胜。"
            
            default_summary = {
                "winner": winner,
                "basic_info": {
                    "num_players": self.num_players,
                    "game_duration": str(self.game_end_time - self.game_start_time),
                    "start_time": self.game_start_time.isoformat(),
                    "end_time": self.game_end_time.isoformat()
                },
                "player_performance": {},
                "key_moments": [],
                "summary": summary_text
            }
            self.storage_manager.save_game_summary(game_id, default_summary, "default")
            return default_summary
    
    def _generate_summary_prompt(self, winner: str) -> str:
        """
        生成游戏总结的提示词
        
        Args:
            winner: 获胜方
            
        Returns:
            str: 提示词
        """
        # 构建游戏基本信息
        game_info = f"游戏规模：{self.num_players}人局\n"
        game_info += f"最终结果：{winner}\n"
        game_info += f"游戏轮次：{len(self.state.rounds_log)}轮\n"
        game_info += f"比分：蓝方 {self.state.blue_score} : 红方 {self.state.red_score}\n"
        
        # 构建角色分配信息
        roles_info = "角色分配：\n"
        for player_id, role in self.state.roles.items():
            agent = next((a for a in self.agents if a.player_id == player_id), None)
            nickname = agent.nickname if agent else f"AI_{player_id}"
            roles_info += f"玩家 {player_id}：{role} (昵称：{nickname})\n"
        
        # 构建轮次信息
        rounds_info = "轮次详情：\n"
        for i, round_log in enumerate(self.state.rounds_log):
            round_num = i + 1
            rounds_info += f"第 {round_num} 轮：\n"
            
            # 队长信息
            leader_id = round_log.get('leader_id', '未知')
            rounds_info += f"  队长：{leader_id}\n"
            
            # 队伍信息
            if 'phases' in round_log and 'team_selection' in round_log['phases']:
                team_selection = round_log['phases']['team_selection']
                if isinstance(team_selection, dict) and 'final' in team_selection and 'team' in team_selection['final']:
                    team = team_selection['final']['team']
                    rounds_info += f"  队伍：{team}\n"
            
            # 任务结果
            if 'phases' in round_log and 'mission' in round_log['phases']:
                mission = round_log['phases']['mission']
                if isinstance(mission, dict) and 'result' in mission:
                    success = mission['result'].get('success', False)
                    rounds_info += f"  任务结果：{'成功' if success else '失败'}\n"
        
        # 构建刺杀信息
        assassination_info = ""
        if hasattr(self.state, 'assassination_target') and self.state.assassination_target:
            target = self.state.assassination_target
            success = getattr(self.state, 'assassination_success', False)
            assassination_info = f"刺杀结果：刺客刺杀玩家 {target}，{'成功' if success else '失败'}\n"
        
        # 构建完整提示词
        # 使用普通字符串而不是f-string来避免JSON格式中的大括号被解析
        prompt = """
# 阿瓦隆游戏总结

请为以下阿瓦隆游戏生成详细的总结报告，包括：

1. 游戏基本情况：游戏规模、最终结果、比分等
2. 玩家表现分析：每个玩家的表现评估，谁表现最好，谁表现一般
3. 关键转折点：游戏中的关键决策和转折点
4. 游戏亮点：玩家的精彩表现和策略
5. 总结评价：对整个游戏的评价

# 游戏数据

"""
        prompt += game_info
        prompt += "\n"
        prompt += roles_info
        prompt += "\n"
        prompt += rounds_info
        prompt += "\n"
        prompt += assassination_info
        prompt += "\n"
        prompt += """
# 输出格式
请以JSON格式输出，包含以下字段：
{
  "winner": "获胜方",
  "basic_info": {
    "num_players": 玩家人数,
    "game_duration": "游戏时长",
    "start_time": "开始时间",
    "end_time": "结束时间"
  },
  "player_performance": {
    "player_id": {
      "role": "角色",
      "nickname": "昵称",
      "performance": "表现评价",
      "key_contributions": ["关键贡献1", "关键贡献2"]
    }
  },
  "key_moments": ["关键事件1", "关键事件2"],
  "highlights": ["亮点1", "亮点2"],
  "summary": "总结评价"
}
"""
        
        return prompt
    
    def _parse_summary_result(self, summary_raw: Any, winner: str) -> Dict[str, Any]:
        """
        解析总结结果
        
        Args:
            summary_raw: 原始总结结果
            winner: 获胜方
            
        Returns:
            Dict[str, Any]: 解析后的总结数据
        """
        import json
        
        try:
            # 记录原始总结结果
            self.logger.debug(f"原始总结结果：{summary_raw}")
            
            # 尝试解析为JSON
            if isinstance(summary_raw, str):
                # 提取JSON部分
                if '{' in summary_raw and '}' in summary_raw:
                    start = summary_raw.find('{')
                    end = summary_raw.rfind('}') + 1
                    summary_json = summary_raw[start:end]
                    self.logger.debug(f"提取的JSON：{summary_json}")
                    summary = json.loads(summary_json)
                    
                    # 验证总结数据是否完整
                    if self._validate_summary(summary):
                        return summary
                    else:
                        self.logger.warning("总结数据不完整，使用默认总结")
            elif isinstance(summary_raw, dict):
                if 'content' in summary_raw:
                    content = summary_raw['content']
                    if isinstance(content, str) and '{' in content and '}' in content:
                        start = content.find('{')
                        end = content.rfind('}') + 1
                        summary_json = content[start:end]
                        self.logger.debug(f"提取的JSON：{summary_json}")
                        summary = json.loads(summary_json)
                        
                        # 验证总结数据是否完整
                        if self._validate_summary(summary):
                            return summary
                        else:
                            self.logger.warning("总结数据不完整，使用默认总结")
        except Exception as e:
            self.logger.error(f"解析总结结果失败：{e}")
        
        # 生成详细的默认总结
        player_performance = {}
        for player_id, role in self.state.roles.items():
            agent = next((a for a in self.agents if a.player_id == player_id), None)
            nickname = agent.nickname if agent else f"AI_{player_id}"
            
            # 根据角色和表现生成更详细的评价
            performance, contributions = self._analyze_player_performance(player_id, role)
            
            player_performance[player_id] = {
                "role": role,
                "nickname": nickname,
                "performance": performance,
                "key_contributions": contributions
            }
        
        # 生成关键事件和亮点
        key_moments = self._generate_key_moments()
        highlights = self._generate_highlights()
        
        # 根据获胜方生成正确的总结文本
        if winner == "蓝方（好人）":
            summary_text = f"蓝方以 {self.state.blue_score}:{self.state.red_score} 的比分获胜，游戏过程中团队配合默契，关键决策正确。"
        elif winner == "红方（坏人）":
            summary_text = f"红方以 {self.state.red_score}:{self.state.blue_score} 的比分获胜，游戏过程中策略运用得当，成功阻止了蓝方的任务。"
        else:
            summary_text = f"游戏以 {self.state.blue_score}:{self.state.red_score} 的比分结束，{winner} 获胜。"
        
        default_summary = {
            "winner": winner,
            "basic_info": {
                "num_players": self.num_players,
                "game_duration": str(self.game_end_time - self.game_start_time),
                "start_time": self.game_start_time.isoformat(),
                "end_time": self.game_end_time.isoformat()
            },
            "player_performance": player_performance,
            "key_moments": key_moments,
            "highlights": highlights,
            "summary": summary_text
        }
        
        return default_summary
    
    def _validate_summary(self, summary: Dict[str, Any]) -> bool:
        """
        验证总结数据是否完整
        
        Args:
            summary: 总结数据
            
        Returns:
            bool: 是否完整
        """
        required_fields = ['winner', 'basic_info', 'player_performance', 'key_moments', 'highlights', 'summary']
        for field in required_fields:
            if field not in summary:
                return False
        
        # 检查player_performance是否有内容
        if not summary.get('player_performance'):
            return False
        
        # 检查key_moments和highlights是否有内容
        if not summary.get('key_moments') and not summary.get('highlights'):
            return False
        
        return True
    
    def _analyze_player_performance(self, player_id: int, role: str) -> tuple:
        """
        分析玩家表现
        
        Args:
            player_id: 玩家ID
            role: 角色
            
        Returns:
            tuple: (表现评价, 关键贡献)
        """
        contributions = []
        
        # 根据角色和游戏表现分析
        if role == 'Merlin':
            # 检查梅林是否成功隐藏
            if not hasattr(self.state, 'assassination_target') or self.state.assassination_target != player_id:
                performance = "表现优秀"
                contributions.append("成功隐藏身份，避免被刺客刺杀")
            else:
                performance = "表现一般"
                contributions.append("身份被刺客识破")
        elif role == 'Percival':
            performance = "表现良好"
            contributions.append("积极参与任务，支持好人队伍")
        elif role == 'Good':
            performance = "表现良好"
            contributions.append("积极参与任务，投成功票")
        elif role == 'Morgana':
            performance = "表现一般"
            contributions.append("尝试伪装成好人")
        elif role == 'Assassin':
            # 检查刺客是否成功刺杀梅林
            if hasattr(self.state, 'assassination_target') and self.state.assassination_target == next((pid for pid, r in self.state.roles.items() if r == 'Merlin'), None):
                if getattr(self.state, 'assassination_success', False):
                    performance = "表现优秀"
                    contributions.append("成功刺杀梅林")
                else:
                    performance = "表现一般"
                    contributions.append("刺杀目标错误")
            else:
                performance = "表现较差"
                contributions.append("未识别出梅林")
        else:
            performance = "表现良好"
            contributions.append("参与游戏")
        
        return performance, contributions
    
    def _generate_key_moments(self) -> list:
        """
        生成关键事件
        
        Returns:
            list: 关键事件列表
        """
        key_moments = []
        
        # 分析轮次记录，提取关键事件
        for i, round_log in enumerate(self.state.rounds_log):
            round_num = i + 1
            
            # 检查队伍选择
            if 'phases' in round_log and 'team_selection' in round_log['phases']:
                team_selection = round_log['phases']['team_selection']
                if isinstance(team_selection, dict) and 'final' in team_selection and 'team' in team_selection['final']:
                    team = team_selection['final']['team']
                    key_moments.append(f"第{round_num}轮：队长选择队伍 {team}")
            
            # 检查任务结果
            if 'phases' in round_log and 'mission' in round_log['phases']:
                mission = round_log['phases']['mission']
                if isinstance(mission, dict) and 'result' in mission:
                    success = mission['result'].get('success', False)
                    if success:
                        key_moments.append(f"第{round_num}轮：任务成功")
                    else:
                        key_moments.append(f"第{round_num}轮：任务失败")
        
        # 检查刺杀事件
        if hasattr(self.state, 'assassination_target') and self.state.assassination_target:
            target = self.state.assassination_target
            success = getattr(self.state, 'assassination_success', False)
            key_moments.append(f"刺杀阶段：刺客选择刺杀玩家 {target}，{'成功' if success else '失败'}")
        
        return key_moments
    
    def _generate_highlights(self) -> list:
        """
        生成游戏亮点
        
        Returns:
            list: 亮点列表
        """
        highlights = []
        
        # 分析游戏表现，提取亮点
        if self.state.blue_score >= 3:
            highlights.append("蓝方团队配合默契，连续完成任务")
        
        if not getattr(self.state, 'assassination_success', False):
            highlights.append("梅林成功隐藏身份，避免被刺杀")
        
        # 检查是否有全票通过的情况
        for i, round_log in enumerate(self.state.rounds_log):
            if 'phases' in round_log and 'voting' in round_log['phases']:
                voting = round_log['phases']['voting']
                if isinstance(voting, dict):
                    # 检查是否全票通过
                    all_approve = True
                    for vote in voting.values():
                        if isinstance(vote, dict) and vote.get('vote') is not True:
                            all_approve = False
                            break
                    if all_approve:
                        highlights.append(f"第{i+1}轮：全票通过队伍")
        
        return highlights
    
    async def end_game(self):
        """
        结束游戏
        """
        # 如果已经在刺杀阶段设置了胜利方,就使用那个结果
        if hasattr(self.state, 'winner') and self.state.winner:
            winner = self.state.winner
        else:
            # 根据阿瓦隆游戏规则判断获胜方
            winner = self.state_manager.get_winner()
        
        self.state.winner = winner
        self.state.game_over = True
        self.game_end_time = datetime.now()
        
        self.logger.info("\n游戏结束")
        self.logger.info(f"胜利方：{winner}")
        
        # 保存到 SQLite
        try:
            game_id = self.storage_manager.save_game(
                self.num_players, 
                self.game_start_time.isoformat(), 
                self.game_end_time.isoformat(), 
                winner
            )
            # 构建玩家昵称字典
            player_nicknames = {agent.player_id: agent.nickname for agent in self.agents}
            self.storage_manager.save_players(game_id, self.state.roles, player_nicknames)
            self.storage_manager.save_rounds(game_id, self.state.rounds_log)
            
            # 生成并保存游戏总结
            await self.generate_game_summary(game_id, winner)
        except Exception as e:
            self.logger.error(f"保存游戏数据失败：{e}")

    async def assassination_phase(self):
        """
        刺客选择刺杀梅林
        """
        if self.state.assassination_attempted:
            return  # 只能执行一次

        # 找刺客
        assassin_id = None
        for pid, role in self.state.roles.items():
            if role == "Assassin":
                assassin_id = pid
                break

        if assassin_id is None:
            return

        # 刺客选择刺杀对象
        target_player, result = await self.decision_manager.assassinate(self.state, assassin_id)
        self.state.assassination_target = target_player

        # 判定刺杀结果
        success = self.rule_engine.check_assassination_success(self.state.roles, target_player)
        self.state.assassination_attempted = True

        if success:
            # 梅林被刺杀,坏人直接获胜
            self.state.winner = "红方（坏人）"
            self.state.assassination_success = True
            self.state.game_over = True
            self.logger.info(f"刺客刺杀成功！玩家 {target_player} 是梅林,红方获胜")
        else:
            # 刺杀失败,蓝方胜利,但不在这里显示胜利信息
            # 胜利信息会在 end_game 中统一显示
            self.logger.info(f"刺客刺杀失败！玩家 {target_player} 不是梅林")

    async def run_round(self):
        """
        运行一轮游戏
        """
        state = self.state
        round_no = state.round
        
        # 每轮开始时清空投票历史
        state.vote_history = []
        
        # 获取当前轮次的队伍大小
        team_size = self.rule_engine.get_team_size(self.num_players, round_no)

        self.logger.info(f"\n=== 第 {round_no} 轮 ===")
        
        # 调用插件的on_round_start方法
        self.plugin_manager.on_round_start(state, round_no)
        
        # 检查是否需要强制发车,在某一轮次组队失败5次后,第六人队伍直接执行任务
        force_mission = getattr(state, 'force_mission', False)
        
        if force_mission:
            self.logger.info(f"当前队长：{state.leader_id}")
            self.logger.info(f"本轮需要选择 {team_size} 人队伍")
            self.logger.info(f"当前比分：蓝方 {state.blue_score} : 红方 {state.red_score}")
            # 队长选择出征队伍
            team, team_raw = await self.decision_manager.select_team(state, state.leader_id)
            await self._handle_force_mission(state, state.leader_id, team, team_raw)
        else:
            # 在同一轮中循环,直到有一个队伍被通过或者达到5次失败的限制
            while True:
                # 再次检查是否需要强制发车（可能在上一次循环中设置）
                force_mission = getattr(state, 'force_mission', False)
                if force_mission:
                    self.logger.info(f"当前队长：{state.leader_id}")
                    self.logger.info(f"本轮需要选择 {team_size} 人队伍")
                    self.logger.info(f"当前比分：蓝方 {state.blue_score} : 红方 {state.red_score}")
                    # 队长选择出征队伍
                    team, team_raw = await self.decision_manager.select_team(state, state.leader_id)
                    await self._handle_force_mission(state, state.leader_id, team, team_raw)
                    break
                
                self.logger.info(f"当前队长：{state.leader_id}")
                self.logger.info(f"本轮需要选择 {team_size} 人队伍")
                self.logger.info(f"当前比分：蓝方 {state.blue_score} : 红方 {state.red_score}")
                # 队长选择出征队伍
                team, team_raw = await self.decision_manager.select_team(state, state.leader_id)
                # 处理正常任务流程
                mission_executed = await self._handle_normal_mission(state, team, team_raw)
                if mission_executed:
                    # 任务执行成功,结束本轮循环
                    break

    async def _handle_force_mission(self, state: GameState, leader_id: int, team: List[int], team_raw: Dict[str, Any]):
        """
        处理强制发车情况
        """
        # 强制发车,跳过投票
        self.logger.info("强制发车：连续5次投票失败,第六人队伍直接执行任务")
        # 清除强制发车标记
        delattr(state, 'force_mission')
        
        # 执行任务
        await self._execute_mission_and_handle_results(state, leader_id, team, team_raw, {}, {})

    async def discussion_phase(self, state: GameState, team: List[int]) -> str:
        """
        执行讨论阶段
        
        Args:
            state: 游戏状态
            team: 出征队伍
            
        Returns:
            讨论记录
        """
        # 使用讨论管理器管理讨论过程
        discussion_history = await self.discussion_manager.manage_discussion(state, team)
        
        # 总结讨论历史,提取关键信息
        summarized_history = self.discussion_manager.summarize_discussion_history(discussion_history)
        
        # 压缩讨论历史,确保不超出模型上下文窗口
        compressed_history = self.discussion_manager.compress_discussion_history(summarized_history)
        
        return compressed_history

    async def _handle_team_adjustment(self, state: GameState, original_team: List[int], discussion_history: str) -> List[int]:
        """
        处理队长调整队伍的步骤
        
        Args:
            state: 游戏状态
            original_team: 原始队伍
            discussion_history: 讨论历史
            
        Returns:
            List[int]: 调整后的队伍
        """
        leader_id = state.leader_id
        team_size = len(original_team)
        
        self.logger.info(f"\n--- 队长调整队伍阶段 ---")
        self.logger.info(f"当前队长：{leader_id}")
        self.logger.info(f"原始队伍：{original_team}")
        
        try:
            # 生成队长调整队伍的提示词（使用PromptEngine）
            prompt = self.prompt_engine.generate_team_adjustment_prompt(
                state=state,
                leader_id=leader_id,
                original_team=original_team,
                discussion_history=discussion_history
            )
            
            # 找到队长的Agent
            leader_agent = next((agent for agent in self.agents if agent.player_id == leader_id), None)
            if not leader_agent:
                self.logger.error(f"未找到队长 {leader_id} 的Agent")
                return original_team
            
            # 调用LLM生成调整后的队伍
            llm_output = await leader_agent.llm.generate(prompt)
            
            # 解析调整后的队伍
            adjusted_team = self._parse_adjusted_team(llm_output, original_team, team_size)
            
            # 验证队伍有效性
            if self._is_valid_team(adjusted_team, team_size, state.num_players):
                self.logger.info(f"队长调整后的队伍：{adjusted_team}")
                return adjusted_team
            else:
                self.logger.warning(f"调整后的队伍无效，使用原始队伍：{original_team}")
                return original_team
        except Exception as e:
            self.logger.error(f"队长调整队伍时出错：{e}")
            return original_team
    
    # 移除了_generate_team_adjustment_prompt方法，改为使用PromptEngine中的方法
    
    def _parse_adjusted_team(self, llm_output: Any, original_team: List[int], team_size: int) -> List[int]:
        """
        解析调整后的队伍
        
        Args:
            llm_output: LLM输出
            original_team: 原始队伍
            team_size: 队伍大小
            
        Returns:
            List[int]: 调整后的队伍
        """
        import json
        
        try:
            # 尝试解析为JSON
            if isinstance(llm_output, str):
                # 提取JSON部分
                if '{' in llm_output and '}' in llm_output:
                    start = llm_output.find('{')
                    end = llm_output.rfind('}') + 1
                    json_str = llm_output[start:end]
                    data = json.loads(json_str)
                    if "adjusted_team" in data:
                        return data["adjusted_team"]
            elif isinstance(llm_output, dict):
                if "adjusted_team" in llm_output:
                    return llm_output["adjusted_team"]
                elif "content" in llm_output:
                    content = llm_output["content"]
                    if isinstance(content, str) and '{' in content and '}' in content:
                        start = content.find('{')
                        end = content.rfind('}') + 1
                        json_str = content[start:end]
                        data = json.loads(json_str)
                        if "adjusted_team" in data:
                            return data["adjusted_team"]
        except Exception as e:
            self.logger.error(f"解析调整后的队伍失败：{e}")
        
        return original_team
    
    def _is_valid_team(self, team: List[int], team_size: int, num_players: int) -> bool:
        """
        验证队伍是否有效
        
        Args:
            team: 队伍列表
            team_size: 队伍大小要求
            num_players: 玩家总数
            
        Returns:
            bool: 是否有效
        """
        if not isinstance(team, list):
            return False
        if len(team) != team_size:
            return False
        for player_id in team:
            if not isinstance(player_id, int):
                return False
            if player_id < 1 or player_id > num_players:
                return False
        # 检查是否有重复的玩家
        if len(set(team)) != len(team):
            return False
        return True
    
    async def _handle_normal_mission(self, state: GameState, team: List[int], team_raw: Dict[str, Any]) -> bool:
        """
        处理正常任务流程
        
        Returns:
            任务是否执行成功
        """
        # 2️⃣ 讨论阶段
        discussion_history = await self.discussion_phase(state, team)

        # 3️⃣ 队长调整队伍阶段
        adjusted_team = await self._handle_team_adjustment(state, team, discussion_history)

        # 4️⃣ 所有玩家投票
        votes, vote_raw = await self.decision_manager.vote(state, adjusted_team, discussion_history)

        # 5️⃣ 处理投票结果
        if not await self._handle_vote_result(state, votes):
            return False

        # 执行任务
        await self._execute_mission_and_handle_results(state, state.leader_id, adjusted_team, team_raw, votes, vote_raw)
        return True

    async def _execute_mission_and_handle_results(self, state: GameState, leader_id: int, team: List[int], 
                                                team_raw: Dict[str, Any], votes: Dict[int, bool], 
                                                vote_raw: Dict[int, Any]):
        """
        执行任务并处理结果
        """
        # 4️⃣ 执行任务
        mission_success, mission_raw = await self.decision_manager.execute_mission(state, team)

        # 更新比分
        self.state_manager.record_mission_result(mission_success)

        # 调用插件的on_mission方法
        self.plugin_manager.on_mission(state, team, mission_success)

        # 5️⃣ 记录本轮
        await self._record_round(state, leader_id, team, team_raw, votes, vote_raw, mission_success, mission_raw)

        # 调用插件的on_round_end方法
        self.plugin_manager.on_round_end(state, state.round)

        # 6️⃣ 胜负判定
        if self.state_manager.check_game_over():
            # 检查是否是蓝方胜利,如果是则触发刺杀阶段
            success_count = state.mission_results.count(True)
            if success_count >= 3:
                # 蓝方3轮成功,触发刺杀阶段
                await self.assassination_phase()
            state.game_over = True
            state.winner = self.state_manager.get_winner()
            return

        # 7️⃣ 进入下一轮
        self.state_manager.next_round()
    

    

    
    async def _handle_vote_result(self, state: GameState, votes: Dict[int, bool]) -> bool:
        """
        处理投票结果
        
        Args:
            state: 游戏状态
            votes: 投票结果
            
        Returns:
            是否继续执行任务
        """
        # 检查是否已经进行了5次投票失败
        max_failed_votes = self.rule_engine.get_max_failed_votes()
        failed_votes_count = sum(1 for v in state.vote_history if sum(v.values()) <= state.num_players // 2)
        
        # 投票失败 → 切队长,记录失败次数
        agree_count = sum(votes.values())
        if agree_count <= state.num_players // 2:
            if failed_votes_count >= max_failed_votes - 1:
                # 第5次失败,下一位队长（第六人）的队伍将强制发车
                self.logger.info(f"连续{failed_votes_count + 1}次投票失败,下一位队长的队伍将强制发车")
                state.next_leader()
                # 标记为需要强制发车
                setattr(state, 'force_mission', True)
                return False
            else:
                self.logger.info("投票未通过,进入下一位队长")
                state.next_leader()
                return False

        return True
    

    
    async def _record_round(self, state: GameState, leader_id: int, team: List[int], 
                          team_raw: Dict[str, Any], votes: Dict[int, bool], 
                          vote_raw: Dict[int, Any], mission_success: bool, 
                          mission_raw: Dict[int, Any]) -> None:
        """
        记录本轮
        
        Args:
            state: 游戏状态
            leader_id: 队长ID
            team: 出征队伍
            team_raw: 原始队伍选择结果
            votes: 投票结果
            vote_raw: 原始投票结果
            mission_success: 任务结果
            mission_raw: 原始任务结果
        """
        # 构建 team_selection 数据
        team_selection = {
            "actor": leader_id,
            "visible_state": state.get_public_state(),
            "private_state": {
                "role": state.roles.get(leader_id)
            },
            "llm_output": {
                "raw": team_raw,
                "parsed": {"team": team}
            },
            "final": {
                "team": team,
                "valid": True
            }
        }
        
        # 构建 votes 数据
        votes_data = {}
        for pid in range(1, state.num_players + 1):
            votes_data[pid] = {
                "actor": pid,
                "visible_state": state.get_public_state(),
                "private_state": {"role": state.roles.get(pid)},
                "llm_output": {"raw": vote_raw.get(pid), "parsed": votes.get(pid)},
                "final": votes.get(pid)
            }
        
        # 构建 mission 数据
        mission_data = {
            "participants": team,
            "actions": {},
            "result": {
                "success": mission_success,
                "fail_count": 0 if mission_success else 1
            }
        }
        
        # 记录本轮
        state.record_round(
            leader_id=leader_id,
            team_selection=team_selection,
            votes=votes_data,
            mission=mission_data
        )


    

    






