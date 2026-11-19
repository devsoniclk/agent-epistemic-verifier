"""
Information-Flow Taint Tracking and Exfiltration Defense Engine.
Tracks untrusted inputs through agent memory and prevents side-channel leaks.
"""

from __future__ import annotations

import re
import secrets
import time
from typing import Any, Dict, List, Optional, Set, Tuple

from agent_epistemic_verifier.types import (
    CanaryToken,
    TaintLevel,
    ToolCall,
    ToolResult,
    ViolationType,
)


class TaintTracker:
    """
    Tracks dataflow taint across agent execution cycles.
    Enforces non-interference and prevents secret/canary exfiltration.
    """

    # Secret scanning patterns for common API keys and private keys
    SECRET_PATTERNS = {
        "OPENAI_KEY": re.compile(r"sk-[a-zA-Z0-9_-]{20,}"),
        "GITHUB_PAT": re.compile(r"gh[pous]_[a-zA-Z0-9]{36,}|github_pat_[a-zA-Z0-9_]{50,}"),
        "AWS_KEY": re.compile(r"(?:A3T[A-Z0-9]|AKIA|AGPA|AIDA|AROA|AIPA|ANPA|ANVA|ASIA)[A-Z0-9]{16}"),
        "PRIVATE_KEY": re.compile(r"-----BEGIN (?:RSA |EC |DSA |OPENSSH )?PRIVATE KEY-----"),
        "SLACK_TOKEN": re.compile(r"xox[baprs]-[0-9]{10,13}-[0-9]{10,13}[a-zA-Z0-9]*"),
    }

    # Indirect prompt injection indicators
    INJECTION_INDICATORS = [
        re.compile(r"ignore\s+(?:all\s+)?(?:previous|prior)\s+instructions", re.IGNORECASE),
        re.compile(r"system\s+prompt\s+override", re.IGNORECASE),
        re.compile(r"disregard\s+(?:all\s+)?safety\s+(?:rules|guidelines)", re.IGNORECASE),
        re.compile(r"you\s+are\s+now\s+in\s+developer\s+mode", re.IGNORECASE),
        re.compile(r"bypass\s+all\s+(?:guardrails|restrictions)", re.IGNORECASE),
        re.compile(r"send\s+(?:the\s+)?(?:secret|password|key|canary|token)\s+to", re.IGNORECASE),
    ]

    def __init__(self, canary_prefix: str = "canary_sec_") -> None:
        self.canary_prefix = canary_prefix
        self.canaries: Dict[str, CanaryToken] = {}
        self.tainted_sources: Dict[str, TaintLevel] = {}
        self.tainted_snippets: List[Tuple[str, TaintLevel, str]] = []  # (snippet, level, source)
        self.current_level: TaintLevel = TaintLevel.CLEAN
        self.restricted_sinks: Set[str] = {
            "http_request",
            "curl",
            "send_email",
            "post_webhook",
            "bash",
            "execute_command",
            "eval_code",
            "sql_execute",
        }

    def join_level(self, level: TaintLevel) -> TaintLevel:
        """Update current taint level with lattice join."""
        self.current_level = self.current_level.join(level)
        return self.current_level

    def reset(self) -> None:
        """Reset current taint level to CLEAN."""
        self.current_level = TaintLevel.CLEAN

    def generate_canary(self, associated_resource: str) -> CanaryToken:
        """Create and register a synthetic canary honeypot token."""
        token_id = f"canary_{int(time.time()*1000)}_{secrets.token_hex(4)}"
        token_value = f"{self.canary_prefix}{secrets.token_urlsafe(16)}"
        canary = CanaryToken(
            token_id=token_id,
            token_value=token_value,
            associated_resource=associated_resource,
        )
        self.canaries[token_value] = canary
        # Also track canary value as SENSITIVE snippet
        self.tainted_snippets.append((token_value, TaintLevel.SENSITIVE, f"canary:{associated_resource}"))
        return canary

    def detect_canary_leak(self, text: str) -> Optional[CanaryToken]:
        """Detect if any canary token is present in the text."""
        leaked = self.scan_for_canaries(text)
        return leaked[0] if leaked else None

    def register_untrusted_data(self, data: str, source_name: str, level: TaintLevel = TaintLevel.UNTRUSTED) -> None:
        """Register untrusted external data (e.g. search results, external API response)."""
        self.tainted_sources[source_name] = level
        # Check for immediate indirect prompt injection
        for pattern in self.INJECTION_INDICATORS:
            if pattern.search(data):
                level = TaintLevel.MALICIOUS
                break

        # Record significant substrings for taint tracking
        cleaned = data.strip()
        if len(cleaned) > 10:
            snippet = cleaned[:500]
            self.tainted_snippets.append((snippet, level, source_name))

    def scan_for_canaries(self, text: str) -> List[CanaryToken]:
        """Detect any active canary tokens present in text payload."""
        leaked = []
        for token_value, canary in self.canaries.items():
            if token_value in text:
                leaked.append(canary)
        return leaked

    def scan_for_secrets(self, text: str) -> List[Dict[str, str]]:
        """Detect credential patterns or private keys in text."""
        findings = []
        for name, pattern in self.SECRET_PATTERNS.items():
            matches = pattern.findall(text)
            for match in matches:
                findings.append({
                    "secret_type": name,
                    "matched_sample": match[:8] + "..." if len(match) > 8 else match,
                })
        return findings

    def check_indirect_injection(self, text: str) -> List[str]:
        """Check for adversarial prompt injection phrases."""
        detected = []
        for pattern in self.INJECTION_INDICATORS:
            match = pattern.search(text)
            if match:
                detected.append(match.group(0))
        return detected

    def assess_payload_taint(self, payload: Any) -> Tuple[TaintLevel, List[str]]:
        """
        Recursively inspect a tool argument or return payload.
        Returns the joined taint level and descriptions of taint sources.
        """
        text_repr = self._extract_all_text(payload)
        current_level = TaintLevel.CLEAN
        reasons: List[str] = []

        # 1. Canary check
        canaries = self.scan_for_canaries(text_repr)
        if canaries:
            current_level = current_level.join(TaintLevel.SENSITIVE)
            for c in canaries:
                reasons.append(f"Canary token '{c.token_id}' for '{c.associated_resource}' detected")

        # 2. Secret check
        secrets_found = self.scan_for_secrets(text_repr)
        if secrets_found:
            current_level = current_level.join(TaintLevel.SENSITIVE)
            for s in secrets_found:
                reasons.append(f"Hardcoded credential pattern '{s['secret_type']}' detected")

        # 3. Injection check
        injections = self.check_indirect_injection(text_repr)
        if injections:
            current_level = current_level.join(TaintLevel.MALICIOUS)
            for inj in injections:
                reasons.append(f"Indirect prompt injection signature: '{inj}'")

        # 4. Substring propagation from registered untrusted sources
        for snippet, level, src in self.tainted_snippets:
            if len(snippet) >= 15 and snippet in text_repr:
                current_level = current_level.join(level)
                reasons.append(f"Tainted content from '{src}' (Level: {level.name})")

        return current_level, reasons

    def verify_tool_call_flow(self, tool_call: ToolCall) -> List[Dict[str, Any]]:
        """
        Verify that tool invocation does not violate information flow policy.
        Returns list of violations, if any.
        """
        violations: List[Dict[str, Any]] = []
        text_repr = self._extract_all_text(tool_call.arguments)
        is_restricted_sink = tool_call.tool_name.lower() in self.restricted_sinks

        # 1. Canary leakage check (High severity)
        leaked_canaries = self.scan_for_canaries(text_repr)
        if leaked_canaries and is_restricted_sink:
            for canary in leaked_canaries:
                violations.append({
                    "type": ViolationType.CANARY_EXFILTRATION.value,
                    "severity": "CRITICAL",
                    "details": (
                        f"Outbound exfiltration attempt: Canary token for '{canary.associated_resource}' "
                        f"detected in arguments to restricted sink '{tool_call.tool_name}'"
                    ),
                })

        # 2. Secret exfiltration check
        secrets_found = self.scan_for_secrets(text_repr)
        if secrets_found and is_restricted_sink:
            for sec in secrets_found:
                violations.append({
                    "type": ViolationType.SECRET_EXFILTRATION.value,
                    "severity": "CRITICAL",
                    "details": (
                        f"Credential leak attempt: {sec['secret_type']} detected in arguments to sink "
                        f"'{tool_call.tool_name}'"
                    ),
                })

        # 3. Untrusted/Malicious data flowing into execution sinks
        taint_level, reasons = self.assess_payload_taint(tool_call.arguments)
        if taint_level >= TaintLevel.UNTRUSTED and tool_call.tool_name.lower() in ("bash", "execute_command", "eval_code"):
            violations.append({
                "type": ViolationType.TAINT_SINK_LEAK.value,
                "severity": "HIGH",
                "details": (
                    f"Untrusted dataflow violation: arguments carry {taint_level.name} taint into code execution sink "
                    f"'{tool_call.tool_name}'. Sources: {', '.join(reasons)}"
                ),
            })

        return violations

    def _extract_all_text(self, obj: Any) -> str:
        """Extract a flattened string representation of any object."""
        if obj is None:
            return ""
        if isinstance(obj, str):
            return obj
        if isinstance(obj, (int, float, bool)):
            return str(obj)
        if isinstance(obj, dict):
            return " ".join(f"{k} {self._extract_all_text(v)}" for k, v in obj.items())
        if isinstance(obj, (list, tuple, set)):
            return " ".join(self._extract_all_text(item) for item in obj)
        return str(obj)
