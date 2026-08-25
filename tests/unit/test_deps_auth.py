"""app/api/deps.py 单元测试 - 令牌签发与权限校验"""
from datetime import datetime, timedelta

import pytest
from fastapi import HTTPException
from jose import jwt

from app.api import deps
from app.models.user import UserRole


class FakeQuery:
    def __init__(self, result):
        self._result = result

    def filter(self, *_args, **_kwargs):
        return self

    def first(self):
        return self._result


class FakeDB:
    """最小化的 Session 替身，仅支持撤销令牌查询"""

    def __init__(self, revoked=None):
        self.revoked = revoked

    def query(self, *_args, **_kwargs):
        return FakeQuery(self.revoked)


class FakeUser:
    def __init__(self, username="alice", role=UserRole.OPERATOR, is_active=True):
        self.username = username
        self.role = role
        self.is_active = is_active


def decode(token):
    return jwt.decode(token, deps.SECRET_KEY, algorithms=[deps.ALGORITHM])


def test_create_access_token_contains_claims():
    token = deps.create_access_token({"sub": "alice"})

    payload = decode(token)

    assert payload["sub"] == "alice"
    assert payload["jti"]
    assert payload["exp"] > datetime.utcnow().timestamp()


def test_create_access_token_uses_unique_jti():
    first = decode(deps.create_access_token({"sub": "alice"}))
    second = decode(deps.create_access_token({"sub": "alice"}))

    assert first["jti"] != second["jti"]


def test_create_access_token_default_expiry():
    payload = decode(deps.create_access_token({"sub": "alice"}))

    expected = datetime.utcnow() + timedelta(minutes=deps.ACCESS_TOKEN_EXPIRE_MINUTES)
    assert abs(payload["exp"] - expected.timestamp()) < 5


def test_create_access_token_custom_expiry():
    payload = decode(
        deps.create_access_token({"sub": "alice"}, expires_delta=timedelta(minutes=1))
    )

    expected = datetime.utcnow() + timedelta(minutes=1)
    assert abs(payload["exp"] - expected.timestamp()) < 5


def test_create_access_token_does_not_mutate_input():
    data = {"sub": "alice"}

    deps.create_access_token(data)

    assert data == {"sub": "alice"}


def test_get_current_user_returns_user(monkeypatch):
    user = FakeUser()
    monkeypatch.setattr(deps, "get_user_by_username", lambda db, username: user)
    token = deps.create_access_token({"sub": "alice"})

    assert deps.get_current_user(db=FakeDB(), token=token, query_token=None) is user


def test_get_current_user_accepts_query_token(monkeypatch):
    user = FakeUser()
    monkeypatch.setattr(deps, "get_user_by_username", lambda db, username: user)
    token = deps.create_access_token({"sub": "alice"})

    assert deps.get_current_user(db=FakeDB(), token=None, query_token=token) is user


def test_get_current_user_without_token():
    with pytest.raises(HTTPException) as exc:
        deps.get_current_user(db=FakeDB(), token=None, query_token=None)

    assert exc.value.status_code == 401


def test_get_current_user_with_invalid_token():
    with pytest.raises(HTTPException) as exc:
        deps.get_current_user(db=FakeDB(), token="not-a-jwt", query_token=None)

    assert exc.value.status_code == 401


def test_get_current_user_with_token_missing_subject():
    token = deps.create_access_token({"role": "operator"})

    with pytest.raises(HTTPException) as exc:
        deps.get_current_user(db=FakeDB(), token=token, query_token=None)

    assert exc.value.status_code == 401


def test_get_current_user_with_expired_token(monkeypatch):
    monkeypatch.setattr(deps, "get_user_by_username", lambda db, username: FakeUser())
    token = deps.create_access_token({"sub": "alice"}, expires_delta=timedelta(minutes=-5))

    with pytest.raises(HTTPException) as exc:
        deps.get_current_user(db=FakeDB(), token=token, query_token=None)

    assert exc.value.status_code == 401


def test_get_current_user_with_revoked_token(monkeypatch):
    monkeypatch.setattr(deps, "get_user_by_username", lambda db, username: FakeUser())
    token = deps.create_access_token({"sub": "alice"})

    with pytest.raises(HTTPException) as exc:
        deps.get_current_user(db=FakeDB(revoked=object()), token=token, query_token=None)

    assert exc.value.detail == "Token has been revoked"


def test_get_current_user_with_deleted_user(monkeypatch):
    monkeypatch.setattr(deps, "get_user_by_username", lambda db, username: None)
    token = deps.create_access_token({"sub": "ghost"})

    with pytest.raises(HTTPException) as exc:
        deps.get_current_user(db=FakeDB(), token=token, query_token=None)

    assert exc.value.status_code == 401


def test_get_current_active_user_passes_active():
    user = FakeUser()

    assert deps.get_current_active_user(current_user=user) is user


def test_get_current_active_user_rejects_inactive():
    with pytest.raises(HTTPException) as exc:
        deps.get_current_active_user(current_user=FakeUser(is_active=False))

    assert exc.value.status_code == 400
    assert exc.value.detail == "Inactive user"


def test_get_current_admin_user_allows_admin():
    admin = FakeUser(role=UserRole.ADMIN)

    assert deps.get_current_admin_user(current_user=admin) is admin


def test_get_current_admin_user_rejects_operator():
    with pytest.raises(HTTPException) as exc:
        deps.get_current_admin_user(current_user=FakeUser())

    assert exc.value.status_code == 403


@pytest.mark.parametrize(
    "resource,action",
    [("datasets", "read"), ("datasets", "write"), ("monitoring", "read")],
)
def test_require_permission_allows_operator_for_granted_permissions(resource, action):
    checker = deps.require_permission(resource, action)
    user = FakeUser()

    assert checker(current_user=user) is user


@pytest.mark.parametrize(
    "resource,action",
    [("monitoring", "write"), ("audit", "read"), ("settings", "write")],
)
def test_require_permission_denies_operator_for_other_permissions(resource, action):
    checker = deps.require_permission(resource, action)

    with pytest.raises(HTTPException) as exc:
        checker(current_user=FakeUser())

    assert exc.value.status_code == 403
    assert action in exc.value.detail and resource in exc.value.detail


def test_require_permission_allows_admin_for_any_permission():
    checker = deps.require_permission("audit", "write")
    admin = FakeUser(role=UserRole.ADMIN)

    assert checker(current_user=admin) is admin
