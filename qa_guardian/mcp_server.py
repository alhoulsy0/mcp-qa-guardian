"""JSON-RPC 2.0 MCP tool server exposing deterministic QA auditing tools."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import ClassVar

from qa_guardian.openapi_auditor import audit_openapi


class MCPQAGuardianServer:
    """Minimal, deterministic Model Context Protocol (MCP) JSON-RPC tool dispatcher."""

    TOOLS: ClassVar[list[dict[str, object]]] = [
        {
            "name": "audit_openapi_spec",
            "description": "Audit an OpenAPI 3.x JSON specification and return contract warnings and generated test cases.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "spec": {"type": "object", "description": "Parsed OpenAPI 3.x JSON object."},
                },
                "required": ["spec"],
                "additionalProperties": False,
            },
        },
        {
            "name": "format_pr_report",
            "description": "Generate a Markdown pull-request QA report from an OpenAPI 3.x specification.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "spec": {"type": "object", "description": "Parsed OpenAPI 3.x JSON object."},
                },
                "required": ["spec"],
                "additionalProperties": False,
            },
        },
    ]

    def handle_request(self, request: dict[str, object]) -> dict[str, object]:
        """Dispatch a JSON-RPC 2.0 MCP request."""
        req_id = request.get("id")
        method = request.get("method")
        params = request.get("params", {})

        if method == "tools/list":
            return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": self.TOOLS}}

        if method == "tools/call" and isinstance(params, dict):
            tool_name = params.get("name")
            arguments = params.get("arguments", {})
            if not isinstance(arguments, dict) or not isinstance(arguments.get("spec"), dict):
                return self._error(req_id, -32602, "Invalid params: 'spec' object is required.")

            summary = audit_openapi(arguments["spec"])
            if tool_name == "audit_openapi_spec":
                return {"jsonrpc": "2.0", "id": req_id, "result": summary.to_dict()}
            if tool_name == "format_pr_report":
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {"markdown": summary.to_markdown_report()},
                }
            return self._error(req_id, -32601, f"Unknown tool: {tool_name}")

        return self._error(req_id, -32601, f"Unsupported method: {method}")

    @staticmethod
    def _error(req_id: object, code: int, message: str) -> dict[str, object]:
        return {"jsonrpc": "2.0", "id": req_id, "error": {"code": code, "message": message}}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Audit an OpenAPI JSON spec via MCP QA Guardian.")
    parser.add_argument("spec_path", type=Path, help="Path to OpenAPI JSON file.")
    parser.add_argument("--markdown", action="store_true", help="Output PR Markdown report.")
    args = parser.parse_args(argv)

    spec = json.loads(args.spec_path.read_text(encoding="utf-8"))
    summary = audit_openapi(spec)
    if args.markdown:
        print(summary.to_markdown_report())
    else:
        print(json.dumps(summary.to_dict(), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
