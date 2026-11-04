astichi_hole(__astichi_root__Root__)

@astichi_insert(__astichi_root__Root__, ref=Root)
def __astichi_root__Root__():
    astichi_hole(body)

    @astichi_insert(body, ref=Root.ClassA)
    def __astichi_contrib__Root__body__0__ClassA():
        astichi_keep(A)

        class A:
            astichi_hole(body)

            @astichi_insert(body, ref=Root.ClassA.InitA)
            def __astichi_contrib__ClassA__body__0__InitA():
                astichi_keep(self)

                def __init__(self, params__astichi_param_hole__):
                    astichi_hole(body)

                    @astichi_insert(body, ref=Root.ClassA.InitA.BodyACount)
                    def __astichi_contrib__InitA__body__0__BodyACount():
                        astichi_import(self)
                        self.astichi_ref('count')._ = astichi_pass(count, bound=True)

                    @astichi_insert(body, order=1, ref=Root.ClassA.InitA.BodyALabel)
                    def __astichi_contrib__InitA__body__1__BodyALabel():
                        astichi_import(self)
                        self.astichi_ref('label')._ = astichi_pass(label, bound=True)

                @astichi_insert(params, kind='params', ref=ParamACount)
                def __astichi_param_contrib__InitA__params__0__ParamACount(*, count):
                    pass

                @astichi_insert(params, kind='params', order=1, ref=ParamALabel)
                def __astichi_param_contrib__InitA__params__1__ParamALabel(*, label):
                    pass

    @astichi_insert(body, order=1, ref=Root.ClassB)
    def __astichi_contrib__Root__body__1__ClassB():
        astichi_keep(B)

        class B:
            astichi_hole(body)

            @astichi_insert(body, ref=Root.ClassB.InitB)
            def __astichi_contrib__ClassB__body__0__InitB():
                astichi_keep(self)

                def __init__(self, params__astichi_param_hole__):
                    astichi_hole(body)

                    @astichi_insert(body, ref=Root.ClassB.InitB.BodyBCount)
                    def __astichi_contrib__InitB__body__0__BodyBCount():
                        astichi_import(self)
                        self.astichi_ref('count')._ = astichi_pass(count, bound=True)

                    @astichi_insert(body, order=1, ref=Root.ClassB.InitB.BodyBLabel)
                    def __astichi_contrib__InitB__body__1__BodyBLabel():
                        astichi_import(self)
                        self.astichi_ref('label')._ = astichi_pass(label, bound=True)

                @astichi_insert(params, kind='params', ref=ParamBCount)
                def __astichi_param_contrib__InitB__params__0__ParamBCount(*, count):
                    pass

                @astichi_insert(params, kind='params', order=1, ref=ParamBLabel)
                def __astichi_param_contrib__InitB__params__1__ParamBLabel(*, label):
                    pass
