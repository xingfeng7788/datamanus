"""
初始化模型配置相关的数据库表
运行方式: python -m src.scripts.init_model_tables
"""

from src.database import engine, Base
from src.models.model_config import ModelProvider, ModelConfig

def init_tables():
    """创建模型配置相关的表"""
    # 只创建model_config模块中定义的表
    ModelProvider.__table__.create(engine, checkfirst=True)
    ModelConfig.__table__.create(engine, checkfirst=True)
    print("模型配置表创建成功!")

if __name__ == "__main__":
    init_tables()
