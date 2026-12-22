"""How many turns that cost an LLM call a day may have, for each account and for all of them together."""

from __future__ import annotations

from collections import Counter
from datetime import datetime, timedelta, timezone
from threading import Lock
from uuid import UUID

from app.core.web import ApiError

VIETNAM = timezone(timedelta(hours=7))


class DailyQuota:
    """0 = no limit. The total matters because anyone can open a second account.

    ponytail: counted in memory, so a restart starts again and two processes would count apart; a table if
    that ever matters. Counting the stored turns would not do: deleting a session would give them back."""

    def __init__(self, per_user: int = 0, total: int = 0):
        self.per_user, self.total = per_user, total
        self._day, self._used, self._lock = None, Counter(), Lock()

    def take(self, user_id: UUID) -> None:
        today = datetime.now(VIETNAM).date()
        with self._lock:
            if today != self._day:
                self._day, self._used = today, Counter()
            if self.per_user and self._used[user_id] >= self.per_user:
                raise ApiError(
                    429,
                    "rate_limited",
                    f"Hôm nay bạn đã dùng hết {self.per_user} lượt hỏi. Mai bạn hỏi tiếp nhé.",
                )
            if self.total and self._used.total() >= self.total:
                raise ApiError(
                    429,
                    "rate_limited",
                    "Hôm nay AMA đã hết lượt trả lời cho mọi người. Mai bạn quay lại nhé.",
                )
            self._used[user_id] += 1
