"""app/crud/user.py 单元测试

用户模型为 SQLite 兼容结构，测试直接在内存库中建表验证 CRUD 与密码哈希。
"""
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.crud.user import (
    authenticate_user,
    create_user,
    delete_user,
    get_password_hash,
    get_user,
    get_user_by_username,
    get_users,
    update_user,
    verify_password,
)
from app.models.user import User, UserRole
from app.schemas.user import UserCreate, UserUpdate


@pytest.fixture
def db():
    engine = create_engine("sqlite://")
    User.__table__.create(engine)
    session = sessionmaker(bind=engine, autocommit=False, autoflush=False)()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


def user_in(username="alice", password="secret123", role=UserRole.OPERATOR):
    return UserCreate(
        username=username, password=password, confirm_password=password, role=role
    )


def test_password_hash_is_not_plaintext():
    hashed = get_password_hash("secret123")

    assert hashed != "secret123"
    assert hashed.startswith("$pbkdf2-sha256$")


def test_verify_password_roundtrip():
    hashed = get_password_hash("secret123")

    assert verify_password("secret123", hashed) is True
    assert verify_password("wrong", hashed) is False


def test_hashes_are_salted():
    assert get_password_hash("secret123") != get_password_hash("secret123")


def test_long_passwords_are_supported():
    """pbkdf2_sha256 无 bcrypt 的 72 字节长度限制"""
    password = "p" * 200
    hashed = get_password_hash(password)

    assert verify_password(password, hashed) is True


def test_create_user_stores_hashed_password(db):
    created = create_user(db, user_in())

    assert created.id is not None
    assert created.password != "secret123"
    assert verify_password("secret123", created.password)
    assert created.role == UserRole.OPERATOR.value


def test_get_user_by_id_and_username(db):
    created = create_user(db, user_in())

    assert get_user(db, created.id).username == "alice"
    assert get_user_by_username(db, "alice").id == created.id


def test_get_user_missing_returns_none(db):
    assert get_user(db, 404) is None
    assert get_user_by_username(db, "nobody") is None


def test_get_users_pagination(db):
    for index in range(3):
        create_user(db, user_in(username=f"user{index}"))

    assert len(get_users(db)) == 3
    assert [u.username for u in get_users(db, skip=1, limit=1)] == ["user1"]


def test_update_user_rehashes_password(db):
    created = create_user(db, user_in())
    old_hash = created.password

    updated = update_user(
        db, created, UserUpdate(username="alice", role=UserRole.OPERATOR, password="newpass1")
    )

    assert updated.password != old_hash
    assert verify_password("newpass1", updated.password)


def test_update_user_without_password_keeps_hash(db):
    created = create_user(db, user_in())
    old_hash = created.password

    updated = update_user(db, created, UserUpdate(username="alice2", role=UserRole.ADMIN))

    assert updated.password == old_hash
    assert updated.username == "alice2"
    assert updated.role == UserRole.ADMIN


def test_update_user_can_deactivate(db):
    created = create_user(db, user_in())

    updated = update_user(
        db, created, UserUpdate(username="alice", role=UserRole.OPERATOR, is_active=False)
    )

    assert updated.is_active is False


def test_delete_user(db):
    created = create_user(db, user_in())

    delete_user(db, created)

    assert get_user_by_username(db, "alice") is None


def test_authenticate_user_success(db):
    create_user(db, user_in())

    assert authenticate_user(db, "alice", "secret123").username == "alice"


def test_authenticate_user_wrong_password(db):
    create_user(db, user_in())

    assert authenticate_user(db, "alice", "nope") is None


def test_authenticate_unknown_user(db):
    assert authenticate_user(db, "ghost", "secret123") is None
