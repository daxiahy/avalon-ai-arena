# games（一局）
CREATE TABLE IF NOT EXISTS games (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    game_uuid TEXT,
    num_players INTEGER,
    rule_version TEXT,
    start_time TEXT,
    end_time TEXT,
    winner TEXT,
    win_reason TEXT
);

# players（玩家）
CREATE TABLE IF NOT EXISTS players (
    game_id INTEGER,
    player_id INTEGER,
    role TEXT,
    agent_id TEXT,
    prompt_version TEXT,
    PRIMARY KEY (game_id, player_id)
);

# rounds（回合）
CREATE TABLE IF NOT EXISTS rounds (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    game_id INTEGER,
    round_index INTEGER,
    leader_id INTEGER,
    public_state_json TEXT
);
# public_state_json示例
{
  "round": 2,
  "past_missions": [true],
  "past_votes": [
    {"1": true, "2": true, "3": false}
  ]
}

# actions（训练核心表）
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
);
