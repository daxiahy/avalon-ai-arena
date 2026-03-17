# agents/skill_manager.py
import json
import os
from typing import Dict, Any, Optional

class SkillManager:
    """
    技能管理器,负责管理和提供AI玩家的各种技能
    """
    
    def __init__(self, schema_path: str = "prompt/schema"):
        """
        初始化技能管理器
        
        Args:
            schema_path: 技能配置目录路径
        """
        self.schema = self._load_modular_schema(schema_path)
        self.skills = self.schema.get("skills", {})
    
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
                except json.JSONDecodeError:
                    pass
                except Exception:
                    pass
            
            # 加载skills模块
            skills_path = os.path.join(schema_path, "skills")
            if os.path.exists(skills_path):
                try:
                    skills_data = {}
                    for file_name in os.listdir(skills_path):
                        if file_name.endswith(".json"):
                            item_name = os.path.splitext(file_name)[0]
                            item_path = os.path.join(skills_path, file_name)
                            try:
                                with open(item_path, "r", encoding="utf-8") as f:
                                    item_data = json.load(f)
                                    skills_data[item_name] = item_data
                            except json.JSONDecodeError:
                                pass
                            except Exception:
                                pass
                    schema["skills"] = skills_data
                except Exception:
                    pass
        except Exception:
            pass
        
        return schema
    
    def get_game_knowledge(self) -> Dict[str, str]:
        """
        获取游戏知识
        
        Returns:
            游戏规则、角色信息和胜利条件
        """
        return self.skills.get("game_knowledge", {})
    
    def get_reasoning_framework(self, role: Optional[str] = None) -> Dict[str, str]:
        """
        获取推理框架
        
        Args:
            role: 角色名称,可选
        
        Returns:
            推理框架,包括身份识别、策略推理和风险评估
        """
        reasoning = self.skills.get("reasoning", {})
        if role and isinstance(reasoning, dict) and role in reasoning:
            return reasoning[role]
        return reasoning
    
    def get_strategy(self, role: str) -> str:
        """
        获取角色策略
        
        Args:
            role: 角色名称
        
        Returns:
            角色专属策略
        """
        strategies = self.skills.get("strategies", {})
        return strategies.get(role, strategies.get("default", ""))
    
    def get_interaction_skills(self, role: Optional[str] = None) -> Dict[str, str]:
        """
        获取互动技巧
        
        Args:
            role: 角色名称,可选
        
        Returns:
            互动技巧,包括发言、说服和信息隐藏
        """
        interaction = self.skills.get("interaction", {})
        if role and isinstance(interaction, dict) and role in interaction:
            return interaction[role]
        return interaction
    
    def get_skill_prompt(self, skill_type: str, role: Optional[str] = None) -> str:
        """
        获取技能提示词
        
        Args:
            skill_type: 技能类型
            role: 角色名称,可选
        
        Returns:
            技能提示词
        """
        if skill_type == "game_knowledge":
            knowledge = self.get_game_knowledge()
            return "\n".join([f"{key}: {value}" for key, value in knowledge.items()])
        
        elif skill_type == "reasoning":
            reasoning = self.get_reasoning_framework(role)
            return "\n".join([f"{key}: {value}" for key, value in reasoning.items()])
        
        elif skill_type == "strategy":
            return self.get_strategy(role)
        
        elif skill_type == "interaction":
            interaction = self.get_interaction_skills(role)
            return "\n".join([f"{key}: {value}" for key, value in interaction.items()])
        
        return ""
    
    def generate_skill_enhanced_prompt(self, base_prompt: str, role: str) -> str:
        """
        生成增强技能的提示词
        
        Args:
            base_prompt: 基础提示词
            role: 角色名称
        
        Returns:
            增强后的提示词,包含技能信息
        """
        # 获取角色策略
        strategy = self.get_strategy(role)
        
        # 获取推理框架
        reasoning = self.get_reasoning_framework()
        reasoning_text = "\n".join([f"{key}: {value}" for key, value in reasoning.items()])
        
        # 构建增强提示词
        enhanced_prompt = base_prompt
        
        # 在提示词中添加技能信息
        if strategy:
            enhanced_prompt += f"\n\n角色策略：\n{strategy}"
        
        if reasoning_text:
            enhanced_prompt += f"\n\n推理框架：\n{reasoning_text}"
        
        return enhanced_prompt
