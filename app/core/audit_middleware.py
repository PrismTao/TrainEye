from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from jose import jwt, JWTError

from app.db.session import SessionLocal
from app.models.audit_log import AuditLog
from app.api.deps import SECRET_KEY, ALGORITHM

SENSITIVE_PREFIXES = ['/api/auth/users', '/api/models', '/api/settings', '/api/training', '/api/tools']

class AuditMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)

        if request.method in ('POST', 'PUT', 'DELETE', 'PATCH'):
            path = request.url.path
            if any(path.startswith(prefix) for prefix in SENSITIVE_PREFIXES):
                username = None
                auth_header = request.headers.get('Authorization', '')
                if auth_header.startswith('Bearer '):
                    token = auth_header[7:]
                    try:
                        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
                        username = payload.get('sub')
                    except JWTError:
                        pass

                db = SessionLocal()
                try:
                    parts = path.split('/')
                    log = AuditLog(
                        username=username,
                        method=request.method,
                        path=path,
                        resource_type=parts[2] if len(parts) > 2 else None,
                        resource_id=parts[3] if len(parts) > 3 else None,
                        ip_address=request.client.host if request.client else None,
                        status_code=response.status_code,
                    )
                    db.add(log)
                    db.commit()
                except Exception:
                    db.rollback()
                finally:
                    db.close()

        return response
