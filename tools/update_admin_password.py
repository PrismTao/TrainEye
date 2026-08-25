import getpass
import logging
import os

import psycopg2
from passlib.context import CryptContext

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 密码加密上下文
pwd_context = CryptContext(
    schemes=["pbkdf2_sha256"],
    deprecated="auto",
    pbkdf2_sha256__default_rounds=29000
)

def get_password_hash(password: str) -> str:
    """生成密码哈希"""
    return pwd_context.hash(password)

def update_admin_password_directly(new_password: str):
    """直接连接数据库修改管理员密码"""
    try:
        # 数据库连接参数，从环境变量读取（参考 .env.example）
        db_params = {
            'dbname': os.environ.get('POSTGRES_DB', 'yolov8_platform'),
            'user': os.environ.get('POSTGRES_USER', 'postgres'),
            'password': os.environ.get('POSTGRES_PASSWORD', ''),
            'host': os.environ.get('POSTGRES_SERVER', 'localhost'),
            'port': os.environ.get('POSTGRES_PORT', '5432'),
        }
        
        # 连接到数据库
        conn = psycopg2.connect(**db_params)
        cursor = conn.cursor()
        
        # 生成新密码的哈希值
        hashed_password = get_password_hash(new_password)
        
        # 直接执行SQL更新语句
        # 使用id=1假设管理员用户是第一个创建的用户
        update_query = """UPDATE users SET password = %s WHERE username = 'admin'"""
        cursor.execute(update_query, (hashed_password,))
        
        # 提交事务
        conn.commit()
        
        # 检查是否有行被更新
        if cursor.rowcount > 0:
            logger.info(f"成功更新管理员密码")
            return True
        else:
            logger.error(f"未找到用户名'admin'的用户")
            return False
            
    except Exception as e:
        logger.error(f"更新密码时出错: {e}")
        return False
    finally:
        # 关闭游标和连接
        if 'cursor' in locals() and cursor:
            cursor.close()
        if 'conn' in locals() and conn:
            conn.close()

if __name__ == "__main__":
    new_password = os.environ.get("NEW_ADMIN_PASSWORD") or getpass.getpass("请输入新的管理员密码: ")
    if not new_password:
        raise SystemExit("未提供新密码（设置 NEW_ADMIN_PASSWORD 环境变量或交互输入）")
    success = update_admin_password_directly(new_password)
    if success:
        print("管理员密码已成功修改")
    else:
        print("修改管理员密码失败，请查看日志获取详细信息")