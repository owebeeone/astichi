"""What Astichi does today on each writer assembly where it differs from the rules.

This is bookkeeping of known differences, recorded from both engines. No
expectation is taken from it: the first value of each pair is what the
evaluator gives, and the test checks that it still does.

The twelve with a returned expectation are finding 1 in Astichi Lean
`dev-docs/ReferenceFindings.md`: a private write captures an outer-bound
read. The forty-eight the rules call invalid are finding 2: an import
through a piece that did not ask for the name.
"""

from __future__ import annotations

from .outcomes import Invalid, Outcome, Returned, UnboundLocal, Unexpected

WRITERS: dict[str, tuple[Outcome, Outcome | Unexpected]] = {
    "plain/private/outer pass/one hole/writer first": (Returned(23), Returned(5)),
    "plain/private/outer pass/one hole/writer first/wrapped": (Returned(23), Returned(5)),
    "plain/private/outer pass/one hole/reader first": (Returned(23), UnboundLocal("renamed")),
    "plain/private/outer pass/one hole/reader first/wrapped": (Returned(23), UnboundLocal("renamed")),
    "plain/private/outer pass/two holes/writer first": (Returned(23), Returned(5)),
    "plain/private/outer pass/two holes/writer first/wrapped": (Returned(23), Returned(5)),
    "plain/private/outer pass/two holes/reader first": (Returned(23), UnboundLocal("renamed")),
    "plain/private/outer pass/two holes/reader first/wrapped": (Returned(23), UnboundLocal("renamed")),
    "plain/private/outer import/one hole/writer first": (Returned(23), Unexpected(NameError)),
    "plain/private/outer import/one hole/writer first/wrapped": (Returned(23), Unexpected(NameError)),
    "plain/private/outer import/two holes/writer first": (Returned(23), Unexpected(NameError)),
    "plain/private/outer import/two holes/writer first/wrapped": (Returned(23), Unexpected(NameError)),
    "parameter/private/bound import/one hole/writer first/wrapped": (Invalid(), Unexpected(NameError)),
    "parameter/private/bound import/one hole/reader first/wrapped": (Invalid(), Unexpected(NameError)),
    "parameter/private/bound import/two holes/writer first/wrapped": (Invalid(), Unexpected(NameError)),
    "parameter/private/bound import/two holes/reader first/wrapped": (Invalid(), Unexpected(NameError)),
    "parameter/private/outer import/one hole/writer first/wrapped": (Invalid(), Unexpected(NameError)),
    "parameter/private/outer import/one hole/reader first/wrapped": (Invalid(), Unexpected(NameError)),
    "parameter/private/outer import/two holes/writer first/wrapped": (Invalid(), Unexpected(NameError)),
    "parameter/private/outer import/two holes/reader first/wrapped": (Invalid(), Unexpected(NameError)),
    "parameter/shared/bound pass/one hole/writer first/wrapped": (Invalid(), Returned(7)),
    "parameter/shared/bound pass/one hole/reader first/wrapped": (Invalid(), Returned(7)),
    "parameter/shared/bound pass/two holes/writer first/wrapped": (Invalid(), Returned(7)),
    "parameter/shared/bound pass/two holes/reader first/wrapped": (Invalid(), Returned(7)),
    "parameter/shared/bound import/one hole/writer first/wrapped": (Invalid(), Returned(5)),
    "parameter/shared/bound import/one hole/reader first/wrapped": (Invalid(), UnboundLocal("renamed")),
    "parameter/shared/bound import/two holes/writer first/wrapped": (Invalid(), Returned(5)),
    "parameter/shared/bound import/two holes/reader first/wrapped": (Invalid(), UnboundLocal("renamed")),
    "parameter/shared/outer pass/one hole/writer first/wrapped": (Invalid(), Returned(7)),
    "parameter/shared/outer pass/one hole/reader first/wrapped": (Invalid(), Returned(7)),
    "parameter/shared/outer pass/two holes/writer first/wrapped": (Invalid(), Returned(7)),
    "parameter/shared/outer pass/two holes/reader first/wrapped": (Invalid(), Returned(7)),
    "parameter/shared/outer import/one hole/writer first/wrapped": (Invalid(), Returned(5)),
    "parameter/shared/outer import/one hole/reader first/wrapped": (Invalid(), UnboundLocal("renamed")),
    "parameter/shared/outer import/two holes/writer first/wrapped": (Invalid(), Returned(5)),
    "parameter/shared/outer import/two holes/reader first/wrapped": (Invalid(), UnboundLocal("renamed")),
    "local/private/bound import/one hole/writer first/wrapped": (Invalid(), Unexpected(NameError)),
    "local/private/bound import/one hole/reader first/wrapped": (Invalid(), Unexpected(NameError)),
    "local/private/bound import/two holes/writer first/wrapped": (Invalid(), Unexpected(NameError)),
    "local/private/bound import/two holes/reader first/wrapped": (Invalid(), Unexpected(NameError)),
    "local/private/outer import/one hole/writer first/wrapped": (Invalid(), Unexpected(NameError)),
    "local/private/outer import/one hole/reader first/wrapped": (Invalid(), Unexpected(NameError)),
    "local/private/outer import/two holes/writer first/wrapped": (Invalid(), Unexpected(NameError)),
    "local/private/outer import/two holes/reader first/wrapped": (Invalid(), Unexpected(NameError)),
    "local/shared/bound pass/one hole/writer first/wrapped": (Invalid(), Returned(3)),
    "local/shared/bound pass/one hole/reader first/wrapped": (Invalid(), Returned(3)),
    "local/shared/bound pass/two holes/writer first/wrapped": (Invalid(), Returned(3)),
    "local/shared/bound pass/two holes/reader first/wrapped": (Invalid(), Returned(3)),
    "local/shared/bound import/one hole/writer first/wrapped": (Invalid(), Returned(5)),
    "local/shared/bound import/one hole/reader first/wrapped": (Invalid(), UnboundLocal("renamed")),
    "local/shared/bound import/two holes/writer first/wrapped": (Invalid(), Returned(5)),
    "local/shared/bound import/two holes/reader first/wrapped": (Invalid(), UnboundLocal("renamed")),
    "local/shared/outer pass/one hole/writer first/wrapped": (Invalid(), Returned(3)),
    "local/shared/outer pass/one hole/reader first/wrapped": (Invalid(), Returned(3)),
    "local/shared/outer pass/two holes/writer first/wrapped": (Invalid(), Returned(3)),
    "local/shared/outer pass/two holes/reader first/wrapped": (Invalid(), Returned(3)),
    "local/shared/outer import/one hole/writer first/wrapped": (Invalid(), Returned(5)),
    "local/shared/outer import/one hole/reader first/wrapped": (Invalid(), UnboundLocal("renamed")),
    "local/shared/outer import/two holes/writer first/wrapped": (Invalid(), Returned(5)),
    "local/shared/outer import/two holes/reader first/wrapped": (Invalid(), UnboundLocal("renamed")),
}
