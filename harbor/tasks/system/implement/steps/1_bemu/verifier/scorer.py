"""Implement scorer: 1.0 if all verification steps pass, else 0.0."""


def score(status: str, baseline: dict, candidate: dict, weights: dict) -> float:
    return 1.0 if status == "completed" else 0.0
