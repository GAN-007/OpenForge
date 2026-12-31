import httpx
import pytest

from openforge_sdk.client import OpenForgeClient, OpenForgeError


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "url", ["http://127.0.0.1:8765", "http://localhost:8765", "http://[::1]:8765"]
)
async def test_loopback_daemon_ignores_inherited_proxy(monkeypatch, url):
    monkeypatch.setenv("all_proxy", "socks5h://127.0.0.1:1")
    monkeypatch.setenv("no_proxy", "")
    async with OpenForgeClient(base_url=url, api_token="test-token") as client:
        assert not client._client.trust_env
        assert client._client.headers["authorization"] == "Bearer test-token"


@pytest.mark.asyncio
async def test_remote_daemon_preserves_environment_override(monkeypatch):
    for name in (
        "all_proxy",
        "http_proxy",
        "https_proxy",
        "ALL_PROXY",
        "HTTP_PROXY",
        "HTTPS_PROXY",
    ):
        monkeypatch.setenv(name, "http://127.0.0.1:1")
    async with OpenForgeClient(base_url="https://daemon.example.test") as client:
        assert client._client.trust_env
    async with OpenForgeClient(base_url="https://daemon.example.test", trust_env=False) as client:
        assert not client._client.trust_env


@pytest.mark.asyncio
async def test_rpc_surfaces_daemon_error(monkeypatch):
    async def fake_post(*args, **kwargs):
        return httpx.Response(
            400,
            json={
                "jsonrpc": "2.0",
                "id": 1,
                "error": {"code": -32000, "message": "bad run"},
            },
            request=httpx.Request("POST", "http://x"),
        )

    client = OpenForgeClient()
    monkeypatch.setattr(client._client, "post", fake_post)

    with pytest.raises(OpenForgeError, match="bad run"):
        await client.get_run("x")

    await client.close()


@pytest.mark.asyncio
@pytest.mark.parametrize("payload", [[], None, {"jsonrpc": "2.0", "id": 99, "result": []}])
async def test_rpc_rejects_invalid_envelopes(monkeypatch, payload):
    async def fake_post(*args, **kwargs):
        return httpx.Response(200, json=payload, request=httpx.Request("POST", "http://x"))

    async with OpenForgeClient() as client:
        monkeypatch.setattr(client._client, "post", fake_post)
        with pytest.raises(OpenForgeError, match="invalid|mismatched"):
            await client.list_runs()


@pytest.mark.asyncio
async def test_authenticated_event_replay_and_heartbeats():
    def respond(request):
        assert request.headers["authorization"] == "Bearer secret"
        assert request.url.params["after_sequence"] == "4"
        return httpx.Response(
            200, text=': ping\r\n\r\nevent: audit\r\ndata: {"sequence":5}\r\n\r\n'
        )

    async with OpenForgeClient(api_token="secret") as client:
        await client._client.aclose()
        client._client = httpx.AsyncClient(
            base_url="http://test",
            headers={"authorization": "Bearer secret"},
            transport=httpx.MockTransport(respond),
        )
        assert [event async for event in client.stream_events("run", 4)] == [{"sequence": 5}]


@pytest.mark.asyncio
async def test_stream_reports_server_error():
    async with OpenForgeClient() as client:
        await client._client.aclose()
        client._client = httpx.AsyncClient(
            base_url="http://test",
            transport=httpx.MockTransport(
                lambda _: httpx.Response(200, text="event: error\ndata: failed\n\n")
            ),
        )
        with pytest.raises(OpenForgeError, match="failed"):
            async for _ in client.stream_events("run"):
                pass


@pytest.mark.asyncio
async def test_local_model_helpers_decode_structured_mcp(monkeypatch):
    async with OpenForgeClient() as client:

        async def fake_rpc(method, params=None):
            if method == "model/preflight":
                return [{"provider": "local", "model": "qwen", "ready": True}]
            if method == "mcp/call_tool":
                if params["tool_name"] == "list_models":
                    return {
                        "content": [],
                        "isError": False,
                        "structuredContent": {"models": [{"name": "qwen"}]},
                    }
                return {
                    "content": [],
                    "isError": False,
                    "structuredContent": {
                        "model": params["arguments"]["model"],
                        "status": "success",
                        "completed": True,
                    },
                }
            raise AssertionError(method)

        monkeypatch.setattr(client, "rpc", fake_rpc)
        assert (await client.model_preflight())[0]["ready"] is True
        assert (await client.ollama_list_models())["models"][0]["name"] == "qwen"
        assert (await client.ollama_pull_model("qwen"))["completed"] is True
