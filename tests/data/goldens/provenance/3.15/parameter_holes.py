astichi_hole(__astichi_root__Root__)

@astichi_insert(__astichi_root__Root__, ref=Root)
def __astichi_root__Root__():

    def run(params__astichi_param_hole__):
        astichi_hole(body)

        @astichi_insert(body, ref=Root.BodyUsesParam)
        def __astichi_contrib__Root__body__0__BodyUsesParam():
            value = astichi_pass(session, outer_bind=True)

        @astichi_insert(body, order=1, ref=Root.BodyLocalCollision)
        def __astichi_contrib__Root__body__1__BodyLocalCollision():
            session = 'local'
            local_session = session
        return session

    @astichi_insert(params, kind='params', ref=Params)
    def __astichi_param_contrib__Root__params__0__Params(session, limit: astichi_insert(limit_type, int)=5, *items, debug=False, **options):
        pass

    async def async_run(async_params__astichi_param_hole__):
        return token

    @astichi_insert(async_params, kind='params', ref=AsyncParams)
    def __astichi_param_contrib__Root__async_params__0__AsyncParams(token):
        pass

    def foo(p1__astichi_param_hole__, user_param, p2__astichi_param_hole__):
        user_code(user_param)
        return (before, user_param, after)

    @astichi_insert(p1, kind='params', ref=P1)
    def __astichi_param_contrib__Root__p1__0__P1(before):
        pass

    @astichi_insert(p2, kind='params', ref=P2)
    def __astichi_param_contrib__Root__p2__0__P2(after):
        pass

    def keyword_only(kw_params__astichi_param_hole__, *, existing=False):
        return (existing, inserted)

    @astichi_insert(kw_params, kind='params', ref=KeywordOnlyParams)
    def __astichi_param_contrib__Root__kw_params__0__KeywordOnlyParams(*, inserted=True):
        pass

    def optional_annotation(optional_params__astichi_param_hole__):
        return timeout

    @astichi_insert(optional_params, kind='params', ref=OptionalAnnotationParams)
    def __astichi_param_contrib__Root__optional_params__0__OptionalAnnotationParams(timeout: astichi_hole(timeout_type)=10):
        pass
