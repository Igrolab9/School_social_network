from abc import ABC, abstractmethod
from dataclasses import dataclass
from io import BytesIO

from PIL import Image, UnidentifiedImageError

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile, File

# Типы вложений (значения совпадают с Message.AttachmentKind)
KIND_IMAGE = 'image'
KIND_FILE = 'file'


# ------------------------------------------------------------------
# Вспомогательные функции (не хранят состояния — просто утилиты)
# ------------------------------------------------------------------

def get_extension(filename: str) -> str:
    """Расширение файла в нижнем регистре ('photo.JPG' -> 'jpg')."""
    name = filename or ''
    return name.rsplit('.', 1)[-1].lower() if '.' in name else ''


def safe_original_name(filename: str) -> str:
    """
    Имя файла для отображения. НИКОГДА не используется как путь на диске!
    Отбрасываем директории (../../ и т.п.) и непечатные символы.
    """
    name = (filename or '').replace('\\', '/').split('/')[-1]
    name = ''.join(ch for ch in name if ch.isprintable()).strip()
    return name[:255] or 'file'


def format_size(size_bytes: int) -> str:
    """Размер для показа человеку: 153600 -> '150 КБ'."""
    if size_bytes >= 1024 * 1024:
        return f'{size_bytes / (1024 * 1024):.1f} МБ'
    return f'{max(1, size_bytes // 1024)} КБ'


@dataclass
class CleanedAttachment:
    """Результат проверки: безопасный файл + метаданные для модели Message."""
    file: File
    kind: str            # 'image' или 'file'
    original_name: str   # исходное имя (только для показа)
    extension: str       # реальное расширение после обработки
    size: int            # байт


# ------------------------------------------------------------------
# Правила-проверки (SOLID: S, O, L, I)
# ------------------------------------------------------------------

class BaseAttachmentRule(ABC):
    """Контракт правила: проверить файл или выбросить ValidationError."""

    @abstractmethod
    def check(self, uploaded_file: File, kind: str) -> None:
        """kind — 'image' или 'file'. Правило само решает, применяться ли к нему."""
        raise NotImplementedError


class ExtensionWhitelist:
    """
    Белый список расширений. Запрещено всё, что не разрешено явно:
    exe, html, svg, js, mp4, mp3, bat, scr, php... — мимо.
    """

    def __init__(self, image_extensions, file_extensions):
        self.image_extensions = frozenset(e.lower() for e in image_extensions)
        self.file_extensions = frozenset(e.lower() for e in file_extensions)

    def get_kind(self, extension: str) -> str:
        if extension in self.image_extensions:
            return KIND_IMAGE
        if extension in self.file_extensions:
            return KIND_FILE
        raise ValidationError(
            f'Формат «.{extension or "?"}» запрещён правилами школы. '
            f'Можно: картинки ({", ".join(sorted(self.image_extensions))}) '
            f'и документы ({", ".join(sorted(self.file_extensions))}). '
            f'Видео и аудио загружать нельзя.'
        )


class SizeRule(BaseAttachmentRule):
    """Проверка размера: не пустой и не больше лимита для своего типа."""

    def __init__(self, max_image_size: int, max_file_size: int):
        self.max_image_size = max_image_size
        self.max_file_size = max_file_size

    def check(self, uploaded_file: File, kind: str) -> None:
        limit = self.max_image_size if kind == KIND_IMAGE else self.max_file_size
        size = uploaded_file.size
        if size == 0:
            raise ValidationError('Файл пустой — отправлять нечего.')
        if size > limit:
            raise ValidationError(
                f'Файл слишком большой ({format_size(size)}). '
                f'Максимум — {format_size(limit)}.'
            )


class ImageContentRule(BaseAttachmentRule):
    """
    Картинка должна быть НАСТОЯЩЕЙ картинкой:
    * Pillow реально распознаёт формат (exe, переименованный в .jpg, отсеется);
    * содержимое совпадает с расширением;
    * число пикселей в пределах лимита (защита от «пиксельных бомб»).
    """

    FORMAT_BY_EXTENSION = {
        'jpg': 'JPEG', 'jpeg': 'JPEG',
        'png': 'PNG', 'gif': 'GIF', 'webp': 'WEBP',
    }

    def __init__(self, max_pixels: int):
        self.max_pixels = max_pixels
        # Глобальный предохранитель Pillow: при раскодировке огромных
        # изображений он сам выбросит DecompressionBombError.
        Image.MAX_IMAGE_PIXELS = max_pixels

    def check(self, uploaded_file: File, kind: str) -> None:
        if kind != KIND_IMAGE:
            return
        expected_format = self.FORMAT_BY_EXTENSION.get(get_extension(uploaded_file.name))
        try:
            uploaded_file.seek(0)
            with Image.open(uploaded_file) as img:
                real_format = img.format
                width, height = img.size
        except (UnidentifiedImageError, Image.DecompressionBombError, OSError, ValueError):
            raise ValidationError(
                'Это не настоящая картинка: файл повреждён или внутри не изображение.'
            )
        finally:
            uploaded_file.seek(0)

        if real_format != expected_format:
            raise ValidationError(
                'Содержимое файла не совпадает с расширением. '
                'Переименовывать файлы под другой формат нельзя.'
            )
        if width * height > self.max_pixels:
            raise ValidationError(
                f'Слишком большое разрешение ({width}×{height}). '
                f'Уменьшите картинку и попробуйте ещё раз.'
            )


