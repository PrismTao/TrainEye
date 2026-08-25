import logging
import math
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, Body, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List, Dict, Any
from uuid import UUID
from app.core.config import settings
from app.core.paths import paths as output_paths
from app.db.session import get_db
from app.crud import annotation_project, image_annotation
from app.crud.crud_model import model
from app.schemas.annotation import (
    AnnotationProjectCreate, AnnotationProjectResponse, AnnotationProjectUpdate,
    ImageAnnotationCreate, ImageAnnotation, ImageAnnotationUpdate,
    ProjectStats, ExportRequest, MergeProjectsRequest
)
from app.services.annotation_service import AnnotationService, BATCH_PROGRESS

router = APIRouter()

@router.get("/test")
def test_annotation():
    """测试标注API"""
    return {"message": "Annotation API is working"}

@router.post("/projects/", response_model=AnnotationProjectResponse)
def create_annotation_project(
    project: AnnotationProjectCreate,
    db: Session = Depends(get_db)
):
    """创建标注项目"""
    service = AnnotationService()
    
    # 提取import_original_annotations并从project中排除
    import_original_annotations = getattr(project, 'import_original_annotations', False)
    
    # 创建项目数据字典，排除import_original_annotations
    project_data_dict = project.model_dump()
    project_data_dict.pop('import_original_annotations', None)
    
    # 创建项目
    project_data = AnnotationProjectCreate(**project_data_dict)
    proj = service.create_project(db=db, project_data=project_data)
    
    # 如果需要导入原标注，则执行导入
    if import_original_annotations:
        import_result = service._import_existing_annotations_with_stats(db, proj)
        # 构建完整的响应数据，确保所有字段都正确序列化
        result = {
            'id': proj.id,
            'name': proj.name,
            'description': proj.description,
            'dataset_id': proj.dataset_id,
            'classes': proj.classes,
            'class_keypoints': proj.class_keypoints,
            'image_directory': proj.image_directory,
            'project_type': proj.project_type,
            'import_original_annotations': proj.import_original_annotations,
            'created_at': proj.created_at,
            'updated_at': proj.updated_at,
            'status': proj.status,
        }
        result['import_result'] = import_result
        return result
    else:
        return proj

@router.post("/projects/from-directory", response_model=AnnotationProjectResponse)
def create_project_from_directory(
    name: str = Body(...),
    description: str = Body(""),
    project_type: str = Body("detection"),
    classes: List[str] = Body(...),
    image_directory: str = Body(...),
    import_original_annotations: bool = Body(False),
    db: Session = Depends(get_db)
):
    """从目录创建标注项目"""
    # 创建项目数据对象，不包含import_original_annotations
    project_data = AnnotationProjectCreate(
        name=name,
        description=description,
        project_type=project_type,
        classes=classes,
        image_directory=image_directory
    )
    
    service = AnnotationService()
    # 调用服务方法，传入额外的导入标志
    project = service.create_project(db=db, project_data=project_data)
    
    # 如果需要导入原标注，则执行导入
    if import_original_annotations:
        import_result = service._import_existing_annotations_with_stats(db, project)
        # 构建完整的响应数据，确保所有字段都正确序列化
        result = {
            'id': project.id,
            'name': project.name,
            'description': project.description,
            'dataset_id': project.dataset_id,
            'classes': project.classes,
            'class_keypoints': project.class_keypoints,
            'image_directory': project.image_directory,
            'project_type': project.project_type,
            'import_original_annotations': project.import_original_annotations,
            'created_at': project.created_at,
            'updated_at': project.updated_at,
            'status': project.status,
        }
        result['import_result'] = import_result
        return result
    else:
        return project

