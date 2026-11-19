"""
Cryptographic Audit Ledger with Hash-Chained Verification Proofs.
Provides tamper-evident mathematical attestation of agent execution history.
"""

from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List, Optional, Tuple

from agent_epistemic_verifier.types import ActionVerdict, TaintLevel, VerificationProof


class CryptographicLedger:
    """
    Append-only tamper-evident verification ledger.
    Every verification cycle produces an immutable SHA-256 sealed proof.
    """

    GENESIS_HASH = "0000000000000000000000000000000000000000000000000000000000000000"

    def __init__(self) -> None:
        self.proofs: List[VerificationProof] = []
        self.last_hash: str = self.GENESIS_HASH

    def append_proof(self, proof: VerificationProof) -> VerificationProof:
        """Append a new proof, sealing it with the parent hash."""
        proof.parent_hash = self.last_hash
        proof.state_hash = proof.compute_hash()
        self.proofs.append(proof)
        self.last_hash = proof.state_hash
        return proof

    def verify_chain_integrity(self) -> Tuple[bool, Optional[str]]:
        """
        Verify every proof in the ledger against parent-link and digest equality.
        Returns: (is_valid: bool, error_reason: Optional[str])
        """
        expected_parent = self.GENESIS_HASH
        for idx, proof in enumerate(self.proofs):
            if proof.parent_hash != expected_parent:
                return False, f"Parent hash mismatch at index {idx}: expected {expected_parent}, got {proof.parent_hash}"

            recalculated = proof.compute_hash()
            if proof.state_hash != recalculated:
                return False, f"Digest mismatch at index {idx}: proof state_hash {proof.state_hash} != {recalculated}"

            expected_parent = proof.state_hash

        return True, None

    def compute_merkle_root(self) -> str:
        """Compute the binary Merkle root hash across all proofs."""
        if not self.proofs:
            return self.GENESIS_HASH

        leaves = [p.state_hash for p in self.proofs]
        # Pad to even count if needed by duplicating last leaf
        current_layer = leaves
        while len(current_layer) > 1:
            next_layer = []
            for i in range(0, len(current_layer), 2):
                left = current_layer[i]
                right = current_layer[i + 1] if i + 1 < len(current_layer) else left
                combined = hashlib.sha256(f"{left}{right}".encode("utf-8")).hexdigest()
                next_layer.append(combined)
            current_layer = next_layer

        return current_layer[0]

    def to_json(self) -> str:
        """Export ledger to formatted JSON."""
        return json.dumps([p.to_dict() for p in self.proofs], indent=2)

    @classmethod
    def from_json(cls, json_str: str) -> CryptographicLedger:
        """Reconstruct a ledger from exported JSON data."""
        ledger = cls()
        data = json.loads(json_str)
        for item in data:
            proof = VerificationProof(
                proof_id=item["proof_id"],
                call_id=item["call_id"],
                tool_name=item["tool_name"],
                verdict=ActionVerdict(item["verdict"]),
                violations=item["violations"],
                taint_level=TaintLevel[item["taint_level"]],
                circuit_state=item["circuit_state"],
                state_hash=item["state_hash"],
                parent_hash=item["parent_hash"],
                timestamp=item["timestamp"],
            )
            ledger.proofs.append(proof)
            ledger.last_hash = proof.state_hash
        return ledger
