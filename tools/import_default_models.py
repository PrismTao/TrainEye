import logging
import os
import sys
from pathlib import Path

# 确保项目根目录在 Python 路径中
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core.config import settings
from app.crud import model
from app.db.session import SessionLocal
from app.models.model import Model

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


def get_model_type(filename: str) -> str:
    """从文件名提取模型类型"""
    name = filename.lower()
    if "yoloe" in name:
        return "yoloe"
    for n in ("8n", "8s", "8m", "8l", "8x"):
        if f"yolo{n}" in name:
            return f"yolov{n}"
    for n in ("11n", "11s", "11m", "11l", "11x"):
        if f"yolo{n}" in name:
            return f"yolov{n}"
    return "yolov8n"


def get_model_task(filename: str) -> str:
    """从文件名提取任务类型"""
    name = filename.lower()
    if "seg" in name:
        return "segment"
    if "cls" in name:
        return "classify"
    if "pose" in name:
        return "pose"
    return "detect"


def _search_dirs() -> list:
    """要搜索的模型目录(去重)"""
    project_root = Path(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    dirs = [
        Path(settings.MODELS_DIR),
        project_root / "weights",
    ]
    unique = []
    for d in dirs:
        if d not in unique:
            unique.append(d)
    return unique


def import_default_models():
    """
    导入预置模型到数据库

    Returns:
        dict: 包含以下键的字典:
            - success: 布尔值，表示导入是否成功
            - total: 整数，表示找到的模型文件总数
            - imported: 整数，表示成功导入的模型数量
            - skipped: 整数，表示跳过的已存在模型数量
            - errors: 列表，包含导入失败的模型信息
    """
    logger.info("开始导入默认模型...")

    model_files = []
    for search_dir in _search_dirs():
        if not search_dir.exists():
            continue
        logger.info(f"在目录中搜索模型文件: {search_dir}")
        for root, _, files in os.walk(search_dir):
            for file in files:
                if file.lower().endswith(".pt"):
                    model_path = Path(root) / file
                    if "temp" not in str(model_path).lower() and model_path.stat().st_size > 10000:
                        model_files.append(str(model_path.resolve()))

    model_files = list(set(model_files))

    result = {
        "success": True,
        "total": len(model_files),
        "imported": 0,
        "skipped": 0,
        "errors": [],
    }

    if not model_files:
        logger.warning("没有找到任何模型文件")
        return result

    logger.info(f"找到 {len(model_files)} 个模型文件")

    db = SessionLocal()
    try:
        for model_path in model_files:
            try:
                filename = os.path.basename(model_path)
                model_name = os.path.splitext(filename)[0]

                existing_model = db.query(Model).filter(Model.name == model_name).first()
                if existing_model:
                    logger.info(f"模型 '{model_name}' 已存在于数据库中，跳过")
                    result["skipped"] += 1
                    continue

                model_type = get_model_type(filename)
                model_task = get_model_task(filename)

                model_data = {
                    "name": model_name,
                    "description": f"默认预置模型 {filename}",
                    "type": model_type,
                    "task": model_task,
                    "path": model_path,
                    "source": "default",
                }

                model.create_with_fields(db, obj_in=model_data)
                logger.info(f"成功导入模型: '{model_name}' ({model_type}, {model_task})")
                result["imported"] += 1

            except Exception as e:
                error_msg = f"导入模型 '{model_path}' 失败: {str(e)}"
                logger.error(error_msg)
                result["errors"].append(error_msg)

        db.commit()
        logger.info("所有模型导入完成！")

    except Exception as e:
        error_msg = f"导入过程中发生错误: {str(e)}"
        logger.error(error_msg)
        result["errors"].append(error_msg)
        result["success"] = False
        db.rollback()
    finally:
        db.close()

    return result


if __name__ == "__main__":
    if sys.prefix == sys.base_prefix:
        logger.warning("警告: 当前不在Python虚拟环境中运行")
        response = input("是否继续? [y/n]: ")
        if response.lower() not in ("y", "yes"):
            sys.exit(0)
    import_default_models()
