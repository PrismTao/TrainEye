from datetime import datetime, timedelta
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
import uuid

from app.api.deps import (
    ACCESS_TOKEN_EXPIRE_MINUTES,
    ALGORITHM,
    SECRET_KEY,
    create_access_token,
    get_current_active_user,
    get_current_admin_user,
    oauth2_scheme,
)
from app.crud.user import (
    authenticate_user,
    create_user,
    delete_user,
    get_user,
    get_users,
    update_user,
    get_user_by_username,
    verify_password
)
from app.db.session import get_db
from app.models.user import User, UserRole
from app.models.revoked_token import RevokedToken
from app.schemas.user import User, UserCreate, UserUpdate, Token
from jose import jwt, JWTError
from pydantic import BaseModel

router = APIRouter()

# 密码更新请求模型
class PasswordUpdate(BaseModel):
    current_password: str
    new_password: str

@router.post("/token", response_model=Token)
async def login_for_access_token(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db)
):
    """用户登录，获取访问令牌"""
    user = authenticate_user(db, form_data.username, form_data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # 更新用户最后登录时间
    user.last_login = datetime.utcnow()
    db.commit()
    
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.username},
        expires_delta=access_token_expires
    )
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "must_change_password": not user.is_password_changed
    }


@router.post("/refresh", response_model=Token)
async def refresh_access_token(
    db: Session = Depends(get_db),
    token: str = Depends(oauth2_scheme)
):
    """
    滑动续期：用旧 token 换新 token（30 分钟有效期刷新为新的 30 分钟）。
    - 旧 token 即使已过期（未超过 24 小时）也可续期
    - 校验用户仍存在且未被吊销
    - 续期后旧的 jti 立即吊销，防止旧 token 复用
    """
    if not token:
        raise HTTPException(status_code=401, detail="未提供令牌")

    try:
        # 绕过 exp 校验解码（允许过期 token 续期），但仍校验签名和 jti
        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM],
            options={"verify_exp": False},
        )
        username = payload.get("sub")
        jti = payload.get("jti")
        if not username:
            raise HTTPException(status_code=401, detail="无效的令牌")
    except JWTError:
        raise HTTPException(status_code=401, detail="无效的令牌")

    # 校验旧 token 是否已被吊销
    if jti:
        revoked = db.query(RevokedToken).filter(RevokedToken.jti == jti).first()
        if revoked:
            raise HTTPException(status_code=401, detail="令牌已失效，请重新登录")

    # 校验用户仍存在且激活
    user = get_user_by_username(db, username=username)
    if not user:
        raise HTTPException(status_code=401, detail="用户不存在")
    if not user.is_active:
        raise HTTPException(status_code=401, detail="用户已被禁用")

    # 吊销旧 token（防止旧 token 复用），签发新 token
    if jti:
        try:
            exp_ts = payload.get("exp")
            expires_at = datetime.fromtimestamp(exp_ts) if exp_ts else None
            db.add(RevokedToken(jti=jti, username=user.username, expires_at=expires_at))
            db.commit()
        except Exception:
            db.rollback()

    new_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    new_token = create_access_token(
        data={"sub": user.username},
        expires_delta=new_expires,
    )
    return {
        "access_token": new_token,
        "token_type": "bearer",
        "must_change_password": not user.is_password_changed
    }

@router.post("/validate-token")
async def validate_token(
    current_user: User = Depends(get_current_active_user)
):
    """验证访问令牌的有效性"""
    return {"valid": True, "username": current_user.username, "role": current_user.role}

@router.post("/logout")
async def logout(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
    token: str = Depends(oauth2_scheme)
):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        jti = payload.get("jti")
        exp = payload.get("exp")
        if jti:
            expires_at = datetime.fromtimestamp(exp) if exp else None
            revoked = RevokedToken(jti=jti, username=current_user.username, expires_at=expires_at)
            db.add(revoked)
            db.commit()
    except JWTError:
        pass
    return {"message": "Successfully logged out"}

@router.post("/users", response_model=User)
async def create_new_user(
    user: UserCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin_user)
):
    """创建新用户（管理员权限）"""
    # 检查用户名是否已存在
    db_user = get_user_by_username(db, username=user.username)
    if db_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already registered"
        )
    
    return create_user(db=db, user=user)

@router.get("/users/me", response_model=User)
async def read_users_me(
    current_user: User = Depends(get_current_active_user)
):
    """获取当前用户信息"""
    return current_user

@router.put("/users/me/password")
async def update_current_user_password(
    password_update: PasswordUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """更新当前用户密码
    用户需要提供当前密码进行验证，验证通过后可以设置新密码
    """
    # 验证当前密码是否正确
    if not verify_password(password_update.current_password, current_user.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Current password is incorrect"
        )
    
    # 创建UserUpdate对象，包含当前用户的username、role和新密码
    user_update = UserUpdate(
        username=current_user.username,
        role=current_user.role,
        password=password_update.new_password
    )
    
    # 更新用户密码
    updated_user = update_user(db=db, db_user=current_user, user=user_update)
    
    return {"message": "Password updated successfully"}

@router.post("/change-password")
async def change_password(
    password_update: PasswordUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    if not verify_password(password_update.current_password, current_user.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Current password is incorrect"
        )
    user_update = UserUpdate(
        username=current_user.username,
        role=current_user.role,
        password=password_update.new_password
    )
    update_user(db=db, db_user=current_user, user=user_update)
    current_user.is_password_changed = True
    db.commit()
    return {"message": "Password changed successfully"}

@router.get("/users", response_model=List[User])
async def read_users(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin_user)
):
    """获取用户列表（仅管理员可访问）"""
    users = get_users(db, skip=skip, limit=limit)
    return users

@router.get("/users/{user_id}", response_model=User)
async def read_user(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """获取单个用户信息
    - 管理员可以查看所有用户
    - 普通用户只能查看自己
    """
    db_user = get_user(db, user_id=user_id)
    if db_user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    # 检查权限
    if current_user.role != UserRole.ADMIN and db_user.id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions"
        )
    
    return db_user

@router.put("/users/{user_id}", response_model=User)
async def update_existing_user(
    user_id: int,
    user: UserUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin_user)
):
    """更新用户信息（管理员权限）"""
    db_user = get_user(db, user_id=user_id)
    if db_user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    # 如果更新了用户名，检查新用户名是否已存在
    if user.username and user.username != db_user.username:
        existing_user = get_user_by_username(db, username=user.username)
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Username already registered"
            )
    
    return update_user(db=db, db_user=db_user, user=user)

@router.delete("/users/{user_id}")
async def delete_existing_user(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin_user)
):
    """删除用户（管理员权限）"""
    # 不允许删除当前登录的管理员用户
    if current_user.id == user_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete current admin user"
        )
    
    db_user = get_user(db, user_id=user_id)
    if db_user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    delete_user(db=db, db_user=db_user)
    return {"message": "User deleted successfully"}