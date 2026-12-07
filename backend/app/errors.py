from __future__ import annotations

from typing import Any

from fastapi import HTTPException


STATUS_ERROR_CODES = {
    400: "BAD_REQUEST",
    401: "AUTH_REQUIRED",
    403: "FORBIDDEN",
    404: "RESOURCE_NOT_FOUND",
    409: "RESOURCE_CONFLICT",
    422: "VALIDATION_ERROR",
    429: "RATE_LIMITED",
    500: "INTERNAL_ERROR",
    502: "UPSTREAM_ERROR",
    503: "SERVICE_UNAVAILABLE",
}


def validation_message(error: dict[str, Any]) -> str:
    error_type = str(error.get("type") or "")
    if error_type == "missing":
        return "缺少必填字段"
    if error_type.startswith("string_too_short"):
        return "输入内容过短"
    if error_type.startswith("string_too_long"):
        return "输入内容过长"
    if error_type.startswith("greater_than"):
        return "输入值低于允许范围"
    if error_type.startswith("less_than"):
        return "输入值超过允许范围"
    message = str(error.get("msg") or "字段值无效")
    if message.startswith("Value error, "):
        return message.removeprefix("Value error, ")
    return message


class AppError(HTTPException):
    """HTTP error with a stable client-facing error code."""

    def __init__(
        self,
        status_code: int,
        code: str,
        message: str,
        *,
        fields: list[dict[str, Any]] | None = None,
        headers: dict[str, str] | None = None,
    ) -> None:
        super().__init__(
            status_code=status_code,
            detail=message,
            headers=headers,
        )
        self.code = code
        self.message = message
        self.fields = fields or []


def error_body(
    *,
    code: str,
    message: str,
    request_id: str,
    status_code: int,
    fields: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    error = {
        "code": code,
        "message": message,
        "request_id": request_id,
    }
    if fields:
        error["fields"] = fields
    return {
        "detail": message,
        "error_code": code,
        "request_id": request_id,
        "error": error,
        "status": status_code,
    }
