# plugins/examples/example_plugin.py

from plugins.base_plugin import BasePlugin

class ExamplePlugin(BasePlugin):
    """
    示例插件
    演示插件系统的使用
    """
    
    # 插件名称
    PLUGIN_NAME = "example_plugin"
    # 插件描述
    PLUGIN_DESCRIPTION = "示例插件，演示插件系统的使用"
    
    def on_game_start(self, game_state):
        """
        游戏开始时调用
        """
        self.logger.info("示例插件：游戏开始")
        # 可以在这里添加自定义逻辑，比如初始化插件状态
    
    def on_round_start(self, game_state, round_no):
        """
        每轮开始时调用
        """
        self.logger.info(f"示例插件：第 {round_no} 轮开始")
        # 可以在这里添加自定义逻辑，比如记录轮次信息
    
    def on_team_selection(self, game_state, leader_id, team):
        """
        队伍选择时调用
        """
        self.logger.info(f"示例插件：队长 {leader_id} 选择了队伍 {team}")
        # 可以在这里添加自定义逻辑，比如分析队伍选择
    
    def on_discussion(self, game_state, discussion_history):
        """
        讨论阶段时调用
        """
        self.logger.info(f"示例插件：讨论阶段，讨论历史长度：{len(discussion_history)}")
        # 可以在这里添加自定义逻辑，比如分析讨论内容
    
    def on_vote(self, game_state, team, votes):
        """
        投票时调用
        """
        agree_count = sum(votes.values())
        self.logger.info(f"示例插件：投票结果，同意 {agree_count} 票，反对 {len(votes) - agree_count} 票")
        # 可以在这里添加自定义逻辑，比如分析投票模式
    
    def on_mission(self, game_state, team, mission_success):
        """
        任务执行时调用
        """
        self.logger.info(f"示例插件：任务 {'成功' if mission_success else '失败'}，队伍 {team}")
        # 可以在这里添加自定义逻辑，比如分析任务结果
    
    def on_round_end(self, game_state, round_no):
        """
        每轮结束时调用
        """
        self.logger.info(f"示例插件：第 {round_no} 轮结束")
        # 可以在这里添加自定义逻辑，比如记录轮次结果
    
    def on_game_end(self, game_state, winner):
        """
        游戏结束时调用
        """
        self.logger.info(f"示例插件：游戏结束，获胜方：{winner}")
        # 可以在这里添加自定义逻辑，比如生成游戏报告
