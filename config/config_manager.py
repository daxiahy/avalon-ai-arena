# config/config_manager.py
import yaml
import os
from typing import Any, Dict, Optional

class ConfigManager:
    """
    配置管理类
    用于加载和管理配置文件
    """
    _instance = None
    
    def __new__(cls, config_path: str = "config/config.yaml"):
        """
        单例模式
        """
        if cls._instance is None:
            cls._instance = super(ConfigManager, cls).__new__(cls)
            cls._instance.config_path = config_path
            cls._instance.config = cls._instance.load_config()
            cls._instance._cache = {}
        return cls._instance
    
    def load_config(self) -> Dict[str, Any]:
        """
        加载配置文件
        """
        try:
            if not os.path.exists(self.config_path):
                # 如果配置文件不存在，返回默认配置
                return self._get_default_config()
            
            with open(self.config_path, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)
                if config is None:
                    return self._get_default_config()
                return config
        except Exception as e:
            print(f"加载配置文件失败: {e}")
            return self._get_default_config()
    
    def _get_default_config(self) -> Dict[str, Any]:
        """
        获取默认配置
        """
        return {
            "team_size": {
                5: [2, 3, 2, 3, 3],
                6: [2, 3, 4, 3, 4],
                7: [2, 3, 3, 4, 4],
                8: [3, 4, 4, 5, 5],
                9: [3, 4, 4, 5, 5],
                10: [3, 4, 4, 5, 5]
            },
            "mission": {
                "fail_probability": {
                    "base": 0.5,
                    "near_win": 0.9,
                    "final_round": 0.8
                }
            },
            "logging": {
                "level": "INFO",
                "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
                "file": "logs/game.log"
            }
        }
    
    def get(self, key: str, default: Any = None) -> Any:
        """
        获取配置值
        
        Args:
            key: 配置键,支持点号分隔的路径
            default: 默认值
            
        Returns:
            配置值
        """
        # 检查缓存
        cache_key = f"{key}:{default}"
        if cache_key in self._cache:
            return self._cache[cache_key]
        
        # 检查环境变量
        env_key = key.upper().replace('.', '_')
        if env_key in os.environ:
            value = os.environ[env_key]
            # 尝试转换类型
            try:
                if value.lower() == 'true':
                    value = True
                elif value.lower() == 'false':
                    value = False
                elif value.isdigit():
                    value = int(value)
                elif '.' in value and all(part.isdigit() for part in value.split('.')):
                    value = float(value)
            except:
                pass
            self._cache[cache_key] = value
            return value
        
        # 从配置文件中获取
        keys = key.split('.')
        value = self.config
        
        for k in keys:
            if isinstance(value, dict):
                # 尝试直接查找
                if k in value:
                    value = value[k]
                else:
                    # 尝试将k转换为整数再查找
                    try:
                        k_int = int(k)
                        if k_int in value:
                            value = value[k_int]
                        else:
                            self._cache[cache_key] = default
                            return default
                    except ValueError:
                        self._cache[cache_key] = default
                        return default
            else:
                self._cache[cache_key] = default
                return default
        
        self._cache[cache_key] = value
        return value
    
    def reload(self) -> None:
        """
        重新加载配置文件
        """
        self.config = self.load_config()
        # 清空缓存
        self._cache.clear()
    
    def get_team_size(self, num_players: int, round_no: int) -> int:
        """
        获取指定玩家人数和轮次的队伍大小
        
        Args:
            num_players: 玩家人数
            round_no: 轮次
            
        Returns:
            队伍大小
        """
        team_sizes = self.get(f"team_size.{num_players}")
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
            任务失败概率
        """
        # 获取基础失败概率
        base_prob = self.get("mission.fail_probability.base", 0.5)
        near_win_prob = self.get("mission.fail_probability.near_win", 0.9)
        final_round_prob = self.get("mission.fail_probability.final_round", 0.8)
        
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
