astichi_hole(__astichi_root__Root__)

@astichi_insert(__astichi_root__Root__, ref=Root)
def __astichi_root__Root__():
    result = []
    astichi_hole(body)

    @astichi_insert(body, ref=('Root', 'Step[0]'))
    def __astichi_contrib__Root__body__0__Step_0_():
        astichi_pass(result, outer_bind=True).append('step-0')

    @astichi_insert(body, order=1, ref=('Root', 'Step[1]'))
    def __astichi_contrib__Root__body__1__Step_1_():
        astichi_pass(result, outer_bind=True).append('step-1')
        astichi_hole(extra)

        @astichi_insert(extra, ref=('Root', 'Step[1]', 'Helper'))
        def __astichi_contrib__Step_1___extra__0__Helper():
            astichi_pass(result, outer_bind=True).append('step-1-extra')

    @astichi_insert(body, order=2, ref=('Root', 'Step[2]'))
    def __astichi_contrib__Root__body__2__Step_2_():
        astichi_pass(result, outer_bind=True).append('step-2')
    final = tuple(result)
# astichi-provenance: eNrtWM1vG0UUd+OPfDgOatwU8SUV2kau2oQ4UsuhFShKQZVcVqLhVkWjtXec2Xi9u9odN/EBiQulEnNAYjhxAHEArhz5BxDH3uDP4c161t6xZxc3dmkPtZSsdua9N29+7/fem50vi9+/fjEX/VjeDClnpU89q+dg/h03jMf8Af+C11ih6Vl9fshrJMcKH5/6gZj9Sk4WH5lOD3MxtW86TqRofB1rtntuK5ozzK5qdMG2OFuFNe0WsRHxYE2Wb9HTSPq+Z1ogfU2IsvMolgqDFmrbQvLykedY4v1927XwKbaQ7YbUdFsYtc2u7fS3/T4Pm6zk2C52Pd5YYCstz0Feux1iyhs5toJdC41m18RrUqJMLpF3e01WMIOjEDZPNoa+kzfYRTR0KvA8itCD6D8nb5F3Iq+Fdtgk7zUWyOVGjlyB59XYpsmWOrh/4gVWZFgrkzKaY+VPAFJqe+5d3AaIasbgR2PEXQE0uU42QXYZfO91sUtDjWTZ90LPdfrx/jYPIfqPzADeucFWOieJSVbunCALt82eQ6P3YudkILeUGAX/SgOWlPbC0D5yVTIsUlDBdBLMUoBDMCHAy7HiAfUCHAdfC2NJwkgqEVds4K1CVzxwRx+LZRVRtkr7PobIdwVO3EjBfTnmO6z52mhPpKrshLw5uWZeWsuDtVVpbXMMAVLS61Wk3vl4w9sRXZIm14d00Y3Wx4JObrJrI+a2PJcGdjMmr8hyhHYQOqDYhydQgnwwbuD2gCnkQ4N8BI89+Ns3yN04+BlAAR33qFivR7FCjExIRyXCN8PwP/IrFd/P9HoVqVdN4ptjizI7FVblBd/ZigfeB6gJVYdH9Fva96LCo1CQVJ6wQkfIxHy6JFe6omT3hjpqjm3n6rAEAW6QnKbvY7FuJgY3Ehj8nPCIlUII69YOJ7/ETm1JlZsqvZLWbmmr0a24jq1ZuOUFJmQslFJIQ9DPCOVaHEqo1TigPDtZ1p8xWcb0Brv5YaT4I8sHUDKjqBU/7/lqkyMPReVSACuItJBw6RxThBdF0jzcOUyXx9Ntd2x0wArd/thigGkvcEMgGTJYOapjPtTvruwqcyoIdVkQ6mcqCLWMivB4yhpAvv0f0j7JFPIT+JMM75NR0sySyeRX8ttM2VufY/Y+557GiviUBibP7mzr6Z2tqk2IajqRb2iILJmLUORM1N3uYcfHwZyb2ysqT0/l1QGVtyQ/Jgh9O53Qd7SEvhMr/J7Zf8gf2UyupmB//Pa5XG4qVQ38fwL8f2V0GfJ0smFU0xtMXddgtPKlmOdp4ng6NMZGJ/vRcO9/iz5E/klLZDxjeOZxHqipB4IiHPIERGqGNM6l93z96MwR1x0pjn1Bu3mfJnAaOmnRm+HksCvr7y56VW1f8MFhd57H/pcukY+/EakylsULL0UWy7q9+xw+DM6cyvcSobs/cWxr267piGPbgepTQVoqgKXi6AYm43uvSKOvrMntCVNL0lTlGXJQ6K1JvQsqe5MmN6RJZIy5vXH2TqS7FJpw+fp013/6U4Ji6el0HqTYTxlO8kIjgOVdGFzcwQ3c4EJv+1/ZelEA
