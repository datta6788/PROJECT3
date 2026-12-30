from typing import Annotated

from fastapi import Depends, Query, Request

from app.services.workspace import WorkspaceServices


def get_services(request: Request) -> WorkspaceServices:
    return request.app.state.services


Services = Annotated[WorkspaceServices, Depends(get_services)]
Search = Annotated[str, Query(max_length=256)]
Limit = Annotated[int, Query(ge=1, le=200)]
Offset = Annotated[int, Query(ge=0)]
