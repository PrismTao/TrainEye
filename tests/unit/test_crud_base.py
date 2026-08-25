"""app/crud/base.py 单元测试

使用独立的 SQLite 内存库与测试专用模型，避免依赖 PostgreSQL 专有类型。
"""
import pytest
from pydantic import BaseModel
from sqlalchemy import Column, Integer, String, create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

from app.crud.base import CRUDBase

ModelBase = declarative_base()


class Item(ModelBase):
    __tablename__ = "items"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(50), nullable=False)
    status = Column(String(20), default="processing")
    owner_id = Column(Integer, nullable=True)


class Note(ModelBase):
    """无 status 字段，用于校验 get_multi_by_status 的报错分支"""

    __tablename__ = "notes"

    id = Column(Integer, primary_key=True, autoincrement=True)
    text = Column(String(50), nullable=False)


class ItemCreate(BaseModel):
    name: str
    status: str = "processing"


class ItemUpdate(BaseModel):
    name: str | None = None
    status: str | None = None


@pytest.fixture
def db():
    engine = create_engine("sqlite://")
    ModelBase.metadata.create_all(engine)
    session = sessionmaker(bind=engine, autocommit=False, autoflush=False)()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


@pytest.fixture
def crud():
    return CRUDBase[Item, ItemCreate, ItemUpdate](Item)


def test_create_and_get(db, crud):
    created = crud.create(db, obj_in=ItemCreate(name="dataset-a"))

    assert created.id is not None
    assert crud.get(db, created.id).name == "dataset-a"


def test_get_missing_returns_none(db, crud):
    assert crud.get(db, 999) is None


def test_create_with_fields(db, crud):
    created = crud.create_with_fields(db, obj_in={"name": "raw", "status": "available"})

    assert (created.name, created.status) == ("raw", "available")


def test_get_multi_pagination(db, crud):
    for index in range(5):
        crud.create(db, obj_in=ItemCreate(name=f"item-{index}"))

    assert len(crud.get_multi(db)) == 5
    page = crud.get_multi(db, skip=1, limit=2)
    assert [item.name for item in page] == ["item-1", "item-2"]


def test_create_for_user_sets_owner(db, crud):
    created = crud.create_for_user(db, obj_in=ItemCreate(name="mine"), user_id=7)

    assert created.owner_id == 7


def test_get_for_user_scopes_by_owner(db, crud):
    mine = crud.create_for_user(db, obj_in=ItemCreate(name="mine"), user_id=7)
    theirs = crud.create_for_user(db, obj_in=ItemCreate(name="theirs"), user_id=8)

    assert crud.get_for_user(db, mine.id, user_id=7, user_role="operator").id == mine.id
    assert crud.get_for_user(db, theirs.id, user_id=7, user_role="operator") is None


def test_get_for_user_admin_sees_everything(db, crud):
    theirs = crud.create_for_user(db, obj_in=ItemCreate(name="theirs"), user_id=8)

    assert crud.get_for_user(db, theirs.id, user_id=7, user_role="admin").id == theirs.id


def test_get_multi_for_user_scopes_by_owner(db, crud):
    crud.create_for_user(db, obj_in=ItemCreate(name="a"), user_id=7)
    crud.create_for_user(db, obj_in=ItemCreate(name="b"), user_id=8)

    own = crud.get_multi_for_user(db, user_id=7, user_role="operator")
    all_items = crud.get_multi_for_user(db, user_id=7, user_role="admin")

    assert [item.name for item in own] == ["a"]
    assert len(all_items) == 2


def test_get_multi_for_user_pagination(db, crud):
    for index in range(4):
        crud.create_for_user(db, obj_in=ItemCreate(name=f"a{index}"), user_id=7)

    page = crud.get_multi_for_user(db, user_id=7, user_role="operator", skip=2, limit=1)

    assert [item.name for item in page] == ["a2"]


def test_get_multi_by_status_single_value(db, crud):
    crud.create(db, obj_in=ItemCreate(name="a", status="available"))
    crud.create(db, obj_in=ItemCreate(name="b", status="error"))

    result = crud.get_multi_by_status(db, status="available")

    assert [item.name for item in result] == ["a"]


def test_get_multi_by_status_list(db, crud):
    crud.create(db, obj_in=ItemCreate(name="a", status="available"))
    crud.create(db, obj_in=ItemCreate(name="b", status="error"))
    crud.create(db, obj_in=ItemCreate(name="c", status="processing"))

    result = crud.get_multi_by_status(db, status=["available", "error"])

    assert {item.name for item in result} == {"a", "b"}


def test_get_multi_by_status_requires_status_column(db):
    note_crud = CRUDBase(Note)

    with pytest.raises(AttributeError, match="does not have 'status'"):
        note_crud.get_multi_by_status(db, status="available")


def test_update_with_schema_ignores_unset_fields(db, crud):
    item = crud.create(db, obj_in=ItemCreate(name="old", status="processing"))

    updated = crud.update(db, db_obj=item, obj_in=ItemUpdate(name="new"))

    assert updated.name == "new"
    assert updated.status == "processing"


def test_update_with_dict(db, crud):
    item = crud.create(db, obj_in=ItemCreate(name="old"))

    updated = crud.update(db, db_obj=item, obj_in={"status": "available"})

    assert updated.status == "available"


def test_update_ignores_unknown_fields(db, crud):
    item = crud.create(db, obj_in=ItemCreate(name="old"))

    updated = crud.update(db, db_obj=item, obj_in={"not_a_column": "x"})

    assert not hasattr(updated, "not_a_column")


def test_remove_deletes_row(db, crud):
    item = crud.create(db, obj_in=ItemCreate(name="doomed"))

    removed = crud.remove(db, id=item.id)

    assert removed.name == "doomed"
    assert crud.get(db, item.id) is None
