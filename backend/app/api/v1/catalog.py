from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Query, Request

from app.core.api_models import Brand, BrandId, Category, CategoryId, DeviceModel, ErrorCode, Symptom

router = APIRouter(prefix="/catalog", tags=["catalog"])
CategoryQ = Annotated[CategoryId | None, Query()]
BrandQ = Annotated[BrandId | None, Query()]


@router.get("/categories", response_model=list[Category], response_model_exclude_none=True)
def list_categories(request: Request):
    return request.app.state.catalog.categories()


@router.get("/brands", response_model=list[Brand], response_model_exclude_none=True)
def list_brands(request: Request, category_id: CategoryQ = None):
    return request.app.state.catalog.brands(category_id)


@router.get("/models", response_model=list[DeviceModel], response_model_exclude_none=True)
def list_models(
    request: Request,
    category_id: CategoryQ = None,
    brand_id: BrandQ = None,
    q: Annotated[str | None, Query(min_length=2, max_length=64)] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
):
    return request.app.state.catalog.models(category_id, brand_id, q, limit)


@router.get("/symptoms", response_model=list[Symptom], response_model_exclude_none=True)
def list_symptoms(request: Request, category_id: CategoryQ = None):
    return request.app.state.catalog.symptoms(category_id)


@router.get("/error-codes", response_model=list[ErrorCode], response_model_exclude_none=True)
def list_error_codes(
    request: Request,
    category_id: CategoryQ = None,
    brand_id: BrandQ = None,
    code: Annotated[str | None, Query(pattern=r"^[A-Z0-9-]+$")] = None,
):
    return request.app.state.catalog.error_codes(category_id, brand_id, code)
