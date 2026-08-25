from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, Body
from fastapi.responses import FileResponse, JSONResponse
from sqlalchemy.orm import Session
from pydantic import BaseModel
from pathlib import Path
import os
import shutil
import uuid
import json
import zipfile
import subprocess
import platform
import tempfile

from app.db.session import get_db
from app.schemas.dataset import Dataset
from app.services import dataset_service
from app.services.upload_service import upload_manager
from app.crud import dataset
from app.core.config import settings
from app.core.paths import paths as output_paths

router = APIRouter()

class UploadResponse(BaseModel):
    file_id: str
    message: str

class UploadStatusResponse(BaseModel):
    file_id: str
    filename: str
    total_size: int
    uploaded_size: int
    upload_speed: float
    status: str
    progress: int
    message: str
    error: Optional[str] = None
    elapsed_time: float
    estimated_time: float
    result_path: Optional[str] = None

@router.post("/upload-init", response_model=UploadResponse)
async def init_dataset_upload(
    name: str = Form(...),
    file: UploadFile = File(...)
):
    """
    初始化数据集上传，返回文件ID用于跟踪上传状态
    """
    # 创建上传任务
    file_id = upload_manager.create_upload(file.filename, file.size)

    return {
        "file_id": file_id,
        "message": "上传初始化成功，请开始上传文件"
    }

@router.get("/upload-status/{file_id}", response_model=UploadStatusResponse)
async def get_upload_status(file_id: str):
    """
    获取上传状态
    """
    status = upload_manager.get_status(file_id)
    if not status:
        raise HTTPException(status_code=404, detail="上传任务不存在")

    return status

@router.post("/", response_model=Dataset)
async def create_dataset(
    name: str = Form(...),
    description: Optional[str] = Form(None),
    task: str = Form("detect"),  # 任务类型
    file: UploadFile = File(...),
    file_id: Optional[str] = Form(None),
    split_dataset_enabled: bool = Form(False),
    train_ratio: float = Form(0.7),
    val_ratio: float = Form(0.15),
    test_ratio: float = Form(0.15),
    random_seed: int = Form(42),
    db: Session = Depends(get_db)
):
    """
    Create a new dataset from a ZIP file
    """
    return await dataset_service.create_dataset(
        db=db,
        name=name,
        description=description,
        task=task,
        file=file,
        file_id=file_id,
        split_dataset_enabled=split_dataset_enabled,
        train_ratio=train_ratio,
        val_ratio=val_ratio,
        test_ratio=test_ratio,
        random_seed=random_seed
    )

