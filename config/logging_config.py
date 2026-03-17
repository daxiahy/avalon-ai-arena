# config/logging_config.py
import logging
import os
from config.config_manager import ConfigManager

class LoggingConfig:
    """
    日志配置类
    用于配置和管理日志系统
    """
    _configured = False
    
    @classmethod
    def configure(cls):
        """
        配置日志系统
        """
        if cls._configured:
            return
        
        # 获取配置管理器实例
        config_manager = ConfigManager()
        
        # 获取日志配置
        log_level = config_manager.get("logging.level", "INFO")
        log_format = config_manager.get("logging.format", "%(asctime)s - %(name)s - %(levelname)s - %(message)s")
        log_file = config_manager.get("logging.file", "logs/game.log")
        
        # 确保logs目录存在
        log_dir = os.path.dirname(log_file)
        if log_dir and not os.path.exists(log_dir):
            os.makedirs(log_dir)
        
        # 配置根日志记录器
        # 创建文件处理器
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setLevel(getattr(logging, log_level))
        file_handler.setFormatter(logging.Formatter(log_format))
        
        # 创建流处理器,使用utf-8编码
        stream_handler = logging.StreamHandler()
        stream_handler.setLevel(getattr(logging, log_level))
        stream_handler.setFormatter(logging.Formatter(log_format))
        
        # 配置根日志记录器
        logging.basicConfig(
            level=getattr(logging, log_level),
            format=log_format,
            handlers=[
                file_handler,
                stream_handler
            ]
        )
        
        # 隐藏httpx的INFO级别日志
        logging.getLogger('httpx').setLevel(logging.WARNING)
        # 隐藏urllib3的INFO级别日志（如果使用）
        logging.getLogger('urllib3').setLevel(logging.WARNING)
        
        cls._configured = True
    
    @classmethod
    def get_logger(cls, name: str = None) -> logging.Logger:
        """
        获取日志记录器
        
        Args:
            name: 日志记录器名称
            
        Returns:
            日志记录器
        """
        if not cls._configured:
            cls.configure()
        
        return logging.getLogger(name)
