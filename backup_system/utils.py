import os
import json
import tempfile
import shutil
import time
import logging

logger = logging.getLogger('backup.utils')

class LockError(Exception):
    pass

def acquire_lock(lock_path):
    """Создаёт файл блокировки. Выбрасывает LockError, если уже залочено."""
    if os.path.exists(lock_path):
        # Проверяем, жив ли процесс-владелец (только для Linux/Unix)
        try:
            with open(lock_path, 'r') as f:
                pid = int(f.read().strip())
            os.kill(pid, 0)  # Проверка существования процесса
        except (OSError, ValueError):
            # Процесс не существует, можно занять лок
            logger.warning("Stale lock file found, removing.")
            os.remove(lock_path)
        else:
            raise LockError("Another backup instance is running.")
    with open(lock_path, 'w') as f:
        f.write(str(os.getpid()))

def release_lock(lock_path):
    """Удаляет файл блокировки."""
    if os.path.exists(lock_path):
        os.remove(lock_path)

def get_file_list(source_dirs, since_timestamp=None):
    """
    Рекурсивно обходит source_dirs и возвращает список объектов BackupFile.
    Если since_timestamp задан, включает только файлы, изменённые после этой метки.
    """
    file_list = []
    for src_dir in source_dirs:
        src_dir = os.path.abspath(src_dir)
        if not os.path.exists(src_dir):
            logger.warning(f"Source directory not found: {src_dir}")
            continue
        for root, dirs, files in os.walk(src_dir):
            for name in files:
                full_path = os.path.join(root, name)
                try:
                    stat = os.stat(full_path)
                    if since_timestamp is None or stat.st_mtime > since_timestamp:
                        rel_path = os.path.relpath(full_path, src_dir)
                        file_list.append(BackupFile(full_path, rel_path, stat.st_size))
                except (PermissionError, FileNotFoundError) as e:
                    logger.warning(f"Cannot access {full_path}: {e}")
    return file_list

class BackupFile:
    """Лёгкая структура для хранения информации о файле."""
    def __init__(self, abs_path, rel_path, size):
        self.abs_path = abs_path
        self.rel_path = rel_path
        self.size = size

def load_catalog(catalog_path):
    """Загружает служебный журнал из JSON."""
    if os.path.exists(catalog_path):
        with open(catalog_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    else:
        return {'last_full': None, 'last_differential': None, 'last_any': None, 'entries': []}

def save_catalog(catalog_path, catalog):
    """Атомарно сохраняет каталог."""
    tmp_fd, tmp_path = tempfile.mkstemp(dir=os.path.dirname(catalog_path))
    with os.fdopen(tmp_fd, 'w', encoding='utf-8') as f:
        json.dump(catalog, f, indent=2, ensure_ascii=False)
    os.replace(tmp_path, catalog_path)

def rotate_backups(config, catalog):
    """Удаляет устаревшие копии согласно правилам."""
    entries = catalog['entries']
    if not entries:
        return
    # По максимальному количеству для каждого типа
    for btype, max_key in [('full', 'max_full'), ('differential', 'max_differential'), ('incremental', 'max_incremental')]:
        max_count = config.retention.get(max_key, 0)
        if max_count <= 0:
            continue
        type_entries = [e for e in entries if e['type'] == btype]
        if len(type_entries) > max_count:
            # Сортируем по дате, старые - первые
            type_entries.sort(key=lambda x: x['timestamp'])
            to_remove = type_entries[:len(type_entries) - max_count]
            for entry in to_remove:
                archive_path = os.path.join(config.target_dir, entry['archive_filename'])
                if os.path.exists(archive_path):
                    os.remove(archive_path)
                    logger.info(f"Rotated out: {archive_path}")
                entries.remove(entry)
    # По сроку хранения
    retention_days = config.retention.get('retention_days', 0)
    if retention_days > 0:
        now = time.time()
        cutoff = now - retention_days * 86400
        to_remove = []
        for entry in entries:
            # Преобразуем timestamp ISO в секунды
            try:
                t = time.mktime(time.strptime(entry['timestamp'][:19], '%Y-%m-%dT%H:%M:%S'))
                if t < cutoff:
                    to_remove.append(entry)
            except (ValueError, KeyError):
                continue
        for entry in to_remove:
            archive_path = os.path.join(config.target_dir, entry['archive_filename'])
            if os.path.exists(archive_path):
                os.remove(archive_path)
                logger.info(f"Rotated out by age: {archive_path}")
            entries.remove(entry)
    catalog['entries'] = entries