@router.get("/", response_model=List[Dataset])
def read_datasets(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """
    Retrieve datasets
    """
    datasets = dataset_service.get_datasets(db, skip=skip, limit=limit)
    return datasets

@router.get("/local-available", response_model=List[Dict[str, Any]])
def get_available_local_datasets():
    """
    获取可用的本地数据集目录列表
    """
    return dataset_service.get_available_local_datasets()

@router.get("/directory-info", response_model=Dict[str, Any])
def get_directory_info(name: str):
    """
    获取指定目录的信息
    """
    return dataset_service.get_directory_info(name)

@router.get("/browse-filesystem", response_model=Dict[str, Any])
def browse_filesystem(path: Optional[str] = None):
    """
    浏览本地文件系统
    """
    return dataset_service.browse_filesystem(path)

# 我们使用browse-filesystem API来浏览文件系统

@router.get("/validate-external-directory", response_model=Dict[str, Any])
def validate_external_directory(path: str):
    """
    验证外部数据集目录是否有效
    """
    return dataset_service.validate_external_directory(path)

@router.get("/validate-local-directory", response_model=Dict[str, Any])
def validate_local_directory(path: str):
    """
    验证本地数据集目录是否有效
    """
    return dataset_service.validate_external_directory(path)  # 复用现有的验证函数

@router.post("/register-external", response_model=Dataset)
def register_external_dataset(
    name: str = Body(...),
    description: Optional[str] = Body(None),
    external_path: str = Body(...),
    task: str = Body("detect"),  # 任务类型
    split_dataset_enabled: bool = Body(False),
    train_ratio: float = Body(0.7),
    val_ratio: float = Body(0.15),
    test_ratio: float = Body(0.15),
    random_seed: int = Body(42),
    db: Session = Depends(get_db)
):
    """
    注册外部数据集目录
    """
    return dataset_service.register_external_dataset(
        db=db,
        name=name,
        description=description,
        external_path=external_path,
        task=task,
        split_dataset_enabled=split_dataset_enabled,
        train_ratio=train_ratio,
        val_ratio=val_ratio,
        test_ratio=test_ratio,
        random_seed=random_seed
    )

class DatasetImageItem(BaseModel):
    """数据集内一张图片的元信息（供预览弹窗使用）。"""
    name: str
    split: str          # train / val / test
    url: str            # 前端可直接放进 <img src> 的地址
    size: int           # 字节数
    has_label: bool     # 是否有配套的标签文件


class DatasetImagesResponse(BaseModel):
    total: int
    skip: int
    limit: int
    has_more: bool
    counts: Dict[str, int]              # 各 split 的图片数
    items: List[DatasetImageItem]


# 注意：本路由必须定义在 `@router.get("/{dataset_id}")` **之前**。
# FastAPI 按注册顺序匹配，`/{dataset_id}` 是贪婪的路径参数，
# 若先注册它，"/xxx/images" 会被它吞掉（dataset_id="xxx" 而 "images" 无处可去 -> 404）。
@router.get("/{dataset_id}/images", response_model=DatasetImagesResponse)
def read_dataset_images(
    dataset_id: str,
    skip: int = 0,
    limit: int = 20,
    split: Optional[str] = None,
    db: Session = Depends(get_db),
):
    """分页列出数据集内的图片，供前端预览弹窗滚动加载。

    图片本身不经过本接口传输：返回的是 `/output/...` 静态地址，
    由浏览器直接去取（可走缓存、支持 Range、不占用应用线程）。
    本接口只负责「有哪些图、在第几页」。

    排序固定为 split(train/val/test) + 文件名，保证分页稳定 ——
    否则滚动加载时会出现重复或漏图。
    """
    db_dataset = dataset_service.get_dataset(db, dataset_id=dataset_id)

    # dataset.path 是 RelPathType 列，ORM 读出来已是绝对路径；
    # 仍过一次 resolve 以兼容尚未迁移的存量绝对路径。
    dataset_dir = output_paths.resolve(str(db_dataset.path))
    if dataset_dir is None or not dataset_dir.exists():
        raise HTTPException(status_code=404, detail=f"数据集目录不存在: {db_dataset.path}")

    image_exts = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
    splits = [split] if split in ("train", "val", "test") else ["train", "val", "test"]

    all_items: List[DatasetImageItem] = []
    counts: Dict[str, int] = {}

    for sp in splits:
        images_dir = dataset_dir / sp / "images"
        labels_dir = dataset_dir / sp / "labels"
        if not images_dir.exists():
            counts[sp] = 0
            continue

        files = sorted(
            (f for f in images_dir.iterdir()
             if f.is_file() and f.suffix.lower() in image_exts),
            key=lambda f: f.name.lower(),
        )
        counts[sp] = len(files)

        for f in files:
            try:
                size = f.stat().st_size
            except OSError:
                size = 0
            all_items.append(DatasetImageItem(
                name=f.name,
                split=sp,
                # relativize -> to_url：换机器后 URL 依然正确（不含 base_dir）
                url=output_paths.to_url(output_paths.relativize(f)),
                size=size,
                has_label=(labels_dir / (f.stem + ".txt")).exists(),
            ))

    total = len(all_items)
    skip = max(0, skip)
    limit = max(1, min(limit, 200))     # 上限防止前端一次拉爆
    page = all_items[skip:skip + limit]

    return DatasetImagesResponse(
        total=total,
        skip=skip,
        limit=limit,
        has_more=(skip + len(page)) < total,
        counts=counts,
        items=page,
    )


@router.get("/{dataset_id}", response_model=Dataset)
def read_dataset(
    dataset_id: str,
    db: Session = Depends(get_db)
):
    """
    Get a specific dataset by id
    """
    dataset = dataset_service.get_dataset(db, dataset_id=dataset_id)
    return dataset

@router.post("/import-local", response_model=Dataset)
def import_local_dataset(
    name: str = Body(...),
    description: Optional[str] = Body(None),
    directory_name: str = Body(...),
    task: str = Body("detect"),  # 任务类型
    split_dataset_enabled: bool = Body(False),
    train_ratio: float = Body(0.7),
    val_ratio: float = Body(0.15),
    test_ratio: float = Body(0.15),
    random_seed: int = Body(42),
    db: Session = Depends(get_db)
):
    """
    从本地目录导入数据集
    """
    return dataset_service.import_local_dataset(
        db=db,
        name=name,
        description=description,
        directory_name=directory_name,
        task=task,
        split_dataset_enabled=split_dataset_enabled,
        train_ratio=train_ratio,
        val_ratio=val_ratio,
        test_ratio=test_ratio,
        random_seed=random_seed
    )

@router.post("/import-external", response_model=Dataset)
def import_external_dataset(
    name: str = Body(...),
    description: Optional[str] = Body(None),
    directory_path: str = Body(...),
    task: str = Body("detect"),  # 任务类型
    split_dataset_enabled: bool = Body(False),
    train_ratio: float = Body(0.7),
    val_ratio: float = Body(0.15),
    test_ratio: float = Body(0.15),
    random_seed: int = Body(42),
    db: Session = Depends(get_db)
):
    """
    从外部目录导入数据集
    """
    return dataset_service.import_external_dataset(
        db=db,
        name=name,
        description=description,
        directory_path=directory_path,
        task=task,
        split_dataset_enabled=split_dataset_enabled,
        train_ratio=train_ratio,
        val_ratio=val_ratio,
        test_ratio=test_ratio,
        random_seed=random_seed
    )

@router.post("/{dataset_id}/split", response_model=Dict[str, Any])
def split_dataset_endpoint(
    dataset_id: str,
    train_ratio: float = Body(0.7),
    val_ratio: float = Body(0.15),
    test_ratio: float = Body(0.15),
    random_seed: int = Body(42),
    mode: str = Body("from_train"),
    db: Session = Depends(get_db)
):
    """
    分割数据集为训练集、验证集和测试集
    """
    # 检查比例总和是否为1
    if abs(train_ratio + val_ratio + test_ratio - 1.0) > 0.001:
        raise HTTPException(
            status_code=400,
            detail="分割比例总和必须为1.0",
        )

    # 获取数据集
    db_dataset = dataset_service.get_dataset(db, dataset_id=dataset_id)

    # 负样本素材集不可分割：标签全为空文件，分出去的 val/test 没有任何 GT 框，
    # 会使 mAP 恒为 0。它的正确用法是被掺入正样本数据集的 train 分片。
    if getattr(db_dataset, "is_negative", False):
        raise HTTPException(
            status_code=400,
            detail=(
                f"「{db_dataset.name}」是负样本素材集，不支持分割。"
                f"负样本标签全为空文件，分割出的验证集没有任何标注框，会使 mAP 恒为 0。"
                f"请改用「掺入负样本」把它按 0-10% 比例加入正样本数据集的训练集。"
            ),
        )

    # 掺过负样本的数据集分割后，负样本会被随机打散进 val/test（from_train 用 random.sample，
    # redistribute 会清空重排），空标签验证图拉低 mAP 且破坏与历史训练的可比性
    from app.crud.crud_negative_blend import negative_blend as _blend_crud
    blend_records = _blend_crud.get_by_target(db, target_dataset_id=dataset_id, only_active=True)
    split_warnings = []
    if blend_records:
        blended_total = sum(r.image_count or 0 for r in blend_records)
        split_warnings.append(
            f"该数据集含 {blended_total} 张掺入的负样本（来自 {len(blend_records)} 个负样本集）。"
            f"分割会将其随机打散到 val/test —— 负样本标签为空，进入验证集会拉低 mAP，"
            f"并破坏与历史训练的可比性。建议先撤销掺入，分割完成后再重新掺入。"
        )

    # 执行分割
    result = dataset_service.split_dataset(
        Path(db_dataset.path),
        train_ratio=train_ratio,
        val_ratio=val_ratio,
        test_ratio=test_ratio,
        random_seed=random_seed,
        mode=mode
    )

    # 更新数据库中的图像数量
    db_dataset = dataset.update(db, db_obj=db_dataset, obj_in={
        "image_count": result["total"]
    })

    return {
        "success": True,
        "message": "数据集分割成功",
        "result": result,
        "warnings": split_warnings
    }

@router.delete("/{dataset_id}", response_model=Dataset)
def delete_dataset(
    dataset_id: str,
    db: Session = Depends(get_db)
):
    """
    Delete a dataset
    """
    return dataset_service.delete_dataset(db, dataset_id=dataset_id)

@router.post("/import-coco", response_model=Dataset)
async def import_coco_dataset(
    name: str = Form(...),
    description: Optional[str] = Form(None),
    file: UploadFile = File(...),
    file_id: Optional[str] = Form(None),
    split_dataset_enabled: bool = Form(False),
    train_ratio: float = Form(0.7),
    val_ratio: float = Form(0.15),
    test_ratio: float = Form(0.15),
    random_seed: int = Form(42),
    db: Session = Depends(get_db)
):
    """
    从COCO格式的JSON文件导入数据集
    """
    # 验证文件类型
    if not file.filename.endswith('.json'):
        raise HTTPException(
            status_code=400,
            detail="只接受JSON格式的COCO数据集文件"
        )

    # 调用服务函数处理导入
    return await dataset_service.import_coco_dataset(
        db=db,
        name=name,
        description=description,
        file=file,
        file_id=file_id,
        split_dataset_enabled=split_dataset_enabled,
        train_ratio=train_ratio,
        val_ratio=val_ratio,
        test_ratio=test_ratio,
        random_seed=random_seed
    )

@router.post("/convert-coco", response_model=Dict[str, Any])
async def convert_coco_json(
    file: UploadFile = File(...),
    split_enabled: bool = Form(True),
    train_ratio: float = Form(0.7),
    val_ratio: float = Form(0.15),
    test_ratio: float = Form(0.15),
    random_seed: int = Form(42)
):
    """
    将COCO格式的JSON文件转换为YOLO格式的标签文件
    """
    # 验证文件类型
    if not file.filename.endswith('.json'):
        raise HTTPException(
            status_code=400,
            detail="只接受JSON格式的COCO数据集文件"
        )

    # 创建临时目录
    temp_dir = Path(settings.TEMP_DIR) / "coco_convert" / str(uuid.uuid4())
    os.makedirs(temp_dir, exist_ok=True)

    # 保存上传的JSON文件
    json_path = temp_dir / "annotations.json"
    with open(json_path, "wb") as f:
        f.write(await file.read())

    try:
        # 创建输出目录结构
        output_dir = temp_dir / "yolo_labels"
        os.makedirs(output_dir, exist_ok=True)

        if split_enabled:
            train_dir = output_dir / "train" / "labels"
            val_dir = output_dir / "val" / "labels"
            test_dir = output_dir / "test" / "labels"
            os.makedirs(train_dir, exist_ok=True)
            os.makedirs(val_dir, exist_ok=True)
            os.makedirs(test_dir, exist_ok=True)

            # 创建图像目录（仅用于说明）
            os.makedirs(output_dir / "train" / "images", exist_ok=True)
            os.makedirs(output_dir / "val" / "images", exist_ok=True)
            os.makedirs(output_dir / "test" / "images", exist_ok=True)
        else:
            labels_dir = output_dir / "labels"
            os.makedirs(labels_dir, exist_ok=True)
            # 创建图像目录（仅用于说明）
            os.makedirs(output_dir / "images", exist_ok=True)

        # 调用转换函数
        result = dataset_service.convert_coco_to_yolo(
            json_path=json_path,
            output_dir=output_dir,
            split_enabled=split_enabled,
            train_ratio=train_ratio,
            val_ratio=val_ratio,
            test_ratio=test_ratio,
            random_seed=random_seed
        )

        # 创建一个README文件，说明如何使用转换后的标签文件
        with open(output_dir / "README.txt", "w", encoding="utf-8") as f:
            f.write("COCO格式转YOLO格式标签文件\n")
            f.write("=======================\n\n")
            f.write("目录结构说明：\n")
            if split_enabled:
                f.write("- train/labels: 训练集标签文件\n")
                f.write("- val/labels: 验证集标签文件\n")
                f.write("- test/labels: 测试集标签文件\n")
                f.write("- train/images: 训练集图像目录（需要手动添加图像）\n")
                f.write("- val/images: 验证集图像目录（需要手动添加图像）\n")
                f.write("- test/images: 测试集图像目录（需要手动添加图像）\n")
            else:
                f.write("- labels: 标签文件\n")
                f.write("- images: 图像目录（需要手动添加图像）\n")
            f.write("\n图像文件名要求：\n")
            f.write("- 图像文件名必须与标签文件名一致（不包括扩展名）\n")
            f.write("- 如果COCO JSON中的文件名包含路径（如'data/image.jpg'），只需使用文件名部分（'image.jpg'）\n")
            f.write("\n类别信息：\n")
            for idx, cls in enumerate(result["classes"]):
                f.write(f"- {idx}: {cls}\n")

        # 创建一个classes.txt文件
        with open(output_dir / "classes.txt", "w", encoding="utf-8") as f:
            for cls in result["classes"]:
                f.write(f"{cls}\n")

        # 创建一个dataset.yaml文件
        with open(output_dir / "dataset.yaml", "w", encoding="utf-8") as f:
            f.write(f"path: {output_dir.absolute()}\n")
            if split_enabled:
                f.write("train: train/images\n")
                f.write("val: val/images\n")
                f.write("test: test/images\n")
            else:
                f.write("train: images\n")
                f.write("val: images\n")
            f.write(f"nc: {len(result['classes'])}\n")
            f.write(f"names: {json.dumps(result['classes'], ensure_ascii=False)}\n")

        # 返回结果
        return {
            "success": True,
            "message": "COCO格式JSON文件已成功转换为YOLO格式标签文件",
            "output_dir": str(output_dir),
            "file_count": result["file_count"],
            "classes": result["classes"],
            "class_count": len(result["classes"]),
            "annotation_count": result["annotation_count"]
        }
    except Exception as e:
        # 发生错误时，删除临时目录
        shutil.rmtree(temp_dir, ignore_errors=True)
        raise HTTPException(
            status_code=500,
            detail=f"转换失败: {str(e)}"
        )

@router.post("/open-folder", response_model=Dict[str, Any])
async def open_folder(data: Dict[str, str]):
    """
    打开本地文件夹
    """
    path = data.get("path")
    if not path or not os.path.exists(path):
        raise HTTPException(
            status_code=404,
            detail="指定的路径不存在"
        )

    try:
        # 根据操作系统打开文件夹
        system = platform.system()
        if system == "Windows":
            os.startfile(path)
        elif system == "Darwin":  # macOS
            subprocess.Popen(["open", path])
        else:  # Linux
            subprocess.Popen(["xdg-open", path])

        return {"success": True, "message": "文件夹已打开"}
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"打开文件夹失败: {str(e)}"
        )

@router.get("/download-labels-zip")
async def download_labels_zip(path: str):
    """
    将标签文件打包成ZIP文件并提供下载
    """
    if not path or not os.path.exists(path):
        raise HTTPException(
            status_code=404,
            detail="指定的路径不存在"
        )

    try:
        # 创建临时ZIP文件
        temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=".zip")
        temp_file.close()

        # 创建ZIP文件
        with zipfile.ZipFile(temp_file.name, 'w', zipfile.ZIP_DEFLATED) as zipf:
            # 遍历目录并添加文件
            for root, dirs, files in os.walk(path):
                for file in files:
                    file_path = os.path.join(root, file)
                    # 计算相对路径
                    rel_path = os.path.relpath(file_path, path)
                    # 添加到ZIP文件
                    zipf.write(file_path, rel_path)

        # 返回ZIP文件
        response = FileResponse(
            path=temp_file.name,
            filename="yolo_labels.zip",
            media_type="application/zip"
        )

        # 设置一个回调函数，在响应发送后删除临时文件
        async def remove_file():
            try:
                os.unlink(temp_file.name)
            except Exception as e:
                print(f"删除临时文件失败: {str(e)}")

        response.background = remove_file
        return response
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"创建ZIP文件失败: {str(e)}"
        )
