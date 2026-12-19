from django.conf import settings
from django.utils.text import format_lazy
from django.utils.translation import gettext_lazy as _
from django.utils.translation import pgettext_lazy
from rest_framework import serializers
from rest_framework.exceptions import ValidationError

from phonenumber_field.phonenumber import (
    PhoneNumber,
    example_phone_number,
    to_python,
    validate_region,
)

# The ``invalid`` message is built per instance, because it contains an example
# number for the field's region. This default is kept so that a subclass
# overriding ``default_error_messages`` still gets its own message.
_INVALID_MESSAGE = _("Enter a valid phone number.")


class PhoneNumberField(serializers.CharField):
    default_error_messages = {"invalid": _INVALID_MESSAGE}

    def __init__(self, *args, region=None, **kwargs):
        """
        :keyword str region: 2-letter country code as defined in ISO 3166-1.
            When not supplied, defaults to :setting:`PHONENUMBER_DEFAULT_REGION`
        """
        super().__init__(*args, **kwargs)
        validate_region(region)
        self.region = region or getattr(settings, "PHONENUMBER_DEFAULT_REGION", None)

        if self.error_messages["invalid"] is _INVALID_MESSAGE:
            example = example_phone_number(self.region)
            if self.region:
                self.error_messages["invalid"] = format_lazy(
                    pgettext_lazy(
                        "Incorrect phone number, with a national and an "
                        "international example number.",
                        "Incorrect phone number. Expected a national number such "
                        "as {national_example}, or an international number such as "
                        "{international_example}.",
                    ),
                    national_example=example.as_national,
                    international_example=example.as_e164,
                )
            else:
                self.error_messages["invalid"] = format_lazy(
                    pgettext_lazy(
                        "Incorrect phone number, with an international example number.",
                        "Incorrect phone number. Expected an international number "
                        "such as {example_number}.",
                    ),
                    example_number=example.as_e164,
                )

    def to_internal_value(self, data):
        if isinstance(data, PhoneNumber):
            phone_number = data
        else:
            str_value = super().to_internal_value(data)
            phone_number = to_python(str_value, region=self.region)

        if phone_number and not phone_number.is_valid():
            raise ValidationError(self.error_messages["invalid"])
        return phone_number
