import pytest
from httpx import AsyncClient, ASGITransport
from main import app
import main
from unittest.mock import AsyncMock, MagicMock

@pytest.fixture
def mocked_supabase():
    mock = MagicMock()
    mock.table = MagicMock()
    mock.table.return_value.select.return_value.execute = AsyncMock(return_value=MagicMock(data=[]))
    mock.table.return_value.select.return_value.eq.return_value.execute = AsyncMock(return_value=MagicMock(data=[]))
    return mock

@pytest.mark.asyncio
async def test_get_sites(mocked_supabase):
    main.supabase = mocked_supabase
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.get("/api/sites")
    assert response.status_code == 200
    assert response.json() == []

@pytest.mark.asyncio
async def test_get_scenarios_by_url(mocked_supabase):
    main.supabase = mocked_supabase
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        # Testing the route structure
        response = await ac.get("/api/scenarios/http://example.com")
    # Should be 404 because mocked site_res.data is []
    assert response.status_code == 404

@pytest.mark.asyncio
async def test_dashboard_route(mocked_supabase):
    main.supabase = mocked_supabase
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.get("/dashboard")
    assert response.status_code == 200
    assert "Web Sites" in response.text
