import logging
import threading
from fastapi import FastAPI, Request, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse, FileResponse
from fastapi.exceptions import RequestValidationError
from fastapi.security import OAuth2PasswordBearer

from app.api.api import api_router
from app.core.config import settings
from app.services.process_monitor import process_monitor
from app.services.tensorboard_service import tensorboard_manager
from app.services.upload_service import start_cleanup
from app.services.monitoring_service import system_monitor
from app.patches.torch_load_patch import apply_patch
from app.core.audit_middleware import AuditMiddleware

# 导入认证相关模块
from app.db.session import get_db
from app.api.deps import get_current_user
from app.models.user import User
logging_level = logging.DEBUG if settings.DEBUG else logging.INFO
logging.basicConfig(
    level=logging_level,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)
logger.info(f"应用启动模式: {'DEBUG' if settings.DEBUG else 'PRODUCTION'}")

# 确保 output 下的数据目录存在。
# 清单集中在 app/core/paths.py 维护，避免此处与 config.py 各存一份而漏建目录。
import os
from app.core.paths import paths as output_paths, OUTPUT_URL_PREFIX

output_paths.ensure_dirs()
logger.info(f"Output base dir (from .env base_dir): {output_paths.HOST_BASE_DIR}")
logger.info(f"Output data root: {output_paths.BASE_DIR}")

app = FastAPI(
    title=settings.PROJECT_NAME,
    description="YOLOv8 Training and Detection Web Platform",
    version="V1",
)

app.add_middleware(AuditMiddleware)

@app.on_event("startup")
async def startup_event():
    logger.info("Application startup")
    try:
        # 应用PyTorch加载补丁，确保使用weights_only=False
        apply_patch()
        logger.info("Applied PyTorch load patch: weights_only=False by default")

        # 检查数据库连接
        from app.db.session import engine
        from sqlalchemy import text
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
            logger.info("Database connection successful")

        # 运行数据库迁移（添加 owner_id、is_password_changed 等新列）
        from app.db.init_db import init_db
        init_db()
        logger.info("Database initialization and migration completed")

        # 添加PyTorch安全全局变量
        try:
            import torch
            # 兼容性: torch.serialization.add_safe_globals 在 torch 2.4+ 才引入
            # macOS Intel 最高仅支持 torch 2.2.2, 项目实际使用 weights_only=False 加载模型
            if not hasattr(torch.serialization, 'add_safe_globals'):
                torch.serialization.add_safe_globals = lambda x: None
            from torch.nn.modules.container import Sequential
            from torch.nn import Module, ModuleList, ModuleDict

            # 导入Ultralytics模型类
            from ultralytics.nn.tasks import DetectionModel, SegmentationModel, ClassificationModel, PoseModel

            # 导入Ultralytics模块类
            from ultralytics.nn.modules import conv
            from ultralytics.nn.modules import block
            from ultralytics.nn.modules import head

            # 添加PyTorch核心类
            torch.serialization.add_safe_globals([
                Sequential,
                Module,
                ModuleList,
                ModuleDict
            ])

            # 添加Ultralytics模型类
            torch.serialization.add_safe_globals([
                DetectionModel,
                SegmentationModel,
                ClassificationModel,
                PoseModel
            ])

            # 添加Ultralytics模块类
            torch.serialization.add_safe_globals([conv.Conv])

            # 添加所有Ultralytics模块类
            # 直接添加常用的类
            try:
                # 添加常用的模块类
                from ultralytics.nn.modules.conv import Conv
                torch.serialization.add_safe_globals([Conv])
                logger.info("Successfully added common module classes to safe globals")
            except Exception as e:
                logger.warning(f"Could not add common module classes to safe globals: {e}")

            # 在PyTorch 2.6+中，使用weights_only=False参数代替添加安全全局变量
            logger.info("Using weights_only=False parameter to load models, avoiding safe globals issues")

            logger.info("PyTorch and Ultralytics safe globals added successfully")
        except ImportError as e:
            logger.warning(f"Could not add PyTorch safe globals: {e}")

        # 启动进程监控服务
        process_monitor.start()
        logger.info("Process monitor started")

        # 启动TensorBoard服务
        if tensorboard_manager.start():
            logger.info(f"TensorBoard started at {tensorboard_manager.get_url()}")
        else:
            logger.warning("Failed to start TensorBoard service")

        # 启动上传状态清理任务
        start_cleanup()
        logger.info("Upload status cleanup task started")
    except Exception as e:
        logger.error(f"Database connection failed: {e}")

# Set up CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 在生产环境中应该限制为特定域名
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files
# /static = 源码静态资源（css/js/html/字体），随代码走
# 用绝对路径挂载：相对路径 "app/static" 依赖进程 cwd，
# 换用 celery/脚本/服务方式启动时 cwd 不同就会挂不上。
app.mount("/static", StaticFiles(directory=str(settings.STATIC_DIR)), name="static")

