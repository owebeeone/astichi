astichi_hole(__astichi_root__Pipeline__)

@astichi_insert(__astichi_root__Pipeline__, ref=Pipeline)
def __astichi_root__Pipeline__():
    astichi_keep(shared)
    result = []
    astichi_hole(cells)

    @astichi_insert(cells, ref=Pipeline.Root.DirectCell)
    def __astichi_contrib__Root__cells__0__DirectCell():
        astichi_keep(shared)
        shared = 10
        astichi_export(shared)

    @astichi_insert(cells, ref=Pipeline.Root.AliasCell)
    def __astichi_contrib__Root__cells__1__AliasCell():
        total = 20
        astichi_export(total)
        astichi_keep(__astichi_assign__inst__Pipeline__ref__Root__ref__AliasCell__name__total)
        astichi_export(__astichi_assign__inst__Pipeline__ref__Root__ref__AliasCell__name__total)
        __astichi_assign__inst__Pipeline__ref__Root__ref__AliasCell__name__total = total
    astichi_hole(consumers)

    @astichi_insert(consumers, ref=Pipeline.Root.DirectConsumer)
    def __astichi_contrib__Pipeline__consumers__0__DirectConsumer():
        astichi_keep(shared)
        astichi_pass(result, outer_bind=True).append(('bind', shared + 5))

    @astichi_insert(consumers, ref=Pipeline.Root.AssignedConsumer)
    def __astichi_contrib__Pipeline__consumers__1__AssignedConsumer():
        astichi_import(__astichi_assign__inst__Pipeline__ref__Root__ref__AliasCell__name__total, bound=True)
        astichi_pass(result, outer_bind=True).append(('assign', __astichi_assign__inst__Pipeline__ref__Root__ref__AliasCell__name__total + 7))
    final = tuple(result)
# astichi-provenance: eNrtWc1vG0UUN7HXSZzYKSSmalGlAm1V1DZQqRRQgdZxQEgBUxWkXqiWtXecWXuzs9pdN80BCQnxITEXxPJ/cOAKZ8QBIXFEiI8LQqoEJ7jyZj37MfasPU6TnIiUODv75s17b37v996M39e+OHaqEP3QouEHIS2/QcyBjcLPw1bro/BW+F54npbaxNwL74TncYGWXrnneuzth/yldtewByhkr5qGbUcTWx/HM7sDpxO9axk7otI5ywzpMqxpdbClYwJr0mInuBdJv04ME6SfYqL0YT2W8r2O3rWY5OVtYpvs+WkT+R3PcgPigZhvbTu64Zh624I/lomcwOpayFt390K/Tcu25SCHhFtztNIhtk66XR8F4VaBVhDIp29r7DErsYRP48cHbVoyvG0fQoHriSf4BD2pJyZ6hAS6ftNyEdOm6yF+DJ+K/GAa/DZ+YmsOP7lVwGfg82ys16ALfbS3SzwzUi6VyRkt0KVXIciBRZxN1IWgnW8Nf4J4DxwWenwBnwPZRbB/sANh8SWSSy7xiWPvxT6euwN4uGt48By2aKW/m3lJl/q7uom6xsAOometvzuUW8iMgn1lhpvFGC64ildSfOBVMY4JHPoIudLIneExSP0/N7oZZR8bHjLVpht4ncd7XHNevMuNCGci0ucD8B4F49goe8iHaDBzClR7C3CKYmRLEVGODatGiWBBUgq5iIaRlcNqUTSWLgd7LgIg77AtD1s5LqntDj45vmaRayuCtuW8DdE6yLb9UD67ymc/Iu5HVvFqsh+y0csjKMbP0ktpOnaIE3hWW9dvRXkZWaLrz+j6puWhTtCEZ8A5fm5UybUh/PHLLXwdPhrw22zhzVkRjW8qpf9YzPBtNdpI0KvKFu9kTH1Xtui2IjIXmsTxA8MR0ImrWxVa6gP3JlgbQST2HwyEtBbvLLrnEi8IJ2OyNkN82bwVPq+ej8ZHpWjko4jWTNQhnsHKkc1yF+areGM5PprqzWqeNx8ozRt6U6DzvNQIvFJk5E2LHpSQaH8XGwFLnEGABJ6Dd78LT4I7C3HdU3MEqiksEtISS05F3/+ilWzqKs0ZGWWRkAeIznsoGHiOD/D1W3QpYk8XCuAOL8uKBHRxGgFd1vWGbRn+/vlnUiJTLSCBEUVnQjpraTp/mc3gNfxVnKMLXLSSl7yV2SrIN/vL1l71oUJhcsKu5SdsXYqC+myWT+HxSl7tey1FAu9OWaoLHSKkXIyO6N8EGLrOOjddTzZzugGyglCRFoQH3zkV/3tXpDt3IJZPyoB43W2FdasqWJMZkJcNCH87kfXxD0dA8z+lE3/Bv47Rdj6J4/uKRIz/VmXsxQzXHSxh438YUeN/c8l5/61tiWsrTWptF4HefThPebL2tsTb21LaH8Qozyo/njgtG5VUlxck1SWlk8SibJvLx4661S1GuzE8VW3M1IqNzUuZfVyluPUbU7deBL/KedQF8g73d/zBaPLBJzdraYVA9+VFVxnhSJH+ZFijmZ7TXM8ZIRh1cXQ0f84muVk2XBc55hTnLmacg1Ps2wNXvCLChAElayFcGkV2J3auc1VXknO0tmE5b7ojF0Y26gZqvfpVrvBF3kzOEZcZV2yYpnjApppnbWPQKrQ5Wmrada7phhDCq+JozjZe4lKN/AZkIkz3UyxkPDFWeT+V1jHJ1EOoFzIDpfVCKkhro6ylNG9kdAh6qb/ZoiEI0BPpVWOHQO/P7qGiLswHV29/FuaT8jVVUmatf9QJIvMoaDlzxNzJOTBnW5ja7I3cCp+6lktkWpsMcjksu3p9rNmrD7dRGJJ2hfUDY/3e17mnjUPj+t53bM1D4vje91MdyvB770eQnkTs5eFBRkLtV4daej9HGuLw9n5jyyuAial6nqt6iav6AyR7f8KfjGjvPpsukPl8aswNkZBH9DaUyHwjn8ybUjJv/k/meWR+bJztjorOFQ6KVOtajvSqROOaNPGqZALTakHUFo27p/GrFKaqOgN1sHk1Pm/kgiOrsp49j2bNru8flUqX1BdmuKQeg+Q02CnfaRt5w1lcCAK943OFQqaeI/49CcAUvp0Zfm+1/h91U5cO
