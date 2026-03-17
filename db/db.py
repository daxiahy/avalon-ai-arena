# db/db.py
import sqlite3
import json
from datetime import datetime
import uuid

class GameDB:
    def __init__(self, db_path="logs/avalon.db"):
        self.conn = sqlite3.connect(db_path)
        self.create_tables()

    def create_tables(self):
        c = self.conn.cursor()
        c.execute("""
        CREATE TABLE IF NOT EXISTS games (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            game_uuid TEXT,
            num_players INTEGER,
            rule_version TEXT,
            start_time TEXT,
            end_time TEXT,
            winner TEXT,
            win_reason TEXT
        )
        """)
        c.execute("""
        CREATE TABLE IF NOT EXISTS players (
            game_id INTEGER,
            player_id INTEGER,
            role TEXT,
            agent_id TEXT,
            prompt_version TEXT,
            nickname TEXT,
            PRIMARY KEY (game_id, player_id)
        )
        """)
        c.execute("""
        CREATE TABLE IF NOT EXISTS rounds (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            game_id INTEGER,
            round_index INTEGER,
            leader_id INTEGER,
            public_state_json TEXT
        )
        """)
        c.execute("""
        CREATE TABLE IF NOT EXISTS actions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            game_id INTEGER,
            round_index INTEGER,
            phase TEXT,               -- team_selection / vote / mission / assassination
            actor_id INTEGER,         -- 谁做的决定
            visible_state_json TEXT,  -- prompt 可见状态
            private_state_json TEXT,  -- 仅训练用（角色等）
            llm_raw TEXT,
            llm_parsed_json TEXT,
            final_action_json TEXT,
            valid INTEGER
        )
        """)
        c.execute("""
        CREATE TABLE IF NOT EXISTS game_summaries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            game_id INTEGER,
            summary_json TEXT,
            created_at TEXT,
            llm_model TEXT
        )
        """)
        self.conn.commit()

    def save_game(self,num_players, start_time, end_time, winner):
        """
        保存游戏信息（兼容旧接口）
        """
        game_uuid = str(uuid.uuid4())
        num_players = 5  # 默认值
        rule_version = "1.0"
        win_reason = "任务成功"
        
        c = self.conn.cursor()
        c.execute("INSERT INTO games (game_uuid, num_players, rule_version, start_time, end_time, winner, win_reason) VALUES (?,?,?,?,?,?,?)",
                  (game_uuid, num_players, rule_version, start_time, end_time, winner, win_reason))
        game_id = c.lastrowid
        self.conn.commit()
        return game_id

    def save_players(self, game_id, roles, nicknames=None):
        """
        保存玩家信息（兼容旧接口）
        """
        c = self.conn.cursor()
        for i, role in enumerate(roles):
            player_id = i + 1
            nickname = nicknames.get(player_id) if nicknames else f"AI_{player_id}"
            c.execute("INSERT INTO players (game_id, player_id, role, agent_id, prompt_version, nickname) VALUES (?,?,?,?,?,?)",
                      (game_id, player_id, role, f"AI_{player_id}", "1.0", nickname))
        self.conn.commit()

    def save_rounds(self, game_id: int, rounds_log: list[dict]):
        """
        拆解 GameState.rounds_log
        → rounds 表
        → actions 表
        """
        c = self.conn.cursor()

        for round_data in rounds_log:
            round_index = round_data["round_index"]
            leader_id = round_data["leader_id"]
            public_state = round_data["public_state"]

            # 1️⃣ 保存 rounds 表
            c.execute(
                """
                INSERT INTO rounds (game_id, round_index, leader_id, public_state_json)
                VALUES (?, ?, ?, ?)
                """,
                (
                    game_id,
                    round_index,
                    leader_id,
                    json.dumps(public_state, ensure_ascii=False),
                ),
            )

            # 2️⃣ 拆 phases → actions
            phases = round_data.get("phases", {})

            for phase, payload in phases.items():

                # --- 队长选人 ---
                if phase == "team_selection":
                    self._insert_action(
                        c,
                        game_id,
                        round_index,
                        phase,
                        payload,
                    )

                # --- 投票（多人） ---
                elif phase == "voting":
                    for _, vote_payload in payload.items():
                        self._insert_action(
                            c,
                            game_id,
                            round_index,
                            phase,
                            vote_payload,
                        )

                # --- 任务阶段（多人） ---
                elif phase == "mission":
                    actions = payload.get("actions", {})
                    for _, action_payload in actions.items():
                        self._insert_action(
                            c,
                            game_id,
                            round_index,
                            phase,
                            action_payload,
                        )

                # --- 刺杀 ---
                elif phase == "assassination":
                    self._insert_action(
                        c,
                        game_id,
                        round_index,
                        phase,
                        payload,
                    )

        self.conn.commit()

    def _insert_action(
        self,
        cursor,
        game_id: int,
        round_index: int,
        phase: str,
        action: dict,
    ):
        """
        将一个 action dict 插入 actions 表
        """
        cursor.execute(
            """
            INSERT INTO actions (
                game_id,
                round_index,
                phase,
                actor_id,
                visible_state_json,
                private_state_json,
                llm_raw,
                llm_parsed_json,
                final_action_json,
                valid
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                game_id,
                round_index,
                phase,
                action.get("actor"),
                json.dumps(action.get("visible_state"), ensure_ascii=False),
                json.dumps(action.get("private_state"), ensure_ascii=False),
                json.dumps(action.get("llm_output", {}).get("raw"), ensure_ascii=False),
                json.dumps(action.get("llm_output", {}).get("parsed"), ensure_ascii=False),
                json.dumps(action.get("final"), ensure_ascii=False),
                int(action.get("final", {}).get("valid", True) if isinstance(action.get("final"), dict) else True),
            ),
        )
    
    def save_game_summary(self, game_id: int, summary: dict, llm_model: str = "default"):
        """
        保存游戏总结
        
        Args:
            game_id: 游戏ID
            summary: 游戏总结数据
            llm_model: 使用的LLM模型
        """
        c = self.conn.cursor()
        c.execute(
            "INSERT INTO game_summaries (game_id, summary_json, created_at, llm_model) VALUES (?, ?, ?, ?)",
            (
                game_id,
                json.dumps(summary, ensure_ascii=False),
                datetime.now().isoformat(),
                llm_model
            )
        )
        self.conn.commit()
        return c.lastrowid
    
    def get_game_summary(self, game_id: int):
        """
        获取游戏总结
        
        Args:
            game_id: 游戏ID
            
        Returns:
            游戏总结数据
        """
        c = self.conn.cursor()
        c.execute("SELECT summary_json FROM game_summaries WHERE game_id = ? ORDER BY created_at DESC LIMIT 1", (game_id,))
        result = c.fetchone()
        if result:
            return json.loads(result[0])
        return None
