import logging

from django.conf import settings
from django.test import TestCase

# Приложения проекта (не считая встроенных в Django).
LOCAL_APPS = ['catalog', 'cart', 'orders', 'users', 'reviews']


class LoggingConfigTests(TestCase):
    """Проверки самой настройки LOGGING.

    Нужны потому, что assertLogs в остальных тестах подключает собственный
    обработчик и работает независимо от LOGGING. Он подтверждает, что код
    зовёт логгер, но не что у логгера есть куда писать. Приложение, забытое
    в настройках, теряет все свои записи молча.
    """

    def test_every_local_app_has_a_logger(self):
        configured = settings.LOGGING['loggers']
        for app in LOCAL_APPS:
            self.assertIn(
                app, configured,
                msg=f'Приложение «{app}» не описано в LOGGING — его записи пропадут.',
            )

    def test_app_loggers_write_to_console_and_file(self):
        for app in LOCAL_APPS:
            handlers = settings.LOGGING['loggers'][app]['handlers']
            self.assertIn('console', handlers)
            self.assertIn('file', handlers)

    def test_request_logger_still_prints_requests(self):
        # django.server печатает «GET / 200». Он дочерний для 'django',
        # которому задан уровень WARNING, поэтому нуждается в своём правиле.
        server = settings.LOGGING['loggers']['django.server']
        self.assertEqual(server['level'], 'INFO')

    def test_logger_actually_has_handlers_at_runtime(self):
        """Настройка применена, а не просто описана в словаре."""
        for app in LOCAL_APPS:
            logger = logging.getLogger(app)
            self.assertTrue(
                logger.handlers,
                msg=f'У логгера «{app}» нет обработчиков — записи никуда не идут.',
            )
