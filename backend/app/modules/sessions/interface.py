"""What `sessions` offers other modules (only `work_orders` uses it)."""

from __future__ import annotations

from typing import Protocol
from uuid import UUID

from app.core.api_models import EscalationSummary


class EscalationSource(Protocol):
    def escalation_summary(self, user_id: UUID, session_id: UUID) -> EscalationSummary:
        """Raises ApiError 404 `not_found` or 409 `not_escalated`."""
        ...
