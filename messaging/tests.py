"""
Тесты безопасности вложений в сообщениях.

Запуск:  python manage.py test messaging
"""

import shutil
import tempfile
from io import BytesIO
from unittest.mock import patch

from PIL import Image

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from accounts.models import CustomUser
from communities.models import Community, Membership
from content_moderation.models import ModerationLog
from content_moderation.validators import ImageContentRule
from .models import Conversation, Message


def make_image_file(name='photo.png', fmt='PNG', size=(20, 20), color=(200, 30, 30)):
    """Настоящая картинка в памяти."""
    buffer = BytesIO()
    mode = 'RGBA' if fmt == 'PNG' else 'RGB'
    Image.new(mode, size, color).save(buffer, format=fmt)
    content_type = {'PNG': 'image/png', 'JPEG': 'image/jpeg', 'GIF': 'image/gif'}[fmt]
    return SimpleUploadedFile(name, buffer.getvalue(), content_type=content_type)


def make_jpeg_with_exif():
    """JPEG с EXIF-меткой (имитация GPS-данных камеры)."""
    buffer = BytesIO()
    exif = Image.Exif()
    exif[271] = 'SecretCamera'  # Make
    exif[272] = 'SecretModel'   # Model
    Image.new('RGB', (20, 20), (10, 120, 200)).save(buffer, format='JPEG', exif=exif)
    return SimpleUploadedFile('holiday.jpg', buffer.getvalue(), content_type='image/jpeg')


