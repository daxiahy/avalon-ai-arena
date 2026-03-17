# engine/game_state.py
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Any
import random
import copy

@dataclass
class GameState:
    """
    GameState 是游戏的唯一状态容器
    包含完整阿瓦隆规则所需的字段
    """

    # 基础配置
    num_players: int

    # 回合信息
    round: int = 1
    leader_id: int = 1

    # 阵营与身份（主持人初始化）
    roles: Dict[int, str] = field(default_factory=dict)

    # 当前出征队伍
    current_team: List[int] = field(default_factory=list)

    # 投票记录
    vote_history: List[Dict[int, bool]] = field(default_factory=list)
    # 🔥 新增：结构化对局日志
    rounds_log: List[Dict[str, Any]] = field(default_factory=list)
    # 任务结果（True=成功,False=失败）
    mission_results: List[bool] = field(default_factory=list)

    # 比分信息
    blue_score: int = 0  # 蓝方（好人）比分
    red_score: int = 0  # 红方（坏人）比分

    # 刺客刺杀阶段是否执行过
    assassination_attempted: bool = False
    assassination_target: Optional[int] = None  # 刺客选择刺杀的玩家编号
    # 刺客是否成功刺杀
    assassination_success: bool = False
    # 游戏是否结束
    game_over: bool = False
    winner: Optional[str] = None

    def __post_init__(self):
        """
        初始化角色分配
        """
        if not self.roles:
            self.roles = self.assign_roles()

    def assign_roles(self) -> Dict[int, str]:
        """
        根据玩家人数分配角色
        5人局：
        - 蓝方（好人）：1梅林,2忠臣
        - 红方（坏人）：1刺客,1坏人
        
        6人局：
        - 蓝方（好人）：1梅林,1派西维尔,2忠臣
        - 红方（坏人）：1莫甘娜,1刺客
        
        7人局：
        - 蓝方（好人）：1梅林,1派西维尔,3忠臣
        - 红方（坏人）：1莫甘娜,1奥伯伦,1刺客
        
        8人局：
        - 蓝方（好人）：1梅林,1派西维尔,4忠臣
        - 红方（坏人）：1莫甘娜,1奥伯伦,1刺客,1莫德雷德
        
        9人局：
        - 蓝方（好人）：1梅林,1派西维尔,5忠臣
        - 红方（坏人）：1莫甘娜,1奥伯伦,1刺客,1莫德雷德,1坏人
        
        10人局：
        - 蓝方（好人）：1梅林,1派西维尔,4忠臣
        - 红方（坏人）：1莫甘娜,1奥伯伦,1刺客,1莫德雷德
        """
        num_players = self.num_players
        roles_list = []
        
        if num_players == 5:
            roles_list = ["Merlin", "Good", "Good", "Assassin", "Bad"]
        elif num_players == 6:
            roles_list = ["Merlin", "Percival", "Good", "Good", "Morgana", "Assassin"]
        elif num_players == 7:
            roles_list = ["Merlin", "Percival", "Good", "Good", "Good", "Morgana", "Oberon", "Assassin"]
            # 7人局应该只有7个角色,移除多余的一个
            roles_list = roles_list[:7]
        elif num_players == 8:
            roles_list = ["Merlin", "Percival", "Good", "Good", "Good", "Good", "Morgana", "Oberon", "Assassin", "Mordred"]
            # 8人局应该只有8个角色,移除多余的两个
            roles_list = roles_list[:8]
        elif num_players == 9:
            roles_list = ["Merlin", "Percival", "Good", "Good", "Good", "Good", "Good", "Morgana", "Oberon", "Assassin", "Mordred", "Bad"]
            # 9人局应该只有9个角色,移除多余的三个
            roles_list = roles_list[:9]
        elif num_players == 10:
            roles_list = ["Merlin", "Percival", "Good", "Good", "Good", "Good", "Morgana", "Oberon", "Assassin", "Mordred"]
        else:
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

    def next_leader(self):
        """
        切换到下一个队长
        """
        self.leader_id += 1
        if self.leader_id > self.num_players:
            self.leader_id = 1

    def next_round(self):
        """
        进入下一轮
        """
        self.round += 1

    def get_public_state(self) -> Dict[str, Any]:
        return {
            "round": self.round,
            "leader_id": self.leader_id,
            "past_missions": copy.deepcopy(self.mission_results),
            "past_votes": copy.deepcopy(self.vote_history),
        }

    def record_round(
        self,
        *,
        leader_id: int,
        team_selection: Dict[str, Any],
        votes: Dict[int, Dict[str, Any]],
        mission: Dict[str, Any]
    ):
        """
        记录一整轮（不关心合法性）
        """

        round_record = {
            "round_index": self.round,
            "leader_id": leader_id,
            "public_state": self.get_public_state(),
            "phases": {
                "team_selection": team_selection,
                "voting": votes,
                "mission": mission
            }
        }

        self.rounds_log.append(round_record)


    def to_public_state(self, player_id: int) -> dict:
        """
        返回某个玩家可见的 public_state
        用于 prompt 输入 & 训练数据
        """

        role = self.roles.get(player_id)

        # 1️⃣ 玩家对其他人的“已知信息”
        players_view = {}

        for pid in range(1, self.num_players + 1):
            if pid == player_id:
                players_view[pid] = {"known_alignment": "self"}
                continue

            # Merlin 知道坏人（不包括莫德雷德）
            if role == "Merlin" and self.roles.get(pid) in ("Assassin", "Bad", "Morgana", "Oberon"):
                players_view[pid] = {"known_alignment": "evil"}

            # 派西维尔知道梅林和莫甘娜,但不知道哪个是哪个
            elif role == "Percival" and self.roles.get(pid) in ("Merlin", "Morgana"):
                players_view[pid] = {"known_alignment": "special"}

            # 坏人互认（奥伯伦除外,他不认识其他坏人,其他坏人也不认识他）
            elif role in ("Assassin", "Bad", "Morgana", "Mordred") and self.roles.get(pid) in ("Assassin", "Bad", "Morgana", "Mordred"):
                players_view[pid] = {"known_alignment": "evil"}

            else:
                players_view[pid] = {"known_alignment": "unknown"}

        # 2️⃣ 当前回合公开信息
        public_state = {
            "self": {
                "player_id": player_id,
                "role": role,
            },

            "players": players_view,

            "game_progress": {
                "round": self.round,
                "leader_id": self.leader_id,
                "mission_results": self.mission_results,
                "failed_votes_count": sum(
                    1 for v in self.vote_history if sum(v.values()) <= self.num_players // 2
                ),
            },

            "current_round": {
                "proposed_team": self.current_team,
                "vote_history": self.vote_history,
                "blue_score": self.blue_score,
                "red_score": self.red_score,
            },
        }

        return public_state


