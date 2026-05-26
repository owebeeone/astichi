astichi_hole(__astichi_root__Pipeline__)

@astichi_insert(__astichi_root__Pipeline__, ref=Pipeline)
def __astichi_root__Pipeline__():
    astichi_keep(shared)
    astichi_keep(shared__astichi_scoped_1)
    result = []
    astichi_hole(cells)

    @astichi_insert(cells, ref=Pipeline.Root.CellA)
    def __astichi_contrib__Root__cells__0__CellA():
        astichi_keep(shared)
        shared = 10
        astichi_export(shared)

    @astichi_insert(cells, ref=Pipeline.Root.CellB)
    def __astichi_contrib__Root__cells__1__CellB():
        astichi_keep(shared__astichi_scoped_1)
        shared__astichi_scoped_1 = 20
        astichi_export(shared__astichi_scoped_1)
    astichi_hole(consumers)

    @astichi_insert(consumers, ref=Pipeline.Root.ConsumerA)
    def __astichi_contrib__Pipeline__consumers__0__ConsumerA():
        astichi_keep(shared)
        astichi_pass(result, outer_bind=True).append(('a', shared))

    @astichi_insert(consumers, ref=Pipeline.Root.ConsumerB)
    def __astichi_contrib__Pipeline__consumers__1__ConsumerB():
        astichi_keep(shared__astichi_scoped_1)
        astichi_pass(result, outer_bind=True).append(('b', shared__astichi_scoped_1))
    final = tuple(result)
# astichi-provenance: eNrtWUFvG0UUdmOvE9tJKkgDtBVSS9MoqBCIACEaCZSkcDFYVUHKqVqtvePMrjc7q511kyBVQkgEDnNBDPwN/gCHHkDizJkjdw4gDpx4szvr3bVn7Y2bhCARKbFn5r03895875s3k8+0b29eL4U/rGzQgLPqR8TsO4h/w1utY/6AP+ZrrNIm5hF/yNdwiVXeP/R8MfqFHNQeGU4fcTG0YzhOqNj6Mtbs9t1OONYy9rNGZyyTs3mY0+pgS8cE5mTlTnAYSn9IDBOkXxai7Bk9lqJ+R+9aQvLuHnFM0X7NRLTjW15AfL1tuaZumcgNrK6FfJ3CnLor/nSI41jUIu66d8Rpm1Udy0Uu4c0ZVocxnXS7FAW8WWJ1BDaS0UXRTEs08A18s99mFcPfoxATvDxwCV9l1/TBWn1CAl2/b3lIWNN1jq/jF0OHhAXaxi81Z/CtZgmvwOft2K7B5nro6ID4ZmhcKZPTW2KNDyDaAXh5D3Uhemut6CeIN0OEguM7eBVka7D+/j6EiiokGx6hxHWOYh9XHwIwHhk+tHmL1XsHqUHW6B3oJuoafScI21rvIJKbS/XC+qoCQLUYN3gBX06AgpeycRzgooeQp4zcioxB4v/q8GZUKTZ8ZBZTN/C6jPeoZXW8i7mC70+5+hei1SeAoh3iQXvjrPwpseoWpdaem03h2QB2EwWjWK/6iMLuiuWUmPYxJCCKU1aJ8Gq8sIUwwy1gmwzJoAgp6jSpZRfL5oMjT6T1voAwbz3dFl0bnbMsrZXB2nzeFmkd5DiUq7UXpPaz2f1IG14a7Ieqd2MoK/FbbC1BQ4e4gW+1df1ByDPhSnT9dV3fgW9bkLL47WH9zSiT8bst/B58bMHvTgvfO2lyqhE9GvzhcOHdYgw4AG5R4iOppdIxJPBpQWzO7RCXBoabwSdeaNZZpQcnzABtQ5jEx08HQ7YY7y069Igf8PGoXMwL8xO13mWpt5yPx+eUeJS9iC2aqEN8Q5y0jshe0C/ijeVSNNGbpTxvviukF3lTYrPy8MwwS1kcR6zsw6EY7m9tKxCp0w9Qhulg7K9MK+POXHySF3ME6gOYhLOKSM9iKnb5ElRhmszfQtEa6hVxUIeHzfoo6PsuBfAet1gjZE8PDvR9WWacFgFtRAS0fSEJyP4XCCictBjz/Jgmmyv45zPiGfzLlMRinxGx4F/HMgn+7Ryo4/dE8Q/85wgV5BODXYKsLZ7fduVE4hEdbJ82Hdh1sC2YwG7Al1wCmL58qkhrlXHlUw0ohMIdxFeVUBVZQlUSoMTISht/fuC6qlfBYG8qGCy5pA1WFJVSsnXu5VQ53IioaN88QTml0EvScdRkdtc3J+56NguKXN88g1I+XXWND8fX1bnpy+oEjvboNYAP0epXEasKOzeknZVMMJazvcMJdDudm1XD85BrTvDvlZR/kM+f9L3s6wr+XGAlvUh2yeDJOtelnQ1pZzIGbjXfkDrvxAyrlHpVSt3NJ+6xSJmGuFVZOrzz9mMlRypUz4a7FRON4+48cVZL8UehQAz1RvBTua3g74wYu5p9NQifUcKXMAp+737NT4EfNxJ+3L6Q/GhfWH60v59YBJw6K9o/iDnPjg3tJxN9SjGh/ZMA8DgKbBelQPt/CvwPUOD2eVOg/Td0r2F7wHVjX4m0ruUajuKRSJM2NbCpJVe1MbWPFoQn/Ki7wtScNLVwgvQWeotS70oWp2mTy+nbYXrZy9NDtdCt+s4JbtUjOC2AxcL3cCOnWwGVjJiEym4CFiTfl609l/go+v/F+j9FTs1G
