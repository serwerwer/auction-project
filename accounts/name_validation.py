import unicodedata

from django.core.exceptions import ValidationError


# Validate the format of first and last name
def validate_personal_name(value):
    normalized_value = unicodedata.normalize("NFC", value.strip())

    # Allow letters, combining marks, spaces, hyphens and apostrophes
    allowed_separators = {" ", "-", "'", "’"}

    if not normalized_value or not normalized_value[0].isalpha():
        raise ValidationError(
            "Wprowadź poprawne imię i/lub nazwisko.",
            code="invalid_name",
        )

    for character in normalized_value:
        if (
            not character.isalpha()
            and not unicodedata.category(character).startswith("M")
            and character not in allowed_separators
        ):
            raise ValidationError(
                "Imię i nazwisko nie mogą zawierać cyfr ani niedozwolonych znaków.",
                code="invalid_name",
            )

    if normalized_value[-1] in allowed_separators:
        raise ValidationError(
            "Wprowadź poprawne imię i/lub nazwisko.",
            code="invalid_name",
        )
