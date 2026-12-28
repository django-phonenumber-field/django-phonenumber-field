import phonenumbers
from django.utils.translation import gettext as _
from pydantic_core import (
    PydanticCustomError,
    PydanticSerializationUnexpectedValue,
    core_schema,
)

from phonenumber_field.phonenumber import PhoneNumber, to_python, validate_region


class PhoneNumberField:
    """
    Annotation to use :class:`~phonenumber_field.phonenumber.PhoneNumber` as the
    type of a Pydantic field.
    """

    def __init__(self, *, region=None):
        """
        :keyword str region: 2-letter country code as defined in ISO 3166-1.
            When not supplied, defaults to :setting:`PHONENUMBER_DEFAULT_REGION`
        """
        validate_region(region)
        self.region = region

    def __get_pydantic_core_schema__(self, source_type, handler):
        schema = core_schema.no_info_plain_validator_function(
            self._validate,
            serialization=core_schema.plain_serializer_function_ser_schema(
                self._serialize, when_used="json-unless-none"
            ),
        )
        if source_type is PhoneNumber:
            return schema
        if source_type == PhoneNumber | None:
            return core_schema.nullable_schema(schema)
        raise TypeError(
            f"{type(self).__name__} can only annotate PhoneNumber or "
            f"PhoneNumber | None, not {source_type!r}."
        )

    def __get_pydantic_json_schema__(self, schema, handler):
        json_schema = {"type": "string", "format": "phone"}
        if schema["type"] == "nullable":
            return {"anyOf": [json_schema, {"type": "null"}]}
        return json_schema

    def _validate(self, value):
        if isinstance(value, (str, phonenumbers.PhoneNumber)):
            phone_number = to_python(value, region=self.region)
            if isinstance(phone_number, PhoneNumber) and phone_number.is_valid():
                return phone_number
        raise PydanticCustomError(
            "phone_number", _("The phone number entered is not valid.")
        )

    @staticmethod
    def _serialize(value):
        if isinstance(value, PhoneNumber):
            return str(value)
        # Let Pydantic try the other types of a union.
        raise PydanticSerializationUnexpectedValue
