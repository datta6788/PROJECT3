"""Business errors independent of FastAPI's routing layer."""


class DomainError(Exception):
    def __init__(self, status_code: int, detail: str):
        super().__init__(detail)
        self.status_code = status_code
        self.detail = detail


def not_found(resource: str) -> DomainError:
    return DomainError(404, f"{resource} not found.")


def conflict(detail: str) -> DomainError:
    return DomainError(409, detail)
