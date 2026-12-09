"""Search and sorting helpers for the CLI modules."""

from modules.scholarship import (
    search_scholarships,
    sort_by_amount,
    sort_by_deadline,
)


def search_scholarship(scholarships, keyword):
    """Alias matching the single-word function name for CLI callers."""
    return search_scholarships(scholarships, keyword)


__all__ = [
    "search_scholarship",
    "search_scholarships",
    "sort_by_amount",
    "sort_by_deadline",
]
