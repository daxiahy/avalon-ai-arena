# plugins/plugin_manager.py

import os
import importlib.util
import logging
from typing import List, Dict, Any, Optional
from config.config_manager import ConfigManager

from plugins.base_plugin import BasePlugin

class PluginManager:
    """
    插件管理器
    负责加载和管理插件
    """
    
    def __init__(self):
        """
        初始化插件管理器
        """
        self.logger = logging.getLogger(__name__)
        self.config_manager = ConfigManager()
        self.plugins: List[BasePlugin] = []
        self.plugin_paths: List[str] = []
        self._load_plugin_paths()
    
    def _load_plugin_paths(self):
        """
        加载插件路径
        """
        # 从配置中获取插件路径
        plugin_config = self.config_manager.get("plugins", {})
        enabled = plugin_config.get("enabled", True)
        
        if not enabled:
            self.logger.info("插件系统已禁用")
            return
        
        # 默认插件路径
        default_paths = ["plugins"]
        # 从配置中获取插件路径
        config_paths = plugin_config.get("paths", [])
        
        # 合并路径
        self.plugin_paths = default_paths + config_paths
        self.logger.info(f"插件路径：{self.plugin_paths}")
    
    def load_plugins(self):
        """
        加载所有插件
        """
        self.logger.info("开始加载插件")
        
        # 清空现有插件
        self.plugins = []
        
        # 扫描插件路径
        for plugin_path in self.plugin_paths:
            if os.path.exists(plugin_path):
                self._scan_directory(plugin_path)
            else:
                self.logger.warning(f"插件路径不存在：{plugin_path}")
        
        self.logger.info(f"插件加载完成，共加载 {len(self.plugins)} 个插件")
    
    def _scan_directory(self, directory: str):
        """
        扫描目录，加载插件
        
        Args:
            directory: 要扫描的目录
        """
        self.logger.info(f"扫描目录：{directory}")
        for root, dirs, files in os.walk(directory):
            # 跳过 __pycache__ 目录
            if "__pycache__" in root:
                continue
            
            # 跳过 examples 目录，除非明确指定
            if "examples" in root and "examples" not in self.plugin_paths:
                continue
            
            self.logger.info(f"在目录 {root} 中找到文件：{files}")
            for file in files:
                if file.endswith(".py") and not file.startswith("__") and file != "base_plugin.py" and file != "plugin_manager.py":
                    file_path = os.path.join(root, file)
                    self.logger.info(f"尝试加载插件文件：{file_path}")
                    self._load_plugin(file_path)
    
    def _load_plugin(self, file_path: str):
        """
        加载单个插件
        
        Args:
            file_path: 插件文件路径
        """
        try:
            # 获取模块名称
            module_name = os.path.basename(file_path).replace(".py", "")
            
            # 加载模块
            spec = importlib.util.spec_from_file_location(module_name, file_path)
            if spec and spec.loader:
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)
                
                # 查找插件类
                for name, obj in module.__dict__.items():
                    if (
                        isinstance(obj, type) and 
                        issubclass(obj, BasePlugin) and 
                        obj != BasePlugin and
                        hasattr(obj, "PLUGIN_NAME") and
                        hasattr(obj, "PLUGIN_DESCRIPTION")
                    ):
                        # 检查是否在禁用列表中
                        if not self._is_plugin_disabled(obj.PLUGIN_NAME):
                            # 创建插件实例
                            plugin = obj()
                            self.plugins.append(plugin)
                            self.logger.info(f"加载插件：{plugin.PLUGIN_NAME} - {plugin.PLUGIN_DESCRIPTION}")
                        else:
                            self.logger.info(f"跳过禁用的插件：{obj.PLUGIN_NAME}")
        except Exception as e:
            self.logger.error(f"加载插件失败：{file_path}，错误：{e}")
    
    def _is_plugin_disabled(self, plugin_name: str) -> bool:
        """
        检查插件是否被禁用
        
        Args:
            plugin_name: 插件名称
            
        Returns:
            是否被禁用
        """
        plugin_config = self.config_manager.get("plugins", {})
        disabled_plugins = plugin_config.get("disabled_plugins", [])
        return plugin_name in disabled_plugins
    
    def get_plugins(self) -> List[BasePlugin]:
        """
        获取所有插件
        
        Returns:
            插件列表
        """
        return self.plugins
    
    def get_plugin(self, plugin_name: str) -> Optional[BasePlugin]:
        """
        根据名称获取插件
        
        Args:
            plugin_name: 插件名称
            
        Returns:
            插件实例，如果不存在则返回None
        """
        for plugin in self.plugins:
            if plugin.PLUGIN_NAME == plugin_name:
                return plugin
        return None
    
    def on_game_start(self, game_state: Any):
        """
        游戏开始时调用所有插件
        
        Args:
            game_state: 游戏状态
        """
        for plugin in self.plugins:
            try:
                plugin.on_game_start(game_state)
            except Exception as e:
                self.logger.error(f"插件 {plugin.PLUGIN_NAME} on_game_start 方法执行失败：{e}")
    
    def on_round_start(self, game_state: Any, round_no: int):
        """
        每轮开始时调用所有插件
        
        Args:
            game_state: 游戏状态
            round_no: 轮次编号
        """
        for plugin in self.plugins:
            try:
                plugin.on_round_start(game_state, round_no)
            except Exception as e:
                self.logger.error(f"插件 {plugin.PLUGIN_NAME} on_round_start 方法执行失败：{e}")
    
    def on_team_selection(self, game_state: Any, leader_id: int, team: list):
        """
        队伍选择时调用所有插件
        
        Args:
            game_state: 游戏状态
            leader_id: 队长ID
            team: 选择的队伍
        """
        for plugin in self.plugins:
            try:
                plugin.on_team_selection(game_state, leader_id, team)
            except Exception as e:
                self.logger.error(f"插件 {plugin.PLUGIN_NAME} on_team_selection 方法执行失败：{e}")
    
    def on_discussion(self, game_state: Any, discussion_history: str):
        """
        讨论阶段时调用所有插件
        
        Args:
            game_state: 游戏状态
            discussion_history: 讨论历史
        """
        for plugin in self.plugins:
            try:
                plugin.on_discussion(game_state, discussion_history)
            except Exception as e:
                self.logger.error(f"插件 {plugin.PLUGIN_NAME} on_discussion 方法执行失败：{e}")
    
    def on_vote(self, game_state: Any, team: list, votes: Dict[int, bool]):
        """
        投票时调用所有插件
        
        Args:
            game_state: 游戏状态
            team: 出征队伍
            votes: 投票结果
        """
        for plugin in self.plugins:
            try:
                plugin.on_vote(game_state, team, votes)
            except Exception as e:
                self.logger.error(f"插件 {plugin.PLUGIN_NAME} on_vote 方法执行失败：{e}")
    
    def on_mission(self, game_state: Any, team: list, mission_success: bool):
        """
        任务执行时调用所有插件
        
        Args:
            game_state: 游戏状态
            team: 出征队伍
            mission_success: 任务是否成功
        """
        for plugin in self.plugins:
            try:
                plugin.on_mission(game_state, team, mission_success)
            except Exception as e:
                self.logger.error(f"插件 {plugin.PLUGIN_NAME} on_mission 方法执行失败：{e}")
    
    def on_round_end(self, game_state: Any, round_no: int):
        """
        每轮结束时调用所有插件
        
        Args:
            game_state: 游戏状态
            round_no: 轮次编号
        """
        for plugin in self.plugins:
            try:
                plugin.on_round_end(game_state, round_no)
            except Exception as e:
                self.logger.error(f"插件 {plugin.PLUGIN_NAME} on_round_end 方法执行失败：{e}")
    
    def on_game_end(self, game_state: Any, winner: str):
        """
        游戏结束时调用所有插件
        
        Args:
            game_state: 游戏状态
            winner: 获胜方
        """
        for plugin in self.plugins:
            try:
                plugin.on_game_end(game_state, winner)
            except Exception as e:
                self.logger.error(f"插件 {plugin.PLUGIN_NAME} on_game_end 方法执行失败：{e}")
