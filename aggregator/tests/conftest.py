import httpx
import pytest

from job_alert_bot.http import HttpClient


@pytest.fixture
def make_http():
    """Build an HttpClient whose requests are answered by `handler(request) -> httpx.Response`."""
    clients = []

    def factory(handler, **kwargs):
        kwargs.setdefault("min_interval", 0)
        client = HttpClient(transport=httpx.MockTransport(handler), **kwargs)
        clients.append(client)
        return client

    yield factory
    for client in clients:
        client.close()
