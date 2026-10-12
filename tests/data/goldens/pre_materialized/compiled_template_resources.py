astichi_hole(__astichi_root__Root__)

@astichi_insert(__astichi_root__Root__, ref=Root)
def __astichi_root__Root__():
    astichi_keep(__slots__)
    astichi_keep(self)
    astichi_hole(body)

    @astichi_insert(body, ref=Root.ClassPair)
    def __astichi_contrib__Root__body__0__ClassPair():
        astichi_keep(Pair)
        astichi_keep(__slots__)
        astichi_keep(self)

        class Pair:
            __slots__ = ('count', 'label')
            astichi_hole(body)

            @astichi_insert(body, ref=Root.ClassPair.InitPair)
            def __astichi_contrib__ClassPair__body__0__InitPair():
                astichi_keep(__slots__)
                astichi_keep(self)

                def __init__(self, params__astichi_param_hole__):
                    astichi_hole(body)

                    @astichi_insert(body, ref=Root.ClassPair.InitPair.AssignPair0)
                    def __astichi_contrib__InitPair__body__0__AssignPair0():
                        astichi_import(self)
                        astichi_keep(__slots__)
                        astichi_keep(self)
                        self.astichi_ref('count')._ = astichi_pass(count, bound=True)

                    @astichi_insert(body, order=1, ref=Root.ClassPair.InitPair.AssignPair1)
                    def __astichi_contrib__InitPair__body__1__AssignPair1():
                        astichi_import(self)
                        astichi_keep(__slots__)
                        astichi_keep(self)
                        self.astichi_ref('label')._ = astichi_pass(label, bound=True)

                @astichi_insert(params, kind='params', ref=ParamPair0)
                def __astichi_param_contrib__InitPair__params__0__ParamPair0(count):
                    pass

                @astichi_insert(params, kind='params', order=1, ref=ParamPair1)
                def __astichi_param_contrib__InitPair__params__1__ParamPair1(label):
                    pass

    @astichi_insert(body, order=1, ref=Root.ClassTriple)
    def __astichi_contrib__Root__body__1__ClassTriple():
        astichi_keep(Triple)
        astichi_keep(__slots__)
        astichi_keep(self)

        class Triple:
            __slots__ = ('enabled', 'count', 'note')
            astichi_hole(body)

            @astichi_insert(body, ref=Root.ClassTriple.InitTriple)
            def __astichi_contrib__ClassTriple__body__0__InitTriple():
                astichi_keep(__slots__)
                astichi_keep(self)

                def __init__(self, params__astichi_param_hole__):
                    astichi_hole(body)

                    @astichi_insert(body, ref=Root.ClassTriple.InitTriple.AssignTriple0)
                    def __astichi_contrib__InitTriple__body__0__AssignTriple0():
                        astichi_import(self)
                        astichi_keep(__slots__)
                        astichi_keep(self)
                        self.astichi_ref('enabled')._ = astichi_pass(enabled, bound=True)

                    @astichi_insert(body, order=1, ref=Root.ClassTriple.InitTriple.AssignTriple1)
                    def __astichi_contrib__InitTriple__body__1__AssignTriple1():
                        astichi_import(self)
                        astichi_keep(__slots__)
                        astichi_keep(self)
                        self.astichi_ref('count')._ = astichi_pass(count, bound=True)

                    @astichi_insert(body, order=2, ref=Root.ClassTriple.InitTriple.AssignTriple2)
                    def __astichi_contrib__InitTriple__body__2__AssignTriple2():
                        astichi_import(self)
                        astichi_keep(__slots__)
                        astichi_keep(self)
                        self.astichi_ref('note')._ = astichi_pass(note, bound=True)

                @astichi_insert(params, kind='params', ref=ParamTriple0)
                def __astichi_param_contrib__InitTriple__params__0__ParamTriple0(enabled):
                    pass

                @astichi_insert(params, kind='params', order=1, ref=ParamTriple1)
                def __astichi_param_contrib__InitTriple__params__1__ParamTriple1(count):
                    pass

                @astichi_insert(params, kind='params', order=2, ref=ParamTriple2)
                def __astichi_param_contrib__InitTriple__params__2__ParamTriple2(note):
                    pass
# astichi-provenance: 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
