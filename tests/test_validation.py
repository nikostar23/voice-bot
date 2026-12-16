import unittest

from bot.validation import check_text, estimate_speech
from bot.voices import RATES, SCENARIOS, VOICES


class TextCheckTests(unittest.TestCase):
    def test_empty(self):
        for value in ("", "   ", "\n\t"):
            result = check_text(value, 4000)
            self.assertFalse(result.ok)
            self.assertEqual(result.code, "empty")

    def test_none(self):
        result = check_text(None, 4000)
        self.assertEqual(result.code, "empty")

    def test_accepts_plain_instruction(self):
        text = "Откройте журнал и запишите, что осталось сделать."
        result = check_text(text, 4000)
        self.assertTrue(result.ok)
        self.assertEqual(result.length, len(text))
        self.assertFalse(result.privacy_hit)

    def test_too_long_is_not_trimmed(self):
        text = "Шаг. " * 801
        result = check_text(text, 4000)
        self.assertFalse(result.ok)
        self.assertEqual(result.code, "too_long")
        self.assertEqual(result.length, len(text))
        self.assertGreater(result.length, 4000)

    def test_phone_and_email_do_not_block_text(self):
        phone = check_text("Позвоните сменщику: +7 (900) 111-22-33 и назовите номер смены.", 4000)
        email = check_text("Черновик для стенда: почта ivan@example.com в текст не входит.", 4000)
        self.assertTrue(phone.ok)
        self.assertTrue(phone.privacy_hit)
        self.assertTrue(email.ok)
        self.assertTrue(email.privacy_hit)

    def test_step_numbers_are_not_treated_as_phone(self):
        text = "Шаг 1. Возьмите 8 коробок. Шаг 2. Поставьте их в ряд."
        self.assertFalse(check_text(text, 4000).privacy_hit)

    def test_estimate(self):
        self.assertEqual(estimate_speech(120), "меньше минуты")
        self.assertEqual(estimate_speech(850), "около 1 минута")
        self.assertEqual(estimate_speech(1700), "около 2 минуты")
        self.assertEqual(estimate_speech(4250), "около 5 минут")


class CatalogTests(unittest.TestCase):
    def test_two_russian_voices_and_three_scenarios(self):
        self.assertEqual(set(VOICES), {"svetlana", "dmitry"})
        self.assertTrue(all(voice.edge_name.startswith("ru-RU-") for voice in VOICES.values()))
        self.assertEqual(set(RATES), {"slow", "normal", "fast"})
        self.assertEqual(set(SCENARIOS), {"instruction", "training", "memo"})
        self.assertEqual(RATES["normal"].edge_rate, "+0%")


if __name__ == "__main__":
    unittest.main()
