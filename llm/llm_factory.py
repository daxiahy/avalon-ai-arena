# llm/llm_factory.py

from typing import Dict, Any, Optional
from config.config_manager import ConfigManager

from llm.base_llm import BaseLLM
from llm.aliyun_llm import AliyunLLM
from llm.fake_llm import FakeLLM


class LLMFactory:
    """
    LLM工厂类
    用于根据配置创建不同的LLM实例
    """
    
    @staticmethod
    def create_llm(name: str, config: Optional[Dict[str, Any]] = None) -> BaseLLM:
        """
        创建LLM实例
        
        Args:
            name: LLM实例名称
            config: LLM配置参数
            
        Returns:
            LLM实例
        """
        # 如果没有提供配置，从全局配置中获取
        if config is None:
            config_manager = ConfigManager()
            config = config_manager.get("llm", {})
        
        # 获取LLM类型
        llm_type = config.get("type", "aliyun")
        
        # 根据类型创建不同的LLM实例
        if llm_type == "aliyun":
            return LLMFactory._create_aliyun_llm(name, config)
        elif llm_type == "fake":
            return LLMFactory._create_fake_llm(name, config)
        else:
            # 默认使用阿里云LLM
            return LLMFactory._create_aliyun_llm(name, config)
    
    @staticmethod
    def _create_aliyun_llm(name: str, config: Dict[str, Any]) -> AliyunLLM:
        """
        创建阿里云百炼LLM实例
        
        Args:
            name: LLM实例名称
            config: LLM配置参数
            
        Returns:
            阿里云百炼LLM实例
        """
        model = config.get("model", "qwen-plus")
        api_key = config.get("api_key")
        base_url = config.get("base_url", "https://dashscope.aliyuncs.com/compatible-mode/v1")
        
        return AliyunLLM(
            name=name,
            model=model,
            api_key=api_key,
            base_url=base_url
        )
    
    @staticmethod
    def _create_fake_llm(name: str, config: Dict[str, Any]) -> FakeLLM:
        """
        创建模拟LLM实例
        
        Args:
            name: LLM实例名称
            config: LLM配置参数
            
        Returns:
            模拟LLM实例
        """
        model_name = config.get("model_name", "fake-llm")
        return FakeLLM(model_name=model_name)
