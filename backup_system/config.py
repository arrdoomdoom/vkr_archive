import os
import configparser
import logging

class ConfigError(Exception):
    """Исключение при ошибках конфигурации."""
    pass

class ConfigManager:
    """Загрузка и валидация параметров из INI-файла."""

    DEFAULTS = {
        'run_mode': 'manual',
        'catalog_file': 'backup_catalog.json',
        'backup_method': 'full',
        'archive_format': 'zip',
        'compression_level': 6,
        'source_dirs': '.',
        'target_dir': './backups',
        'max_full': 10,
        'max_differential': 10,
        'max_incremental': 30,
        'retention_days': 0,
        'log_file': 'backup.log',
        'log_level': 'INFO',
        'log_to_console': 'no',
        'log_to_syslog': 'no',
        'notify_on': 'never',
        'smtp_server': 'localhost',
        'smtp_port': 25,
        'smtp_use_tls': 'no',
        'smtp_user': '',
        'smtp_password': '',
        'email_from': '',
        'email_to': ''
    }

    VALID_METHODS = {'full', 'differential', 'incremental'}
    VALID_FORMATS = {'zip', 'tar.gz', 'tar.bz2'}
    VALID_LOG_LEVELS = {'DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL'}
    VALID_NOTIFY = {'always', 'on_error', 'never'}
    VALID_RUN_MODES = {'manual', 'daemon'}

    def __init__(self, path=None, overrides=None):
        self._cfg = configparser.ConfigParser()
        # Установка значений по умолчанию
        self._cfg['DEFAULT'] = self.DEFAULTS
        if path and os.path.exists(path):
            try:
                self._cfg.read(path, encoding='utf-8')
            except configparser.Error as e:
                raise ConfigError(f"Error reading config file: {e}")
        elif path and not os.path.exists(path):
            # Файл не существует – используем умолчания с предупреждением
            print(f"Warning: Config file '{path}' not found, using defaults.")
        # Применяем переопределения из командной строки
        if overrides:
            self._apply_overrides(overrides)
        self._validate()

    def _apply_overrides(self, overrides):
        """Применяет переопределения параметров (словарь)."""
        for section, key, value in overrides:
            if not self._cfg.has_section(section) and section != 'DEFAULT':
                self._cfg.add_section(section)
            self._cfg.set(section, key, str(value))

    def _validate(self):
        """Проверяет корректность значений."""
        # Метод копирования
        method = self._cfg.get('backup', 'method', fallback='full')
        if method not in self.VALID_METHODS:
            raise ConfigError(f"Invalid backup method: {method}. Allowed: {self.VALID_METHODS}")
        # Формат архива
        fmt = self._cfg.get('backup', 'archive_format', fallback='zip')
        if fmt not in self.VALID_FORMATS:
            raise ConfigError(f"Invalid archive format: {fmt}. Allowed: {self.VALID_FORMATS}")
        # Уровень сжатия
        level = self._cfg.getint('backup', 'compression_level', fallback=6)
        if not (0 <= level <= 9):
            raise ConfigError("compression_level must be between 0 and 9")
        # Логирование
        log_level = self._cfg.get('logging', 'log_level', fallback='INFO')
        if log_level not in self.VALID_LOG_LEVELS:
            raise ConfigError(f"Invalid log level: {log_level}")
        # Уведомления
        notify = self._cfg.get('notification', 'notify_on', fallback='never')
        if notify not in self.VALID_NOTIFY:
            raise ConfigError(f"Invalid notify_on value: {notify}")
        # Режим работы
        run_mode = self._cfg.get('general', 'run_mode', fallback='manual')
        if run_mode not in self.VALID_RUN_MODES:
            raise ConfigError(f"Invalid run_mode: {run_mode}")
        # Исходные каталоги
        src = self._cfg.get('backup', 'source_dirs', fallback='.')
        self.source_dirs_list = [d.strip() for d in src.split(',') if d.strip()]
        if not self.source_dirs_list:
            raise ConfigError("No source directories specified.")
        # Целевой каталог (может не существовать)
        self.target_dir = self._cfg.get('storage', 'target_dir', fallback='./backups')
        # Остальные числовые параметры
        self.max_full = self._cfg.getint('storage', 'max_full', fallback=10)
        self.max_differential = self._cfg.getint('storage', 'max_differential', fallback=10)
        self.max_incremental = self._cfg.getint('storage', 'max_incremental', fallback=30)
        self.retention_days = self._cfg.getint('storage', 'retention_days', fallback=0)

    # Удобные свойства для доступа к часто используемым параметрам
    @property
    def backup_method(self):
        return self._cfg.get('backup', 'method', fallback='full')

    @property
    def archive_format(self):
        return self._cfg.get('backup', 'archive_format', fallback='zip')

    @property
    def compression_level(self):
        return self._cfg.getint('backup', 'compression_level', fallback=6)

    @property
    def source_dirs(self):
        return self._cfg.get('backup', 'source_dirs', fallback='.')

    @property
    def run_mode(self):
        return self._cfg.get('general', 'run_mode', fallback='manual')

    @property
    def catalog_path(self):
        fname = self._cfg.get('general', 'catalog_file', fallback='backup_catalog.json')
        return os.path.join(self.target_dir, fname)

    @property
    def log_file(self):
        return self._cfg.get('logging', 'log_file', fallback='backup.log')

    @property
    def log_level(self):
        return self._cfg.get('logging', 'log_level', fallback='INFO')

    @property
    def log_to_console(self):
        return self._cfg.getboolean('logging', 'log_to_console', fallback=False)

    @property
    def log_to_syslog(self):
        return self._cfg.getboolean('logging', 'log_to_syslog', fallback=False)

    @property
    def notify_on(self):
        return self._cfg.get('notification', 'notify_on', fallback='never')

    @property
    def smtp_config(self):
        return {
            'server': self._cfg.get('notification', 'smtp_server', fallback='localhost'),
            'port': self._cfg.getint('notification', 'smtp_port', fallback=25),
            'use_tls': self._cfg.getboolean('notification', 'smtp_use_tls', fallback=False),
            'user': self._cfg.get('notification', 'smtp_user', fallback=''),
            'password': self._cfg.get('notification', 'smtp_password', fallback=''),
            'from': self._cfg.get('notification', 'email_from', fallback=''),
            'to': self._cfg.get('notification', 'email_to', fallback='')
        }

    @property
    def retention(self):
        return {
            'max_full': self.max_full,
            'max_differential': self.max_differential,
            'max_incremental': self.max_incremental,
            'retention_days': self.retention_days
        }