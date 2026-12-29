"""Four tiny workflow checks. Python 3.10+, standard library only."""
from collections import Counter
from itertools import zip_longest


def amount_scores(expected: str, observed: str) -> tuple[float, bool]:
    """Compare aligned digits. The positional score is not edit distance."""
    if not all(s.isascii() and s.isdigit() for s in (expected, observed)):
        raise ValueError("Use non-empty ASCII digits without separators")
    pairs = zip_longest(expected, observed)
    return sum(a == b for a, b in pairs) / max(len(expected), len(observed)), expected == observed


def choose_row(rows: list[str], target: str) -> str:
    """Act only on one unambiguous, nonblank row ID in this toy example."""
    return "select" if target.strip() and rows.count(target) == 1 else "hold"


def citation_check(retrieved: list[str], cited: str, approved: str) -> tuple[bool, bool]:
    """Return evidence present, then evidence correctly cited."""
    present = approved in retrieved
    return present, present and cited == approved


def quantity_gaps(orders: list[tuple[str, int]], bills: list[tuple[str, int]]):
    """One row per SKU per side. Quantities must use the same unit."""
    for table in (orders, bills):
        counts = Counter(code for code, _ in table)
        if any(not code.strip() or n > 1 for code, n in counts.items()):
            raise ValueError("Missing or duplicate SKU")
    left, right = dict(orders), dict(bills)
    return [(code, left.get(code), right.get(code))
            for code in sorted(left.keys() | right.keys())
            if left.get(code) != right.get(code)]


if __name__ == "__main__":
    print("OCR", amount_scores("1234567890", "1234567898"))
    print("UI", choose_row(["R1", "R1"], "R1"))
    print("RAG", citation_check(["old", "current"], "old", "current"))
    print("CSV", quantity_gaps([("A", 10), ("B", 20)], [("B", 18), ("A", 10)]))
