#!/usr/bin/env python3
"""
启动应用（使用MySQL数据库）
"""
import os
import sys

def load_env_file():
    """安全地加载.env文件"""
    if not os.path.exists('.env'):
        return
    
    print("加载 .env 文件...")
    try:
        # 尝试不同的编码方式
        encodings = ['utf-8', 'gbk', 'utf-8-sig', 'latin1']
        
        for encoding in encodings:
            try:
                with open('.env', 'r', encoding=encoding) as f:
                    for line in f:
                        line = line.strip()
                        if line and not line.startswith('#') and '=' in line:
                            key, value = line.split('=', 1)
                            os.environ[key.strip()] = value.strip()
                print(f"✅ .env文件加载成功 (编码: {encoding})")
                return
            except UnicodeDecodeError:
                continue
        
        print("❌ 无法读取.env文件，使用默认配置")
        
    except Exception as e:
        print(f"⚠️  加载.env文件时出错: {e}")
        print("使用默认配置继续...")

# 加载环境变量
load_env_file()

# 导入并运行应用
if __name__ == "__main__":
    try:
        from app_new import app
        
        print("启动小说管理系统...")
        print("访问地址:")
        print("  用户端: http://localhost:5000")
        print("  管理端: http://localhost:5000/admin")
        print("  管理员: admin / admin123")
        print("-" * 50)
        app.run(debug=False, host='0.0.0.0', port=5000)
    except ImportError as e:
        print(f"导入失败: {e}")
        print("请确保已安装所需依赖: pip install -r requirements.txt")
        sys.exit(1)
    except Exception as e:
        print(f"启动失败: {e}")
        sys.exit(1)