# /output = 用户数据（数据集图片、标注图、检测结果图等），位置由 .env 的 base_dir 决定。
# 与 /static 分开挂载，是为了让「源码」与「用户数据」的访问边界保持清晰。
#
# 安全约束：只挂载浏览器确实需要直接读取的子目录，**绝不挂载 output 根**。
# 挂载根会让 models/*.pt 训练权重、logs/tensorboard/*/train_script.py 生成脚本、
# export/*.zip 导出包全部可被匿名下载 —— 本挂载不经过 JWT 校验，
# 而其余 API 全部要求 JWT，挂根等于凭空开一个无鉴权文件服务器。
# 因此 models / logs / temp / export / uploads / datasets_import 一律不在此暴露；
# 这些内容如确需下载，走已有的带鉴权 API 路由。
_BROWSABLE_OUTPUT_DIRS = (
    "datasets",
    "annotations",
    "results",
    "processed_images",
    "processed_videos",
    "video_frames",
)
for _rel in _BROWSABLE_OUTPUT_DIRS:
    _browsable_dir = output_paths.BASE_DIR / _rel
    os.makedirs(_browsable_dir, exist_ok=True)
    app.mount(
        f"{OUTPUT_URL_PREFIX}/{_rel}",
        StaticFiles(directory=str(_browsable_dir)),
        name=f"output_{_rel}",
    )

# 添加调试日志
logger.info(f"Static files directory: {settings.STATIC_DIR}")
logger.info(
    f"Output data root: {output_paths.BASE_DIR}; "
    f"browsable subdirs mounted under {OUTPUT_URL_PREFIX}/: {', '.join(_BROWSABLE_OUTPUT_DIRS)}"
)
logger.info(f"CSS files: {os.listdir(settings.STATIC_DIR / 'css')}")
logger.info(f"JS files: {os.listdir(settings.STATIC_DIR / 'js')}")

# 错误处理
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    logger.error(f"Validation error: {exc}")
    return JSONResponse(
        status_code=422,
        content={"detail": str(exc)},
    )

@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    logger.error(f"Request path: {request.url.path}")
    logger.error(f"Request method: {request.method}")
    logger.error(f"Request headers: {request.headers}")

    # 返回更详细的错误信息（仅在开发环境中）
    return JSONResponse(
        status_code=500,
        content={
            "detail": "Internal server error",
            "error": str(exc),
            "path": request.url.path,
            "method": request.method
        },
    )

# 应用关闭事件
@app.on_event("shutdown")
async def shutdown_event():
    logger.info("Application shutdown")

    # 停止进程监控服务
    process_monitor.stop()
    logger.info("Process monitor stopped")

    # 停止TensorBoard服务
    if tensorboard_manager.stop():
        logger.info("TensorBoard service stopped")
    else:
        logger.warning("Failed to stop TensorBoard service")

# Include API router
app.include_router(api_router, prefix="/api")

# 添加直接访问 CSS 和 JS 文件的路由
@app.get("/css/{file_path:path}", include_in_schema=False)
async def get_css(file_path: str):
    logger.info(f"Accessing CSS file: {file_path}")
    return RedirectResponse(url=f"/static/css/{file_path}")

@app.get("/js/{file_path:path}", include_in_schema=False)
async def get_js(file_path: str):
    logger.info(f"Accessing JS file: {file_path}")
    return RedirectResponse(url=f"/static/js/{file_path}")

@app.get("/favicon.ico", include_in_schema=False)
async def get_favicon():
    return FileResponse(str(settings.STATIC_DIR / "favicon.ico"))

@app.get("/", response_class=HTMLResponse)
async def root(request: Request):
    # 检查请求头中是否有Authorization
    auth_header = request.headers.get("Authorization")
    if auth_header:
        try:
            # 尝试获取当前用户，如果成功则返回主页面
            db = next(get_db())
            user = get_current_user(db=db, token=auth_header.replace("Bearer ", ""))
            if user:
                with open(settings.STATIC_DIR / "index.html", "r", encoding="utf-8") as f:
                    html_content = f.read()
                return HTMLResponse(content=html_content)
        except Exception:
            # 认证失败，重定向到登录页面
            pass
    
    # 检查Cookie中是否有token（备用认证方式）
    cookies = request.cookies
    if "access_token" in cookies:
        try:
            db = next(get_db())
            user = get_current_user(db=db, token=cookies["access_token"])
            if user:
                with open(settings.STATIC_DIR / "index.html", "r", encoding="utf-8") as f:
                    html_content = f.read()
                return HTMLResponse(content=html_content)
        except Exception:
            pass
    
    # 没有认证信息或认证失败，重定向到登录页面
    return RedirectResponse(url="/login")

@app.get("/login", response_class=HTMLResponse)
async def login_page():
    # 返回登录页面
    try:
        with open(settings.STATIC_DIR / "login.html", "r", encoding="utf-8") as f:
            html_content = f.read()
        return HTMLResponse(content=html_content)
    except Exception as e:
        logger.error(f"Error loading login.html: {e}")
        return HTMLResponse(content="<h1>Error loading login page</h1><p>Please check server logs.</p>", status_code=500)


