import phonenumbers
from django.test import SimpleTestCase, override_settings

from phonenumber_field.phonenumber import PhoneNumber, example_phone_number, to_python


class PhoneNumberTest(SimpleTestCase):
    def test_phonenumber_default_format(self):
        phone = PhoneNumber.from_string("+33612345678")
        # E164 by default.
        self.assertEqual(str(phone), "+33612345678")
        with override_settings(PHONENUMBER_DEFAULT_FORMAT="E164"):
            self.assertEqual(str(phone), "+33612345678")
        with override_settings(PHONENUMBER_DEFAULT_FORMAT="INTERNATIONAL"):
            self.assertEqual(str(phone), "+33 6 12 34 56 78")
        with override_settings(PHONENUMBER_DEFAULT_FORMAT="NATIONAL"):
            self.assertEqual(str(phone), "06 12 34 56 78")
        with override_settings(PHONENUMBER_DEFAULT_FORMAT="RFC3966"):
            self.assertEqual(str(phone), "tel:+33-6-12-34-56-78")

    def test_phonenumber_extensions(self):
        for data in [
            "+33612345678 extension 456",
            "+33612345678 ext. 456",
            "+33612345678,456",
        ]:
            with self.subTest(data):
                phone = PhoneNumber.from_string(data)
                self.assertEqual(phone.as_international, "+33 6 12 34 56 78 ext. 456")
                self.assertEqual(phone.as_rfc3966, "tel:+33-6-12-34-56-78;ext=456")
                self.assertEqual(phone.as_national, "06 12 34 56 78 ext. 456")

    def test_phonenumber_formatting_properties(self):
        phone = PhoneNumber.from_string("+33612345678")
        self.assertEqual(phone.as_e164, "+33612345678")
        self.assertEqual(phone.as_international, "+33 6 12 34 56 78")
        self.assertEqual(phone.as_national, "06 12 34 56 78")
        self.assertEqual(phone.as_rfc3966, "tel:+33-6-12-34-56-78")


class InvalidPhoneNumberWithoutRawInputTest(SimpleTestCase):
    def test_str_of_empty_phone_number(self):
        phone = PhoneNumber()
        self.assertEqual(str(phone), "")
        self.assertEqual(len(phone), 0)
        self.assertFalse(phone)

    def test_str_of_invalid_number_without_raw_input(self):
        # Parsing without keep_raw_input leaves raw_input as None.
        phone = to_python(phonenumbers.parse("+1000000000"))
        self.assertFalse(phone.is_valid())
        self.assertIsNone(phone.raw_input)
        self.assertEqual(str(phone), "")
        self.assertFalse(phone)

    def test_distinct_invalid_numbers_without_raw_input_are_not_equal(self):
        french = PhoneNumber(country_code=33, national_number=123)
        british = PhoneNumber(country_code=44, national_number=456)
        self.assertNotEqual(french, british)
        self.assertEqual(french, PhoneNumber(country_code=33, national_number=123))

    @override_settings(
        PHONENUMBER_DEFAULT_FORMAT="INTERNATIONAL",
        PHONENUMBER_DB_FORMAT="E164",
    )
    def test_hash_is_based_on_components_not_formatted_string(self):
        phone = PhoneNumber.from_string("+33612345678")
        same = PhoneNumber.from_string("+33 6 12 34 56 78")
        # Equality and hashing ignore raw_input variations and the
        # display/database format settings for valid numbers.
        self.assertEqual(phone, same)
        self.assertEqual(hash(phone), hash(same))
        self.assertIn(phone, {same})
        # Containment in a set of strings is not supported: parse the
        # string into a PhoneNumber to test for containment.
        self.assertNotIn(phone, {"+33612345678"})


class ExamplePhoneNumberTest(SimpleTestCase):
    def test_example_number_for_region(self):
        # The national format of the region's example number.
        self.assertEqual(example_phone_number("FR").as_national, "01 23 45 67 89")
        self.assertEqual(example_phone_number("GB").as_national, "0121 234 5678")

    def test_example_number_without_region(self):
        self.assertEqual(example_phone_number().as_e164, "+12125552368")


class PhoneNumberOrdering(SimpleTestCase):
    def test_ordering(self):
        phone1 = PhoneNumber.from_string("+33600000000")
        phone2 = PhoneNumber.from_string("+33600000001")
        self.assertLess(phone1, phone2)
        # Ordering is total.
        self.assertGreater(phone2, phone1)
        self.assertLessEqual(phone1, phone1)
        self.assertGreaterEqual(phone1, phone1)
        self.assertEqual(phone1, phone1)

    def test_ordering_with_phonenumbers(self):
        phone1 = PhoneNumber.from_string("+33600000000")
        phone2 = phonenumbers.parse("+33600000001")
        self.assertLess(phone1, phone2)

    def test_ordering_contains_None(self):
        phone1 = PhoneNumber.from_string("+33600000000")
        msg = "'<' not supported between instances of 'PhoneNumber' and 'NoneType'"
        for assertion in [
            self.assertLess,
            self.assertLessEqual,
            self.assertGreater,
            self.assertGreaterEqual,
        ]:
            with self.subTest(assertion):
                with self.assertRaisesMessage(TypeError, msg):
                    assertion(phone1, None)

    def test_ordering_with_invalid_value(self):
        phone1 = PhoneNumber.from_string("+33600000000")
        invalid = PhoneNumber.from_string("+1000000000")
        invalid_phonenumbers = phonenumbers.parse("+1000000000")
        for number in [invalid, invalid_phonenumbers]:
            with self.subTest(number):
                for p1, p2 in [[phone1, number], [number, phone1]]:
                    with self.subTest([p1, p2]):
                        with self.assertRaisesRegex(
                            ValueError, r"^Invalid phone number: "
                        ):
                            self.assertLess(p1, p2)
