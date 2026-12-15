"""Lesson 08, exercise 2: a pairwise judge that is not fooled by position.

Asked "which of these two answers is better?", judges often prefer the one
shown FIRST (or second), whatever it says. The cure: ask twice, with the
order swapped, and only accept a winner both orders agree on.

`ask(question, first, second)` is any judge call that returns "first" or
"second". Plug in a real model call, or a fake one in tests.
"""

from __future__ import annotations

from typing import Callable

Ask = Callable[[str, str, str], str]


def pairwise(ask: Ask, question: str, answer_a: str, answer_b: str) -> str:
    """Returns "a", "b", or "tie" when the two orders disagree."""
    forward = ask(question, answer_a, answer_b)     # a shown first
    backward = ask(question, answer_b, answer_a)    # b shown first
    for value in (forward, backward):
        if value not in ("first", "second"):
            raise ValueError(f"judge answered {value!r}, expected 'first' or 'second'")
    winner_forward = "a" if forward == "first" else "b"
    winner_backward = "b" if backward == "first" else "a"
    return winner_forward if winner_forward == winner_backward else "tie"


def position_bias(ask: Ask, pairs: list[tuple[str, str, str]]) -> float:
    """Share of pairs where the verdict flipped with the order: 0.0 is a steady judge."""
    if not pairs:
        return 0.0
    flips = sum(pairwise(ask, q, a, b) == "tie" for q, a, b in pairs)
    return flips / len(pairs)
