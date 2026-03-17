# engine/storage_manager.py
from typing import Dict, Any, List, Optional
from datetime import datetime
from db.db import GameDB
from config.logging_config import LoggingConfig

# 导入错误处理模块
from utils.error_handler import StorageError, handle_error

class StorageManager:
    """
    存储管理器
    统一数据存储接口
    """
    def __init__(self):
        """
        初始化存储管理器
        """
        self.db = GameDB()
        self.logger = LoggingConfig.get_logger(__name__)
    
    @handle_error(exception_classes=(Exception,), default_return=-1)
    def save_game(self, num_players: int, start_time: str, end_time: str, winner: str) -> int:
        """
        保存游戏记录
        
        Args:
            num_players: 玩家人数
            start_time: 游戏开始时间
            end_time: 游戏结束时间
            winner: 获胜方
            
        Returns:
            int: 游戏ID
        """
        game_id = self.db.save_game(num_players, start_time, end_time, winner)
        self.logger.info(f"游戏数据已保存到数据库，游戏ID：{game_id}")
        return game_id
    
    @handle_error(exception_classes=(Exception,), default_return=None)
    def save_players(self, game_id: int, roles: Dict[int, str], player_nicknames: Dict[int, str]):
        """
        保存玩家信息
        
        Args:
            game_id: 游戏ID
            roles: 角色分配
            player_nicknames: 玩家昵称
        """
        self.db.save_players(game_id, roles, player_nicknames)
        self.logger.info(f"玩家数据已保存到数据库，游戏ID：{game_id}")
    
    @handle_error(exception_classes=(Exception,), default_return=None)
    def save_rounds(self, game_id: int, rounds_log: List[Dict[str, Any]]):
        """
        保存轮次信息
        
        Args:
            game_id: 游戏ID
            rounds_log: 轮次日志
        """
        self.db.save_rounds(game_id, rounds_log)
        self.logger.info(f"轮次数据已保存到数据库，游戏ID：{game_id}")
    
    def get_game_history(self, limit: int = 10) -> List[Dict[str, Any]]:
        """
        获取游戏历史记录
        
        Args:
            limit: 限制返回的记录数
            
        Returns:
            List[Dict[str, Any]]: 游戏历史记录
        """
        try:
            # 这里需要根据实际的数据库接口实现
            # 暂时返回空列表
            return []
        except Exception as e:
            self.logger.error(f"获取游戏历史记录失败：{e}")
            return []
    
    def get_game_statistics(self) -> Dict[str, Any]:
        """
        获取游戏统计数据
        
        Returns:
            Dict[str, Any]: 游戏统计数据
        """
        try:
            # 这里需要根据实际的数据库接口实现
            # 暂时返回空字典
            return {
                "total_games": 0,
                "blue_wins": 0,
                "red_wins": 0,
                "average_duration": 0
            }
        except Exception as e:
            self.logger.error(f"获取游戏统计数据失败：{e}")
            return {}
    
    @handle_error(exception_classes=(Exception,), default_return=None)
    def save_game_summary(self, game_id: int, summary: Dict[str, Any], llm_model: str = "default"):
        """
        保存游戏总结
        
        Args:
            game_id: 游戏ID
            summary: 游戏总结数据
            llm_model: 使用的LLM模型
        """
        summary_id = self.db.save_game_summary(game_id, summary, llm_model)
        self.logger.info(f"游戏总结已保存到数据库，总结ID：{summary_id}")
        return summary_id
    
    @handle_error(exception_classes=(Exception,), default_return=None)
    def get_game_summary(self, game_id: int) -> Dict[str, Any]:
        """
        获取游戏总结
        
        Args:
            game_id: 游戏ID
            
        Returns:
            Dict[str, Any]: 游戏总结数据
        """
        summary = self.db.get_game_summary(game_id)
        if summary:
            self.logger.info(f"获取游戏总结成功，游戏ID：{game_id}")
        else:
            self.logger.info(f"未找到游戏总结，游戏ID：{game_id}")
        return summary
