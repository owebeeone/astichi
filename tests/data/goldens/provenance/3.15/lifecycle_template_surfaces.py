astichi_hole(__astichi_root__Root__)

@astichi_insert(__astichi_root__Root__, ref=Root)
def __astichi_root__Root__():
    astichi_pyimport(module=types, names=(SimpleNamespace,))
    astichi_comment('lifecycle template module')

    class ExampleState:
        __slots__ = (*astichi_insert(state_slots, '_count_current'), *astichi_insert(state_slots, '_label_value'))

        def __init__(self, state_params__astichi_param_hole__):
            astichi_hole(state_init_body)

            @astichi_insert(state_init_body, ref=Root.StateInitBody)
            def __astichi_contrib__Root__state_init_body__0__StateInitBody():
                astichi_comment('state field initialization')
                astichi_import(self)
                self.astichi_ref('_count_current')._ = astichi_pass(count, outer_bind=True)
                self.astichi_ref('_label_value')._ = astichi_pass(label, outer_bind=True)

        @astichi_insert(state_params, kind='params', ref=StateParams)
        def __astichi_param_contrib__Root__state_params__0__StateParams(*, count: astichi_ref('int')=0, label: astichi_ref('str')='x'):
            pass

    class Example(*astichi_insert(class_bases, object)):
        __slots__ = ('_state',)

        def __init__(self, facade_params__astichi_param_hole__):
            self._state = ExampleState(astichi_hole(state_ctor_args), astichi_insert(state_ctor_args, astichi_funcargs(count=astichi_pass(count, outer_bind=True), label=astichi_pass(label, outer_bind=True))))

        @astichi_insert(facade_params, kind='params', ref=FacadeParams)
        def __astichi_param_contrib__Root__facade_params__0__FacadeParams(*, count: astichi_ref('int')=0, label: astichi_ref('str')='x'):
            pass
        astichi_hole(properties)

        @astichi_insert(properties, ref=Root.CountProperty)
        def __astichi_contrib__Root__properties__0__CountProperty():
            astichi_comment('count property template')

            @property
            def count(self):
                return self._state.astichi_ref('_count_current')

            @count.setter
            def count(self, value):
                self._state.astichi_ref('_count_current')._ = value

        @astichi_insert(properties, order=1, ref=Root.LabelProperty)
        def __astichi_contrib__Root__properties__1__LabelProperty():
            astichi_comment('label property template')

            @property
            def label(self):
                return self._state.astichi_ref('_label_value')
    result = Example(count=1, label='alpha')
    result.count = 2
    summary = SimpleNamespace(count=result.count, label=result.label, class_name=type(result).__name__)
# astichi-provenance: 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
