astichi_hole(__astichi_root__Root__)

@astichi_insert(__astichi_root__Root__, ref=Root)
def __astichi_root__Root__():
    from types import SimpleNamespace

    def consume(class_name):
        return class_name

    def generate(function):

        def wrapper(wrapper_params__astichi_param_hole__):
            return function(astichi_hole(function_params), astichi_insert(function_params, astichi_funcargs(class_name=astichi_ref('cls_ctx').astichi_ref('class_name'))))

        @astichi_insert(wrapper_params, kind='params', ref=Param)
        def __astichi_param_contrib__Root__wrapper_params__0__Param(cls_ctx):
            pass
        return wrapper
    result = generate(consume)(SimpleNamespace(class_name='Counter'))
# astichi-provenance: eNqVV1tvG0UUdhrfYjtxmqiFtqpEaRrcRgpFkPYBiRKltEKBVZWKN6LV2B57NlnvrHbGSc1FggdAQvMEy3/hmT/R38ALD+QPcGY8u5m94lpK7J3LOd855zvfzP5Q+4N2K+ojlhHjoah/SYdTF4e/h5b1c3gUfh/2RLVPh7PwOOyRiqh+9soP5OxPerJ2htwpDuXUAXJdtdH6Jdo5mnoDNWehSdLoFWcYig74dAbEsQkFn2J5wF+p1V9QNITV9+VScdWOVrFgYI8cufL2mLpD+fx+gEe2jwI0scls7GAP7/qzkPVF3XU87NHwcEm0BtS16WjEMA8PK6KFvaF9ObsmH80Vd8g75M60L6ooGDMIm1yLUZMb4rodwwko5bZ9pP6H5Ba5rfDK3axP3j1cIncPK2QLvu9FNpFonuLZOQ2GynDumoLRimg/g2Ryh3pP8QiS07PmHx7l2pMpJjtkG9auAPbpBHuc5axs+5RRz51F8W0fQ93PIIfBOLRE6/TcmBTt03N7iEdo6nL1XDs9n69rGqOArz7nR+vziU8D/iygk8hz5LY+mVNL1PjMxwy+JWKFoCJqyHUQMxlC9kT3pTPxXSy5w3w0gK11xFSYls7SRjq/NRefYVeWueEw20XfzOB3QUo/SCUGPDYG1GNTmcdt8jg9/fE8V0T2CqQgwXQ1AkxzEWO2gihayPMoR7JikK6ODBp4NpFVUfirAKkDkKoA6brGTz6xyBNwsQ9/BxZ5ehxqrHXlt36E+TTwjP4jqwl6EpLlYQ38tMFPDfxcizkmR6vJUSTWhnhAA8RpAA0CcgD1bgTKJQPIJ5ZoqyhUv2kGV3ViTes5iW2OoTXBcnlmB5cZJWPRHGnCh8SR3sFbE7ytgremgbosZ73cIp8HyPdx8AZQtvQWHfqlBmjpAfmSGhDBXAGY6wBzBWB+tEhpfaOeXcPzZrK6v2ar2wJXXXDVAldvaYvbMvASMzfzzbytzWxdmklqXzcqSMSAfDv3tJ048l3FFNPFnnZRDFKsRSl2PIYDHpZj3jNDTwT752IbS5CsR0hk+EoXy8V+3cjfrurbhlb9hL6NoVnT1Qbl3uc8cPpTjhMCU8oL0Y6PJDgasuCWAVwTwC0DuE0DXEU0D0DvOAJFMpGtgg66zJansaieOt5Q6ZVp5b1kaXOm4PiEQELydzmcDw04/xgIIDcXaafPi50+j3Xtita1xIbL+kixXZoP42JemlNRcz2KXbS0Y2MUkRls+Fa1/3dq64rGYW7N0aLHaSmBA0jWP7pXpHXnoW2/kD8X1y7ybyxLMgmbmqS7i5041RdwoEVXsV5+XPPgS/TmrywH8tKT0Zu1ZPThQmYUPXrktdloF0Aok12iHlm8sArA5I+aVsWy6rbkASxqujwLRZw7iovi+j96+UWXgt+yaDr6UtCB/Rsxmo62aoziDLObupXMrXA12WfMGXvJW1GDg1xinr1F1wPM4O4o0wR3v5dw4cARyWKIXe2nC37qUQ7SMljCuh+zUUuTK9rk1QLWka/z923ofTeSKmSavGmYLAH2Vb6DW9rKg9Tx8Tp9ZCSY3DigU4/Ly4yisjT0SBt6EtdVju4kR1HK66fFYe1rOydWqir7JkXerP/z7uOZSuws9lKVydLJw6VKJd2YVSmoi72mFfkpGDabI2cB1nd/6A6g+fx1afc/MeBCrw==
