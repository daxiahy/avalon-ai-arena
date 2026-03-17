# engine/rule_engine.py
from typing import Dict, List, Optional
from config.config_manager import ConfigManager
from config.logging_config import LoggingConfig

class RuleEngine:
    """
    游戏规则引擎
    专门负责封装游戏规则
    """
    def __init__(self):
        """
        初始化规则引擎
        """
        self.config_manager = ConfigManager()
        self.logger = LoggingConfig.get_logger(__name__)
    
    def assign_roles(self, num_players: int) -> Dict[int, str]:
        """
        根据玩家人数分配角色
        
        Args:
            num_players: 玩家人数
            
        Returns:
            Dict[int, str]: 玩家ID到角色的映射
        """
        import random
        roles_list = []
        
        # 从配置文件中获取角色列表
        roles_list = self.config_manager.get(f"roles.{num_players}")
        
        if not roles_list:
            # 默认5人局
            roles_list = ["Merlin", "Good", "Good", "Assassin", "Bad"]
        
        # 确保角色列表长度与玩家人数一致
        if len(roles_list) != num_players:
            # 根据玩家人数调整角色列表
            if num_players < len(roles_list):
                roles_list = roles_list[:num_players]
            else:
                # 如果玩家人数多于角色列表长度,添加忠臣
                roles_list.extend(["Good"] * (num_players - len(roles_list)))
        
        random.shuffle(roles_list)
        return {i+1: role for i, role in enumerate(roles_list)}
    
    def get_team_size(self, num_players: int, round_no: int) -> int:
        """
        获取指定玩家人数和轮次的队伍大小
        
        Args:
            num_players: 玩家人数
            round_no: 轮次
            
        Returns:
            int: 队伍大小
        """
        team_sizes = self.config_manager.get(f"team_size.{num_players}")
        if not team_sizes:
            # 默认使用5人局的队伍大小
            team_sizes = [2, 3, 2, 3, 3]
        
        # 确保轮次在有效范围内
        round_index = min(round_no - 1, len(team_sizes) - 1)
        return team_sizes[round_index]
    
    def get_fail_probability(self, game_state, player_id) -> float:
        """
        获取任务失败概率
        
        Args:
            game_state: 游戏状态
            player_id: 玩家ID
            
        Returns:
            float: 任务失败概率
        """
        # 获取基础失败概率
        base_prob = self.config_manager.get("mission_probabilities.fail.base", 0.5)
        near_win_prob = self.config_manager.get("mission_probabilities.fail.near_win", 0.9)
        final_round_prob = self.config_manager.get("mission_probabilities.fail.final_round", 0.8)
        
        # 计算当前任务失败次数
        fail_count = len(game_state.mission_results) - game_state.mission_results.count(True)
        current_round = game_state.round
        
        # 根据游戏状态调整失败概率
        if fail_count == 2:
            return near_win_prob
        elif current_round == 5:
            return final_round_prob
        else:
            return base_prob
    
    def check_vote_result(self, votes: Dict[int, bool], num_players: int) -> bool:
        """
        检查投票结果
        
        Args:
            votes: 投票结果
            num_players: 玩家人数
            
        Returns:
            bool: 投票是否通过
        """
        agree_count = sum(votes.values())
        # 投票通过需要超过半数
        return agree_count > num_players // 2
    
    def check_assassination_success(self, roles: Dict[int, str], target_player: int) -> bool:
        """
        检查刺杀是否成功
        
        Args:
            roles: 角色分配
            target_player: 刺杀目标
            
        Returns:
            bool: 刺杀是否成功
        """
        return roles.get(target_player) == "Merlin"
    
    def get_max_rounds(self) -> int:
        """
        获取最大轮数
        
        Returns:
            int: 最大轮数
        """
        return self.config_manager.get("game.max_rounds", 5)
    
    def get_success_threshold(self) -> int:
        """
        获取成功阈值
        
        Returns:
            int: 成功阈值
        """
        return self.config_manager.get("game.success_threshold", 3)
    
    def get_max_failed_votes(self) -> int:
        """
        获取最大失败投票次数
        
        Returns:
            int: 最大失败投票次数
        """
        return self.config_manager.get("game.max_failed_votes", 5)
