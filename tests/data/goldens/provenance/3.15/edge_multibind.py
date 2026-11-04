astichi_hole(__astichi_root__Root__)

@astichi_insert(__astichi_root__Root__, ref=Root)
def __astichi_root__Root__():

    def collect(**kwds):
        return kwds

    def run(params__astichi_param_hole__):
        values = []
        astichi_hole(body)

        @astichi_insert(body, ref=Root.Body)
        def __astichi_contrib__Root__body__0__Body():
            astichi_keep(pinned)
            astichi_pass(values, outer_bind=True).append(astichi_pass(first, bound=True))
            pinned = astichi_pass(first, bound=True)

        @astichi_insert(body, order=1, ref=Root.Body)
        def __astichi_contrib__Root__body__1__Body():
            astichi_pass(values, outer_bind=True).append(astichi_pass(second, bound=True))
            pinned = astichi_pass(second, bound=True)
        call_result = collect(**astichi_hole(kwargs), **astichi_insert(kwargs, astichi_funcargs(a=10)), **astichi_insert(kwargs, astichi_funcargs(b=20)))
        return (first, second, values, call_result, pinned)

    @astichi_insert(params, kind='params', ref=Params)
    def __astichi_param_contrib__Root__params__0__Params(first=1):
        pass

    @astichi_insert(params, kind='params', order=1, ref=Params)
    def __astichi_param_contrib__Root__params__1__Params(second=1):
        pass
    result = run()
# astichi-provenance: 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
