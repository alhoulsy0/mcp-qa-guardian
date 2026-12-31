# MCP QA Guardian

[![CI](https://github.com/alhoulsy0/mcp-qa-guardian/actions/workflows/ci.yml/badge.svg)](https://github.com/alhoulsy0/mcp-qa-guardian/actions/workflows/ci.yml)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

A deterministic **Model Context Protocol (MCP) JSON-RPC tool server** and autonomous **OpenAPI 3.x Contract QA Agent** that inspects API specifications, flags missing security/error contracts, generates happy-path + negative auth/schema test matrices, and produces PR-ready Markdown reports.

---

## Architecture

```mermaid
flowchart LR
    A[OpenAPI 3.x Spec] --> B[MCP JSON-RPC Server]
    B --> C[Contract & Security Auditor]
    C --> D[Generated Test Matrix]
    C --> E[PR Markdown QA Report]
```

## Quick Start

```bash
git clone https://github.com/alhoulsy0/mcp-qa-guardian.git
cd mcp-qa-guardian
pip install -r requirements.txt

# Generate a PR-ready QA report from an OpenAPI spec
python -m qa_guardian.mcp_server examples/sample_openapi.json --markdown

# Run unit tests
python -m pytest -v
```

## License

Licensed under the [MIT License](LICENSE).
