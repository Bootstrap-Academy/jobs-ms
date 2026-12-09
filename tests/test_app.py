from typing import Any, Callable
from unittest.mock import AsyncMock, MagicMock

import pytest
from _pytest.monkeypatch import MonkeyPatch
from httpx import ASGITransport, AsyncClient
from pytest_mock import MockerFixture

from ._utils import import_module, mock_asynccontextmanager
from api import app
from api.settings import settings


def get_decorated_function(
    fastapi_patch: MagicMock, decorator_name: str, *decorator_args: Any, **decorator_kwargs: Any
) -> tuple[Any, Callable[..., Any]]:
    functions: list[Callable[..., Any]] = []
    decorator = MagicMock(side_effect=functions.append)
    getattr(fastapi_patch(), decorator_name).side_effect = lambda *args, **kwargs: (
        decorator if (args, kwargs) == (decorator_args, decorator_kwargs) else MagicMock()
    )
    fastapi_patch.reset_mock()

    module = import_module(app)

    decorator.assert_called_once()
    assert len(functions) == 1
    return module, functions[0]


async def test__db_session(mocker: MockerFixture) -> None:
    fastapi_patch = mocker.patch("fastapi.FastAPI")
    expected = MagicMock()
    request = MagicMock()

    module, db_session = get_decorated_function(fastapi_patch, "middleware", "http")

    module.db_context, [func_callback], assert_calls = mock_asynccontextmanager(1, None)
    call_next = AsyncMock(side_effect=lambda _: func_callback() or expected)

    result = await db_session(request, call_next)

    assert_calls()
    call_next.assert_called_once_with(request)
    assert result == expected


async def test__rollback_on_exception(mocker: MockerFixture) -> None:
    fastapi_patch = mocker.patch("fastapi.FastAPI")
    db_patch = mocker.patch("api.database.db")
    db_patch.session.rollback = AsyncMock()
    http_exception_patch = mocker.patch("starlette.exceptions.HTTPException")
    http_exception_handler_patch = mocker.patch("fastapi.exception_handlers.http_exception_handler", AsyncMock())

    _, rollback_on_exception = get_decorated_function(fastapi_patch, "exception_handler", http_exception_patch)

    result = await rollback_on_exception(request := MagicMock(), exc := MagicMock())

    db_patch.session.rollback.assert_called_once_with()
    http_exception_handler_patch.assert_called_once_with(request, exc)
    assert result == await http_exception_handler_patch()


async def test__status(client: AsyncClient) -> None:
    response = await client.head("/status")
    assert response.status_code == 200


@pytest.mark.parametrize(
    "path,status_code,detail",
    [("/jobs", 200, None), ("/jobs/job42", 404, "Job not found"), ("/companies", 401, "Invalid token")],
)
async def test__routes_behind_root_path(
    monkeypatch: MonkeyPatch, path: str, status_code: int, detail: str | None
) -> None:
    monkeypatch.setattr(settings, "root_path", "/jobs")
    module = import_module(app)

    # The app must not set a root path of its own; uvicorn sets it and prefixes it to the path the proxy forwards.
    assert module.app.root_path == ""
    assert module.app.openapi()["servers"] == [{"url": "/jobs"}]
    transport = ASGITransport(app=module.app, root_path="/jobs")
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/jobs" + path)

    assert response.status_code == status_code
    if detail:
        assert response.json()["detail"] == detail
