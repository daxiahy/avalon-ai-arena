# prompt/prompt_engine.py
import json
from typing import Dict, Any, List, Optional, TYPE_CHECKING
import logging
import os

if TYPE_CHECKING:
    from engine.game_state import GameState
    from agents.skill_manager import SkillManager
    from plugins.plugin_manager import PluginManager

class PromptEngine:
    def __init__(self, schema_path: str = "prompt/schema", plugin_manager: Optional['PluginManager'] = None):
        # 加载模块化schema文件
        self.schema = self._load_modular_schema(schema_path)
        
        # 初始化技能管理器
        from agents.skill_manager import SkillManager
        self.skill_manager = SkillManager()
        
        # 插件管理器
        self.plugin_manager = plugin_manager
        
        # 配置日志记录
        self.logger = logging.getLogger(__name__)
    
    def _load_modular_schema(self, schema_path: str) -> Dict[str, Any]:
        """
        加载模块化schema文件
        
        Args:
            schema_path: schema目录路径
            
        Returns:
            合并后的schema字典
        """
        schema = {}
        
        try:
            # 加载基础模板
            base_path = os.path.join(schema_path, "base.json")
            if os.path.exists(base_path):
                try:
                    with open(base_path, "r", encoding="utf-8") as f:
                        base_schema = json.load(f)
                        schema.update(base_schema)
                except json.JSONDecodeError as e:
                    self.logger.error(f"解析base.json失败: {e}")
                except Exception as e:
                    self.logger.error(f"读取base.json失败: {e}")
            
            # 加载各个模块
            modules = [
                ("roles", "roles"),
                ("skills", "skills"),
                ("requirements", "requirements")
            ]
            
            for module_name, module_dir in modules:
                module_path = os.path.join(schema_path, module_dir)
                if os.path.exists(module_path):
                    try:
                        module_data = self._load_module_files(module_path)
                        schema[module_name] = module_data
                    except Exception as e:
                        self.logger.error(f"加载{module_name}模块失败: {e}")
        except Exception as e:
            self.logger.error(f"加载模块化schema失败: {e}")
        
        return schema
    
    def _load_module_files(self, module_path: str) -> Dict[str, Any]:
        """
        加载模块目录下的所有文件
        
        Args:
            module_path: 模块目录路径
            
        Returns:
            模块数据字典
        """
        module_data = {}
        try:
            for file_name in os.listdir(module_path):
                if file_name.endswith(".json"):
                    item_name = os.path.splitext(file_name)[0]
                    item_path = os.path.join(module_path, file_name)
                    try:
                        with open(item_path, "r", encoding="utf-8") as f:
                            item_data = json.load(f)
                            module_data[item_name] = item_data
                    except json.JSONDecodeError as e:
                        self.logger.error(f"解析{item_path}失败: {e}")
                    except Exception as e:
                        self.logger.error(f"读取{item_path}失败: {e}")
        except Exception as e:
            self.logger.error(f"遍历模块目录{module_path}失败: {e}")
        return module_data
    
    def _get_template(self, phase: str, role: str = None) -> str:
        """
        获取模板
        
        Args:
            phase: 游戏阶段
            role: 角色名称
            
        Returns:
            模板字符串
        """
        # 优先使用基础模板
        base_template = self.schema.get("base", {}).get(phase, {}).get("prompt", "")
        if not base_template:
            # 如果基础模板不存在，使用通用模板
            base_template = self.schema.get(phase, {}).get("prompt", "")
        
        self.logger.debug(f"使用基础模板: 阶段={phase}")
        return base_template

    def _generate_game_history(self, state: 'GameState') -> str:
        """
        生成游戏历史信息
        
        Args:
            state: 游戏状态
            
        Returns:
            游戏历史信息字符串
        """
        game_history = ""
        if state.round > 1:
            game_history += "\n游戏历史："
            for i in range(state.round - 1):
                round_num = i + 1
                # 获取该轮的任务结果
                mission_result = state.mission_results[i] if i < len(state.mission_results) else "未知"
                # 获取该轮的出征队伍（从rounds_log中获取）
                mission_team = []
                if i < len(state.rounds_log):
                    round_log = state.rounds_log[i]
                    # 获取出征队伍
                    if "phases" in round_log and "team_selection" in round_log["phases"]:
                        team_selection = round_log["phases"]["team_selection"]
                        if isinstance(team_selection, dict):
                            # 从final字段中获取team
                            if "final" in team_selection and "team" in team_selection["final"]:
                                mission_team = team_selection["final"]["team"]
                            # 兼容旧格式
                            elif "team_choice" in team_selection:
                                mission_team = team_selection["team_choice"]
                        elif isinstance(team_selection, list):
                            mission_team = team_selection
                # 格式化该轮信息
                result_desc = "成功" if mission_result else "失败"
                game_history += f"\n第{round_num}轮：队伍={mission_team},结果={result_desc}"
                # 强调失败队伍与任务失败的关系
                if not mission_result and mission_team:
                    game_history += "（失败队伍可能有坏人）"
        return game_history

    def generate_team_prompt(self, state: 'GameState', leader_id: int) -> str:
        """
        生成队长选择出征队伍的 prompt
        """
        # 获取队长的可见状态及当前已知信息
        public_state = state.to_public_state(leader_id)
        role = public_state["self"]["role"]
        
        # 获取当前轮次的队伍大小
        from config.config_manager import ConfigManager
        config_manager = ConfigManager()
        team_size = config_manager.get_team_size(state.num_players, state.round)
        
        # 生成additional_info
        additional_info = f"本轮需要选择 {team_size} 人队伍,请不要多选。当前比分：蓝方 {state.blue_score} : 红方 {state.red_score}。"
        
        # 如果是梅林,告诉他他知道的坏人
        if role == "Merlin":
            bad_players = [pid for pid, info in public_state["players"].items() if info["known_alignment"] == "evil"]
            if bad_players:
                additional_info += f"你是梅林,你知道这些玩家是坏人：{bad_players}。"
        
        # 如果是坏人,告诉他他的同伙
        elif role in ["Assassin", "Bad", "Morgana", "Mordred"]:
            evil_players = [pid for pid, info in public_state["players"].items() if info["known_alignment"] == "evil"]
            if evil_players:
                additional_info += f"你是坏人,你的同伙是：{evil_players}。"
        
        # 如果是派西维尔,告诉他他知道的特殊角色
        elif role == "Percival":
            special_players = [pid for pid, info in public_state["players"].items() if info["known_alignment"] == "special"]
            if special_players:
                additional_info += f"你是派西维尔,你知道这些玩家是特殊角色（梅林或莫甘娜）：{special_players}。"

        # 生成游戏历史信息
        game_history = self._generate_game_history(state)

        # 从schema中获取模板
        template = self._get_template("team_selection", role)

        # 获取角色专属信息
        role_description = ""
        role_strategy = ""
        if "roles" in self.schema and role in self.schema["roles"]:
            role_schema = self.schema["roles"][role]
            role_description = role_schema.get("role_description", "")
            if "team_selection" in role_schema:
                role_strategy = role_schema["team_selection"].get("strategy", "")

        # 计算每轮失败票数
        fail_counts = []
        for i, result in enumerate(state.mission_results):
            if not result:
                fail_counts.append(1)
            else:
                fail_counts.append(0)
        
        # 获取游戏分析插件的分析结果
        analysis_info = ""
        if self.plugin_manager:
            game_analysis_plugin = self.plugin_manager.get_plugin("game_analysis")
            if game_analysis_plugin:
                try:
                    analysis = game_analysis_plugin.get_analysis(leader_id)
                    # 提取关键分析信息
                    analysis_info += "\n游戏分析："
                    analysis_info += f"\n可能的坏人：{analysis['predictions']['likely_evil_players']}"
                    analysis_info += f"\n可能的好人：{analysis['predictions']['likely_good_players']}"
                    analysis_info += f"\n下一次任务成功概率：{analysis['predictions']['next_mission_success']:.2f}"
                except Exception as e:
                    self.logger.error(f"获取游戏分析失败：{e}")
        
        # 格式化模板
        prompt = template.format(
            leader_id=leader_id,
            role=role,
            role_description=role_description,
            role_strategy=role_strategy,
            round=state.round,
            players=list(range(1, state.num_players + 1)),
            previous_teams=fail_counts,
            additional_info=additional_info,
            game_history=game_history,
            analysis_info=analysis_info
        )
        
        # 使用技能管理器增强提示词
        enhanced_prompt = self.skill_manager.generate_skill_enhanced_prompt(prompt, role)

        # 添加选队要求
        if "requirements" in self.schema and "team_selection" in self.schema["requirements"]:
            enhanced_prompt += f"\n\n{self.schema['requirements']['team_selection']['prompt']}"

        self.logger.info(f"Generated team prompt for player {leader_id} with role {role}")
        self.logger.debug(f"Team prompt: {enhanced_prompt}")
        
        return enhanced_prompt
    
    def generate_assassination_prompt(self, state: 'GameState', assassin_id: int) -> str:
        """
        生成刺客刺杀的 prompt
        """
        # 获取刺客角色
        role = state.roles.get(assassin_id)

        # 从schema中获取模板,优先使用角色专属模板
        template = self._get_template("assassination", role)

        # 获取刺客的可见状态
        public_state = state.to_public_state(assassin_id)
        
        # 获取刺客知道的坏人
        bad_players = [pid for pid, info in public_state["players"].items() if info["known_alignment"] == "evil"]
        
        # 生成游戏历史信息
        game_history = self._generate_game_history(state)
        
        # 格式化模板
        prompt = template.format(
            assassin_id=assassin_id,
            num_players=state.num_players,
            bad_players=bad_players,
            self_id=assassin_id,
            game_history=game_history
        )
        
        # 使用技能管理器增强提示词
        enhanced_prompt = self.skill_manager.generate_skill_enhanced_prompt(prompt, "Assassin")

        # 添加刺杀要求
        if "requirements" in self.schema and "assassination" in self.schema["requirements"]:
            enhanced_prompt += f"\n\n{self.schema['requirements']['assassination']['prompt']}"

        # 添加输出格式要求
        output_format = self.schema.get("requirements", {}).get("assassination", {}).get("output", "")
        if output_format:
            enhanced_prompt += "\n\n输出格式要求：\n"
            enhanced_prompt += "请严格按照以下JSON格式输出，不要添加任何其他文本：\n"
            enhanced_prompt += output_format

        # 确保输出格式要求在提示词末尾
        enhanced_prompt += "\n\n重要：请只返回JSON格式的响应，不要返回任何其他文本，包括Markdown格式的分析。"

        self.logger.info(f"Generated assassination prompt for player {assassin_id} with role {role}")
        self.logger.debug(f"Assassination prompt: {enhanced_prompt}")
        return enhanced_prompt

    def generate_vote_prompt(self, state: 'GameState', team: list[int], player_id: int, discussion_history: str = "") -> str:
        """
        生成投票 prompt
        """
        # 获取玩家的角色
        role = state.roles.get(player_id)
        
        # 生成游戏历史信息
        game_history = self._generate_game_history(state)
        
        # 如果有讨论历史，添加到 prompt 中
        if discussion_history:
            game_history += f"\n\n讨论记录：\n{discussion_history}"
            game_history += "\n\n提示：请分析讨论中的关键信息，特别是对队伍的怀疑和担忧。"

        # 添加推理规则提示（针对好人）
        if state.roles.get(player_id) in ["Good", "Percival"]:
            game_history += "\n\n投票推理指南：\n"
            game_history += "1. 分析失败队伍组成\n"
            game_history += "2. 基于历史数据推断可疑玩家\n"
            game_history += "3. 使用逻辑推理支持/反对当前队伍\n"
            game_history += "4. 示例：'第1轮1+2失败 → 至少1坏；第2轮只有1 fail → 1号概率极高'\n"

        # 从schema中获取模板
        template = self._get_template("vote", role)

        # 获取玩家的可见状态
        public_state = state.to_public_state(player_id)
        
        # 准备变量
        bad_players = []
        role_description = ""
        role_info = ""
        role_strategy = ""
        
        # 获取角色专属信息
        if "roles" in self.schema and role in self.schema["roles"]:
            role_schema = self.schema["roles"][role]
            role_description = role_schema.get("role_description", "")
            if "vote" in role_schema:
                role_info = role_schema["vote"].get("info", "")
                role_strategy = role_schema["vote"].get("strategy", "")
        
        # 如果是梅林,获取他知道的坏人
        if role == "Merlin":
            bad_players = [pid for pid, info in public_state["players"].items() if info["known_alignment"] == "evil"]
        
        # 如果是坏人,获取他的同伙
        elif role in ["Assassin", "Bad", "Morgana", "Mordred"]:
            bad_players = [pid for pid, info in public_state["players"].items() if info["known_alignment"] == "evil"]
        
        # 格式化角色信息
        if role_info:
            try:
                # 尝试使用所有可能的占位符进行格式化
                role_info = role_info.format(
                    bad_players=bad_players,
                    special_players=[],  # 默认空列表
                    evil_players=bad_players  # 别名，确保兼容性
                )
            except KeyError as e:
                # 如果有其他占位符，忽略它们
                self.logger.warning(f"角色信息格式化失败：{e}")
                # 使用原始字符串
                pass
        
        # 获取游戏分析插件的分析结果
        analysis_info = ""
        if self.plugin_manager:
            game_analysis_plugin = self.plugin_manager.get_plugin("game_analysis")
            if game_analysis_plugin:
                try:
                    analysis = game_analysis_plugin.get_analysis(player_id)
                    # 提取关键分析信息
                    analysis_info += "\n游戏分析："
                    analysis_info += f"\n可能的坏人：{analysis['predictions']['likely_evil_players']}"
                    analysis_info += f"\n可能的好人：{analysis['predictions']['likely_good_players']}"
                    analysis_info += f"\n下一次任务成功概率：{analysis['predictions']['next_mission_success']:.2f}"
                except Exception as e:
                    self.logger.error(f"获取游戏分析失败：{e}")
        
        # 格式化模板
        prompt = template.format(
            player_id=player_id,
            role=role,
            role_description=role_description,
            role_info=role_info,
            role_strategy=role_strategy,
            round=state.round,
            team=team,
            vote_history=state.vote_history,
            game_history=game_history,
            blue_score=state.blue_score,
            red_score=state.red_score,
            bad_players=bad_players,
            analysis_info=analysis_info
        )
        
        # 使用技能管理器增强提示词
        enhanced_prompt = self.skill_manager.generate_skill_enhanced_prompt(prompt, role)

        # 添加投票要求
        if "requirements" in self.schema and "vote" in self.schema["requirements"]:
            enhanced_prompt += f"\n\n{self.schema['requirements']['vote']['prompt']}"

        # 添加输出格式要求
        output_format = self.schema.get("requirements", {}).get("vote", {}).get("output", "")
        if output_format:
            enhanced_prompt += "\n\n输出格式要求：\n"
            enhanced_prompt += "请严格按照以下JSON格式输出，不要添加任何其他文本：\n"
            enhanced_prompt += output_format

        # 确保输出格式要求在提示词末尾
        enhanced_prompt += "\n\n重要：请只返回JSON格式的响应，不要返回任何其他文本，包括Markdown格式的分析。"

        self.logger.info(f"Generated vote prompt for player {player_id} with role {role}")
        self.logger.debug(f"Vote prompt: {enhanced_prompt}")
        return enhanced_prompt
    
    def generate_discussion_prompt(self, state: 'GameState', player_id: int, team: list[int], discussion_history: str = "") -> str:
        """
        生成讨论阶段的 prompt
        
        Args:
            state: 游戏状态
            player_id: 玩家 ID
            team: 出征队伍
            discussion_history: 之前的讨论历史
            
        Returns:
            讨论阶段的 prompt
        """
        # 获取玩家的角色
        role = state.roles.get(player_id)
        
        # 生成游戏状态信息
        game_state_info = f"当前轮次：{state.round}\n"
        game_state_info += f"当前队长：{state.leader_id}\n"
        game_state_info += f"当前比分：蓝方 {state.blue_score} : 红方 {state.red_score}\n"
        game_state_info += f"出征队伍：{team}\n"
        
        # 生成游戏历史信息
        game_history = self._generate_game_history(state)
        if game_history:
            game_state_info += game_history
        
        # 如果有讨论历史,添加到 prompt 中
        if discussion_history:
            game_state_info += f"\n之前的讨论：\n{discussion_history}\n"
        
        # 获取玩家的可见状态
        public_state = state.to_public_state(player_id)
        
        # 准备变量
        bad_players = []
        role_description = ""
        role_strategy = ""
        role_info = ""
        
        # 获取角色专属信息
        if "roles" in self.schema and role in self.schema["roles"]:
            role_schema = self.schema["roles"][role]
            role_description = role_schema.get("role_description", "")
            
            # 获取讨论策略
            if "discussion" in role_schema:
                role_strategy = role_schema["discussion"].get("strategy", "")
                role_info = role_schema["discussion"].get("info", "")
        
        # 如果是梅林,获取他知道的坏人
        if role == "Merlin":
            bad_players = [pid for pid, info in public_state["players"].items() if info["known_alignment"] == "evil"]
            if role_info:
                role_info = role_info.format(bad_players=bad_players)
        
        # 如果是坏人,获取他的同伙
        elif role in ["Assassin", "Bad", "Morgana", "Mordred"]:
            bad_players = [pid for pid, info in public_state["players"].items() if info["known_alignment"] == "evil"]
            if role_info:
                role_info = role_info.format(bad_players=bad_players)
        
        # 添加硬推理规则提示
        hard_reasoning_prompt = ""
        if role in ["Good", "Percival"]:
            hard_reasoning_prompt = "\n\n推理指南：\n"
            hard_reasoning_prompt += "1. 分析失败队伍组成\n"
            hard_reasoning_prompt += "2. 基于历史数据推断可疑玩家\n"
            hard_reasoning_prompt += "3. 使用逻辑推理支持/反对当前队伍\n"
            hard_reasoning_prompt += "4. 示例：'第1轮1+2失败 → 至少1坏；第2轮只有1 fail → 1号概率极高'\n"

        # 使用基础讨论模板
        template = self.schema.get("base", {}).get("discussion", {}).get("prompt", "")
        if not template:
            template = self.schema.get("discussion", {}).get("prompt", "")

        # 获取游戏分析插件的分析结果
        analysis_info = ""
        if self.plugin_manager:
            game_analysis_plugin = self.plugin_manager.get_plugin("game_analysis")
            if game_analysis_plugin:
                try:
                    analysis = game_analysis_plugin.get_analysis(player_id)
                    # 提取关键分析信息
                    analysis_info += "\n游戏分析："
                    analysis_info += f"\n可能的坏人：{analysis['predictions']['likely_evil_players']}"
                    analysis_info += f"\n可能的好人：{analysis['predictions']['likely_good_players']}"
                    analysis_info += f"\n下一次任务成功概率：{analysis['predictions']['next_mission_success']:.2f}"
                except Exception as e:
                    self.logger.error(f"获取游戏分析失败：{e}")
        
        # 格式化模板
        prompt = template.format(
            player_id=player_id,
            role=role,
            role_description=role_description,
            role_strategy=role_strategy,
            round=state.round,
            leader_id=state.leader_id,
            blue_score=state.blue_score,
            red_score=state.red_score,
            team=team,
            game_history=game_history,
            analysis_info=analysis_info
        )

        # 添加角色信息
        if role_info:
            prompt += f"\n{role_info}"

        # 添加硬推理规则提示
        prompt += hard_reasoning_prompt
        
        # 使用技能管理器增强提示词
        enhanced_prompt = self.skill_manager.generate_skill_enhanced_prompt(prompt, role)

        # 添加讨论要求
        if "requirements" in self.schema and "discussion" in self.schema["requirements"]:
            enhanced_prompt += f"\n\n{self.schema['requirements']['discussion']['prompt']}"

        self.logger.info(f"Generated discussion prompt for player {player_id} with role {role}")
        return enhanced_prompt

    def generate(self, phase: str, public_state: dict) -> str:
        """
        生成分层提示词
        
        Args:
            phase: 游戏阶段
            public_state: 公共状态信息
            
        Returns:
            分层结构的提示词
        """
        try:
            # 获取角色信息
            role = public_state.get("self", {}).get("role", "Good")
            player_id = public_state.get("self", {}).get("id", 1)
            
            # 构建分层提示词
            # 第一层：角色定位和核心目标
            role_prompt = self._generate_role_prompt(role, player_id)
            
            # 第二层：关键记忆和历史教训
            memory_prompt = self._generate_memory_prompt(public_state)
            
            # 第三层：当前任务和局势分析
            task_prompt = self._generate_task_prompt(phase, public_state)
            
            # 第四层：决策框架和输出要求
            framework_prompt = self._generate_framework_prompt(phase, public_state)
            
            # 第五层：链式思考提示
            cot_prompt = self._generate_cot_prompt(phase, public_state)
            
            # 获取输出格式
            output_format = self._get_output_format(phase, role)
            
            # 组合所有提示词
            prompt = f"""
{role_prompt}

{memory_prompt}

{task_prompt}

{framework_prompt}

{cot_prompt}

STATE:
{json.dumps(public_state, ensure_ascii=False, indent=2)}

OUTPUT FORMAT:
{output_format}
"""
            
            self.logger.debug(f"Generated prompt for phase {phase} and role {role}")
            return prompt
        except Exception as e:
            self.logger.error(f"生成提示词失败: {e}")
            # 返回默认提示词
            return f"# 阿瓦隆游戏\n你是玩家 {public_state.get('self', {}).get('id', 1)}，角色是 {public_state.get('self', {}).get('role', 'Good')}。\n请根据当前局势做出明智的决策。"
    
    def _get_output_format(self, phase: str, role: str) -> str:
        """
        获取指定阶段和角色的输出格式
        
        Args:
            phase: 游戏阶段
            role: 角色名称
            
        Returns:
            输出格式字符串
        """
        # 首先尝试从base中获取
        output_format = self.schema.get("base", {}).get(phase, {}).get("output", "")
        
        # 如果base中没有，尝试从直接配置中获取
        if not output_format:
            output_format = self.schema.get(phase, {}).get("output", "")
        
        # 如果仍然没有，从output_formats.specific中获取
        if not output_format:
            output_format = self.schema.get("output_formats", {}).get("specific", {}).get(phase, "")
        
        # 如果仍然没有，返回默认格式
        if not output_format:
            output_format = "{{\"content\": \"请根据角色做出决策\"}}"
        
        return output_format
    
    def _generate_framework_prompt(self, phase: str, public_state: dict) -> str:
        """
        生成决策框架和输出要求提示词
        
        Args:
            phase: 游戏阶段
            public_state: 公共状态信息
            
        Returns:
            决策框架提示词
        """
        prompt = "# 决策框架"
        prompt += "\n请按照以下步骤思考并做出决策："
        prompt += "\n1. 分析当前局势：了解比分、轮次、队伍组成等信息"
        prompt += "\n2. 回顾历史：分析前几轮的任务结果和失败队伍"
        prompt += "\n3. 考虑角色目标：根据你的角色目标做出有利于阵营的决策"
        prompt += "\n4. 预测后果：考虑你的决策可能带来的影响"
        prompt += "\n5. 做出决策：基于以上分析做出最终决策"
        
        prompt += "\n\n# 输出要求"
        prompt += "\n请严格按照以下格式输出，不要添加任何额外内容："
        
        return prompt
    
    def _generate_role_prompt(self, role: str, player_id: int) -> str:
        """
        生成角色定位和核心目标提示词
        
        Args:
            role: 角色名称
            player_id: 玩家ID
            
        Returns:
            角色定位提示词
        """
        goal = self.schema.get("game_elements", {}).get("role_goals", {}).get(role, "你是阿瓦隆玩家，你的目标是帮助你的阵营获得胜利。")
        
        return f"# 角色定位\n你是玩家 {player_id}，角色是 {role}。\n{goal}"
    
    def _generate_memory_prompt(self, public_state: dict) -> str:
        """
        生成关键记忆和历史教训提示词
        
        Args:
            public_state: 公共状态信息
            
        Returns:
            记忆和教训提示词
        """
        memory = public_state.get("memory", "")
        mission_results = public_state.get("mission_results", [])
        
        prompt = "# 关键记忆"
        
        if memory:
            prompt += f"\n{memory}"
        else:
            prompt += "\n无关键记忆"
        
        # 添加历史教训
        if mission_results:
            prompt += "\n\n# 历史教训"
            fail_count = mission_results.count(False)
            if fail_count > 0:
                prompt += f"\n前 {len(mission_results)} 轮任务中有 {fail_count} 轮失败，说明队伍中存在坏人。"
                prompt += "\n请从历史失败中吸取教训，仔细分析失败队伍的组成。"
        
        return prompt
    
    def _generate_task_prompt(self, phase: str, public_state: dict) -> str:
        """
        生成当前任务和局势分析提示词
        
        Args:
            phase: 游戏阶段
            public_state: 公共状态信息
            
        Returns:
            任务提示词
        """
        task = self.schema.get("game_elements", {}).get("phase_tasks", {}).get(phase, "完成当前任务")
        
        prompt = "# 当前任务"
        prompt += f"\n你当前的任务是：{task}"
        
        # 添加局势分析
        prompt += "\n\n# 局势分析"
        prompt += f"\n当前轮次：{public_state.get('round', 1)}"
        prompt += f"\n当前比分：蓝方 {public_state.get('blue_score', 0)} : 红方 {public_state.get('red_score', 0)}"
        prompt += f"\n当前队长：{public_state.get('leader_id', 1)}"
        
        if phase == "vote" or phase == "mission":
            team = public_state.get('current_team', [])
            prompt += f"\n当前出征队伍：{team}"
        
        return prompt
    

    
    def _generate_cot_prompt(self, phase: str, public_state: dict) -> str:
        """
        生成链式思考（Chain-of-Thought）提示词
        
        Args:
            phase: 游戏阶段
            public_state: 公共状态信息
            
        Returns:
            链式思考提示词
        """
        prompt = "# 链式思考"
        
        cot_prompt = self.schema.get("prompt_templates", {}).get("cot_prompts", {}).get(phase, self.schema.get("prompt_templates", {}).get("cot_prompts", {}).get("default", "\n请详细分析当前局势，考虑历史经验，做出符合角色目标的决策。"))
        prompt += cot_prompt
        
        return prompt
    
    def generate_mission_prompt(self, state: 'GameState', player_id: int, team: list[int]) -> str:
        """
        生成任务执行的提示词
        
        Args:
            state: 游戏状态
            player_id: 玩家 ID
            team: 出征队伍
            
        Returns:
            任务执行的提示词
        """
        try:
            # 获取玩家的角色
            role = state.roles.get(player_id)
            
            # 生成额外信息
            additional_info = self._generate_mission_additional_info(state, player_id, role)
            
            # 生成角色特定指令
            role_specific_instructions = self._generate_mission_role_instructions(state, player_id, team, role)
            
            # 从schema中获取模板
            template = self.schema.get("mission", {}).get("prompt", "")
            
            # 计算每轮失败票数
            fail_counts = self._calculate_fail_counts(state.mission_results)
            
            # 获取游戏分析插件的分析结果
            analysis_info = ""
            if self.plugin_manager:
                game_analysis_plugin = self.plugin_manager.get_plugin("game_analysis")
                if game_analysis_plugin:
                    try:
                        analysis = game_analysis_plugin.get_analysis(player_id)
                        # 提取关键分析信息
                        analysis_info += "\n游戏分析："
                        analysis_info += f"\n可能的坏人：{analysis['predictions']['likely_evil_players']}"
                        analysis_info += f"\n可能的好人：{analysis['predictions']['likely_good_players']}"
                        analysis_info += f"\n下一次任务成功概率：{analysis['predictions']['next_mission_success']:.2f}"
                    except Exception as e:
                        self.logger.error(f"获取游戏分析失败：{e}")
            
            # 格式化模板
            prompt = template.format(
                player_id=player_id,
                role=role,
                round=state.round,
                blue_score=state.blue_score,
                red_score=state.red_score,
                team=team,
                mission_results=fail_counts,
                additional_info=additional_info,
                role_specific_instructions=role_specific_instructions,
                analysis_info=analysis_info
            )
            
            # 使用技能管理器增强提示词
            enhanced_prompt = self.skill_manager.generate_skill_enhanced_prompt(prompt, role)

            # 添加任务执行要求
            if "requirements" in self.schema and "mission" in self.schema["requirements"]:
                enhanced_prompt += f"\n\n{self.schema['requirements']['mission']['prompt']}"

            # 添加输出格式要求
            output_format = self.schema.get("requirements", {}).get("mission", {}).get("output", "")
            if output_format:
                enhanced_prompt += "\n\n输出格式要求：\n"
                enhanced_prompt += "请严格按照以下JSON格式输出，不要添加任何其他文本：\n"
                enhanced_prompt += output_format

            # 确保输出格式要求在提示词末尾
            enhanced_prompt += "\n\n重要：请只返回JSON格式的响应，不要返回任何其他文本，包括Markdown格式的分析。"

            self.logger.info(f"Generated mission prompt for player {player_id} with role {role}")
            return enhanced_prompt
        except Exception as e:
            self.logger.error(f"生成任务执行提示词失败: {e}")
            # 返回默认提示词
            default_prompt = f"你是玩家 {player_id}，角色是 {role}。\n当前任务：执行任务\n出征队伍：{team}\n请根据你的角色做出决策。\n\n输出格式要求：\n请严格按照以下JSON格式输出，不要添加任何其他文本：\n{{\"action\": \"success\" | \"fail\"}}\n\n示例输出：\n{{\"action\": \"success\"}}\n\n或\n{{\"action\": \"fail\"}}\n\n重要：请只返回JSON格式的响应，不要返回任何其他文本，包括Markdown格式的分析。"
            return default_prompt
    
    def _generate_mission_additional_info(self, state: 'GameState', player_id: int, role: str) -> str:
        """
        生成任务执行的额外信息
        
        Args:
            state: 游戏状态
            player_id: 玩家 ID
            role: 角色
            
        Returns:
            额外信息字符串
        """
        additional_info = ""
        public_state = state.to_public_state(player_id)
        
        if role == "Merlin":
            bad_players = [pid for pid, info in public_state["players"].items() if info["known_alignment"] == "evil"]
            if bad_players:
                additional_info += f"你是梅林,你知道这些玩家是坏人：{bad_players}。\n"
            additional_info += "作为好人,你必须让任务成功。\n"
        elif role in ["Assassin", "Bad", "Morgana", "Mordred"]:
            evil_players = [pid for pid, info in public_state["players"].items() if info["known_alignment"] == "evil"]
            if evil_players:
                additional_info += f"你是坏人,你的同伙是：{evil_players}。\n"
            additional_info += "作为坏人,你可以选择让任务成功或失败。\n"
        elif role == "Percival":
            special_players = [pid for pid, info in public_state["players"].items() if info["known_alignment"] == "special"]
            if special_players:
                additional_info += f"你是派西维尔,你知道这些玩家是特殊角色（梅林或莫甘娜）：{special_players}。\n"
            additional_info += "作为好人,你必须让任务成功。\n"
        elif role == "Oberon":
            additional_info += "你是奥伯伦,你不知道其他坏人,其他坏人也不知道你。\n"
            additional_info += "作为坏人,你可以选择让任务成功或失败。\n"
        elif role == "Good":
            additional_info += "作为普通好人,你必须让任务成功。\n"
        
        # 生成游戏历史信息
        game_history = self._generate_game_history(state)
        if game_history:
            additional_info += game_history + "\n"
        
        return additional_info
    
    def _generate_mission_role_instructions(self, state: 'GameState', player_id: int, team: list[int], role: str) -> str:
        """
        生成任务执行的角色特定指令
        
        Args:
            state: 游戏状态
            player_id: 玩家 ID
            team: 出征队伍
            role: 角色
            
        Returns:
            角色特定指令字符串
        """
        # 对于坏人和奥伯伦，保留特殊处理逻辑（需要从config获取额外策略）
        if role in ["Assassin", "Bad", "Morgana", "Mordred"]:
            return self._generate_bad_mission_instructions(state, player_id, team, role)
        elif role == "Oberon":
            return self._generate_oberon_mission_instructions(state, role)
        
        # 对于其他角色，从schema中获取指令
        return self.schema.get("game_elements", {}).get("mission_instructions", {}).get(role, "")
    
    def _generate_bad_mission_instructions(self, state: 'GameState', player_id: int, team: list[int], role: str) -> str:
        """
        生成坏人任务执行策略
        
        Args:
            state: 游戏状态
            player_id: 玩家 ID
            team: 出征队伍
            role: 角色
            
        Returns:
            坏人任务执行策略字符串
        """
        from config.config_manager import ConfigManager
        config_manager = ConfigManager()
        mission_strategies = config_manager.get("mission.strategies", {})
        
        # 获取当前角色的策略
        role_strategies = mission_strategies.get(role, {})
        
        # 获取当前轮次的策略
        round_strategy = role_strategies.get(f"round_{state.round}", {})
        
        # 构建策略指令
        strategy_instructions = ""
        if round_strategy:
            # 检查是否在任务队伍中
            if player_id in team:
                if "if_on_mission" in round_strategy:
                    strategy_instructions += f"当前轮次策略：{round_strategy['if_on_mission']}\n"
                elif "if_red_behind" in round_strategy:
                    if state.red_score < state.blue_score:
                        strategy_instructions += f"当前轮次策略：{round_strategy['if_red_behind']}\n"
                elif "default" in round_strategy:
                    strategy_instructions += f"当前轮次策略：{round_strategy['default']}\n"
            else:
                if "else" in round_strategy:
                    strategy_instructions += f"当前轮次策略：{round_strategy['else']}\n"
        
        return f"坏人任务执行策略：\n1. 战略破坏：根据当前局势决定是否破坏任务\n2. 隐藏身份：破坏任务时不要过于明显,避免被好人发现\n3. 团队协作：与其他坏人同伙协调行动\n4. 局势评估：考虑当前比分和游戏阶段,做出最有利于坏人阵营的决策\n{strategy_instructions}"
    
    def _generate_oberon_mission_instructions(self, state: 'GameState', role: str) -> str:
        """
        生成奥伯伦任务执行策略
        
        Args:
            state: 游戏状态
            role: 角色
            
        Returns:
            奥伯伦任务执行策略字符串
        """
        from config.config_manager import ConfigManager
        config_manager = ConfigManager()
        mission_strategies = config_manager.get("mission.strategies", {})
        oberon_strategies = mission_strategies.get("Oberon", {})
        round_strategy = oberon_strategies.get(f"round_{state.round}", {})
        
        strategy_instructions = ""
        if round_strategy and "default" in round_strategy:
            strategy_instructions += f"当前轮次策略：{round_strategy['default']}\n"
        
        return f"奥伯伦任务执行策略：\n1. 独立行动：由于你不知道其他坏人,需要独立做出决策\n2. 战略破坏：根据当前局势决定是否破坏任务\n3. 隐藏身份：避免被好人或其他坏人发现你的真实身份\n{strategy_instructions}"
    
    def _calculate_fail_counts(self, mission_results: list) -> list:
        """
        计算每轮失败票数
        
        Args:
            mission_results: 任务结果列表
            
        Returns:
            失败票数列表
        """
        fail_counts = []
        for result in mission_results:
            if not result:
                fail_counts.append(1)
            else:
                fail_counts.append(0)
        return fail_counts
    
    def generate_team_adjustment_prompt(self, state: 'GameState', leader_id: int, original_team: List[int], discussion_history: str) -> str:
        """
        生成队长调整队伍的提示词
        
        Args:
            state: 游戏状态
            leader_id: 队长ID
            original_team: 原始队伍
            discussion_history: 讨论历史
            
        Returns:
            队长调整队伍的提示词
        """
        try:
            # 获取队长的角色
            role = state.roles.get(leader_id, "")
            team_size = len(original_team)
            
            # 从schema中获取模板
            template = self.schema.get("prompt_templates", {}).get("team_adjustment", {}).get("prompt", "")
            
            if not template:
                # 如果模板不存在，使用默认提示词
                default_prompt = f"你是玩家 {leader_id}，当前是本轮的队长。\n\n原始队伍：{original_team}\n请根据讨论调整队伍，保持 {team_size} 人。\n\n输出格式：{{\"adjusted_team\": [队员ID列表], \"reason\": \"调整原因\"}}"
                return default_prompt
            
            # 格式化模板
            prompt = template.format(
                leader_id=leader_id,
                role=role,
                original_team=original_team,
                team_size=team_size,
                round=state.round,
                blue_score=state.blue_score,
                red_score=state.red_score,
                discussion_history=discussion_history
            )
            
            self.logger.info(f"Generated team adjustment prompt for leader {leader_id} with role {role}, original team: {original_team}")
            self.logger.debug(f"Team adjustment prompt generated successfully")
            return prompt
        except Exception as e:
            self.logger.error(f"生成队长调整队伍提示词失败: {e}")
            # 返回默认提示词
            default_prompt = f"你是玩家 {leader_id}，当前是本轮的队长。\n\n原始队伍：{original_team}\n请根据讨论调整队伍，保持 {len(original_team)} 人。\n\n输出格式：{{\"adjusted_team\": [队员ID列表], \"reason\": \"调整原因\"}}"
            return default_prompt