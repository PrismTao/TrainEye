import os
import sys

# 确保虚拟环境 bin 目录在 PATH 中（PyCharm 运行配置用 SDK_HOME 指定解释器，
# 不 activate venv，导致 yolo/pip/tensorboard 等 venv/bin 下的 CLI 找不到）
_venv_bin = os.path.dirname(sys.executable)
if _venv_bin not in os.environ.get('PATH', '').split(os.pathsep):
    os.environ['PATH'] = _venv_bin + os.pathsep + os.environ.get('PATH', '')

import logging
import uvicorn
from app.db.init_db import init_db
# from app.services.tensorboard_service import tensorboard_manager

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

if __name__ == "__main__":
    try:
        # Initialize database
        logger.info("Initializing database...")
        init_db()
        logger.info("Database initialization completed successfully")

        # # Start TensorBoard service
        # logger.info("Starting TensorBoard service...")
        # if tensorboard_manager.start():
        #     logger.info(f"TensorBoard service started successfully at {tensorboard_manager.get_url()}")
        # else:
        #     logger.warning("Failed to start TensorBoard service")

        # Start server
        logger.info("Starting server...")
        uvicorn.run(
            "app.main:app",
            host="0.0.0.0",
            port=9000,
            reload=True,
            # 排除训练产物目录：train_script.py / results.csv / 模型权重等写入
            # 会触发 watchfiles 重载，导致服务重启并杀掉训练子进程
            reload_excludes=[
                "logs/tensorboard/*",
                "logs/tensorboard",
                "app/static/models/*",
                "app/static/models",
                "models/*",
            ],
        )
    except Exception as e:
        logger.error(f"Error during startup: {e}", exc_info=True)