class DocumentSignatureRule(BaseAttachmentRule):
    """
    Проверка «магических байтов» документа: первые байты файла должны
    соответствовать заявленному формату. Так .exe не пройдёт под видом .pdf.
    Архивы zip НЕ распаковываются на сервере (защита от zip-slip и мусора).
    """

    OLE2 = b'\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1'  # старые doc/xls/ppt
    ZIP = b'PK\x03\x04'                        # docx/xlsx/pptx/odt/zip...

    SIGNATURES = {
        'pdf': (b'%PDF-',),
        'doc': (OLE2,), 'xls': (OLE2,), 'ppt': (OLE2,),
        'docx': (ZIP,), 'xlsx': (ZIP,), 'pptx': (ZIP,),
        'odt': (ZIP,), 'ods': (ZIP,), 'odp': (ZIP,),
        'zip': (ZIP,),
        'rtf': (b'{\\rtf',),
    }
    TEXT_EXTENSIONS = frozenset({'txt', 'csv'})

    def check(self, uploaded_file: File, kind: str) -> None:
        if kind != KIND_FILE:
            return
        extension = get_extension(uploaded_file.name)
        try:
            uploaded_file.seek(0)
            head = uploaded_file.read(8)

            if extension in self.TEXT_EXTENSIONS:
                uploaded_file.seek(0)
                sample = uploaded_file.read(64 * 1024)
                if b'\x00' in sample:
                    raise ValidationError(
                        'В текстовом файле найдены двоичные данные — это не текст.'
                    )
                for encoding in ('utf-8-sig', 'cp1251'):
                    try:
                        sample.decode(encoding)
                        break
                    except UnicodeDecodeError:
                        continue
                else:
                    raise ValidationError('Файл не похож на текст (не UTF-8 и не Windows-1251).')
                return

            expected = self.SIGNATURES.get(extension)
            if expected and not any(head.startswith(sig) for sig in expected):
                raise ValidationError(
                    'Содержимое файла не совпадает с заявленным форматом. '
                    'Возможно, файл переименован или повреждён.'
                )
        finally:
            uploaded_file.seek(0)


# ------------------------------------------------------------------
# Санитайзер картинок (S: отдельная задача — очистка, не проверка)
# ------------------------------------------------------------------

class ImageSanitizer:
    """
    Перекодирует картинку через Pillow. Это главная защита:
      * EXIF (GPS-координаты дома ребёнка!) удаляется — ФЗ-152;
      * любой спрятанный внутри код (PHP/JS-полиглоты) уничтожается;
      * анимация GIF/WEBP схлопывается в первый кадр;
      * на выходе всегда только JPEG или PNG.
    Возвращает (новый_файл, новое_расширение).
    """

    def sanitize(self, uploaded_file: File) -> tuple:
        try:
            uploaded_file.seek(0)
            with Image.open(uploaded_file) as img:
                img.load()  # полное раскодирование: битые файлы отвалятся здесь
                has_alpha = (
                    img.mode in ('RGBA', 'LA', 'PA')
                    or (img.mode == 'P' and 'transparency' in img.info)
                )
                if has_alpha:
                    out_img = img.convert('RGBA')
                    out_format, out_ext = 'PNG', 'png'
                else:
                    out_img = img.convert('RGB')
                    out_format, out_ext = 'JPEG', 'jpg'

                buffer = BytesIO()
                if out_format == 'JPEG':
                    out_img.save(buffer, format='JPEG', quality=90, optimize=True)
                else:
                    out_img.save(buffer, format='PNG', optimize=True)
        except ValidationError:
            raise
        except (UnidentifiedImageError, Image.DecompressionBombError, OSError, ValueError):
            raise ValidationError('Не удалось обработать изображение: файл повреждён.')
        finally:
            uploaded_file.seek(0)

        return ContentFile(buffer.getvalue(), name=f'image.{out_ext}'), out_ext


# ------------------------------------------------------------------
# Фасад: собирает правила в конвейер (SOLID: D — зависимости извне)
# ------------------------------------------------------------------

class AttachmentValidationService:
    """
    Единая точка входа для проверки вложений.
    Все зависимости можно подменить (например, в тестах) — принцип D.
    """

    def __init__(self, whitelist=None, rules=None, sanitizer=None):
        self.whitelist = whitelist or ExtensionWhitelist(
            image_extensions=settings.MESSAGE_ALLOWED_IMAGE_EXTENSIONS,
            file_extensions=settings.MESSAGE_ALLOWED_FILE_EXTENSIONS,
        )
        self.rules = rules if rules is not None else [
            SizeRule(
                max_image_size=settings.MESSAGE_ATTACHMENT_MAX_IMAGE_SIZE,
                max_file_size=settings.MESSAGE_ATTACHMENT_MAX_FILE_SIZE,
            ),
            ImageContentRule(max_pixels=settings.MESSAGE_ATTACHMENT_MAX_PIXELS),
            DocumentSignatureRule(),
        ]
        self.sanitizer = sanitizer or ImageSanitizer()

    def validate(self, uploaded_file: File) -> CleanedAttachment:
        """Проверяет файл и возвращает CleanedAttachment либо ValidationError."""
        if not uploaded_file:
            raise ValidationError('Файл не получен.')

        original_name = safe_original_name(uploaded_file.name)
        extension = get_extension(original_name)

        # 1. Белый список расширений заодно определяет тип вложения.
        kind = self.whitelist.get_kind(extension)

        # 2. Все правила по очереди (размер, содержимое, сигнатуры).
        for rule in self.rules:
            rule.check(uploaded_file, kind)

        # 3. Картинки перекодируем и перепроверяем правила на очищенном
        #    файле (после перекодировки размер мог измениться).
        if kind == KIND_IMAGE:
            cleaned_file, extension = self.sanitizer.sanitize(uploaded_file)
            for rule in self.rules:
                rule.check(cleaned_file, kind)
        else:
            cleaned_file = uploaded_file

        return CleanedAttachment(
            file=cleaned_file,
            kind=kind,
            original_name=original_name,
            extension=extension,
            size=cleaned_file.size,
        )
