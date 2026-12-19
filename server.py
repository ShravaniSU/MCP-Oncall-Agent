from mcp.server.mcpserver import MCPServer

mcp = MCPServer("incident-tools")

SERVICE_STATES = {
    "auth-api": {"status": "degraded", "latency_ms": 640, "owner": "identity-team"},
    "billing-worker": {"status": "healthy", "latency_ms": 95, "owner": "payments-team"},
    "search-index": {"status": "outage", "latency_ms": None, "owner": "core-platform"},
}


@mcp.tool()
def lookup_service_status(service_name: str) -> dict:
    """Look up the current health status, latency, and owning team for a service."""
    key = service_name.strip().lower()
    record = SERVICE_STATES.get(key)
    if not record:
        return {
            "service": key,
            "status": "unknown",
            "known_services": list(SERVICE_STATES.keys()),
        }
    return {"service": key, **record}


if __name__ == "__main__":
    mcp.run(transport="stdio")