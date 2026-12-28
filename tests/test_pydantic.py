from typing import Annotated, Optional

import phonenumbers
from django.test import SimpleTestCase, override_settings
from pydantic import BaseModel, ValidationError

from phonenumber_field.phonenumber import PhoneNumber
from phonenumber_field.pydantic import PhoneNumberField


class Contact(BaseModel):
    phone: Annotated[PhoneNumber, PhoneNumberField()]


class FrenchContact(BaseModel):
    phone: Annotated[PhoneNumber, PhoneNumberField(region="FR")]


class PydanticPhoneNumberFieldTest(SimpleTestCase):
    def assertInvalid(self, model, value):
        with self.assertRaises(ValidationError) as cm:
            model(phone=value)
        (error,) = cm.exception.errors(include_url=False)
        self.assertEqual(
            error,
            {
                "type": "phone_number",
                "loc": ("phone",),
                "msg": "The phone number entered is not valid.",
                "input": value,
            },
        )

    def test_international_number(self):
        for contact in [
            Contact(phone="+33612345678"),
            Contact.model_validate_json('{"phone": "+33612345678"}'),
        ]:
            with self.subTest(contact):
                self.assertIsInstance(contact.phone, PhoneNumber)
                self.assertEqual(contact.phone.as_e164, "+33612345678")

    def test_phone_number_instance(self):
        number = PhoneNumber.from_string("+33612345678")
        self.assertIs(Contact(phone=number).phone, number)

    def test_phonenumbers_instance(self):
        contact = Contact(phone=phonenumbers.parse("+33612345678"))
        self.assertIsInstance(contact.phone, PhoneNumber)
        self.assertEqual(contact.phone.as_e164, "+33612345678")

    def test_invalid(self):
        for value in [
            "",
            "invalid",
            "0612345678",
            "+33111",
            33612345678,
            None,
            PhoneNumber(),
            PhoneNumber.from_string("+33111"),
        ]:
            with self.subTest(value):
                self.assertInvalid(Contact, value)

    def test_region(self):
        contact = FrenchContact(phone="0612345678")
        self.assertEqual(contact.phone.as_e164, "+33612345678")
        self.assertInvalid(FrenchContact, "(604) 401-1234")

    @override_settings(PHONENUMBER_DEFAULT_REGION="CA")
    def test_default_region(self):
        self.assertEqual(Contact(phone="(604) 401-1234").phone.as_e164, "+16044011234")
        self.assertEqual(
            FrenchContact(phone="0612345678").phone.as_e164, "+33612345678"
        )

    def test_unknown_region(self):
        with self.assertRaisesMessage(ValueError, "“XX” is not a valid region code."):
            PhoneNumberField(region="XX")

    def test_optional(self):
        class OptionalContact(BaseModel):
            phone: Annotated[PhoneNumber, PhoneNumberField()] | None = None

        class OptionalInsideContact(BaseModel):
            phone: Annotated[PhoneNumber | None, PhoneNumberField()] = None

        class TypingOptionalContact(BaseModel):
            phone: Annotated[Optional[PhoneNumber], PhoneNumberField()] = None  # noqa: UP045

        for model in [OptionalContact, OptionalInsideContact, TypingOptionalContact]:
            with self.subTest(model):
                self.assertIsNone(model().phone)
                self.assertIsNone(model(phone=None).phone)
                self.assertEqual(model().model_dump_json(), '{"phone":null}')
                contact = model(phone="+33612345678")
                self.assertIsInstance(contact.phone, PhoneNumber)
                self.assertEqual(contact.model_dump_json(), '{"phone":"+33612345678"}')
                self.assertEqual(
                    model.model_json_schema()["properties"]["phone"]["anyOf"],
                    [{"type": "string", "format": "phone"}, {"type": "null"}],
                )

    def test_unsupported_type(self):
        with self.assertRaisesMessage(
            TypeError,
            "PhoneNumberField can only annotate PhoneNumber or PhoneNumber | None, "
            "not list[",
        ):

            class Contacts(BaseModel):
                phones: Annotated[list[PhoneNumber], PhoneNumberField()]

    def test_list(self):
        class Contacts(BaseModel):
            phones: list[Annotated[PhoneNumber, PhoneNumberField()]]

        contacts = Contacts(phones=["+33612345678"])
        self.assertIsInstance(contacts.phones[0], PhoneNumber)
        self.assertEqual(contacts.model_dump_json(), '{"phones":["+33612345678"]}')

    def test_union(self):
        class Email(BaseModel):
            address: str

        class Reachable(BaseModel):
            contact: Annotated[PhoneNumber, PhoneNumberField()] | Email

        for value, expected in [
            ("+33612345678", '{"contact":"+33612345678"}'),
            (Email(address="a@example.com"), '{"contact":{"address":"a@example.com"}}'),
        ]:
            with self.subTest(value):
                self.assertEqual(Reachable(contact=value).model_dump_json(), expected)

    def test_dump(self):
        contact = Contact(phone="+33612345678")
        self.assertIs(contact.model_dump()["phone"], contact.phone)
        self.assertEqual(contact.model_dump(mode="json"), {"phone": "+33612345678"})
        self.assertEqual(contact.model_dump_json(), '{"phone":"+33612345678"}')

    @override_settings(PHONENUMBER_DEFAULT_FORMAT="INTERNATIONAL")
    def test_dump_default_format(self):
        contact = Contact(phone="+33612345678")
        self.assertEqual(contact.model_dump_json(), '{"phone":"+33 6 12 34 56 78"}')

    def test_json_schema(self):
        for mode in ["validation", "serialization"]:
            with self.subTest(mode):
                self.assertEqual(
                    Contact.model_json_schema(mode=mode)["properties"]["phone"],
                    {"type": "string", "format": "phone", "title": "Phone"},
                )
