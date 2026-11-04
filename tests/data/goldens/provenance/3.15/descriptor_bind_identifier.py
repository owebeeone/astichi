astichi_hole(__astichi_root__Pipeline__)

@astichi_insert(__astichi_root__Pipeline__, ref=Pipeline)
def __astichi_root__Pipeline__():
    astichi_keep(shared)
    result = []
    astichi_hole(cells)

    @astichi_insert(cells, ref=Pipeline.Root.Cell)
    def __astichi_contrib__Root__cells__0__Cell():
        astichi_keep(shared)
        shared = 10
        astichi_export(shared)
    astichi_hole(consumers)

    @astichi_insert(consumers, ref=Pipeline.Root.Consumer)
    def __astichi_contrib__Pipeline__consumers__0__Consumer():
        astichi_keep(shared)
        astichi_pass(result, outer_bind=True).append(shared + 5)
    final = tuple(result)
# astichi-provenance: eNq9V89v3EQUXrLrzf7IpiphqVqEVCANQaUBVJVWQgKFFC4LpiqHXqiM157dcdfxWJ7ZJntAQkJAD3NBDP8HB/4Ijtw5gDgjlRNceWOP1561d+MNEpGixDPvvXnvzfe+9+ZL44dbF2vxD6/blAne/Ji4Ux+J74VpfiPuiy/EPm8MiTsTD8U+rvHGB6dhJHe/VpvGY9ufIiG3jmzfjxXNb1PN0TRw4j3TPtaNbniu4Ftwpudgz8IEzuR1h53G0h8R2wXp16Qov2ilUjRyrJEnJffGxHfl9xsuok7khYxE1tALXMtzUcC8kYeig3Am6JA3fS9AARGDDd5xiG+R0YgiJgY13kEgn+1uy8+8RBdfxS9Nh7xhR2MK8eP+3H18mV+x5n5FhDDLuueFSFqzLIFfwC/GzksLdIhfHmzgVwY1vAt/r6V2bd6aoNkJidzYeKnMktUa734ImWUeCe6iEWRq30x+WJr4QOYbX8d7INsG/6fHkBZaItkNCSWBP0tj3HsIIHhsR/AtTN6ZnOQ2eXdyYrloZE99Fn8bk5NErpVbBf+aEiztFCO4hy9koMA7eh7nGJggFJZmblflIIt/b/EymhTbEXKrqdv4QOW7aHlZvpuHlHrjQIf3JoPoEStioxkhCtmQ7tS48SmAE6VwLkVEM3WsF6Pfg0rUChAlmS2HVVt3lm+xWYgAyMfyyoW5JKRqt4OvFM+sK2t1sLa17EIMB/k+FeXaPaX9rH4fecM78/soW31rAcX4Fn81K0eHBCzyhpZ1P67L2BPLetOyjuA/QDi+vaj+TgJ8/K6J34M/h/B7ZOK762IZ36tU+IVs4QfVCGOO26o88VnO1c/LDh1XxGTriASU2YGGS9wbdHhjAqw7R9kCFjH9b/Dj2+mdotOQREysRuP2GvmVeheUXn85Dp8vxaFaRXzbRQ6JbNl9fFm1oF8lGi+g6MxodpZF81UlvSSaGt9UTUZjlLqkbV6PoHnE99s+ZLJkpgxpDAd7f2hfWjittONVCwT6KBwieEOWZcXYn8JUERdtJemFVZmD8tTwzQixaRRQAC41eTdmzBCa3rFqxWXWz8+YDWWtsYox20BbFNp0VMaaDcWajQx8KVrzxi/NE1G2WsKaN0tYM5tj5h4l7Km+/m8Grcf3kLTpO2tVeEEvq/CiSf3S75x56XphVBlwQptScb5+itHqTqrV/K+Z4m+8Q6Cok9lYlvqPOfZ+gn8ylZ2rys6uloy+vrpYTdfmRdq0wxAF7hnBvZ4LDsai973gk3DhveCjEavG3TeU0ZuKXDZIKK3WD11XH7W4EXljDFbzoQ+MLPa3laXbWuw39NWy3rASOQj/vLIZ4F9W88SlJUh41HqmVqukWgQD/r1A6MvpHf9ZzcGn+K+KgskUkVBIJY2F1QSBpZH+LXkc/1MkRH45ez06BFhevjIs+TqiEOSD70SFSYkbIy+w4ya0MC8Z6igDjjKyeWkFGRhsGvplDVOaailTvTVYQOptK73ndKzmTfbzA1ne7f754VpptL2+xmhbwOpZeKw8CdvLlvPA0QQePYE6yyEEqXcVPALhNZe8cw/+BXpdvak=
