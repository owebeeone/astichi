"""What an assembly can come to, on either side of the comparison.

Nothing here imports Astichi.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Reason:
    """Why something was refused. The class is compared, the detail is not."""

    detail: str = field(default="", compare=False)


@dataclass(frozen=True)
class RequestRefused(Reason):
    """A request the piece or the edge cannot take (Q4)."""


@dataclass(frozen=True)
class NoSuchInstance(Reason):
    """An edge names an instance that is not registered in its build (S3)."""


@dataclass(frozen=True)
class NoSuchUse(Reason):
    """An edge addresses a use that is not at that address (S3)."""


@dataclass(frozen=True)
class NoSuchHole(Reason):
    """An edge names a hole its target does not have (S3)."""


@dataclass(frozen=True)
class UnfilledHole(Reason):
    """A plain hole with no contribution at the final build (S6)."""


@dataclass(frozen=True)
class UnresolvedDemand(Reason):
    """A plain import or pass that no request touched (F2)."""


@dataclass(frozen=True)
class ConflictingDemands(Reason):
    """Astichi calls two demands of one name incompatible. No rule refuses this."""


@dataclass(frozen=True)
class Returned:
    value: object


@dataclass(frozen=True)
class RefusedAtBind:
    reason: Reason


@dataclass(frozen=True)
class RefusedAtBuild:
    reason: Reason


@dataclass(frozen=True)
class UnboundLocal:
    """A read of ``symbol`` before any write of it in that call."""

    symbol: str


@dataclass(frozen=True)
class Invalid:
    """The author's mistake, not Astichi's: an import nobody answered.

    An import takes its name from the piece directly around it. When
    that piece neither has the name nor asked for it, the name comes
    from elsewhere. It cannot then also be a parameter or local of a
    function further out. Nothing is expected of such an assembly.
    """

    reason: str = field(default="", compare=False)


@dataclass(frozen=True)
class Unexpected:
    """Astichi did something the rules have no outcome for.

    ``kind`` is the exception Astichi or the generated program raised.
    """

    kind: type[BaseException]
    detail: str = field(default="", compare=False)


type Outcome = Returned | RefusedAtBind | RefusedAtBuild | UnboundLocal | Invalid
