"""Fail-closed errors of AV-min."""


class NotRepresentable(Exception):
    """A document, table, event or data file holds something AV-min's parsers or model cannot represent (rule R0)."""

    def __init__(self, what: str):
        super().__init__(what)
        self.what = what


class OutOfScope(Exception):
    """The task is outside build 1's scope (F1, F2, F4, filtration, G-epa, ambiguous golds)."""

    def __init__(self, why: str):
        super().__init__(why)
        self.why = why


class BudgetExceeded(Exception):
    """The CPU budget ran out before the full-resolution pass (rule R4)."""
