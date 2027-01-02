# content_moderation/moderators/dictionary.py
import re
from functools import lru_cache

import pymorphy3

from .base import BaseTextModerator, ModerationResult, ModerationStatus
from ..models import BannedWord, AllowedWord


class DictionaryModerator(BaseTextModerator):
    """
    Быстрый фильтр на основе черного/белого списков и морфологии.
    Защищен от обходов через пробелы, спецсимволы и повторения букв.
    """

    def __init__(self):
        self.morph = pymorphy3.MorphAnalyzer()
        self._banned_cache = None
        self._allowed_cache = None

    def _load_banned(self) -> set[str]:
        if self._banned_cache is None:
            self._banned_cache = set(
                BannedWord.objects.values_list('word', flat=True)
            )
        return self._banned_cache

    def _load_allowed(self) -> set[str]:
        if self._allowed_cache is None:
            self._allowed_cache = set(
                AllowedWord.objects.values_list('word', flat=True)
            )
        return self._allowed_cache

    def invalidate_cache(self):
        """Вызывать после изменения списков в админке."""
        self._banned_cache = None
        self._allowed_cache = None

    def _normalize_word(self, word: str) -> str:
        """Приводит слово к нормальной форме (лемме)."""
        parsed = self.morph.parse(word.lower())
        return parsed[0].normal_form if parsed else word.lower()

    def _clean_text_for_check(self, text: str) -> str:
        """
        Агрессивная очистка текста для выявления обходов:
        1. Удаляем ВСЕ не-буквенные символы (пробелы, цифры, @, # и т.д.)
           'у р о д' -> 'урод', 'у@р#о%д' -> 'урод'
        2. Схлопываем повторяющиеся буквы: 'уууррроооддд' -> 'урод'
        """
        # Оставляем только кириллицу (а-яА-ЯёЁ)
        only_cyrillic = re.sub(r'[^а-яё]', '', text.lower())

        # Схлопываем повторы: aaa -> a, ббб -> б
        # Регулярка: (буква)\1+ заменяется на \1
        collapsed = re.sub(r'(.)\1+', r'\1', only_cyrillic)

        return collapsed

    def _extract_words_variants(self, text: str) -> list[str]:
        """
        Генерирует варианты слов для проверки:
        1. Оригинальные слова (с пунктуацией)
        2. Очищенный текст целиком (для ловли 'урод' внутри 'у р о д')
        """
        variants = []

        # Вариант 1: обычные слова из оригинального текста
        cleaned_spaces = re.sub(r'[^\w\s]', '', text.lower())
        words = [w for w in cleaned_spaces.split() if len(w) >= 2]
        variants.extend(words)

        # Вариант 2: полностью очищенный текст (без пробелов и повторов)
        # Это ловит обходы типа "у р о д" или "сссууукккааа"
        collapsed_text = self._clean_text_for_check(text)
        if len(collapsed_text) >= 2:
            # Разбиваем схлопнутый текст на "слова" по границам,
            # но так как пробелов нет, проверяем подстроки длиной 2-15 символов
            # Для простоты: добавляем весь схлопнутый текст как одно "слово"
            # и также пробуем разбить его на части по 2-6 букв (эвристика)
            variants.append(collapsed_text)

            # Эвристика: проверяем все подстроки длиной от 2 до 8 символов
            # Это нужно, если в одном сообщении несколько нарушений без пробелов
            for i in range(len(collapsed_text)):
                for length in range(2, min(9, len(collapsed_text) - i + 1)):
                    sub = collapsed_text[i:i + length]
                    if sub not in variants:
                        variants.append(sub)

        return list(set(variants))  # Убираем дубликаты

    def check(self, text: str) -> ModerationResult:
        if not text or not text.strip():
            return ModerationResult(status=ModerationStatus.PASS)

        banned = self._load_banned()
        allowed = self._load_allowed()

        if not banned:
            return ModerationResult(status=ModerationStatus.PASS)

        # Получаем все варианты написания слов (включая схлопнутые)
        variants = self._extract_words_variants(text)
        matched = []

        for variant in variants:
            lemma = self._normalize_word(variant)

            # Белый список имеет абсолютный приоритет
            if lemma in allowed or variant in allowed:
                continue

            # Проверяем точное совпадение или вхождение в черный список
            if lemma in banned or variant in banned:
                # Добавляем оригинальное слово из текста для лога, если возможно
                matched.append(variant)

                # Оптимизация: если нашли явное нарушение — можно останавливаться
                # Но мы соберем все для полноты лога (максимум 5)
                if len(matched) >= 5:
                    break

        if matched:
            # Берем первое найденное для сообщения об ошибке
            primary_match = matched[0]
            return ModerationResult(
                status=ModerationStatus.BLOCK,
                reason=f"Обнаружено запрещенное слово (возможный обход фильтра): {primary_match}",
                matched_words=tuple(matched[:5])
            )

        return ModerationResult(status=ModerationStatus.PASS)