@router.get("/projects/")
def get_annotation_projects(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """获取标注项目列表"""
    return annotation_project.get_multi(db, skip=skip, limit=limit)

@router.get("/projects/{project_id}", response_model=AnnotationProjectResponse)
def get_annotation_project(
    project_id: UUID,
    db: Session = Depends(get_db)
):
    """获取单个标注项目"""
    project = annotation_project.get(db, id=project_id)
    if not project:
        raise HTTPException(status_code=404, detail="项目未找到")
    return project

@router.put("/projects/{project_id}", response_model=AnnotationProjectResponse)
def update_annotation_project(
    project_id: UUID,
    project_update: AnnotationProjectUpdate,
    db: Session = Depends(get_db)
):
    """更新标注项目"""
    service = AnnotationService()
    return service.update_annotation_project(db, project_id, project_update)

@router.delete("/projects/{project_id}")
def delete_annotation_project(
    project_id: UUID,
    db: Session = Depends(get_db)
):
    """删除标注项目"""
    project = annotation_project.get(db, id=project_id)
    if not project:
        raise HTTPException(status_code=404, detail="项目未找到")
    
    # 获取项目目录并删除实际文件
    import shutil
    import os
    from pathlib import Path
    
    if project.image_directory:
        # image_directory 在 DB 里存的是相对 output 根的相对路径，
        # 先 resolve 成完整路径再做归属校验，否则相对路径永远匹配不上绝对前缀。
        project_dir = output_paths.resolve(str(project.image_directory))
        # 如果image_directory指向的是项目的images子目录，则获取父目录
        if project_dir is not None and project_dir.name == "images":
            project_dir = project_dir.parent
        annotations_root = output_paths.ANNOTATIONS_DIR
        # 确保只删除 annotations 目录下的项目目录，防止误删其他目录
        is_inside_annotations = False
        if project_dir is not None:
            try:
                project_dir.resolve().relative_to(annotations_root.resolve())
                is_inside_annotations = True
            except (ValueError, OSError):
                is_inside_annotations = False

        if project_dir is not None and project_dir.exists() and is_inside_annotations:
            try:
                shutil.rmtree(project_dir)
                logging.info(f"成功删除项目目录: {project_dir}")
            except Exception as e:
                logging.error(f"删除项目目录失败 {project_dir}: {str(e)}")
    
    annotation_project.remove(db, id=project_id)
    return {"message": "项目删除成功"}

@router.get("/projects/{project_id}/stats", response_model=ProjectStats)
def get_project_stats(
    project_id: UUID,
    db: Session = Depends(get_db)
):
    """获取项目统计信息"""
    project = annotation_project.get(db, id=project_id)
    if not project:
        raise HTTPException(status_code=404, detail="项目未找到")
    return annotation_project.get_project_stats(db, project_id=project_id)

@router.post("/projects/{project_id}/scan")
def scan_project_images(
    project_id: UUID,
    db: Session = Depends(get_db)
):
    """扫描项目图片"""
    project = annotation_project.get(db, id=project_id)
    if not project:
        raise HTTPException(status_code=404, detail="项目未找到")
    
    service = AnnotationService()
    image_directory_value = str(project.image_directory) if project.image_directory is not None else ""
    count = service.scan_images(db, project_id, image_directory_value)
    return {"message": f"扫描完成，发现 {count} 张图片"}

@router.get("/projects/{project_id}/images")
def get_project_images(
    project_id: UUID,
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db)
):
    """获取项目图片列表"""
    return image_annotation.get_by_project_id(db, project_id=project_id, skip=skip, limit=limit)

@router.get("/images/{image_id}", response_model=ImageAnnotation)
def get_image_annotation(
    image_id: UUID,
    db: Session = Depends(get_db)
):
    """获取图片标注"""
    image = image_annotation.get(db, id=image_id)
    if not image:
        raise HTTPException(status_code=404, detail="图片未找到")
    return image

@router.put("/images/{image_id}", response_model=ImageAnnotation)
def update_image_annotation(
    image_id: UUID,
    annotation_update: ImageAnnotationUpdate,
    db: Session = Depends(get_db)
):
    """更新图片标注"""
    image = image_annotation.get(db, id=image_id)
    if not image:
        raise HTTPException(status_code=404, detail="图片未找到")
    return image_annotation.update(db, db_obj=image, obj_in=annotation_update)

@router.delete("/images/{image_id}")
def delete_image_annotation(
    image_id: UUID,
    db: Session = Depends(get_db)
):
    """删除图片"""
    image = image_annotation.get(db, id=image_id)
    if not image:
        raise HTTPException(status_code=404, detail="图片未找到")
    image_annotation.remove(db, id=image_id)
    return {"message": "图片删除成功"}

