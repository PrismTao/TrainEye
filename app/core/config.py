import os
from pathlib import Path
from typing import Any, List, Optional

from pydantic import AnyHttpUrl, PostgresDsn, field_validator
from pydantic_settings import BaseSettings

from app.core.paths import paths as output_paths

class Settings(BaseSettings):
    PROJECT_NAME: str = "YOLOv8 Training Platform"
    API_V1_STR: str = "/api/v1"
    DEBUG: bool = False  # 全局DEBUG模式开关
    SECRET_KEY: str = ""  # JWT签名密钥，必须从.env配置

    # Database
    POSTGRES_SERVER: str = "localhost"
    POSTGRES_USER: str = "postgres"
    POSTGRES_PASSWORD: str = "postgres"
    POSTGRES_DB: str = "yolov8_platform"
    SQLALCHEMY_DATABASE_URI: Optional[PostgresDsn] = None

    @field_validator("SQLALCHEMY_DATABASE_URI", mode="before")
    def assemble_db_connection(cls, v: Optional[str], info) -> Any:
        if isinstance(v, str):
            return v

        # 从模型中获取值
        values = {}
        for field_name in ["POSTGRES_USER", "POSTGRES_PASSWORD", "POSTGRES_SERVER", "POSTGRES_DB"]:
            try:
                values[field_name] = info.data.get(field_name)
            except (KeyError, AttributeError):
                values[field_name] = None

        return PostgresDsn.build(
            scheme="postgresql",
            username=values["POSTGRES_USER"],
            password=values["POSTGRES_PASSWORD"],
            host=values["POSTGRES_SERVER"],
            path=f"{values['POSTGRES_DB'] or ''}",
            query="client_encoding=utf8"
        )

    # Paths
    # ------------------------------------------------------------------
    # 源码目录：仍然是 app/static，只放 css/js/html/字体等**随代码走**的静态资源。
    BASE_DIR: Path = Path(__file__).resolve().parent.parent.parent
    STATIC_DIR: Path = BASE_DIR / "app" / "static"

    # 数据目录：全部落在可配置的 output 根下（见 app/core/paths.py）。
    # 通过 .env 的 OUTPUT_BASE_DIR 可整体搬迁，数据库只存相对路径。
    # 这里保留原有属性名，使既有调用方（settings.DATASETS_DIR 等）无需改动。
    OUTPUT_BASE_DIR: Path = output_paths.BASE_DIR
    UPLOADS_DIR: Path = output_paths.UPLOADS_DIR
    DATASETS_DIR: Path = output_paths.DATASETS_DIR
    MODELS_DIR: Path = output_paths.MODELS_DIR
    RESULTS_DIR: Path = output_paths.RESULTS_DIR
    ANNOTATIONS_DIR: Path = output_paths.ANNOTATIONS_DIR
    EXPORT_DIR: Path = output_paths.EXPORT_DIR
    DATASETS_IMPORT_DIR: Path = output_paths.DATASETS_IMPORT_DIR
    TEMP_DIR: Path = output_paths.TEMP_DIR
    # 图像/视频处理产物目录
    ADVANCED_AUGMENTATIONS_DIR: Path = output_paths.ADVANCED_AUGMENTATIONS_DIR
    AUGMENTED_DATASETS_DIR: Path = output_paths.AUGMENTED_DATASETS_DIR
    PROCESSED_IMAGES_DIR: Path = output_paths.PROCESSED_IMAGES_DIR
    PROCESSED_VIDEOS_DIR: Path = output_paths.PROCESSED_VIDEOS_DIR
    VIDEO_DATASETS_DIR: Path = output_paths.VIDEO_DATASETS_DIR
    VIDEO_FRAMES_DIR: Path = output_paths.VIDEO_FRAMES_DIR

    # TensorBoard
    TENSORBOARD_LOGS_DIR: Path = output_paths.TENSORBOARD_LOGS_DIR
    TENSORBOARD_PORT: int = 6006

    # YOLOv8 Settings
    YOLO_MODEL_TYPES: List[str] = ["yolov8n", "yolov8s", "yolov8m", "yolov8l", "yolov8x"]
    YOLO_TASK_TYPES: List[str] = ["detect", "segment", "pose", "obb", "detection", "segmentation", "keypoints"]

    # Celery
    CELERY_BROKER_URL: str = "redis://localhost:6379/0"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/0"

    class Config:
        case_sensitive = True
        env_file = ".env"
        extra = "allow"  # 允许额外的配置项

settings = Settings()

# 启动时确保所有 output 数据目录存在。
# 交给 paths 统一管理，避免这里和 app/main.py 各维护一份清单而漏创建目录。
output_paths.ensure_dirs()