class MessagingAttachmentTests(TestCase):
    """Полный цикл: отправка, фильтрация, приватность, скачивание."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._private_dir = tempfile.mkdtemp(prefix='test_private_media_')
        cls._settings_override = override_settings(PRIVATE_MEDIA_ROOT=cls._private_dir)
        cls._settings_override.enable()

    @classmethod
    def tearDownClass(cls):
        cls._settings_override.disable()
        shutil.rmtree(cls._private_dir, ignore_errors=True)
        super().tearDownClass()

    def setUp(self):
        self.alice = CustomUser.objects.create_user('alice', password='Pass12345!')
        self.bob = CustomUser.objects.create_user('bob', password='Pass12345!')
        self.stranger = CustomUser.objects.create_user('stranger', password='Pass12345!')
        self.teacher = CustomUser.objects.create_user('teacher', password='Pass12345!', role='teacher')
        self.moderator = CustomUser.objects.create_user('moderator', password='Pass12345!', role='moderator')

        self.community = Community.objects.create(name='9А')
        Membership.objects.create(user=self.alice, community=self.community)
        Membership.objects.create(user=self.bob, community=self.community)

        self.conversation = Conversation.objects.create()
        self.conversation.participants.add(self.alice, self.bob)
        self.chat_url = reverse('chat_room', kwargs={'conv_id': self.conversation.id})

    # ---------- отправка ----------

    def test_send_text_only(self):
        self.client.force_login(self.alice)
        response = self.client.post(self.chat_url, {'content': 'Привет, Боб!'})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.conversation.messages.count(), 1)

    def test_send_image_without_text(self):
        self.client.force_login(self.alice)
        response = self.client.post(self.chat_url, {'content': '', 'attachment': make_image_file()})
        self.assertEqual(response.status_code, 302)
        msg = self.conversation.messages.get()
        self.assertTrue(msg.has_attachment)
        self.assertEqual(msg.attachment_kind, Message.AttachmentKind.IMAGE)
        self.assertEqual(msg.attachment_original_name, 'photo.png')
        self.assertGreater(msg.attachment_size, 0)

    def test_attachment_stored_in_private_storage(self):
        """Файл НЕ должен попадать в публичный MEDIA_ROOT."""
        from django.conf import settings
        self.client.force_login(self.alice)
        self.client.post(self.chat_url, {'attachment': make_image_file()})
        msg = self.conversation.messages.get()
        path = msg.attachment.path
        self.assertTrue(path.startswith(self._private_dir))
        self.assertFalse(path.startswith(str(settings.MEDIA_ROOT)))
        # Имя на диске — случайный uuid, а не пользовательское
        self.assertNotIn('photo', path)

    def test_exif_stripped_from_photo(self):
        """EXIF (геолокация!) должен быть удалён перекодировкой."""
        self.client.force_login(self.alice)
        self.client.post(self.chat_url, {'attachment': make_jpeg_with_exif()})
        msg = self.conversation.messages.get()
        with msg.attachment.storage.open(msg.attachment.name, 'rb') as fh:
            with Image.open(fh) as img:
                self.assertEqual(dict(img.getexif()), {})

    def test_gif_reencoded_to_safe_format(self):
        """GIF перекодируется в JPEG/PNG (анимация схлопывается в первый кадр)."""
        self.client.force_login(self.alice)
        self.client.post(self.chat_url, {'attachment': make_image_file('anim.gif', fmt='GIF')})
        msg = self.conversation.messages.get()
        self.assertTrue(msg.attachment.name.endswith(('.jpg', '.png')))
        with msg.attachment.storage.open(msg.attachment.name, 'rb') as fh:
            with Image.open(fh) as img:
                self.assertIn(img.format, ('JPEG', 'PNG'))

    def test_pdf_document_ok(self):
        self.client.force_login(self.alice)
        pdf = SimpleUploadedFile('homework.pdf', b'%PDF-1.4 test document', content_type='application/pdf')
        self.client.post(self.chat_url, {'attachment': pdf})
        msg = self.conversation.messages.get()
        self.assertEqual(msg.attachment_kind, Message.AttachmentKind.FILE)
        self.assertEqual(msg.attachment_original_name, 'homework.pdf')

    def test_txt_document_ok(self):
        self.client.force_login(self.alice)
        txt = SimpleUploadedFile('note.txt', 'Привет! Это текст.'.encode('utf-8'))
        self.client.post(self.chat_url, {'attachment': txt})
        self.assertEqual(self.conversation.messages.count(), 1)

    # ---------- фильтрация ----------

    def test_exe_rejected(self):
        self.client.force_login(self.alice)
        exe = SimpleUploadedFile('virus.exe', b'MZ\x90\x00binary')
        self.client.post(self.chat_url, {'attachment': exe})
        self.assertEqual(self.conversation.messages.count(), 0)

    def test_svg_rejected(self):
        self.client.force_login(self.alice)
        svg = SimpleUploadedFile('xss.svg', b'<svg onload="alert(1)"></svg>')
        self.client.post(self.chat_url, {'attachment': svg})
        self.assertEqual(self.conversation.messages.count(), 0)

    def test_mp4_rejected_by_school_policy(self):
        self.client.force_login(self.alice)
        video = SimpleUploadedFile('clip.mp4', b'\x00\x00\x00\x18ftypmp42')
        self.client.post(self.chat_url, {'attachment': video})
        self.assertEqual(self.conversation.messages.count(), 0)

    def test_exe_renamed_to_jpg_rejected(self):
        """Содержимое проверяется, а не только расширение."""
        self.client.force_login(self.alice)
        fake = SimpleUploadedFile('photo.jpg', b'MZ\x90\x00binary')
        self.client.post(self.chat_url, {'attachment': fake})
        self.assertEqual(self.conversation.messages.count(), 0)

    def test_exe_renamed_to_pdf_rejected(self):
        self.client.force_login(self.alice)
        fake = SimpleUploadedFile('doc.pdf', b'MZ\x90\x00binary')
        self.client.post(self.chat_url, {'attachment': fake})
        self.assertEqual(self.conversation.messages.count(), 0)

    def test_binary_renamed_to_txt_rejected(self):
        self.client.force_login(self.alice)
        fake = SimpleUploadedFile('note.txt', b'\x00\x01\x02\x03binary\x00')
        self.client.post(self.chat_url, {'attachment': fake})
        self.assertEqual(self.conversation.messages.count(), 0)

    @override_settings(MESSAGE_ATTACHMENT_MAX_IMAGE_SIZE=1024)
    def test_oversize_image_rejected(self):
        self.client.force_login(self.alice)
        big = make_image_file('big.png', size=(300, 300))  # заведомо > 1 КБ
        self.client.post(self.chat_url, {'attachment': big})
        self.assertEqual(self.conversation.messages.count(), 0)

    def test_pixel_bomb_rejected(self):
        """Маленький файл с огромным разрешением не должен пройти."""
        self.client.force_login(self.alice)
        with patch.object(ImageContentRule, '__init__', lambda self, max_pixels: setattr(self, 'max_pixels', 100)):
            self.client.post(self.chat_url, {'attachment': make_image_file(size=(20, 20))})
        self.assertEqual(self.conversation.messages.count(), 0)

    def test_empty_message_rejected(self):
        self.client.force_login(self.alice)
        self.client.post(self.chat_url, {'content': '   '})
        self.assertEqual(self.conversation.messages.count(), 0)

    def test_rejection_written_to_moderation_log(self):
        self.client.force_login(self.alice)
        exe = SimpleUploadedFile('virus.exe', b'MZ\x90\x00binary')
        self.client.post(self.chat_url, {'attachment': exe})
        self.assertTrue(
            ModerationLog.objects.filter(action='Вложение отклонено автофильтром').exists()
        )

    # ---------- приватность и права ----------

    def test_stranger_cannot_write_into_chat(self):
        self.client.force_login(self.stranger)
        response = self.client.post(self.chat_url, {'content': 'взлом'})
        self.assertEqual(response.status_code, 302)  # редирект в inbox с ошибкой
        self.assertEqual(self.conversation.messages.count(), 0)

    def test_stranger_cannot_open_chat(self):
        self.client.force_login(self.stranger)
        response = self.client.get(self.chat_url)
        self.assertRedirects(response, reverse('inbox'))

    def test_participant_can_download_attachment(self):
        self.client.force_login(self.alice)
        self.client.post(self.chat_url, {'attachment': make_image_file()})
        msg = self.conversation.messages.get()
        self.client.force_login(self.bob)
        response = self.client.get(reverse('message_attachment', kwargs={'message_id': msg.id}))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'image/png')
        self.assertEqual(response['X-Content-Type-Options'], 'nosniff')

    def test_stranger_gets_404_on_attachment(self):
        self.client.force_login(self.alice)
        self.client.post(self.chat_url, {'attachment': make_image_file()})
        msg = self.conversation.messages.get()
        self.client.force_login(self.stranger)
        response = self.client.get(reverse('message_attachment', kwargs={'message_id': msg.id}))
        self.assertEqual(response.status_code, 404)

    def test_anonymous_redirected_to_login(self):
        self.client.force_login(self.alice)
        self.client.post(self.chat_url, {'attachment': make_image_file()})
        msg = self.conversation.messages.get()
        self.client.logout()
        response = self.client.get(reverse('message_attachment', kwargs={'message_id': msg.id}))
        self.assertEqual(response.status_code, 302)
        self.assertIn('login', response['Location'])

    def test_moderator_can_download_attachment(self):
        self.client.force_login(self.alice)
        self.client.post(self.chat_url, {'attachment': make_image_file()})
        msg = self.conversation.messages.get()
        self.client.force_login(self.moderator)
        response = self.client.get(reverse('message_attachment', kwargs={'message_id': msg.id}))
        self.assertEqual(response.status_code, 200)

    def test_document_downloaded_as_attachment_with_original_name(self):
        self.client.force_login(self.alice)
        pdf = SimpleUploadedFile('homework.pdf', b'%PDF-1.4 test', content_type='application/pdf')
        self.client.post(self.chat_url, {'attachment': pdf})
        msg = self.conversation.messages.get()
        response = self.client.get(reverse('message_attachment', kwargs={'message_id': msg.id}))
        self.assertIn('attachment', response['Content-Disposition'])
        self.assertIn('homework.pdf', response['Content-Disposition'])

    def test_cannot_message_stranger_via_new_message(self):
        """Подмена recipient_id не должна позволять писать кому угодно."""
        self.client.force_login(self.alice)
        response = self.client.post(reverse('new_message'), {
            'recipient_id': self.stranger.id,
            'content': 'привет',
        })
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Conversation.objects.count(), 1)  # только исходный alice+bob

    def test_can_message_teacher_with_photo(self):
        self.client.force_login(self.alice)
        response = self.client.post(reverse('new_message'), {
            'recipient_id': self.teacher.id,
            'content': 'Здравствуйте!',
            'attachment': make_image_file(),
        })
        self.assertEqual(response.status_code, 302)
        conv = Conversation.objects.filter(participants=self.teacher).get()
        self.assertTrue(conv.messages.get().has_attachment)

    def test_file_removed_when_message_deleted(self):
        self.client.force_login(self.alice)
        self.client.post(self.chat_url, {'attachment': make_image_file()})
        msg = self.conversation.messages.get()
        storage = msg.attachment.storage
        name = msg.attachment.name
        self.assertTrue(storage.exists(name))
        msg.delete()
        self.assertFalse(storage.exists(name))

    def test_blocked_message_attachment_not_served(self):
        self.client.force_login(self.alice)
        self.client.post(self.chat_url, {'attachment': make_image_file()})
        msg = self.conversation.messages.get()
        msg.status = Message.MessageStatus.BLOCKED
        msg.save()
        response = self.client.get(reverse('message_attachment', kwargs={'message_id': msg.id}))
        self.assertEqual(response.status_code, 404)