# astichi-provenance: eNrtW01z20QYtuOPpvkkpA0U6Exb0ow7GVpyoB1gKGOlMAMunk45cOpoZHudlaJIRpKTZhgGLhQOe2EQw3/IrTduHEoO/AF+CmfeXUm2Pla25FhJ3Nozia3V7mr3eZ9933f3sX8s/f7h3Rx7kYJkWjYpf6W3uiqyf7Pr9Wf2Y/t7u0KKDb11aD+xKzhHip897Rj07k/uzdK+pHaRTW9tS6rKGtZ/9lq2u1qT3atLe8FOZ+SWTRbgmXITyyLW4Zmk0LSestoPdakFtW/RqmRF9GqZRlNsy7Tm+o6utuj1nY5kQNcWMlgfotSRRQ0KzNudQ9tskLIqa0jT7doMmWvqqqi32yay7FqOzCGtJfbvLtFLf43X8TV8vdsgRcnYMWH2+HJv8PgKWRN7ozJ03RLFx+y/jd/GV9mwaWuzgW/UZvC7tRxeh/ebXp8Smd1Fhwe60WIdc+vElObI/OeAqSXr2gPUBowqdedleZDT2dt4E29A3Ysw9u4e0iyTU3O+o5u6ph5689t4AubfBziNHbtO5nYPfDfJ/O6B2EJtqata7Lq0e+DUm/WVwvjKlCYXPXbgRbzcpwNeDWCI3xoM1oI75Y0Q9rjMb7fotltxQca3U2K7FUIIf0AqfTM3dc0y5IZnabomRPF9UdxWJdOsAnz4Xrj9xw6q+H4dfwpvVfjbruMHaYHqL5NdhDpciq3XCmxCN2trMaiRfDVZyz5u0U77uBV8pTkyy0AIELKHId4npYZkIsYx2vUJKULHVHRH8FoKitB2K267y8Gp+rvsT5VXyqHILQ5FHE74SPKFJluZcgTrI9KiaCK1nRUzOHDNiqIMYFBXGY8GjTQF6l8C0YSV4OdkTtI03ZKoDwQHtGAddhBAv0f9nF3nOwP8lw+5F+QdFjXMvuXYtRNBYGB/1/Gx19Gq29EdpyMUNZT7hJeM1u9xaM1Y7GO1AB+q23oXcM/S/S15A5H3OrphDYmxS3HgPee3W3bbrcaHjUvcsHGp5/7KVdOUd7QgWy9YQFfE4iKNxFWLYti1UKBWeOLKbD6XC9weNoWCb9kVeykLPAxidi9DQbwV7m/pZxx157pmWhKY1Zex4UVSajJbk+KurLXYUvP3sRFkXq/Y6Vp5A2ZG8ixDypHS15ZuIC/F4w6p4tkjWWjsgMeNmeSm2+O9GGYo12Fo0aZFd6EUoemynxw5csFN3wL4vIA4B/i0bLyoXGVm7CH3i3KDFvjGU4ZO891GtEQKF7mDPvbD7buByFILNXVDAkAhnYUcHkaYaDFpJuIuJp6DSOqJQu0YXspHATBekALj42KE68MLQqGLZmLJJuCwr+zlasmblNzInbzFnN8rJgI3VNrnQBhNcsFAVtfQTJsGKDLPIp8TyuxYjz+Kb99yfftDqYHUTNOW/86XM1fyAcYpJbgEBkd4OH6nzcijvMn1RDGeOuxlSEll9go4mxTeWVlnT1c24O2Eflm5EzuRod74KJU3DnsX5T5tfqoeWBEYSwbB8WUsHOP0tJWIqy1BkEIGJyLV8gFAEqWJEai/caA+oR9XWknBcVi6k666kqq6675dxzea+0YxJlI6DPHjuvKtQxhuNY9OnNoJt1h3w/uasJP3dj+Qwj+iH5Pn8IFtlJM3+TdLa8HNkkTjQl2K7JPoEd8jmq+5+V+FPzdp5IXFAyqy8y27kTNRc/76Ymsourh6XffWGG9A3NKYNRYc+XzAaolmzy1FcbhnT70tj3qJU4wg9Y5GpJ5SnnGD25mQTlmbSdg0FeGUa9DtGMj2L7d3X6zIhMdxzvaUeHx+4vfIAfZcxtPk+5phgZFc6UtATR32PPQc3JF5YMLPf7VDkTMba/Mkg6TaRFgASmPtJMblPGOQcRNoIo61eGMfsKpYNeUZOKMK3vfMMoqusuWeoQvn8sw8L2R1YP5dWD1RjmnA+OEVk06EkHRyLmnAP4PIRDXBfw4USwKpEQzLnxcNFELwP1OtY8B5mBDSOoTMtY7pedgYz8PY/nTCD8OuTw/DTjuZHmt27WoOQmrNQUitOQiZaA7JDq1G8qquyiBMVYaJ8qpHk+9VpxLD2CSG4WdGk6Yv2IVU1f8opNcXhJdYXxCi+oJwyvrCGR/yZqgsjOugN/40Vpg4VUGIqgrCK6YqfFKcqgphHk9VhTNVFbKKouPbubjn1JMqH1RGX2dDfwpxKtIEnyGJpAl0ImmCnamHrZ6RQTdPrAeNiHHcg0YDzvuuqfNle/iuM3x71/nFz+3/AaFmnjQ=
