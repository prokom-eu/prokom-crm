from core.domain.errors import DomainError


class ProposalDecidedError(DomainError, code="proposal_decided"):
    """Somebody, maybe the same person on another screen, has already decided."""


class ProposalModuleOffError(DomainError, code="proposal_module_off"):
    """The module of the proposed action is turned off (docs/21 §7)."""