# astichi-provenance: eNrNWs9vG0UUdv0ztuM0bpqQ0KZpmzS4AtImokWoIiik9OLihkLVXqrV2h5n1nF2rd110xwq0QO0SHNjERckJCTKkRM3xK0SB/hDOPA/8GZ3dj27O7teG1VqpETx7Lw3b773vW9+rL/MfffPWsr+IRnZMC2S/1RrD3rI+tZqNL627lpPrBrJNrX2sfXQquEUyX7yuK/Tp1+xh7lHcm+ALPpoV+71bMPGM9eyM1Bb9rOGfOh3mlbaFpmGMZUWViSswZgk0zIf271va3Ibel+mXUlVcnsZekvqKLTnmX2t16afr/RlHVybSLd9GBv9Y8toknxPUZGqWfU0KbW0nqR1OgYyrXqKlJDaltynWTJDP/I9TuHz+MKgSbKyvm/ApPG8FzNeIguSF4yuaaYk3bX/WvgMXrajpdZGE1+sp/FqPYXX6ll8yfUpk6kDdHyk6W3bsbBPRGuKlG8BlKaiqTdRB6CpNZwf00VapQDjt/E69C1C7INDpJqGoGe5rxma2jt257f+ELL+CFDU960GKR0ccQ9J+eBIaqOOPOiZ9ufcwZHTb4prhfjylB2bgaHwNZLRByoMgd8PPrrhjIwp78ChjzV2CzlrZ9YYAm5/trMMgJOSrKqaKVNEIJxp87iPII+HdNZWg6E4BSimAcU1hj/ebuCPYNAd+N1t4JsPLQavHX7R5TSu4JPDcPCcjwL4zXCuMzBWFsbKwFizzOV6gDo4L7arMrt5N8YNmxq8ywWPGqJWAepXhqC1NNXUlaZLVFrJknRVkj6Gf+4ZyNijoMZmKISZgxdkLr9jGMq+6k9ewYTsITNUOgDqGbDJfW5qOnJrO1QtNFs5F4m4NAyloy8bRkT9ufk/HZETUgAEDMogsf08sz/L5yZFCqyKeT3D90hJG1AZaipq24LYU2RqV1MNUwZC8h0rz0n2gPZxWXqZjfKuTwHO+VvlwJQ2WOcHjQB6G67WzLRRS9NlgBvkDqQdQo+Bc8aFU1ENpJtWPMkXxiR5wM4B8gcevIwOsmajVtwxKWMBSx+x4Jkv4CwldLIwQcvBpUUqAdInmmKg1cmEaE6koCNzoKsGJPZBg5RtRXI0zIosaUHxvjeieDed4r2tteTertaD3NoEHr+Ca/gJB+/TYCq/B3yeRVdpYVilP3HkJrkeDczCL1xilphBNYqx7oO4aEjFditx9fosnLsUQ7cyjC00JUHKZ5nZG3yEvD/2AOFfYosI//rqq6bmL5scyBDSrUAS6icc+JMvIrxT/Du4+yOy8vDLZLP8k5wS8XSyokNRkPxFiw3/HVlgsErdtcuS27MmoEUWXJVDO7MsG4BrdTjBRyHavgnK/GpwYxModnf3A/32HBGJKfEa/ozL1z2Y0f3GkMYuJmUWja8vFKxyqICS3h+T2TxEq0Nm1/x1W7K9S1QMrWQ+fOYZRTVjNtdUPjJuIpyNk8iljQSfvFXXZjsIhmIiCrULXw6McmCUA6MS80a1NGDVRs3B/tAqz4bKg1XRZSqVX75Iv3FqNM8kkvY96fbdDQxQ0Pp0o8sFVgCzPJgVhnJn72d9MpBzhqAzX2czf8sdwtv40vPWHt1DsT1ZLeLwMoH4iUohtAfLszUy2REqrIH4RXAJ8jy+aIx1yAqJoD/OvTHiFLeiqEmN0o8Umd0xjtVW7BkQRKUo017SqEOXn1wXHaPY45aP2qcZXa8nOFZ1V06kUhHCS3KmdoBEa0KBFXGBO1A5rVl/qxyS3zyDjzcVyO+NEfLrxwRE2MZ/tBL7se3+DLP3sKOZXWKqdS4Jdvtg7dWkYGKT1KQIn1BNTvPTtxI5SVKZ3acUDk/2UqEMi1rjq7Lsy0ui2QpbUdSsJuBWpqNpY6zWZLG/OarsiuzoV4SRzwuX8dIAzm2Otd/sIjN7R2i22N9KMvYGc3LLWzj//00KKdoht7S2aGtQYsVe4ha4IE+7/1I+CU1nmOmi/1qF97rk8UHQGtQtuLn4YtAPXowi5wIssOfJN1GHXnKEIyszXStzx54EE6Jmc8xsWbRNyskdkx4DhJYrzHLNzV1sWGseKmWGis82KLdFVhK8qaAkaqN2u5vOTndzDG1dSAe0dY5p69LY2iqYxSTaKgIjpK3p/qaVyHRMRRUNLm6NV9T0XsL4xK0oajKvgjVbDmu2xmDNhSjWLL7mrNl6zVmz9bqwZppdz0r0RcYY++AVeNeRbBNcYff2FQjkaoA2fp9T6DHcvSrqvt/4GjP+cMThkPbdZn13vcNh/Ba7WwGGe666VfgUXKG6P6ZFy8wMWwZmYLQ50TIz5VwOo7YlNp5nxsuRKw0/xLJHiBm20nCt4Y19hWWfNxVkf3uEZnBJBumoO1S5A0xJsLcXpbj7W1BQFoJb/GBynw8Ppius72pkcn2KI8BgEsURQRlSnKKHlJXIw5jCI4pB3BovPFVBChNNWNiKouY2ARPnnEsbuLXmXlUml6NLnnkyUZqFqBYhqlleVyY9mRdM5RDB+ywBllVWwlXfbUeVlXA1eGPEAzfLgKvGX43WR5RwCBgo5DusbceDeuyzejFDC3nMV7+0iM+yIq5FHqcZmlHXoPxbwGv+Awvv/3rwDcqc/4Eo3b77wNJQeD5gpjdC94F+xRGkbBLFEWU+BNPJQGKtRH7G1B1RJOLWeN1ZjGZcotkLW1HUFEdUEXpFl7PwfZLEt7LxeIneGiW+N5UnvDdF7Hsh8CUFOI87X1XZ+A/XYUvH