@router.post("/projects/{project_id}/export")
def export_annotations(
    project_id: UUID,
    export_request: ExportRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """导出标注数据"""
    from fastapi.responses import FileResponse
    import os
    
    project = annotation_project.get(db, id=project_id)
    if not project:
        raise HTTPException(status_code=404, detail="项目未找到")
    
    service = AnnotationService()
    temp_zip_path = service.export_annotations(db, project_id, export_request)
    
    # 返回文件下载响应
    filename = f"{project.name}_export.zip"
    
    # 添加清理任务
    def cleanup_file(file_path: str):
        try:
            os.unlink(file_path)
        except:
            pass
    
    background_tasks.add_task(cleanup_file, temp_zip_path)
    
    return FileResponse(
        path=temp_zip_path,
        filename=filename,
        media_type='application/zip'
    )

@router.post("/projects/upload")
def create_project_with_images(
    name: str = Form(...),
    description: str = Form(""),
    project_type: str = Form("detection"),
    classes: str = Form(None),  # 可选参数，因为当import_original_annotations为True时可能不需要
    class_keypoints: str = Form(None),  # 新增关键点配置参数
    import_original_annotations: bool = Form(False),
    images_zip: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """创建标注项目并上传图片ZIP"""
    import json
    
    # 根据import_original_annotations决定是否需要classes
    if not import_original_annotations:
        # 如果没勾选导入原标注，则classes是必需的
        if not classes:
            raise HTTPException(status_code=400, detail="类别列表是必需的")
        
        try:
            classes_list = json.loads(classes)
        except json.JSONDecodeError:
            raise HTTPException(status_code=400, detail="类别数据格式错误")
    else:
        # 如果勾选了导入原标注，classes将从ZIP文件中解析
        classes_list = []
    
    # 解析关键点配置
    class_keypoints_config = None
    if class_keypoints:
        try:
            class_keypoints_config = json.loads(class_keypoints)
        except json.JSONDecodeError:
            raise HTTPException(status_code=400, detail="关键点配置数据格式错误")
    
    if images_zip.filename and not images_zip.filename.endswith('.zip'): 
        raise HTTPException(status_code=400, detail="只支持ZIP文件")
    
    service = AnnotationService()
    project = service.create_project_with_zip_and_import(
        db=db,
        name=name,
        description=description,
        project_type=project_type,
        classes=classes_list,
        class_keypoints=class_keypoints_config,
        import_original_annotations=import_original_annotations,
        zip_file=images_zip
    )
    
    return project

@router.post("/projects/{project_id}/export-to-dataset")
def export_to_dataset(
    project_id: UUID,
    dataset_name: str = Form(...),
    dataset_description: str = Form(""),
    # 负样本支持：为 True 时零标注的已完成图片也导出，生成空标签文件（YOLO 约定：空标签文件即负样本）
    include_negatives: bool = Form(False),
    db: Session = Depends(get_db)
):
    """将标注项目导出为数据集"""
    project = annotation_project.get(db, id=project_id)
    if not project:
        raise HTTPException(status_code=404, detail="项目未找到")
    
    service = AnnotationService()
    new_dataset = service.export_to_dataset(db, project_id, dataset_name, dataset_description, include_negatives)
    return {"message": "导出为数据集成功", "dataset_id": new_dataset.id}

@router.post("/projects/upload-folder")
def create_project_with_folder(
    name: str = Form(...),
    description: str = Form(""),
    project_type: str = Form("detection"),
    classes: str = Form(...),
    import_original_annotations: bool = Form(False),
    images: List[UploadFile] = File(...),
    db: Session = Depends(get_db)
):
    """从本地文件夹创建标注项目"""
    import json
    import tempfile
    import zipfile
    
    try:
        classes_list = json.loads(classes)
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="类别数据格式错误")
    
    # 创建临时ZIP文件
    with tempfile.NamedTemporaryFile(delete=False, suffix='.zip') as temp_zip:
        with zipfile.ZipFile(temp_zip, 'w', zipfile.ZIP_DEFLATED) as zipf:
            for image_file in images:
                # 读取文件内容
                content = image_file.file.read()
                # 将文件添加到ZIP中
                filename_value = image_file.filename if image_file.filename is not None else "unknown"
                zipf.writestr(filename_value, content)
                # 重置文件指针
                image_file.file.seek(0)
        
        temp_zip_path = temp_zip.name
    
    # 使用临时ZIP文件创建项目
    try:
        with open(temp_zip_path, 'rb') as f:
            # 创建UploadFile对象
            zip_upload = UploadFile(filename=f"{name}.zip", file=f)
            
            service = AnnotationService()
            project = service.create_project_with_zip_and_import(
                db=db,
                name=name,
                description=description,
                project_type=project_type,
                classes=classes_list,
                import_original_annotations=import_original_annotations,
                zip_file=zip_upload
            )
            
            return project
    
    finally:
        # 清理临时文件
        import os
        try:
            os.unlink(temp_zip_path)
        except:
            pass

@router.get("/browse-directories")
def browse_directories(path: str = ""): 
    """浏览本地目录"""
    import os
    import platform
    from pathlib import Path
    
    # 如果没有提供路径，返回根目录列表
    if not path:
        if platform.system() == "Windows":
            # Windows: 返回所有驱动器
            drives = []
            for letter in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
                drive_path = f"{letter}:\\"
                if os.path.exists(drive_path):
                    drives.append({
                        "name": f"{letter}:",
                        "path": drive_path,
                        "type": "drive",
                        "is_directory": True
                    })
            return {"items": drives, "current_path": ""}
        else:
            # Linux/Mac: 从根目录开始
            path = "/"
    
    try:
        path_obj = Path(path)
        if not path_obj.exists():
            raise HTTPException(status_code=404, detail="路径不存在")
        
        if not path_obj.is_dir():
            raise HTTPException(status_code=400, detail="不是有效的目录")
        
        items = []
        
        # 添加上级目录（除非是根目录）
        if path_obj.parent != path_obj:
            items.append({
                "name": "..",
                "path": str(path_obj.parent),
                "type": "parent",
                "is_directory": True
            })
        
        # 列出目录内容
        try:
            for item in sorted(path_obj.iterdir()):
                if item.is_dir():
                    items.append({
                        "name": item.name,
                        "path": str(item),
                        "type": "directory",
                        "is_directory": True
                    })
        except PermissionError:
            raise HTTPException(status_code=403, detail="没有权限访问此目录")
        
        return {
            "items": items,
            "current_path": str(path_obj)
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"浏览目录失败: {str(e)}")

@router.get("/scan-directory-images")
def scan_directory_images(directory_path: str):
    """扫描目录中的图片数量"""
    from pathlib import Path
    
    try:
        path_obj = Path(directory_path)
        if not path_obj.exists():
            raise HTTPException(status_code=404, detail="目录不存在")
        
        if not path_obj.is_dir():
            raise HTTPException(status_code=400, detail="不是有效的目录")
        
        # 支持的图片格式
        image_extensions = {'.jpg', '.jpeg', '.png', '.bmp', '.webp', '.tiff', '.tif'}
        
        image_count = 0
        image_files = []
        
        try:
            for item in path_obj.iterdir():
                if item.is_file() and item.suffix.lower() in image_extensions:
                    image_count += 1
                    image_files.append({
                        "name": item.name,
                        "path": str(item),
                        "size": item.stat().st_size
                    })
                    
                    # 只返回前10个文件作为预览
                    if len(image_files) >= 10:
                        break
        
        except PermissionError:
            raise HTTPException(status_code=403, detail="没有权限访问此目录")
        
        return {
            "directory_path": directory_path,
            "image_count": image_count,
            "sample_images": image_files,
            "is_valid": image_count > 0
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"扫描目录失败: {str(e)}")

@router.get("/projects/{project_id}/images/{image_id}/file")
def get_image_file(
    project_id: UUID,
    image_id: UUID,
    db: Session = Depends(get_db)
):
    """获取图片文件"""
    from fastapi.responses import FileResponse
    from pathlib import Path
    
    # 获取项目信息
    project = annotation_project.get(db, id=project_id)
    if not project:
        raise HTTPException(status_code=404, detail="项目未找到")
    
    # 获取图片信息
    image = image_annotation.get(db, id=image_id)
    # 检查image是否存在
    if not image:
        raise HTTPException(status_code=404, detail="图片未找到")
    
    # 获取实际的project_id值
    image_project_id = image.project_id if image.project_id is not None else UUID('00000000-0000-0000-0000-000000000000')
    if str(image_project_id) != str(project_id):
        raise HTTPException(status_code=404, detail="图片未找到")
    
    # 构建图片文件路径
    image_path_str = str(image.image_path) if image.image_path is not None else ""
    image_name_str = str(image.image_name) if image.image_name is not None else ""
    image_directory_str = str(project.image_directory) if project.image_directory is not None else ""
    
    logging.info(f"get_image_file: image_path={image_path_str}, image_name={image_name_str}, project_directory={image_directory_str}")
    
    image_file_path = None

    # image_path 的可能形态（按真实数据分布）：
    #   1. 裸文件名（"1071.png"）—— 实测 2858/2858 行全是这种，需与项目目录拼接
    #   2. 含目录层级的相对路径 —— 相对 output 根
    #   3. 绝对路径 —— 历史遗留数据
    #
    # 注意 image_path 列刻意保持普通 String（非 RelPathType）：它存的是相对
    # 「所属项目 image_directory」的路径，而不是相对 output 根，故必须在此手工拼接。
    # 而 project.image_directory 是 RelPathType 列，ORM 读出来已是绝对路径。
    project_dir = output_paths.resolve(image_directory_str) if image_directory_str else None

    if image_path_str and Path(image_path_str.replace("\\", "/")).name == image_path_str:
        # 裸文件名：项目目录 + 文件名
        if project_dir:
            image_file_path = project_dir / image_path_str
            logging.info(f"get_image_file: project_dir + image_path: {image_file_path}")
    elif image_path_str:
        # 含目录层级：可能是相对 output 根的相对路径，也可能是旧的绝对路径，
        # 统一交给 resolve()（它同时负责把旧绝对路径重挂到当前 base_dir）。
        # 绝不能直接 Path(image_path_str)：相对路径会按**进程工作目录**解析，
        # 不报错却静默找错文件。
        image_file_path = output_paths.resolve(image_path_str)
        logging.info(f"get_image_file: resolved image_path: {image_file_path}")

    # 兜底：改用 image_name 与项目目录再拼一次
    if (not image_file_path or not image_file_path.exists()) and project_dir and image_name_str:
        fallback_path = project_dir / image_name_str
        logging.info(f"get_image_file: trying fallback path: {fallback_path}")
        if fallback_path.exists():
            image_file_path = fallback_path
        else:
            logging.info(f"get_image_file: Fallback path does not exist")
    
    if not image_file_path or not image_file_path.exists():
        logging.info(f"get_image_file: Final path does not exist: {image_file_path}")
        raise HTTPException(status_code=404, detail="图片文件不存在")
    else:
        logging.info(f"get_image_file: Final path exists: {image_file_path}")
    
    return FileResponse(image_file_path)

@router.post("/images/{image_id}/auto-annotate")
def auto_annotate_image(
    image_id: UUID,
    model_id: str = Body(...),
    confidence: float = Body(0.25),
    iou: float = Body(0.45),
    overwrite: bool = Body(True),
    db: Session = Depends(get_db)
):
    """使用AI模型自动标注图片"""
    import uuid

    # 验证model_id格式
    try:
        # 尝试将model_id转换为UUID对象
        uuid.UUID(model_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="模型ID格式无效，请使用有效的UUID格式")

    # 获取图片信息
    image = image_annotation.get(db, id=image_id)
    if not image:
        raise HTTPException(status_code=404, detail="图片未找到")

    # 获取模型信息
    db_model = model.get(db, id=model_id)
    if not db_model:
        raise HTTPException(status_code=404, detail="模型未找到")
    
    # 获取项目信息
    project = annotation_project.get(db, id=image.project_id)
    if not project:
        raise HTTPException(status_code=404, detail="项目未找到")
    
    try:
        service = AnnotationService()
        project_classes_value = project.classes if project.classes is not None else []
        project_classes_final = project_classes_value if isinstance(project_classes_value, list) else []
        
        annotations = service.auto_annotate_image(
                db=db,
                image_id=image_id,
                model_path=str(db_model.path) if db_model.path is not None else "",
                project_classes=project_classes_final,
                model_type=db_model.type if db_model.type else "",
                project_type=project.project_type if project.project_type else "detection",
                confidence=confidence,
                iou=iou,
                overwrite=overwrite
            )
        
        return {
            "success": True,
            "message": "自动标注完成",
            "annotations": annotations,
            "annotation_count": len(annotations)
        }
        
    except HTTPException as e:
        # 重新抛出HTTPException，保持原始状态码和详细信息
        raise
    except ImportError as e:
        raise HTTPException(status_code=500, detail=f"依赖库安装失败: {str(e)}")
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=f"文件未找到: {str(e)}")
    except Exception as e:
        # 捕获其他所有异常，提供更详细的错误信息
        import traceback
        traceback_str = traceback.format_exc()
        logging.error(f"自动标注失败: {traceback_str}")
        raise HTTPException(status_code=500, detail=f"自动标注失败: {str(e)}")



