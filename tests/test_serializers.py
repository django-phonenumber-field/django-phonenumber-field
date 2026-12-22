from unittest import mock

from django.test import SimpleTestCase, override_settings
from django.utils.functional import lazy
from rest_framework import renderers, serializers

from phonenumber_field.phonenumber import PhoneNumber
from phonenumber_field.serializerfields import PhoneNumberField

from .models import OptionalPhoneNumber


class PhoneNumberSerializerTest(SimpleTestCase):
    def test_blank_field(self):
        class PhoneNumberSerializer(serializers.ModelSerializer):
            class Meta:
                model = OptionalPhoneNumber
                fields = ["phone_number"]

        for data in [{}, {"phone": ""}]:
            with self.subTest(data):
                s = PhoneNumberSerializer(data=data)
                self.assertIs(s.is_valid(), True)
                self.assertEqual(s.data, {})

    def test_int(self):
        class PhoneNumberSerializer(serializers.Serializer):
            phone = PhoneNumberField()

        s = PhoneNumberSerializer(data={"phone": 1})
        self.assertIs(s.is_valid(), False)

    def test_empty_required(self):
        class PhoneNumberSerializer(serializers.Serializer):
            phone = PhoneNumberField()

        serializer = PhoneNumberSerializer(data={"phone": ""})
        self.assertIs(serializer.is_valid(), False)
        self.assertEqual(serializer.validated_data, {})

    def test_empty_optional(self):
        class PhoneNumberSerializer(serializers.Serializer):
            phone = PhoneNumberField(allow_blank=True)

        serializer = PhoneNumberSerializer(data={"phone": ""})
        self.assertIs(serializer.is_valid(), True)
        self.assertEqual(serializer.validated_data, {"phone": ""})

    def test_e164_phone_number(self):
        class PhoneNumberSerializer(serializers.Serializer):
            phone = PhoneNumberField()

        serializer = PhoneNumberSerializer(data={"phone": "+33612345678"})
        self.assertIs(serializer.is_valid(), True)
        self.assertEqual(serializer.validated_data, {"phone": "+33612345678"})
        self.assertIsInstance(serializer.validated_data["phone"], PhoneNumber)

    def test_region(self):
        class PhoneNumberSerializer(serializers.Serializer):
            phone = PhoneNumberField(region="FR")

        serializer = PhoneNumberSerializer(data={"phone": "0612345678"})
        self.assertIs(serializer.is_valid(), True)
        self.assertEqual(serializer.validated_data, {"phone": "+33612345678"})
        self.assertIsInstance(serializer.validated_data["phone"], PhoneNumber)

    def test_region_invalid(self):
        class PhoneNumberSerializer(serializers.Serializer):
            phone = PhoneNumberField(region="GB")

        serializer = PhoneNumberSerializer(data={"phone": "0612345678"})
        self.assertIs(serializer.is_valid(), False)
        self.assertEqual(serializer.validated_data, {})
        self.assertEqual(
            serializer.errors,
            {
                "phone": [
                    "Incorrect phone number. Expected a national number such as "
                    "0121 234 5678, or an international number such as "
                    "+441212345678."
                ]
            },
        )

    def test_error_message_without_region(self):
        class PhoneNumberSerializer(serializers.Serializer):
            phone = PhoneNumberField()

        serializer = PhoneNumberSerializer(data={"phone": "invalid"})
        self.assertIs(serializer.is_valid(), False)
        self.assertEqual(
            serializer.errors,
            {
                "phone": [
                    "Incorrect phone number. Expected an international number "
                    "such as +12125552368."
                ]
            },
        )

    def test_error_message_uses_region(self):
        class PhoneNumberSerializer(serializers.Serializer):
            phone = PhoneNumberField(region="FR")

        serializer = PhoneNumberSerializer(data={"phone": "invalid"})
        self.assertIs(serializer.is_valid(), False)
        self.assertEqual(
            serializer.errors,
            {
                "phone": [
                    "Incorrect phone number. Expected a national number such as "
                    "01 23 45 67 89, or an international number such as "
                    "+33123456789."
                ]
            },
        )

    @override_settings(PHONENUMBER_DEFAULT_REGION="FR")
    def test_error_message_uses_default_region(self):
        class PhoneNumberSerializer(serializers.Serializer):
            phone = PhoneNumberField()

        serializer = PhoneNumberSerializer(data={"phone": "invalid"})
        self.assertIs(serializer.is_valid(), False)
        self.assertEqual(
            serializer.errors,
            {
                "phone": [
                    "Incorrect phone number. Expected a national number such as "
                    "01 23 45 67 89, or an international number such as "
                    "+33123456789."
                ]
            },
        )

    def test_override_error_message_inline(self):
        class PhoneNumberSerializer(serializers.Serializer):
            phone = PhoneNumberField(
                region="FR", error_messages={"invalid": "MY INLINE INVALID MESSAGE!"}
            )

        serializer = PhoneNumberSerializer(data={"phone": "invalid"})
        self.assertIs(serializer.is_valid(), False)
        self.assertEqual(serializer.errors, {"phone": ["MY INLINE INVALID MESSAGE!"]})

    def test_override_error_message_in_subclass(self):
        class MyPhoneNumberField(PhoneNumberField):
            default_error_messages = {"invalid": "MY INVALID MESSAGE!"}

        class PhoneNumberSerializer(serializers.Serializer):
            phone = MyPhoneNumberField(region="FR")

        serializer = PhoneNumberSerializer(data={"phone": "invalid"})
        self.assertIs(serializer.is_valid(), False)
        self.assertEqual(serializer.errors, {"phone": ["MY INVALID MESSAGE!"]})

    def test_error_message_lazy(self):
        def fail_gettext(msgid):
            raise Exception("gettext was called unexpectedly.")

        with mock.patch(
            "phonenumber_field.serializerfields.pgettext_lazy",
            side_effect=lazy(fail_gettext, str),
        ):
            PhoneNumberField()
            PhoneNumberField(region="FR")

    @override_settings(PHONENUMBER_DEFAULT_REGION="FR")
    def test_region_from_settings(self):
        class PhoneNumberSerializer(serializers.Serializer):
            phone = PhoneNumberField()

        serializer = PhoneNumberSerializer(data={"phone": "0612345678"})
        self.assertIs(serializer.is_valid(), True)
        self.assertEqual(serializer.validated_data, {"phone": "+33612345678"})
        self.assertIsInstance(serializer.validated_data["phone"], PhoneNumber)

    @override_settings(PHONENUMBER_DEFAULT_REGION="GB")
    def test_region_kwarg_precedes_setting(self):
        class PhoneNumberSerializer(serializers.Serializer):
            phone = PhoneNumberField(region="FR")

        serializer = PhoneNumberSerializer(data={"phone": "0612345678"})
        self.assertIs(serializer.is_valid(), True)
        self.assertEqual(serializer.validated_data, {"phone": "+33612345678"})
        self.assertIsInstance(serializer.validated_data["phone"], PhoneNumber)

    def test_invalid_region(self):
        with self.assertRaisesMessage(
            ValueError, "“INVALID” is not a valid region code. Choices are"
        ):

            class PhoneNumberSerializer(serializers.Serializer):
                phone = PhoneNumberField(region="INVALID")

    def test_multiple_isvalid_calls(self):
        class PhoneNumberSerializer(serializers.Serializer):
            phone = PhoneNumberField()

        serializer = PhoneNumberSerializer(data={"phone": "+33612345678"})
        self.assertIs(serializer.is_valid(), True)
        self.assertIs(serializer.is_valid(), True)

    def test_serialization(self):
        class PhoneNumberSerializer(serializers.Serializer):
            phone = PhoneNumberField(region="FR")

        for fmt, expected in [
            ("E164", b"+33612345678"),
            ("INTERNATIONAL", b"+33 6 12 34 56 78"),
            ("RFC3966", b"tel:+33-6-12-34-56-78"),
        ]:
            with override_settings(PHONENUMBER_DEFAULT_FORMAT=fmt), self.subTest(fmt):
                serializer = PhoneNumberSerializer(data={"phone": "0612345678"})
                serializer.is_valid()
                self.assertEqual(
                    b'{"phone":"%b"}' % expected,
                    renderers.JSONRenderer().render(serializer.data),
                )
