import sys
import logging

class Scheduler:
    """
    Управляет интеграцией с системными планировщиками или встроенным циклом.
    В данной реализации только предоставляет информацию и опциональный режим daemon.
    """
    def __init__(self, config, core, logger=None):
        self.config = config
        self.core = core
        self.logger = logger or logging.getLogger('backup.scheduler')

    def run(self):
        """Запускает модуль в соответствии с режимом."""
        mode = self.config.run_mode
        if mode == 'manual':
            # Одноразовый запуск
            self.core.run_backup()
        elif mode == 'daemon':
            # Встроенный планировщик (требуется библиотека schedule)
            try:
                import schedule
                import time
            except ImportError:
                self.logger.error("schedule library not installed. Install it to use daemon mode.")
                sys.exit(1)
            self._run_daemon(schedule)
        else:
            self.logger.error(f"Unknown run mode: {mode}")

    def _run_daemon(self, schedule):
        """Внутренний цикл с schedule."""
        self.logger.info("Starting daemon mode...")
        # Парсим расписание из конфигурации (упрощённо: каждый день в 2:00)
        schedule.every().day.at("02:00").do(self.core.run_backup)
        while True:
            schedule.run_pending()
            time.sleep(60)