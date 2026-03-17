# engine/state_manager.py
from typing import Dict, Any, List, Optional
from engine.game_state import GameState
from config.config_manager import ConfigManager
from config.logging_config import LoggingConfig

# 导入错误处理模块
from utils.error_handler import GameStateError, handle_error

class StateManager:
    """
    游戏状态管理器
    专门负责游戏状态的管理和操作
    """
    def __init__(self, num_players: int):
        """
        初始化状态管理器
        
        Args:
            num_players: 玩家人数
        """
        self.num_players = num_players
        self.state = GameState(num_players=num_players)
        self.config_manager = ConfigManager()
        self.logger = LoggingConfig.get_logger(__name__)
    
    def get_state(self) -> GameState:
        """
        获取当前游戏状态
        
        Returns:
            GameState: 当前游戏状态
        """
        return self.state
    
    def reset_state(self):
        """
        重置游戏状态
        """
        self.state = GameState(num_players=self.num_players)
        self.logger.info("游戏状态已重置")
    
    def next_round(self):
        """
        进入下一轮
        """
        self.state.next_round()
        self.state.next_leader()
        self.logger.info(f"进入第 {self.state.round} 轮，当前队长：{self.state.leader_id}")
    
    @handle_error(exception_classes=(Exception,), default_return=None)
    def record_mission_result(self, success: bool):
        """
        记录任务结果
        
        Args:
            success: 任务是否成功
        """
        self.state.mission_results.append(success)
        if success:
            self.state.blue_score += 1
            self.logger.info(f"任务成功！比分更新：蓝方 {self.state.blue_score} : 红方 {self.state.red_score}")
        else:
            self.state.red_score += 1
            self.logger.info(f"任务失败！比分更新：蓝方 {self.state.blue_score} : 红方 {self.state.red_score}")
    
    def check_game_over(self) -> bool:
        """
        检查游戏是否结束
        
        Returns:
            bool: 游戏是否结束
        """
        success_count = self.state.mission_results.count(True)
        fail_count = len(self.state.mission_results) - success_count
        
        # 蓝方成功3次任务或红方成功破坏3次任务,游戏结束
        if success_count >= 3 or fail_count >= 3:
            return True
        return False
    
    def get_winner(self) -> str:
        """
        获取游戏胜利方
        
        Returns:
            str: 胜利方
        """
        # 如果已经在刺杀阶段设置了胜利方,就使用那个结果
        if hasattr(self.state, 'winner') and self.state.winner:
            return self.state.winner
        
        success_count = self.state.mission_results.count(True)
        fail_count = len(self.state.mission_results) - success_count
        
        if success_count >= 3:
            # 蓝方成功3次任务
            return "蓝方（好人）"
        elif fail_count >= 3:
            # 红方成功破坏3次任务
            return "红方（坏人）"
        else:
            # 所有轮次结束后,没有任何一方达到3分,红方胜利
            return "红方（坏人）"
    
    @handle_error(exception_classes=(Exception,), default_return=None)
    def record_round(self, leader_id: int, team_selection: Dict[str, Any], 
                    votes: Dict[int, Dict[str, Any]], mission: Dict[str, Any]):
        """
        记录本轮游戏
        
        Args:
            leader_id: 队长ID
            team_selection: 队伍选择信息
            votes: 投票信息
            mission: 任务信息
        """
        self.state.record_round(
            leader_id=leader_id,
            team_selection=team_selection,
            votes=votes,
            mission=mission
        )
        self.logger.info(f"第 {self.state.round} 轮记录完成")
    
    def get_public_state(self, player_id: Optional[int] = None) -> Dict[str, Any]:
        """
        获取公开游戏状态
        
        Args:
            player_id: 玩家ID，可选，用于获取特定玩家可见的状态
            
        Returns:
            Dict[str, Any]: 公开游戏状态
        """
        if player_id:
            return self.state.to_public_state(player_id)
        return self.state.get_public_state()
    
    def get_team_size(self, round_no: int) -> int:
        """
        获取指定轮次的队伍大小
        
        Args:
            round_no: 轮次
            
        Returns:
            int: 队伍大小
        """
        return self.config_manager.get_team_size(self.num_players, round_no)
