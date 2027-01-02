# content_moderation/management/commands/load_banned_words.py
import os
from django.core.management.base import BaseCommand
from django.conf import settings
from content_moderation.models import BannedWord


class Command(BaseCommand):
    help = 'Загружает начальный список запрещенных слов из файла в БД'

    def add_arguments(self, parser):
        parser.add_argument(
            '--file',
            type=str,
            default='initial_banned_words.txt',
            help='Имя файла со списком слов (в папке content_moderation/data/)'
        )
        parser.add_argument(
            '--clear',
            action='store_true',
            help='Очистить текущий черный список перед загрузкой'
        )

    def handle(self, *args, **options):
        filename = options['file']
        clear_existing = options['clear']

        # Путь к файлу данных
        data_dir = os.path.join(
            settings.BASE_DIR,
            'content_moderation',
            'data'
        )
        filepath = os.path.join(data_dir, filename)

        if not os.path.exists(filepath):
            self.stderr.write(self.style.ERROR(
                f'❌ Файл не найден: {filepath}\n'
                f'Создайте файл со списком слов (по одному на строку).'
            ))
            return

        # Очистка существующих записей (если запрошена)
        if clear_existing:
            deleted_count = BannedWord.objects.all().delete()[0]
            self.stdout.write(self.style.WARNING(
                f'🗑️  Очищено существующих записей: {deleted_count}'
            ))

        # Чтение и загрузка слов
        loaded_count = 0
        skipped_count = 0

        with open(filepath, 'r', encoding='utf-8') as f:
            for line_num, line in enumerate(f, 1):
                word = line.strip().lower()

                # Пропускаем пустые строки и комментарии
                if not word or word.startswith('#'):
                    continue

                # Проверка длины (минимум 2 символа)
                if len(word) < 2:
                    self.stdout.write(self.style.WARNING(
                        f'⚠️  Строка {line_num}: слово "{word}" слишком короткое, пропущено'
                    ))
                    skipped_count += 1
                    continue

                # Создание записи (get_or_create для идемпотентности)
                obj, created = BannedWord.objects.get_or_create(word=word)
                if created:
                    loaded_count += 1
                else:
                    skipped_count += 1

        # Итоговый отчет
        self.stdout.write(self.style.SUCCESS(
            f'\n✅ Загрузка завершена!\n'
            f'   Добавлено новых слов: {loaded_count}\n'
            f'   Пропущено (дубликаты/короткие): {skipped_count}\n'
            f'   Всего в черном списке: {BannedWord.objects.count()}'
        ))