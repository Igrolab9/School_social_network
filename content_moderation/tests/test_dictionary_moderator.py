# content_moderation/tests/test_dictionary_moderator.py
from django.test import TestCase
from content_moderation.moderators.dictionary import DictionaryModerator
from content_moderation.moderators.base import ModerationStatus
from content_moderation.models import BannedWord, AllowedWord


class DictionaryModeratorTest(TestCase):
    """Тесты словарного фильтра цензуры (п. 6.1 Служебной записки)."""

    @classmethod
    def setUpTestData(cls):
        """Загружаем тестовые данные один раз для всех тестов."""
        # Черный список
        BannedWord.objects.bulk_create([
            BannedWord(word='урод'),
            BannedWord(word='дурак'),
            BannedWord(word='идиот'),
            BannedWord(word='сука'),
        ])
        # Белый список (приоритет над черным)
        AllowedWord.objects.bulk_create([
            AllowedWord(word='урод', category='медицинский термин'),
            AllowedWord(word='дурак', category='название игры'),
        ])
        cls.moderator = DictionaryModerator()

    def test_clean_text_passes(self):
        """Чистый текст должен проходить проверку."""
        result = self.moderator.check("Привет! Как дела?")
        self.assertEqual(result.status, ModerationStatus.PASS)
        self.assertTrue(result.is_safe)

    def test_banned_word_blocked(self):
        """Запрещенное слово без белого списка должно блокироваться."""
        result = self.moderator.check("Ты полный идиот!")
        self.assertEqual(result.status, ModerationStatus.BLOCK)
        self.assertIn('идиот', result.matched_words)
        self.assertFalse(result.is_safe)

    def test_white_list_priority(self):
        """Белый список имеет приоритет над черным (п. 4.3)."""
        # Слово "урод" есть в обоих списках → разрешено
        result = self.moderator.check("Врач сказал, что это уродство кожи")
        self.assertEqual(result.status, ModerationStatus.PASS)

        # Слово "дурак" есть в обоих списках → разрешено
        result = self.moderator.check("Давай сыграем в Дурака?")
        self.assertEqual(result.status, ModerationStatus.PASS)

    def test_case_insensitive(self):
        """Регистр не должен влиять на проверку (п. 6.1)."""
        variants = ["УРОД", "Урод", "уРоД", "УрОд"]
        for text in variants:
            with self.subTest(text=text):
                result = self.moderator.check(text)
                # "урод" в белом списке → PASS
                self.assertEqual(result.status, ModerationStatus.PASS)

    def test_punctuation_ignored(self):
        """Пунктуация и спецсимволы должны игнорироваться."""
        result = self.moderator.check("Ты... сука!!!")
        self.assertEqual(result.status, ModerationStatus.BLOCK)
        self.assertIn('сука', result.matched_words)

    def test_mixed_content(self):
        """Текст с разрешенными и запрещенными словами."""
        result = self.moderator.check("Привет, идиот! Давай в дурака?")
        self.assertEqual(result.status, ModerationStatus.BLOCK)
        self.assertIn('идиот', result.matched_words)
        # "дурак" в белом списке → не должен попадать в matched_words
        self.assertNotIn('дурак', result.matched_words)

    def test_empty_text(self):
        """Пустой текст должен проходить проверку."""
        result = self.moderator.check("")
        self.assertEqual(result.status, ModerationStatus.PASS)

        result = self.moderator.check("   ")
        self.assertEqual(result.status, ModerationStatus.PASS)

    def test_multiple_banned_words(self):
        """Несколько запрещенных слов в одном сообщении."""
        result = self.moderator.check("Ты сука и идиот!")
        self.assertEqual(result.status, ModerationStatus.BLOCK)
        self.assertEqual(len(result.matched_words), 2)
        self.assertIn('сука', result.matched_words)
        self.assertIn('идиот', result.matched_words)

    def test_word_boundaries(self):
        """Слова должны проверяться по границам (не как подстроки)."""
        # "идиотизм" содержит "идиот", но это другое слово
        result = self.moderator.check("Это полный идиотизм!")
        # pymorphy3 должен привести "идиотизм" к лемме "идиотизм", которой нет в списке
        self.assertEqual(result.status, ModerationStatus.PASS)

    def test_cyrillic_only(self):
        """Фильтр работает только с кириллицей (латиница игнорируется)."""
        result = self.moderator.check("You are idiot!")
        self.assertEqual(result.status, ModerationStatus.PASS)

    def test_evasion_with_spaces(self):
        """Обход через пробелы должен блокироваться."""
        # "сука" нет в белом списке
        result = self.moderator.check("с у к а")
        self.assertEqual(result.status, ModerationStatus.BLOCK)

    def test_evasion_with_repeats(self):
        """Обход через повторение букв должен блокироваться."""
        result = self.moderator.check("сссууукккааа")
        self.assertEqual(result.status, ModerationStatus.BLOCK)

    def test_evasion_with_symbols(self):
        """Обход через спецсимволы должен блокироваться."""
        result = self.moderator.check("с@у#к%а")
        self.assertEqual(result.status, ModerationStatus.BLOCK)