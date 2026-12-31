"""Unit tests for MCP QA Guardian OpenAPI auditor and JSON-RPC server."""

import json
from pathlib import Path

from qa_guardian.mcp_server import MCPQAGuardianServer, main
from qa_guardian.openapi_auditor import audit_openapi

SAMPLE_SPEC_PATH = Path(__file__).resolve().parent.parent / "examples" / "sample_openapi.json"


def test_audit_generates_happy_auth_and_schema_tests():
    spec = json.loads(SAMPLE_SPEC_PATH.read_text(encoding="utf-8"))
    summary = audit_openapi(spec)
    assert summary.endpoints_audited == 2
    assert summary.warnings == []
    categories = [tc.category for tc in summary.generated_tests]
    assert categories.count("happy-path") == 2
    assert categories.count("auth-negative") == 2
    assert categories.count("schema-negative") == 1


def test_flags_unsecured_mutating_endpoint():
    spec = {
        "openapi": "3.0.3",
        "info": {"title": "Unsafe API"},
        "paths": {"/items": {"delete": {"responses": {"200": {"description": "OK"}}}}},
    }
    summary = audit_openapi(spec)
    assert any("mutating endpoint lacks declared security" in w for w in summary.warnings)
    assert any("missing 4xx" in w for w in summary.warnings)


def test_mcp_jsonrpc_tools_list_and_call():
    server = MCPQAGuardianServer()
    list_resp = server.handle_request({"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
    tool_names = [t["name"] for t in list_resp["result"]["tools"]]
    assert "audit_openapi_spec" in tool_names
    assert "format_pr_report" in tool_names

    spec = json.loads(SAMPLE_SPEC_PATH.read_text(encoding="utf-8"))
    call_resp = server.handle_request(
        {
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/call",
            "params": {"name": "format_pr_report", "arguments": {"spec": spec}},
        }
    )
    assert "MCP QA Guardian Report" in call_resp["result"]["markdown"]


def test_cli_runs_cleanly():
    assert main([str(SAMPLE_SPEC_PATH), "--markdown"]) == 0
