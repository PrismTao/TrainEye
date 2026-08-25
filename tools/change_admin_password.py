import getpass
import logging
import os

from sqlalchemy.orm import Session
from app.db.session import SessionLocal
from app.crud.user import get_user_by_username, update_user
from app.schemas.user import UserUpdate

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def change_admin_password(new_password: str):
    """修改管理员用户的密码"""
    db = SessionLocal()
    try:
        # 获取管理员用户
        admin_user = get_user_by_username(db, username="admin")
        if admin_user:
            # 创建用户更新对象，提供所有必需字段
            user_update = UserUpdate(
                username=admin_user.username,
                role=admin_user.role,
                password=new_password
            )
            # 更新用户密码
            updated_user = update_user(db=db, db_user=admin_user, user=user_update)
            logger.info("Admin user password updated successfully")
            return True
        else:
            logger.error("Admin user not found")
            return False
    finally:
        db.close()

if __name__ == "__main__":
    new_password = os.environ.get("NEW_ADMIN_PASSWORD") or getpass.getpass("请输入新的管理员密码: ")
    if not new_password:
        raise SystemExit("未提供新密码（设置 NEW_ADMIN_PASSWORD 环境变量或交互输入）")
    success = change_admin_password(new_password)
    if success:
        print("管理员密码已成功修改")
    else:
        print("修改管理员密码失败")