"""Small, dependency-light GF(2^8) implementation for experiment correctness.

The field uses primitive polynomial 0x11d.  Vector operations use NumPy lookup
tables, while matrix inversion is implemented with ordinary Gauss-Jordan
elimination over GF(2^8).
"""

from __future__ import annotations

from functools import lru_cache

import numpy as np


PRIMITIVE_POLYNOMIAL = 0x11D


def _build_tables() -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    exp = np.zeros(512, dtype=np.uint16)
    log = np.zeros(256, dtype=np.int16)
    value = 1
    for i in range(255):
        exp[i] = value
        log[value] = i
        value <<= 1
        if value & 0x100:
            value ^= PRIMITIVE_POLYNOMIAL
    exp[255:] = exp[:257]

    mul = np.zeros((256, 256), dtype=np.uint8)
    for a in range(1, 256):
        for b in range(1, 256):
            mul[a, b] = exp[int(log[a]) + int(log[b])]
    return exp, log, mul


EXP_TABLE, LOG_TABLE, MUL_TABLE = _build_tables()


def mul(a: int, b: int) -> int:
    return int(MUL_TABLE[a, b])


def inv(a: int) -> int:
    if a == 0:
        raise ZeroDivisionError("zero has no multiplicative inverse in GF(256)")
    return int(EXP_TABLE[255 - int(LOG_TABLE[a])])


def pow_(a: int, exponent: int) -> int:
    if exponent == 0:
        return 1
    if a == 0:
        return 0
    return int(EXP_TABLE[(int(LOG_TABLE[a]) * exponent) % 255])


def vector_mul(coefficient: int, values: np.ndarray) -> np.ndarray:
    """Multiply a uint8 vector by a scalar in GF(256)."""
    if coefficient == 0:
        return np.zeros_like(values, dtype=np.uint8)
    if coefficient == 1:
        return values.astype(np.uint8, copy=True)
    return MUL_TABLE[coefficient, values]


def matrix_multiply(left: np.ndarray, right: np.ndarray) -> np.ndarray:
    if left.shape[1] != right.shape[0]:
        raise ValueError("matrix dimensions do not align")
    result = np.zeros((left.shape[0], right.shape[1]), dtype=np.uint8)
    for i in range(left.shape[0]):
        for j in range(right.shape[1]):
            value = 0
            for k in range(left.shape[1]):
                value ^= mul(int(left[i, k]), int(right[k, j]))
            result[i, j] = value
    return result


def matrix_inverse(matrix: np.ndarray) -> np.ndarray:
    matrix = np.asarray(matrix, dtype=np.uint8)
    if matrix.ndim != 2 or matrix.shape[0] != matrix.shape[1]:
        raise ValueError("matrix must be square")
    size = matrix.shape[0]
    augmented = np.concatenate(
        [matrix.copy(), np.eye(size, dtype=np.uint8)], axis=1
    )
    for column in range(size):
        pivot = next(
            (row for row in range(column, size) if augmented[row, column] != 0),
            None,
        )
        if pivot is None:
            raise ValueError("matrix is singular over GF(256)")
        if pivot != column:
            augmented[[column, pivot]] = augmented[[pivot, column]]

        pivot_inverse = inv(int(augmented[column, column]))
        augmented[column] = vector_mul(pivot_inverse, augmented[column])
        for row in range(size):
            if row == column:
                continue
            factor = int(augmented[row, column])
            if factor:
                augmented[row] ^= vector_mul(factor, augmented[column])
    return augmented[:, size:]


@lru_cache(maxsize=128)
def systematic_generator_matrix(n: int, k: int) -> np.ndarray:
    """Return an n-by-k systematic Vandermonde MDS generator matrix."""
    if not (1 <= k <= n <= 255):
        raise ValueError("require 1 <= k <= n <= 255")
    vandermonde = np.zeros((n, k), dtype=np.uint8)
    for row in range(n):
        base = row + 1
        for column in range(k):
            vandermonde[row, column] = pow_(base, column)
    top_inverse = matrix_inverse(vandermonde[:k])
    return matrix_multiply(vandermonde, top_inverse)

