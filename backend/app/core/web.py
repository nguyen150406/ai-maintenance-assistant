"""HTTP plumbing shared by all routers: request IDs and the single Error shape (openapi.yaml `Error`)."""

from __future__ import annotations

import logging
import re
import uuid

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import OperationalError
from starlette.exceptions import HTTPException

log = logging.getLogger("ama.api")

MESSAGES = {  # Vietnamese, safe to show (NFR-03); the UI may map `code` to its own text
    "validation_error": "Dữ liệu gửi lên không hợp lệ.",
    "unauthorized": "Bạn cần đăng nhập.",
    "invalid_credentials": "Email hoặc mật khẩu không đúng.",
    "email_taken": "Email này đã được đăng ký.",
    "not_found": "Không tìm thấy.",
    "session_closed": "Phiên chẩn đoán đã kết thúc.",
    "not_escalated": "Phiên này chưa được chuyển cho kỹ thuật viên.",
    "work_order_exists": "Phiên này đã có phiếu công việc.",
    "invalid_status_transition": "Không thể chuyển phiếu sang trạng thái này.",
    "payload_too_large": "Ảnh quá lớn.",
    "unsupported_media_type": "Chỉ nhận ảnh JPEG hoặc PNG.",
    "rate_limited": "Bạn thao tác quá nhanh, vui lòng thử lại sau.",
    "service_unavailable": "Hệ thống tạm thời chưa sẵn sàng.",
    "internal_error": "Đã có lỗi xảy ra, vui lòng thử lại.",
}
_REQUEST_ID = re.compile(r"[A-Za-z0-9-]{8,64}")


class ApiError(Exception):
    """Raised by services and routers; rendered as the openapi `Error` shape."""

    def __init__(self, status: int, code: str, message: str | None = None, details: list | None = None):
        super().__init__(code)
        self.status, self.code, self.details = status, code, details
        self.message = message or MESSAGES[code]


def request_id(request: Request) -> str:
    return getattr(request.state, "request_id", None) or uuid.uuid4().hex


def error_response(request: Request, status: int, code: str, message: str | None = None, details=None):
    rid = request_id(request)
    body = {"code": code, "message": message or MESSAGES[code], "request_id": rid}
    if details:
        body["details"] = details
    return JSONResponse(status_code=status, content=body, headers={"X-Request-ID": rid})


def install(app: FastAPI) -> None:
    @app.middleware("http")
    async def add_request_id(request: Request, call_next):
        rid = request.headers.get("x-request-id", "")
        request.state.request_id = rid if _REQUEST_ID.fullmatch(rid) else uuid.uuid4().hex
        response = await call_next(request)
        response.headers["X-Request-ID"] = request.state.request_id
        return response

    @app.exception_handler(ApiError)
    async def _api_error(request: Request, exc: ApiError):
        return error_response(request, exc.status, exc.code, exc.message, exc.details)

    @app.exception_handler(RequestValidationError)
    async def _validation(request: Request, exc: RequestValidationError):
        details = [{"loc": list(e["loc"]), "msg": e["msg"], "type": e["type"]} for e in exc.errors()]
        return error_response(request, 422, "validation_error", details=details)

    @app.exception_handler(HTTPException)
    async def _http(request: Request, exc: HTTPException):
        code = {401: "unauthorized", 404: "not_found"}.get(exc.status_code)
        code = code or ("internal_error" if exc.status_code >= 500 else "validation_error")
        return error_response(request, exc.status_code, code)

    @app.exception_handler(OperationalError)
    async def _db_down(request: Request, exc: OperationalError):
        log.warning("database error: %s", exc.orig)
        return error_response(request, 503, "service_unavailable")

    @app.exception_handler(Exception)
    async def _unhandled(request: Request, exc: Exception):
        log.exception("unhandled error (request_id=%s)", request_id(request))
        return error_response(request, 500, "internal_error")
