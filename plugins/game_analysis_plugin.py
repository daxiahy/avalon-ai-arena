# plugins/game_analysis_plugin.py

import logging
from typing import Dict, Any, List, Optional
from plugins.base_plugin import BasePlugin

class GameAnalysisPlugin(BasePlugin):
    """
    对局分析插件
    用于分析游戏对局情况，为AI提供推理支持
    """
    
    # 插件名称
    PLUGIN_NAME = "game_analysis"
    # 插件描述
    PLUGIN_DESCRIPTION = "对局分析插件，为AI提供游戏推理支持"
    
    def __init__(self):
        """
        初始化插件
        """
        super().__init__()
        # 玩家身份概率记录
        self.player_probabilities = {}
        # 游戏历史记录
        self.game_history = []
        # 当前游戏状态
        self.current_game_state = None
    
    def on_game_start(self, game_state: Any):
        """
        游戏开始时调用
        
        Args:
            game_state: 游戏状态
        """
        self.logger.info(f"游戏开始，玩家人数：{game_state.num_players}")
        # 初始化玩家身份概率
        self.player_probabilities = {}
        for player_id in range(1, game_state.num_players + 1):
            self.player_probabilities[player_id] = {
                "good": 0.5,  # 初始概率各占一半
                "evil": 0.5
            }
        # 初始化游戏历史
        self.game_history = []
        self.current_game_state = game_state
    
    def on_round_start(self, game_state: Any, round_no: int):
        """
        每轮开始时调用
        
        Args:
            game_state: 游戏状态
            round_no: 轮次编号
        """
        self.logger.info(f"第 {round_no} 轮开始")
        self.current_game_state = game_state
    
    def on_team_selection(self, game_state: Any, leader_id: int, team: list):
        """
        队伍选择时调用
        
        Args:
            game_state: 游戏状态
            leader_id: 队长ID
            team: 选择的队伍
        """
        self.logger.info(f"队长 {leader_id} 选择了队伍：{team}")
        # 记录队伍选择
        self.game_history.append({
            "type": "team_selection",
            "round": game_state.round,
            "leader_id": leader_id,
            "team": team
        })
        # 更新玩家身份概率（基于队伍选择）
        self.update_probabilities_from_team_selection(leader_id, team)
    
    def on_vote(self, game_state: Any, team: list, votes: Dict[int, bool]):
        """
        投票时调用
        
        Args:
            game_state: 游戏状态
            team: 出征队伍
            votes: 投票结果
        """
        self.logger.info(f"队伍 {team} 的投票结果：{votes}")
        # 记录投票结果
        self.game_history.append({
            "type": "vote",
            "round": game_state.round,
            "team": team,
            "votes": votes
        })
        # 更新玩家身份概率（基于投票结果）
        self.update_probabilities_from_vote(team, votes)
    
    def on_mission(self, game_state: Any, team: list, mission_success: bool):
        """
        任务执行时调用
        
        Args:
            game_state: 游戏状态
            team: 出征队伍
            mission_success: 任务是否成功
        """
        self.logger.info(f"队伍 {team} 的任务结果：{'成功' if mission_success else '失败'}")
        # 记录任务结果
        self.game_history.append({
            "type": "mission",
            "round": game_state.round,
            "team": team,
            "success": mission_success
        })
        # 更新玩家身份概率（基于任务结果）
        self.update_probabilities_from_mission(team, mission_success)
    
    def on_round_end(self, game_state: Any, round_no: int):
        """
        每轮结束时调用
        
        Args:
            game_state: 游戏状态
            round_no: 轮次编号
        """
        self.logger.info(f"第 {round_no} 轮结束")
        self.current_game_state = game_state
    
    def on_game_end(self, game_state: Any, winner: str):
        """
        游戏结束时调用
        
        Args:
            game_state: 游戏状态
            winner: 获胜方
        """
        self.logger.info(f"游戏结束，获胜方：{winner}")
        # 记录游戏结束
        self.game_history.append({
            "type": "game_end",
            "winner": winner
        })
    
    def update_probabilities_from_team_selection(self, leader_id: int, team: list):
        """
        根据队伍选择更新玩家身份概率
        
        Args:
            leader_id: 队长ID
            team: 选择的队伍
        """
        # 简单的概率更新逻辑，实际可以更复杂
        # 例如：如果队长多次不选某个玩家，可能认为该玩家是坏人
        pass
    
    def update_probabilities_from_vote(self, team: list, votes: Dict[int, bool]):
        """
        根据投票结果更新玩家身份概率
        
        Args:
            team: 出征队伍
            votes: 投票结果
        """
        # 简单的概率更新逻辑，实际可以更复杂
        # 例如：坏人可能更倾向于反对包含好人的队伍
        pass
    
    def update_probabilities_from_mission(self, team: list, mission_success: bool):
        """
        根据任务结果更新玩家身份概率
        
        Args:
            team: 出征队伍
            mission_success: 任务是否成功
        """
        # 基于任务结果更新概率
        if not mission_success:
            # 任务失败，队伍中至少有一个坏人
            for player_id in team:
                # 增加该玩家是坏人的概率
                self.player_probabilities[player_id]["evil"] *= 1.5
                self.player_probabilities[player_id]["good"] *= 0.8
        else:
            # 任务成功，队伍中可能都是好人
            for player_id in team:
                # 增加该玩家是好人的概率
                self.player_probabilities[player_id]["good"] *= 1.3
                self.player_probabilities[player_id]["evil"] *= 0.9
        
        # 归一化概率
        for player_id in self.player_probabilities:
            total = self.player_probabilities[player_id]["good"] + self.player_probabilities[player_id]["evil"]
            if total > 0:
                self.player_probabilities[player_id]["good"] /= total
                self.player_probabilities[player_id]["evil"] /= total
    
    def get_analysis(self, player_id: int) -> Dict[str, Any]:
        """
        获取对局分析结果
        
        Args:
            player_id: 玩家ID
            
        Returns:
            分析结果
        """
        # 获取玩家角色
        role = self.current_game_state.roles.get(player_id)
        is_good = role in ("Merlin", "Percival", "Good")
        
        # 分析当前游戏状态
        analysis = {
            "player_id": player_id,
            "role": role,
            "is_good": is_good,
            "current_round": self.current_game_state.round,
            "score": {
                "blue": self.current_game_state.blue_score,
                "red": self.current_game_state.red_score
            },
            "player_probabilities": self.player_probabilities,
            "game_history": self.game_history,
            "predictions": {
                "next_mission_success": self.predict_next_mission_success(),
                "likely_evil_players": self.get_likely_evil_players(),
                "likely_good_players": self.get_likely_good_players()
            }
        }
        
        return analysis
    
    def predict_next_mission_success(self) -> float:
        """
        预测下一次任务成功的概率
        
        Returns:
            成功概率
        """
        # 基于历史任务结果和当前队伍预测
        if not self.current_game_state.mission_results:
            return 0.5
        
        # 简单的预测逻辑，实际可以更复杂
        success_rate = sum(self.current_game_state.mission_results) / len(self.current_game_state.mission_results)
        return success_rate
    
    def get_likely_evil_players(self) -> List[int]:
        """
        获取可能是坏人的玩家列表
        
        Returns:
            可能是坏人的玩家ID列表
        """
        # 按邪恶概率排序
        evil_players = sorted(
            self.player_probabilities.items(),
            key=lambda x: x[1]["evil"],
            reverse=True
        )
        # 返回邪恶概率大于0.6的玩家
        return [player_id for player_id, probs in evil_players if probs["evil"] > 0.6]
    
    def get_likely_good_players(self) -> List[int]:
        """
        获取可能是好人的玩家列表
        
        Returns:
            可能是好人的玩家ID列表
        """
        # 按善良概率排序
        good_players = sorted(
            self.player_probabilities.items(),
            key=lambda x: x[1]["good"],
            reverse=True
        )
        # 返回善良概率大于0.6的玩家
        return [player_id for player_id, probs in good_players if probs["good"] > 0.6]
    
    def get_recommendation(self, player_id: int) -> Dict[str, Any]:
        """
        获取针对特定玩家的推荐
        
        Args:
            player_id: 玩家ID
            
        Returns:
            推荐结果
        """
        analysis = self.get_analysis(player_id)
        role = analysis["role"]
        is_good = analysis["is_good"]
        
        recommendation = {
            "player_id": player_id,
            "role": role,
            "strategy": "",
            "suggested_actions": [],
            "communication_tips": []
        }
        
        # 根据阵营和角色生成推荐
        if is_good:
            # 好人策略
            recommendation["strategy"] = "作为好人，你应该努力找出坏人并支持包含好人的队伍"
            recommendation["suggested_actions"] = [
                "支持包含高概率好人的队伍",
                "反对包含高概率坏人的队伍",
                "观察其他玩家的投票行为"
            ]
            recommendation["communication_tips"] = [
                "清晰表达你的怀疑对象和理由",
                "询问其他玩家的投票理由",
                "注意保护梅林"
            ]
        else:
            # 坏人策略
            recommendation["strategy"] = "作为坏人，你应该隐藏身份并尝试破坏任务"
            recommendation["suggested_actions"] = [
                "支持包含其他坏人的队伍",
                "反对包含太多好人的队伍",
                "在合适的时机破坏任务"
            ]
            recommendation["communication_tips"] = [
                "伪装成好人，避免被怀疑",
                "质疑其他玩家的动机",
                "为自己的投票行为找合理借口"
            ]
        
        return recommendation
