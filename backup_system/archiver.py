import os
import zipfile
import tarfile
import time
import logging

class ArchiveError(Exception):
    pass

class Archiver:
    """Управление созданием и извлечением архивов."""
    def __init__(self, logger=None):
        self.logger = logger or logging.getLogger('backup.archiver')

    def create_archive(self, file_list, target_dir, fmt, compresslevel):
        """
        Создаёт архив заданного формата.
        Возвращает (путь_к_архиву, размер_байт, время_сек).
        """
        timestamp = time.strftime('%Y%m%d_%H%M%S')
        ext = fmt.replace('.', '_')  # 'tar.gz' -> 'tar_gz'
        name = f"backup_{timestamp}.{ext}"
        path = os.path.join(target_dir, name)
        os.makedirs(target_dir, exist_ok=True)
        start = time.perf_counter()
        if fmt == 'zip':
            with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED, compresslevel=compresslevel) as zf:
                for bf in file_list:
                    zf.write(bf.abs_path, bf.rel_path)
        elif fmt == 'tar.gz':
            with tarfile.open(path, 'w:gz', compresslevel=compresslevel) as tf:
                for bf in file_list:
                    tf.add(bf.abs_path, bf.rel_path)
        elif fmt == 'tar.bz2':
            with tarfile.open(path, 'w:bz2', compresslevel=compresslevel) as tf:
                for bf in file_list:
                    tf.add(bf.abs_path, bf.rel_path)
        else:
            raise ArchiveError(f"Unsupported format: {fmt}")
        elapsed = time.perf_counter() - start
        size = os.path.getsize(path)
        return path, size, elapsed

    def extract_archive(self, archive_path, destination, members=None):
        """Извлекает архив (или указанные файлы) в каталог."""
        os.makedirs(destination, exist_ok=True)
        if archive_path.endswith('.zip') or archive_path.endswith('.tar_gz') or archive_path.endswith('.tar_bz2'):
            # Определяем реальный формат по расширению
            if '.zip' in archive_path:
                with zipfile.ZipFile(archive_path, 'r') as zf:
                    if members:
                        zf.extractall(destination, members=members)
                    else:
                        zf.extractall(destination)
            elif '.tar' in archive_path:
                with tarfile.open(archive_path, 'r:*') as tf:
                    if members:
                        tf.extractall(destination, members=members)
                    else:
                        tf.extractall(destination)
        else:
            raise ArchiveError(f"Unknown archive type: {archive_path}")

    def list_archive(self, archive_path):
        """Возвращает список имён файлов в архиве."""
        if '.zip' in archive_path:
            with zipfile.ZipFile(archive_path, 'r') as zf:
                return zf.namelist()
        elif '.tar' in archive_path:
            with tarfile.open(archive_path, 'r:*') as tf:
                return tf.getnames()
        return []