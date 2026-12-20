from __future__ import annotations

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query

from app.api.deps import CurrentUser, WorkOrders
from app.core import api_models as api

router = APIRouter(prefix="/work-orders", tags=["work-orders"])
NONE = {"response_model_exclude_none": True}


@router.get("", response_model=api.WorkOrderPage, **NONE)
def list_work_orders(
    user: CurrentUser,
    work_orders: WorkOrders,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=50)] = 20,
):
    return work_orders.list(user.user_id, page, page_size)


@router.post("", status_code=201, response_model=api.WorkOrder, **NONE)
def create_work_order(body: api.WorkOrderCreate, user: CurrentUser, work_orders: WorkOrders):
    return work_orders.create(user.user_id, body)


@router.get("/{work_order_id}", response_model=api.WorkOrder, **NONE)
def get_work_order(work_order_id: UUID, user: CurrentUser, work_orders: WorkOrders):
    return work_orders.get(user.user_id, work_order_id)


@router.patch("/{work_order_id}", response_model=api.WorkOrder, **NONE)
def update_work_order(
    work_order_id: UUID, body: api.WorkOrderUpdate, user: CurrentUser, work_orders: WorkOrders
):
    return work_orders.update(user.user_id, work_order_id, body)
