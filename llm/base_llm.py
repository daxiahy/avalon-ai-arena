# llm/base_llm.py

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional


class BaseLLM(ABC):
    """
    LLM基类
    所有LLM实现都应该继承自这个类
    """
    
    def __init__(self, name: str, model: str = None):
        """
        初始化LLM
        
        Args:
            name: LLM实例名称
            model: 模型名称
        """
        self.name = name
        self.model = model
    
    @abstractmethod
    async def generate(self, prompt: str) -> Dict[str, Any]:
        """
        生成LLM响应
        
        Args:
            prompt: 提示词
            
        Returns:
            结构化的响应数据
        """
        pass
    
    def get_name(self) -> str:
        """
        获取LLM名称
        
        Returns:
            LLM名称
        """
        return self.name
    
    def get_model(self) -> Optional[str]:
        """
        获取模型名称
        
        Returns:
            模型名称
        """
        return self.model
