"""Error types shared by all modules (system-design.md §2, module-interfaces.md §1)."""


class ModuleError(Exception):
    """Base class: a module raises only its own subclass of this, or ModuleUnavailable."""


class ModuleUnavailable(ModuleError):
    """A dependency is down; the caller switches to a degraded mode (system-design.md §7)."""

    def __init__(self, module: str, reason: str = ""):
        super().__init__(f"{module} unavailable: {reason}" if reason else f"{module} unavailable")
        self.module = module
        self.reason = reason