@router.post("/projects/{project_id}/mark-all-completed")
def mark_all_completed(
    project_id: UUID,
    db: Session = Depends(get_db)
):
    """一键标记所有图片为已完成"""
    # 获取项目信息
    project = annotation_project.get(db, id=project_id)
    if not project:
        raise HTTPException(status_code=404, detail="项目未找到")
    
    try:
        # 获取所有图片
        images = image_annotation.get_by_project_id(db, project_id=project_id, skip=0, limit=10000)
        
        # 批量更新
        updated_count = 0
        for img in images:
            img_is_completed = img.is_completed if img.is_completed is not None else False
            if img_is_completed is False:
                image_annotation.update(db, db_obj=img, obj_in={"is_completed": True})
                updated_count += 1
        
        return {
            "success": True,
            "message": f"已标记 {updated_count} 张图片为完成",
            "updated_count": updated_count,
            "total_count": len(images)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"标记失败: {str(e)}")


# 扩展数据功能
@router.post("/projects/{project_id}/expand-data")
async def expand_annotation_project(
    project_id: UUID,
    import_original_annotations: bool = Form(...),
    zip_file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """为现有标注项目扩展数据"""
    project = annotation_project.get(db, id=project_id)
    if not project:
        raise HTTPException(status_code=404, detail="项目未找到")
    
    service = AnnotationService()
    result = service.expand_project_data(
        db=db,
        project_id=project_id,
        import_original_annotations=import_original_annotations,
        zip_file=zip_file
    )
    
    return result


@router.post("/merge-projects")
def merge_annotation_projects(
    request: MergeProjectsRequest,
    db: Session = Depends(get_db)
):
    """合并多个标注项目"""
    service = AnnotationService()
    return service.merge_projects(
        db=db,
        target_project_name=request.target_project_name,
        source_project_ids=request.source_project_ids,
        delete_source_projects=request.delete_source_projects,
        duplicate_handling=request.duplicate_handling
    )


# ========================================================================
# 批量预标注（v1：SAM3 文本批量；YOLO 留作 v1.1）
# ========================================================================

# 多边形简化容差的合法区间：(0, POLYGON_TOLERANCE_MAX]
# 下限必须**严格大于 0**：epsilon = tolerance × 轮廓周长，tolerance=0 意味着
# approxPolyDP 的 epsilon 为 0，即**零简化** —— 正是"单实例 452 顶点"那个缺陷本身。
# 因此 0 / 负数 / NaN / inf 一律夹到正下限，绝不放行。
POLYGON_TOLERANCE_MIN = 0.001
POLYGON_TOLERANCE_MAX = 0.2
POLYGON_TOLERANCE_DEFAULT = 0.01


def _clamp_polygon_tolerance(value: Any) -> float:
    """把任意外部输入夹进 (0, POLYGON_TOLERANCE_MAX]，并在夹紧时告警。

    刻意**夹紧而不是抛 400**：这个参数只影响多边形疏密，不影响任务能否完成，
    为它 500/400 掉一个跑几百张图的后台任务是不划算的。
    但夹紧是**强制**的 —— 恶意或手滑的客户端不能借此恢复零简化。

    非数值 / NaN / inf 落回默认值 0.01（而不是下限），因为这类输入表达的是
    "没给出有效意图"，用默认值比用极端下限更贴合语义。
    """
    try:
        tolerance = float(value)
    except (TypeError, ValueError):
        logging.warning(
            f"[BatchPreAnnotate] polygon_tolerance={value!r} 非数值，回落为默认 {POLYGON_TOLERANCE_DEFAULT}"
        )
        return POLYGON_TOLERANCE_DEFAULT

    if not math.isfinite(tolerance):
        logging.warning(
            f"[BatchPreAnnotate] polygon_tolerance={value!r} 非有限数，回落为默认 {POLYGON_TOLERANCE_DEFAULT}"
        )
        return POLYGON_TOLERANCE_DEFAULT

    if tolerance <= 0:
        logging.warning(
            f"[BatchPreAnnotate] polygon_tolerance={tolerance} ≤ 0 会关闭多边形简化，"
            f"已夹到下限 {POLYGON_TOLERANCE_MIN}"
        )
        return POLYGON_TOLERANCE_MIN

    if tolerance > POLYGON_TOLERANCE_MAX:
        logging.warning(
            f"[BatchPreAnnotate] polygon_tolerance={tolerance} 超过上限，"
            f"已夹到 {POLYGON_TOLERANCE_MAX}"
        )
        return POLYGON_TOLERANCE_MAX

    return tolerance


def _run_batch_pre_annotate(project_id: str, mode: str, sam3_text_mapping: list,
                             sam3_imgsz: int, sam3_half_precision: bool,
                             device: str = "auto",
                             polygon_tolerance: float = POLYGON_TOLERANCE_DEFAULT,
                             overwrite: bool = False):
    """后台任务：跑批量预标注（独立 DB session，因为请求 session 已关闭）

    polygon_tolerance 的夹紧**只在这里做一次**。这是通往
    `AnnotationService.batch_pre_annotate` 的唯一入口，所以夹在这里没有旁路：
    HTTP 端点、直接调用、将来任何新的调用方都必须经过此处。

    overwrite 与 tolerance 相反，**刻意不做任何"纠正"**：默认 False，
    收到什么就原样往下传（只做 bool 归一化）。它控制的是「是否删掉人工修正」，
    任何形式的自动提升为 True 都等于替用户做了不可逆的销毁决定。
    """
    from app.db.session import SessionLocal

    safe_tolerance = _clamp_polygon_tolerance(polygon_tolerance)

    db = SessionLocal()
    try:
        service = AnnotationService()
        service.batch_pre_annotate(
            db=db,
            project_id=UUID(project_id),
            mode=mode,
            sam3_text_mapping=sam3_text_mapping,
            sam3_imgsz=sam3_imgsz,
            sam3_half_precision=sam3_half_precision,
            device=device,
            polygon_tolerance=safe_tolerance,
            overwrite=bool(overwrite),
        )
    except Exception as e:
        logging.error(f"批量预标注后台任务异常: project_id={project_id}, err={e}", exc_info=True)
        BATCH_PROGRESS[project_id] = {
            "status": "failed",
            "error": str(e),
            "total": 0,
            "done": 0,
            "failed": 0,
        }
    finally:
        db.close()


@router.post("/projects/{project_id}/batch-pre-annotate")
def start_batch_pre_annotate(
    project_id: UUID,
    background_tasks: BackgroundTasks,
    mode: str = Body("sam3"),
    sam3_text_mapping: List[Dict[str, Any]] = Body(...),
    sam3_imgsz: int = Body(512),
    sam3_half_precision: bool = Body(False),
    device: str = Body("auto"),
    polygon_tolerance: float = Body(POLYGON_TOLERANCE_DEFAULT),
    overwrite: bool = Body(False),
    db: Session = Depends(get_db),
):
    """
    启动批量预标注任务（异步，立即返回；前端轮询查询进度）。

    v1 仅支持 sam3 模式 + 实例分割项目。

    device: "auto" (按 ultralytics 默认选 GPU/CPU) / "cpu" / "cuda:0" / "cuda:1" ...
    polygon_tolerance: 多边形简化容差，服务端强制夹进 (0, 0.2]，见 _clamp_polygon_tolerance。
    overwrite: 默认 **False**。False 时已有标注的图片被跳过（返回 skipped 计数）；
        True 时整列替换 —— 会**永久删掉人工修正过的 polygon**，
        而这些 polygon 是负样本（LaMa）流水线的掩膜来源。
        默认值绝不能改成 True，也不在任何条件下自动提升为 True。
    """

    # 验证项目存在
    project = annotation_project.get(db, id=project_id)
    if not project:
        raise HTTPException(status_code=404, detail="项目不存在")
    if project.project_type != "segmentation":
        raise HTTPException(status_code=400, detail="批量预标注（SAM3）仅支持实例分割项目")

    if mode != "sam3":
        raise HTTPException(status_code=400, detail=f"模式 {mode} 暂未实现，v1 仅支持 sam3")

    if not sam3_text_mapping:
        raise HTTPException(status_code=400, detail="请至少配置一个文本→类别映射")

    # 验证文本映射格式
    valid_mappings = []
    project_classes = project.classes if isinstance(project.classes, list) else []
    for m in sam3_text_mapping:
        texts = m.get("texts") if isinstance(m, dict) else None
        class_id = m.get("class_id") if isinstance(m, dict) else None
        if not texts or not isinstance(texts, list):
            continue
        if not isinstance(class_id, int) or class_id < 0 or class_id >= len(project_classes):
            continue
        valid_mappings.append({"texts": [str(t).strip() for t in texts if t], "class_id": class_id})

    if not valid_mappings:
        raise HTTPException(status_code=400, detail="文本映射无效：检查 texts/class_id 是否正确")

    project_id_str = str(project_id)

    # 若已有同名任务在进行中，拒绝重复启动
    existing = BATCH_PROGRESS.get(project_id_str, {})
    if existing.get("status") == "running":
        raise HTTPException(status_code=409, detail="该项目已有批量预标注任务进行中")

    # 验证 device 参数（限制范围，避免传奇怪值）
    allowed_devices = {"auto", "cpu"}
    try:
        import torch as _torch
        if _torch.cuda.is_available():
            for i in range(_torch.cuda.device_count()):
                allowed_devices.add(f"cuda:{i}")
    except ImportError:
        pass

    if device not in allowed_devices:
        # 不抛错，降级到 auto
        logging.warning(f"[BatchPreAnnotate] 未知 device={device}，降级为 auto")
        device = "auto"

    # 注册后台任务
    background_tasks.add_task(
        _run_batch_pre_annotate,
        project_id=project_id_str,
        mode=mode,
        sam3_text_mapping=valid_mappings,
        sam3_imgsz=sam3_imgsz,
        sam3_half_precision=sam3_half_precision,
        device=device,
        polygon_tolerance=polygon_tolerance,
        overwrite=overwrite,
    )

    # 立刻占位进度（前端首次轮询不会拿到 404）
    BATCH_PROGRESS[project_id_str] = {
        "status": "running",
        "total": 0,
        "done": 0,
        "failed": 0,
        "skipped": 0,
        "low_confidence_count": 0,
        "current_image": "",
        "device": device,  # 让前端知道实际跑什么设备
        "overwrite": bool(overwrite),
    }

    return {
        "success": True,
        "project_id": project_id_str,
        "mode": mode,
        "message": "批量预标注任务已启动，前端请轮询 /batch-pre-annotate-progress 查询进度",
    }


@router.get("/projects/{project_id}/batch-pre-annotate-progress")
def get_batch_pre_annotate_progress(project_id: UUID):
    """查询批量预标注任务进度"""
    progress = BATCH_PROGRESS.get(str(project_id))
    if not progress:
        return {"status": "not_found", "total": 0, "done": 0, "failed": 0}
    return progress

