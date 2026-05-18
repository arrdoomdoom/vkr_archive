import os
import time
import logging
import utils
from archiver import Archiver
from notifier import Notifier

class BackupCore:
    """Ядро системы резервного копирования."""
    def __init__(self, config, logger=None):
        self.config = config
        self.logger = logger or logging.getLogger('backup.core')
        self.archiver = Archiver(self.logger)
        self.notifier = Notifier(config, self.logger)
        self.lock_path = os.path.join(config.target_dir, 'backup.lock')

    def run_backup(self, method=None):
        """Выполняет резервное копирование заданным методом."""
        if method is None:
            method = self.config.backup_method
        self.logger.info(f"Starting {method} backup")
        try:
            utils.acquire_lock(self.lock_path)
            # Определяем временную метку отбора файлов
            catalog = utils.load_catalog(self.config.catalog_path)
            since = None
            if method == 'differential':
                since = catalog.get('last_full')
                if since is None:
                    self.logger.warning("No full backup found, performing full backup instead.")
                    method = 'full'
            elif method == 'incremental':
                since = catalog.get('last_any')
                if since is None:
                    self.logger.warning("No previous backup found, performing full backup instead.")
                    method = 'full'
            # Получаем список файлов
            if method == 'full':
                file_list = utils.get_file_list(self.config.source_dirs_list)
            else:
                # Преобразуем ISO-строку в секунды
                if since:
                    try:
                        since_ts = time.mktime(time.strptime(since[:19], '%Y-%m-%dT%H:%M:%S'))
                    except ValueError:
                        since_ts = 0
                else:
                    since_ts = None
                file_list = utils.get_file_list(self.config.source_dirs_list, since_ts)
            if not file_list:
                self.logger.info("No files to backup.")
                return True
            # Создание архива
            archive_path, size, elapsed = self.archiver.create_archive(
                file_list, self.config.target_dir,
                self.config.archive_format, self.config.compression_level
            )
            # Обновление каталога
            entry = {
                'type': method,
                'timestamp': time.strftime('%Y-%m-%dT%H:%M:%S'),
                'archive_filename': os.path.basename(archive_path),
                'source_dirs': self.config.source_dirs_list,
                'file_count': len(file_list),
                'archive_size': size
            }
            catalog['entries'].append(entry)
            if method == 'full':
                catalog['last_full'] = entry['timestamp']
            if method in ('full', 'incremental'):
                catalog['last_any'] = entry['timestamp']
            if method == 'differential':
                catalog['last_differential'] = entry['timestamp']
            utils.save_catalog(self.config.catalog_path, catalog)
            # Ротация
            utils.rotate_backups(self.config, catalog)
            utils.save_catalog(self.config.catalog_path, catalog)  # сохраняем изменения после ротации
            self.logger.info(f"Backup completed: {len(file_list)} files, {size} bytes, {elapsed:.2f}s")
            self.notifier.send_success(method, len(file_list), size, elapsed)
            return True
        except Exception as e:
            self.logger.error(f"Backup failed: {e}")
            self.notifier.send_failure(method, str(e))
            return False
        finally:
            utils.release_lock(self.lock_path)