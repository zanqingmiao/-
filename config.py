"""
数据库配置文件
"""
import os
from typing import Dict, Any

# MySQL数据库配置
MYSQL_CONFIG = {
    'host': os.getenv('MYSQL_HOST', 'localhost'),
    'port': int(os.getenv('MYSQL_PORT', 3306)),
    'user': os.getenv('MYSQL_USER', 'root'),
    'password': os.getenv('MYSQL_PASSWORD', '123456'),
    'database': os.getenv('MYSQL_DATABASE', 'novels_db'),
    'charset': 'utf8mb4',
    'autocommit': True
}

def get_database_config() -> Dict[str, Any]:
    """获取数据库配置"""
    return MYSQL_CONFIG