import os
import shutil
import tempfile
import time
import logging
import utils
from archiver import Archiver

class RestoreError(Exception):
    pass

class RestoreEngine:
    """Модуль восстановления данных."""
    def __init__(self, config, logger=None):
        self.config = config
        self.logger = logger or logging.getLogger('backup.restore')
        self.archiver = Archiver(self.logger)
        self.target_dir = config.target_dir
        self.catalog = utils.load_catalog(config.catalog_path)

    def build_chain(self, target_date_str):
        """
        Строит цепочку копий до указанной даты (ISO-формат).
        Возвращает список записей в хронологическом порядке.
        """
        target_ts = time.mktime(time.strptime(target_date_str[:19], '%Y-%m-%dT%H:%M:%S'))
        # Ищем последнюю полную копию до target_ts
        full_entries = [e for e in self.catalog['entries'] if e['type'] == 'full']
        full_entries.sort(key=lambda x: x['timestamp'])
        base_full = None
        for e in full_entries:
            t = time.mktime(time.strptime(e['timestamp'][:19], '%Y-%m-%dT%H:%M:%S'))
            if t <= target_ts:
                base_full = e
        if not base_full:
            raise RestoreError("No full backup found before the specified date.")
        chain = [base_full]
        # Добавляем все инкрементальные/дифференциальные между base_full и target_ts
        base_ts = time.mktime(time.strptime(base_full['timestamp'][:19], '%Y-%m-%dT%H:%M:%S'))
        for e in self.catalog['entries']:
            if e is base_full:
                continue
            if e['type'] in ('incremental', 'differential'):
                t = time.mktime(time.strptime(e['timestamp'][:19], '%Y-%m-%dT%H:%M:%S'))
                if base_ts < t <= target_ts:
                    chain.append(e)
        # Сортируем по времени
        chain.sort(key=lambda x: x['timestamp'])
        return chain

    def restore_full(self, target_date_str, destination):
        """Полное восстановление на заданную дату."""
        chain = self.build_chain(target_date_str)
        total_size = sum(e['archive_size'] for e in chain)
        os.makedirs(destination, exist_ok=True)
        free = shutil.disk_usage(destination).free
        if free < total_size:
            raise RestoreError(f"Not enough disk space: need {total_size}, available {free}")
        with tempfile.TemporaryDirectory() as tmp:
            for entry in chain:
                archive_path = os.path.join(self.target_dir, entry['archive_filename'])
                self.logger.info(f"Extracting {entry['archive_filename']}...")
                self.archiver.extract_archive(archive_path, tmp)
                # Копируем содержимое в destination с перезаписью
                for item in os.listdir(tmp):
                    s = os.path.join(tmp, item)
                    d = os.path.join(destination, item)
                    if os.path.isdir(s):
                        shutil.copytree(s, d, dirs_exist_ok=True)
                    else:
                        shutil.copy2(s, d)
                # Очищаем временный каталог
                for item in os.listdir(tmp):
                    p = os.path.join(tmp, item)
                    if os.path.isdir(p):
                        shutil.rmtree(p)
                    else:
                        os.remove(p)
        self.logger.info("Restore completed successfully.")

    def restore_file(self, target_date_str, relative_path, destination):
        """Выборочное восстановление файла или каталога."""
        chain = self.build_chain(target_date_str)
        # Ищем в цепочке с конца
        for entry in reversed(chain):
            archive_path = os.path.join(self.target_dir, entry['archive_filename'])
            names = self.archiver.list_archive(archive_path)
            # Проверяем, есть ли искомый путь (как файл или префикс каталога)
            found = False
            members = []
            for name in names:
                if name == relative_path or name.startswith(relative_path + '/'):
                    found = True
                    members.append(name)
            if found:
                self.archiver.extract_archive(archive_path, destination, members=members)
                self.logger.info(f"Restored '{relative_path}' from {entry['archive_filename']}")
                return True
        self.logger.warning(f"'{relative_path}' not found in any backup up to {target_date_str}")
        return False