"""Words of this app that other apps may use when they call its actions (docs/03 §3)."""

from apps.cases.domain.progress import CaseKind, CaseSource, CaseState, Outcome

__all__ = ["CaseKind", "CaseSource", "CaseState", "Outcome"]
