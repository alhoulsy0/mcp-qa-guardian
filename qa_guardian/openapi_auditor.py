"""OpenAPI 3.x contract auditor and automated edge-case test generator."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field

HTTP_METHODS = {"get", "post", "put", "patch", "delete"}


@dataclass(frozen=True)
class ContractTestCase:
    """Generated API contract or negative-path test case."""

    test_id: str
    method: str
    path: str
    category: str
    expected_status: int
    description: str


@dataclass
class AuditSummary:
    """Structured QA contract audit result."""

    api_title: str
    endpoints_audited: int
    warnings: list[str] = field(default_factory=list)
    generated_tests: list[ContractTestCase] = field(default_factory=list)

    def to_dict(self) -> dict[str, object]:
        return {
            "api_title": self.api_title,
            "endpoints_audited": self.endpoints_audited,
            "warnings_count": len(self.warnings),
            "tests_generated": len(self.generated_tests),
            "warnings": self.warnings,
            "generated_tests": [asdict(tc) for tc in self.generated_tests],
        }

    def to_markdown_report(self) -> str:
        lines = [
            f"## MCP QA Guardian Report — {self.api_title}",
            "",
            f"- **Endpoints Audited**: {self.endpoints_audited}",
            f"- **Contract Tests Generated**: {len(self.generated_tests)}",
            f"- **Spec Warnings**: {len(self.warnings)}",
            "",
        ]
        if self.warnings:
            lines.append("### Spec Warnings")
            for warn in self.warnings:
                lines.append(f"- {warn}")
            lines.append("")
        lines.append("### Generated Test Matrix")
        lines.append("| ID | Method | Path | Category | Expected |")
        lines.append("| :--- | :---: | :--- | :---: | :---: |")
        for tc in self.generated_tests:
            lines.append(
                f"| `{tc.test_id}` | `{tc.method}` | `{tc.path}` | `{tc.category}` | `{tc.expected_status}` |"
            )
        return "\n".join(lines)


def audit_openapi(spec: dict[str, object]) -> AuditSummary:
    """Audit an OpenAPI 3.x spec dict and synthesize deterministic contract test cases."""
    info = spec.get("info", {})
    title = str(info.get("title", "Untitled API")) if isinstance(info, dict) else "Untitled API"
    paths = spec.get("paths", {})
    global_security = spec.get("security")

    summary = AuditSummary(api_title=title, endpoints_audited=0)
    if not isinstance(paths, dict):
        summary.warnings.append("Spec is missing a valid 'paths' object.")
        return summary

    counter = 1
    for path, path_item in paths.items():
        if not isinstance(path_item, dict):
            continue
        for method, op in path_item.items():
            if method.lower() not in HTTP_METHODS or not isinstance(op, dict):
                continue

            summary.endpoints_audited += 1
            verb = method.upper()
            responses = op.get("responses", {})
            has_security = bool(op.get("security") or global_security)

            if not isinstance(responses, dict) or not any(str(k).startswith("2") for k in responses):
                summary.warnings.append(f"{verb} {path}: missing 2xx success response definition.")

            if not isinstance(responses, dict) or not any(str(k).startswith("4") for k in responses):
                summary.warnings.append(f"{verb} {path}: missing 4xx client error response contract.")

            if not has_security and verb in {"POST", "PUT", "PATCH", "DELETE"}:
                summary.warnings.append(f"{verb} {path}: mutating endpoint lacks declared security scheme.")

            # 1. Happy-path contract test
            success_status = 201 if verb == "POST" else 200
            summary.generated_tests.append(
                ContractTestCase(
                    test_id=f"TC-{counter:03d}",
                    method=verb,
                    path=str(path),
                    category="happy-path",
                    expected_status=success_status,
                    description=f"Verify {verb} {path} returns schema-valid {success_status}.",
                )
            )
            counter += 1

            # 2. Negative auth test if secured
            if has_security:
                summary.generated_tests.append(
                    ContractTestCase(
                        test_id=f"TC-{counter:03d}",
                        method=verb,
                        path=str(path),
                        category="auth-negative",
                        expected_status=401,
                        description=f"Verify {verb} {path} rejects unauthenticated requests with 401.",
                    )
                )
                counter += 1

            # 3. Malformed payload test for mutating operations
            if verb in {"POST", "PUT", "PATCH"}:
                summary.generated_tests.append(
                    ContractTestCase(
                        test_id=f"TC-{counter:03d}",
                        method=verb,
                        path=str(path),
                        category="schema-negative",
                        expected_status=422,
                        description=f"Verify {verb} {path} rejects invalid payload types with 400/422.",
                    )
                )
                counter += 1

    return summary
