import pytest

from tests.integration.test_native_persistence import container as container

pytestmark = pytest.mark.integration


async def test_catalogue_search_endpoint_is_removed(client):
    response = await client.post(
        "/internal/music/search", json={"query": "Song"}
    )
    assert response.status_code == 404
