"""Score model completions against integer reference answers."""

import re


def score_answers(completions, answer, **kwargs):
    rewards = []
    for completion, expected in zip(completions, answer, strict=True):
        text = completion[0]["content"].strip()
        match = re.fullmatch(r"[+-]?\d+", text)
        rewards.append(float(match is not None and int(match[0]) == expected))
    return rewards
