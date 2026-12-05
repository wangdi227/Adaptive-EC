"""Real byte-level Reed-Solomon and linear-fingerprint primitives."""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import math

import numpy as np

from gf256 import MUL_TABLE, matrix_inverse, systematic_generator_matrix, vector_mul


@dataclass(frozen=True)
class EncodedStripe:
    n: int
    k: int
    original_size: int
    shard_size: int
    shards: tuple[bytes, ...]


class ReedSolomonCodec:
    """Systematic Reed-Solomon codec over GF(2^8)."""

    def encode(self, payload: bytes, n: int, k: int) -> EncodedStripe:
        if not payload:
            raise ValueError("payload must not be empty")
        generator = systematic_generator_matrix(n, k)
        shard_size = math.ceil(len(payload) / k)
        padded = payload + bytes(shard_size * k - len(payload))
        data = np.frombuffer(padded, dtype=np.uint8).reshape(k, shard_size)
        coded: list[bytes] = []
        for row in generator:
            output = np.zeros(shard_size, dtype=np.uint8)
            for coefficient, source in zip(row, data):
                if coefficient:
                    output ^= vector_mul(int(coefficient), source)
            coded.append(output.tobytes())
        return EncodedStripe(n, k, len(payload), shard_size, tuple(coded))

    def decode(
        self,
        shards: dict[int, bytes],
        *,
        n: int,
        k: int,
        original_size: int,
    ) -> bytes:
        if len(shards) < k:
            raise ValueError(f"need at least {k} shards, got {len(shards)}")
        selected = sorted(shards)[:k]
        lengths = {len(shards[index]) for index in selected}
        if len(lengths) != 1:
            raise ValueError("all shards must have the same size")
        shard_size = lengths.pop()
        generator = systematic_generator_matrix(n, k)
        inverse = matrix_inverse(generator[selected])
        coded = np.stack(
            [np.frombuffer(shards[index], dtype=np.uint8) for index in selected]
        )
        data = np.zeros((k, shard_size), dtype=np.uint8)
        for row_index, row in enumerate(inverse):
            for coefficient, source in zip(row, coded):
                if coefficient:
                    data[row_index] ^= vector_mul(int(coefficient), source)
        return data.tobytes()[:original_size]

    def encode_shard(self, payload: bytes, *, n: int, k: int, index: int) -> bytes:
        """Encode only one target shard, as used by conventional EC repair."""
        if not (0 <= index < n):
            raise ValueError("shard index is outside the stripe")
        generator = systematic_generator_matrix(n, k)
        shard_size = math.ceil(len(payload) / k)
        padded = payload + bytes(shard_size * k - len(payload))
        data = np.frombuffer(padded, dtype=np.uint8).reshape(k, shard_size)
        output = np.zeros(shard_size, dtype=np.uint8)
        for coefficient, source in zip(generator[index], data):
            if coefficient:
                output ^= vector_mul(int(coefficient), source)
        return output.tobytes()


class LinearHomomorphicFingerprint:
    """Experimental linear fingerprint over GF(2^8).

    Multiple independent challenge vectors are used, so a random corruption
    passes with probability 2^(-8 * tag_bytes).  This prototype demonstrates
    the algebra and measures its CPU cost.  It is not presented as a formally
    proven replacement for the paper's cited cryptographic construction.
    """

    def __init__(self, tag_bytes: int = 16, seed: int = 20260726):
        if not (1 <= tag_bytes <= 32):
            raise ValueError("tag_bytes must be between 1 and 32")
        self.tag_bytes = tag_bytes
        self.seed = seed
        self._challenge_cache: dict[int, np.ndarray] = {}

    def _challenges(self, length: int) -> np.ndarray:
        cached = self._challenge_cache.get(length)
        if cached is not None:
            return cached
        material = hashlib.shake_256(
            f"adaptive-ec-fingerprint:{self.seed}:{length}".encode()
        ).digest(self.tag_bytes * length)
        challenges = np.frombuffer(material, dtype=np.uint8).reshape(
            self.tag_bytes, length
        )
        self._challenge_cache[length] = challenges
        return challenges

    def tag(self, shard: bytes) -> bytes:
        values = np.frombuffer(shard, dtype=np.uint8)
        challenges = self._challenges(len(shard))
        output = np.zeros(self.tag_bytes, dtype=np.uint8)
        for index, coefficients in enumerate(challenges):
            products = MUL_TABLE[coefficients, values]
            output[index] = np.bitwise_xor.reduce(products, initial=np.uint8(0))
        return output.tobytes()

    def combine(self, source_tags: list[bytes], coefficients: np.ndarray) -> bytes:
        if len(source_tags) != len(coefficients):
            raise ValueError("one coefficient is required per source tag")
        result = np.zeros(self.tag_bytes, dtype=np.uint8)
        for tag, coefficient in zip(source_tags, coefficients):
            if coefficient:
                result ^= vector_mul(
                    int(coefficient), np.frombuffer(tag, dtype=np.uint8)
                )
        return result.tobytes()

    def verify(self, shard: bytes, expected_tag: bytes) -> bool:
        return self.tag(shard) == expected_tag
