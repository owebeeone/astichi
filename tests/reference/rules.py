"""The clauses of the rule sheet that the evaluator decides.

The evaluator records each clause it takes. A test then requires that
every clause here is taken by at least one recorded case, so no rule
can sit in the evaluator without a witness. Nothing here imports
Astichi.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Clause:
    """One decision a rule makes, in the words of the rule sheet."""

    rule: str
    text: str


ALL: list[Clause] = []


def _clause(rule: str, text: str) -> Clause:
    found = Clause(rule, text)
    ALL.append(found)
    return found


# -- the model ---------------------------------------------------------------
M3_PIECE_LEVEL = _clause("M3", "a piece-level local is read inside the piece's own function")
M3_PARAMETER_WRITE = _clause("M3", "a write of a parameter's symbol stores to the parameter")

# -- expansion and selection -------------------------------------------------
S1_TWO_USES = _clause("S1", "one piece is used twice and each use keeps its own locals")
S2_TIE = _clause("S2", "a saved contribution and a later one meet at the same order")
S3_SAVED_USE = _clause("S3", "a later build addresses a use inside a saved build")
S3_SAVED_ROOT = _clause("S3", "a saved root is addressed by the name it was saved under")
S3_NO_INSTANCE = _clause("S3", "an edge from or to an unregistered instance is refused")
S3_NO_USE = _clause("S3", "an edge to an address with no use is refused")
S3_NO_HOLE = _clause("S3", "an edge into a hole its target does not have is refused")
S4_SELECTED = _clause("S4", "a default suite with no contribution runs")
S4_REPLACED = _clause("S4", "a contribution replaces a default suite")
S5_INACTIVE = _clause("S5", "a declaration inside a replaced default does not count")
S6_UNFILLED = _clause("S6", "an unfilled plain hole is refused")
S7_LATE = _clause("S7", "a default kept by a save is replaced by a later build")

# -- requests ----------------------------------------------------------------
Q1_BATCH = _clause("Q1", "one request exchanges two keys")
Q3_SUITE = _clause("Q3", "an import inside a default suite is no alias outside it")
Q4_NO_SITE = _clause("Q4", "a request for a key with no site is refused")
Q4_CANNOT_BIND = _clause("Q4", "a request whose every site the piece cannot bind is refused")
Q4_REBIND = _clause("Q4", "a second target for a bound key is refused")
Q4_COMPLETED = _clause("Q4", "a key that a completed site already reads is refused")
Q4_REPEAT = _clause("Q4", "repeating a request changes nothing")
Q4_EDGE = _clause("Q4", "a request on an edge is refused at build")

# -- forwarding --------------------------------------------------------------
F0_OWN_REQUEST = _clause("F0", "a site completed on its own piece starts with the target")
F0_EDGE_REQUEST = _clause("F0", "a site completed on its insertion edge starts with the target")
F1_APPLIED = _clause("F1", "an owner's live request is applied")
F1_PARAMETER = _clause("F1", "a use stops at an owner's parameter")
F1_LOCAL = _clause("F1", "a use stops at an owner's local")
F1_HANDED_ON = _clause("F1", "an owner that imports the name hands the question on")
F1_CONTINUE = _clause("F1", "an owner with nothing of that name is passed")
F1_PASS_THROUGH = _clause("F1", "a pass takes a name through a piece that did not ask for it")
F1_IMPORT_STOPPED = _clause("F1", "an import does not take a name through a piece that did not ask")
F1_AFTER_REQUEST = _clause(
    "F1", "an import takes the name that an importing owner's request yields")
F1A_INVALID = _clause("F1a", "an import nobody answered is the author's mistake")
F1A_OTHER_SPELLING = _clause(
    "F1a", "a name skipped before a request renamed the question does not count")
F2_OUTSIDE = _clause("F2", "a use ends at the outside binding")
F2_TOUCHED = _clause("F2", "a plain site counts as touched when an owner's request reached it")
F2_REFUSED = _clause("F2", "an untouched plain demand is refused")
F3_DECLINED = _clause("F3", "a request with no live site declines")
F5_APPLIED = _clause("F5", "a request on an owner's insertion edge is applied")

# -- bindings and execution --------------------------------------------------
X1_PRIVATE = _clause("X1", "a local shares its spelling with another binding and stays apart")
X3_SHARED = _clause("X3", "a write through an import updates the binding it resolves to")
X4_LOCAL = _clause("X4", "a shared write makes the name a local of the function")
X4_UNBOUND = _clause("X4", "a read before the write in that call is an unbound local")
X5_FREE = _clause("X5", "an undeclared read in a root piece reads the outside binding")
