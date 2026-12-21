from databricks_agentkit import DurableAgentServer
from databricks_agentkit.runtime.store import InMemoryRuntimeStore


async def _invoke(request, context):
    """Echo the request back as the invocation result for the route test."""
    return request


def test_runtime_exposes_invocation_routes() -> None:
    """Check that the server exposes the invocation and recovery routes."""
    app = DurableAgentServer(runtime_store=InMemoryRuntimeStore())
    app.invoke(_invoke)
    app.recover(_invoke)
    paths = app.openapi()["paths"]

    assert paths["/api/invocations"]["post"]
    assert paths["/api/invocations/{invocation_id}"]["get"]
    assert paths["/api/invocations/{invocation_id}/events"]["get"]
    assert "/invocations" not in paths
    assert "/api/health" not in paths
