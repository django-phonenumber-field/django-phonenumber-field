import phonenumbers
from django.conf import settings
from django.utils.text import format_lazy
from django.utils.translation import pgettext_lazy
from rest_framework import serializers
from rest_framework.exceptions import ValidationError

from phonenumber_field.phonenumber import PhoneNumber, to_python, validate_region


class PhoneNumberField(serializers.CharField):
    def __init__(self, *args, region=None, **kwargs):
        """
        :keyword str region: 2-letter country code as defined in ISO 3166-1.
            When not supplied, defaults to :setting:`PHONENUMBER_DEFAULT_REGION`
        """
        super().__init__(*args, **kwargs)
        validate_region(region)
        self.region = region or getattr(settings, "PHONENUMBER_DEFAULT_REGION", None)
        if "invalid" not in (kwargs.get("error_messages") or {}):
            self.error_messages["invalid"] = self.invalid_message()

    def invalid_message(self):
        """
        Build the ``invalid`` error message, with an example phone number.

        Mirrors :class:`phonenumber_field.formfields.PhoneNumberField`: the
        example number is a national number when a region is set, and an
        international number otherwise.

        Override to customize the message, or pass
        ``error_messages={"invalid": ...}`` to leave it untouched.
        """
        if self.region:
            example_number = to_python(
                phonenumbers.example_number(self.region)
            ).as_national
            error_message = pgettext_lazy(
                "{example_number} is a national phone number.",
                "Enter a valid phone number (e.g. {example_number}) "
                "or a number with an international call prefix.",
            )
        else:
            example_number = "+12125552368"  # Ghostbusters
            error_message = pgettext_lazy(
                "{example_number} is an international phone number.",
                "Enter a valid phone number (e.g. {example_number}).",
            )
        return format_lazy(error_message, example_number=example_number)

    def to_internal_value(self, data):
        if isinstance(data, PhoneNumber):
            phone_number = data
        else:
            str_value = super().to_internal_value(data)
            phone_number = to_python(str_value, region=self.region)

        if phone_number and not phone_number.is_valid():
            raise ValidationError(self.error_messages["invalid"])
        return phone_number
