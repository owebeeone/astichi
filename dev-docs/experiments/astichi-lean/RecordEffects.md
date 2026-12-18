# Record ordering and recursive graph walks

The optional [fragment observer](open_fragments.py) reads the composable's
tree on inspection. It can now give a mathematical meaning to selected
operations in a record-processing fragment. This work is confined to the
experiment. It adds no production API.

```python
import astichi
from open_fragments import Fragment

piece = astichi.compile(
    "people = sorted(ctx.records(Users), key=lambda person: person.rank)"
)
fragment = Fragment.inspect("People", piece)
print(fragment.records.lean())  # Standalone after importing Std
print(fragment.lean())          # Includes source, ports and the projection
```

[Record reads](record_effects.py) model an initial sequence of ascending
stable sorts. Each assignment names a result, a context collection and
a direct key attribute on the lambda parameter. Lean maps each input
collection to a list of rows and each row attribute to a natural number.
The model assumes a pure context read, the ordinary Python sorting
function, and total, side-effect-free keys representable as natural
numbers. Missing output names in the projection return an empty list.
Projection consumers must require the named reads they depend on.
Unsupported sort shapes stop translation at that point.

The [walk observer](walk_effects.py) recognizes an optional recursive
depth-first walk nested in a loop. It reads the local roles from the
initializers and visitor, including both membership tests, recursive
argument and result insertion. It emits an executable visitor using the
[scan definition](Walk.lean). The graph and root list are explicit inputs.
A successful result is the completion order. A failure identifies the
first active ancestor encountered. A distinct exhausted result makes
termination a proof obligation. The consumer must establish the meaning
of the adjacency expression, the diagnostic callback and the outer driver.
A diagnostic must prevent publication of the partial order.

The generated record functions are available through the same fragment
that supplies the source tree. They have a separate type from the scalar
setter block. The observer rejects a record program in a scalar block
hole. For a partial projection the full effect remains `unknown`. For
example, ordering records and traversing an input graph do not establish
how intervening Python constructs that graph or publishes the result.
The Lifecycle consumer compares the inserted operation against the
composable and checks those functions in its own proof library.

The standalone executable AST has a [known lambda discrepancy](../../proposals/AstichiLeanFindings.md#f2-direct-executable-ast-disagrees-with-the-emitted-lambda).
Check the actual consumer's emitted body before transferring any result.

Run the focused tests from this directory with the member environment
and Lean on the path.

```sh
PYTHONPATH=../../../src ../../../.venv/bin/python -B -m unittest test_open test_record_effects
```
