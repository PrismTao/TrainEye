"""单元测试公共配置

导入 app 包前需保证 SECRET_KEY 已配置（app.api.deps 在缺失时会抛 RuntimeError），
同时将项目根目录加入 sys.path，使测试可脱离安装直接运行。
"""
import os
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

os.environ.setdefault("SECRET_KEY", "unit-test-secret-key")
