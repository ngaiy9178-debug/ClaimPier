"""ClaimPier: local evidence and citation audits for generated answers."""

from .audit import Auditor, audit
from .model import LocalNLI, ModelError, Scores
from .schema import InputError

__all__ = ["Auditor", "InputError", "LocalNLI", "ModelError", "Scores", "audit"]
__version__ = "1.0.0"
