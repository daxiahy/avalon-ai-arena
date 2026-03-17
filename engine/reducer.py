# engine/reducer.py

from typing import Dict, List, Any
import random

from config.config_manager import ConfigManager
from engine.game_state import GameState

'''
1、解析 LLM 原始输出
2、修正非法输入
3、强制符合阿瓦隆规则
4、兜底,保证永远有结果
Reducer 不关心是谁说的,也 不关心 Prompt,'''
class Reducer:
    """
    Reducer = 规则裁判 + 修复器
    所有 LLM 输出在这里被“洗干净”
    """

    # ========= 队伍选择 =========

    def resolve_team(
        self,
        raw: Any,
        state: GameState,
        leader_id: int = None
    ) -> List[int]:
        """
        输入：LLM 原始输出
        输出：合法的玩家编号列表（1~N）
        
        Args:
            raw: LLM 原始输出
            state: 游戏状态
            leader_id: 队长ID
            
        Returns:
            合法的玩家编号列表
        """

        team_size = self.get_team_size(state.round, state.num_players)

        # 1️⃣ 尝试解析
        team = self._extract_list(raw, key="team_choice")

        # 2️⃣ 基础清洗
        team = self._normalize_player_ids(team, state.num_players)

        # 3️⃣ 去重 + 剪裁
        team = list(dict.fromkeys(team))[:team_size]

        # 4️⃣ 补齐
        if len(team) < team_size:
            candidates = [
                pid for pid in range(1, state.num_players + 1)
                if pid not in team
            ]
            random.shuffle(candidates)
            team.extend(candidates[: team_size - len(team)])

        return team

    # ========= 投票 =========

    def resolve_votes(
        self,
        raw: Dict[int, Any],
        state: GameState,
        team: List[int],
    ) -> Dict[int, bool]:
        """
        解析并修正投票结果
        
        Args:
            raw: {player_id: LLM_output}
            state: 游戏状态
            team: 出征队伍
            
        Returns:
            修正后的投票结果
        """
        votes: Dict[int, bool] = {}

        for pid in range(1, state.num_players + 1):
            # 现在每个玩家的输出是 LLM 直接返回的结果
            text = raw.get(pid)
            vote = self._extract_bool(text, key="vote")
            votes[pid] = vote

        return votes

    # ========= 任务执行 =========

    def resolve_mission(
        self,
        raw: Dict[int, Any],
        state: GameState,
        team: List[int],
    ) -> bool:
        """
        解析并判定任务结果
        阿瓦隆规则：
        - 好人永远成功
        - 坏人可选择失败
        - 只要 1 个失败（特殊局除外） → 任务失败
        
        Args:
            raw: {player_id: LLM_output}
            state: 游戏状态
            team: 出征队伍
            
        Returns:
            任务是否成功
        """

        fails = 0

        for pid in team:
            role = state.roles.get(pid, "good")

            if role in ["Assassin", "Bad", "Morgana", "Mordred", "Oberon"]:
                # 现在每个玩家的输出是 LLM 直接返回的结果
                player_output = raw.get(pid)
                choice = self._extract_bool(player_output, key="success")
                if not choice:
                    fails += 1

        # 五人局无双失败规则
        return fails == 0

    # ========= 工具方法 =========

    def get_team_size(self, round_no: int, num_players: int) -> int:
        """
        根据玩家人数和轮次返回队伍大小
        
        Args:
            round_no: 轮次
            num_players: 玩家人数
            
        Returns:
            队伍大小
        """
        # 使用配置管理器获取队伍大小
        config_manager = ConfigManager()
        return config_manager.get_team_size(num_players, round_no)

    def _extract_list(self, raw: Any, key: str) -> List[int]:
        """
        从原始输出中提取列表
        
        Args:
            raw: 原始输出
            key: 键名
            
        Returns:
            提取的列表
        """
        # 处理dict类型
        if isinstance(raw, dict):
            # 尝试使用指定的key
            value = raw.get(key)
            if isinstance(value, list):
                return value
            # 尝试使用其他可能的key
            for alt_key in ["team", "team_choice", "players", "members", "adjusted_team"]:
                value = raw.get(alt_key)
                if isinstance(value, list):
                    return value
            # 尝试从content字段中提取
            if "content" in raw:
                return self._extract_list_from_string(raw["content"])
        # 处理list类型
        elif isinstance(raw, list):
            return raw
        # 处理字符串类型
        elif isinstance(raw, str):
            return self._extract_list_from_string(raw)
        # 处理其他类型
        else:
            # 尝试转换为字符串再提取
            try:
                raw_str = str(raw)
                return self._extract_list_from_string(raw_str)
            except:
                pass
        return []
    
    def _extract_list_from_string(self, text: str) -> List[int]:
        """
        从字符串中提取数字列表
        
        Args:
            text: 输入字符串
            
        Returns:
            提取的数字列表
        """
        import re
        # 尝试提取JSON格式的列表
        try:
            import json
            # 查找JSON对象
            if '{' in text and '}' in text:
                start = text.find('{')
                end = text.rfind('}') + 1
                json_str = text[start:end]
                data = json.loads(json_str)
                # 尝试从JSON对象中提取列表
                for key in ["team", "team_choice", "players", "members", "adjusted_team"]:
                    if key in data and isinstance(data[key], list):
                        return data[key]
            # 查找JSON数组
            elif '[' in text and ']' in text:
                start = text.find('[')
                end = text.rfind(']') + 1
                json_str = text[start:end]
                data = json.loads(json_str)
                if isinstance(data, list):
                    return data
        except:
            pass
        
        # 尝试提取数字列表
        numbers = re.findall(r'\d+', text)
        return [int(num) for num in numbers]

    def _extract_bool(self, raw: Any, key: str) -> bool:
        """
        从原始输出中提取布尔值
        
        Args:
            raw: 原始输出
            key: 键名
            
        Returns:
            提取的布尔值
        """
        # 处理dict类型
        if isinstance(raw, dict):
            # 尝试使用指定的key
            value = raw.get(key)
            if isinstance(value, bool):
                return value
            # 尝试使用其他可能的key
            for alt_key in ["vote", "success", "result", "decision", "action"]:
                value = raw.get(alt_key)
                if isinstance(value, bool):
                    return value
            # 尝试将字符串值转换为布尔值
            for alt_key in ["vote", "success", "result", "decision", "action"]:
                value = raw.get(alt_key)
                if isinstance(value, str):
                    if value.lower() in ["true", "yes", "同意", "成功", "是", "真", "approve", "support"]:
                        return True
                    elif value.lower() in ["false", "no", "反对", "失败", "否", "假", "reject", "oppose", "fail"]:
                        return False
            # 尝试从content字段中提取
            if "content" in raw:
                return self._extract_bool_from_string(raw["content"])
        # 处理字符串类型
        elif isinstance(raw, str):
            return self._extract_bool_from_string(raw)
        # 处理其他类型
        else:
            # 尝试转换为字符串再提取
            try:
                raw_str = str(raw)
                return self._extract_bool_from_string(raw_str)
            except:
                pass
        return True  # 默认偏保守
    
    def _extract_bool_from_string(self, text: str) -> bool:
        """
        从字符串中提取布尔值
        
        Args:
            text: 输入字符串
            
        Returns:
            提取的布尔值
        """
        # 尝试从JSON格式中提取
        try:
            import json
            # 查找JSON对象
            if '{' in text and '}' in text:
                start = text.find('{')
                end = text.rfind('}') + 1
                json_str = text[start:end]
                data = json.loads(json_str)
                # 尝试从JSON对象中提取布尔值
                for key in ["vote", "success", "result", "decision", "action"]:
                    if key in data:
                        value = data[key]
                        if isinstance(value, bool):
                            return value
                        elif isinstance(value, str):
                            if value.lower() in ["true", "yes", "同意", "成功", "是", "真", "approve", "support"]:
                                return True
                            elif value.lower() in ["false", "no", "反对", "失败", "否", "假", "reject", "oppose", "fail"]:
                                return False
        except:
            pass
        
        # 从普通字符串中提取
        lower_text = text.lower()
        if any(word in lower_text for word in ["true", "yes", "同意", "成功", "是", "真", "approve", "support"]):
            return True
        elif any(word in lower_text for word in ["false", "no", "反对", "失败", "否", "假", "reject", "oppose", "fail"]):
            return False
        return True  # 默认偏保守

    def _normalize_player_ids(
        self,
        team: List[Any],
        num_players: int,
    ) -> List[int]:
        """
        统一转成 1~N
        
        Args:
            team: 玩家编号列表
            num_players: 玩家人数
            
        Returns:
            标准化的玩家编号列表
        """
        normalized = []
        for x in team:
            try:
                pid = int(x)
                if pid == 0:
                    # 特殊情况：如果是0,转换为1
                    pid = 1
                elif pid < 0:
                    # 特殊情况：如果是负数,转换为正数
                    pid = abs(pid)
                # 确保pid在1到num_players之间
                if 1 <= pid <= num_players:
                    normalized.append(pid)
            except Exception:
                continue
        return normalized

    @staticmethod
    def assassination_success(roles: dict, target_player: int) -> bool:
        """
        刺客刺杀梅林
        
        Args:
            roles: 角色字典 {player_id: role}
            target_player: 目标玩家ID
            
        Returns:
            刺杀是否成功
        """
        return roles.get(target_player) == "Merlin"