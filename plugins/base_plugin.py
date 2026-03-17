# plugins/base_plugin.py

import logging
from typing import Optional, Dict, Any

class BasePlugin:
    """
    插件基类
    所有插件都应该继承自这个类
    """
    
    # 插件名称，子类必须定义
    PLUGIN_NAME = "base_plugin"
    # 插件描述，子类必须定义
    PLUGIN_DESCRIPTION = "插件基类"
    
    def __init__(self):
        """
        初始化插件
        """
        # 获取日志记录器
        self.logger = logging.getLogger(f"plugin.{self.PLUGIN_NAME}")
        self.logger.info(f"初始化插件：{self.PLUGIN_NAME}")
    
    def on_game_start(self, game_state: Any):
        """
        游戏开始时调用
        
        Args:
            game_state: 游戏状态
        """
        pass
    
    def on_round_start(self, game_state: Any, round_no: int):
        """
        每轮开始时调用
        
        Args:
            game_state: 游戏状态
            round_no: 轮次编号
        """
        pass
    
    def on_team_selection(self, game_state: Any, leader_id: int, team: list):
        """
        队伍选择时调用
        
        Args:
            game_state: 游戏状态
            leader_id: 队长ID
            team: 选择的队伍
        """
        pass
    
    def on_discussion(self, game_state: Any, discussion_history: str):
        """
        讨论阶段时调用
        
        Args:
            game_state: 游戏状态
            discussion_history: 讨论历史
        """
        pass
    
    def on_vote(self, game_state: Any, team: list, votes: Dict[int, bool]):
        """
        投票时调用
        
        Args:
            game_state: 游戏状态
            team: 出征队伍
            votes: 投票结果
        """
        pass
    
    def on_mission(self, game_state: Any, team: list, mission_success: bool):
        """
        任务执行时调用
        
        Args:
            game_state: 游戏状态
            team: 出征队伍
            mission_success: 任务是否成功
        """
        pass
    
    def on_round_end(self, game_state: Any, round_no: int):
        """
        每轮结束时调用
        
        Args:
            game_state: 游戏状态
            round_no: 轮次编号
        """
        pass
    
    def on_game_end(self, game_state: Any, winner: str):
        """
        游戏结束时调用
        
        Args:
            game_state: 游戏状态
            winner: 获胜方
        """
        pass
    
    def get_name(self) -> str:
        """
        获取插件名称
        
        Returns:
            插件名称
        """
        return self.PLUGIN_NAME
    
    def get_description(self) -> str:
        """
        获取插件描述
        
        Returns:
            插件描述
        """
        return self.PLUGIN_DESCRIPTION
