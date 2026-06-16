from marshmallow import decorators


def test_set_hook_marks_function_with_multiple_hook_configurations():
    # Arrange
    def processor(self, data, **kwargs):
        return data

    # Act
    decorated = decorators.pre_load(processor)
    decorated = decorators.post_load(pass_original=True)(decorated)

    # Assert
    assert decorated is processor
    assert decorated.__marshmallow_hook__[decorators.PRE_LOAD] == [
        (False, {}),
    ]
    assert decorated.__marshmallow_hook__[decorators.POST_LOAD] == [
        (False, {"pass_original": True}),
    ]


def test_validates_and_validates_schema_store_expected_hook_kwargs():
    # Arrange
    def validator(self, data, **kwargs):
        return data

    # Act
    field_validator = decorators.validates("name", "email")(validator)
    schema_validator = decorators.validates_schema(
        pass_collection=True,
        pass_original=True,
        skip_on_field_errors=False,
    )(validator)

    # Assert
    assert field_validator.__marshmallow_hook__[decorators.VALIDATES] == [
        (False, {"field_names": ("name", "email")}),
    ]
    assert schema_validator.__marshmallow_hook__[decorators.VALIDATES_SCHEMA] == [
        (
            True,
            {"pass_original": True, "skip_on_field_errors": False},
        ),
    ]


def test_dump_decorators_record_collection_and_original_flags():
    # Arrange
    def processor(self, data, **kwargs):
        return data

    # Act
    pre = decorators.pre_dump(pass_collection=True)(processor)
    post = decorators.post_dump(pass_collection=True, pass_original=True)(processor)

    # Assert
    assert pre.__marshmallow_hook__[decorators.PRE_DUMP] == [(True, {})]
    assert post.__marshmallow_hook__[decorators.POST_DUMP] == [
        (True, {"pass_original": True})
    ]
