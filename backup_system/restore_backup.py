#!/usr/bin/env python3
"""
Скрипт восстановления данных из резервной копии.
Использование:
  python restore_backup.py --config config.ini --date 2026-05-18T15:30:00 [--path subdir/file.txt] [--target ./restored]
"""
import argparse
import sys
from config import ConfigManager
from restore import RestoreEngine
from logger_setup import setup_logging

def main():
    parser = argparse.ArgumentParser(description='Restore from backup')
    parser.add_argument('--config', required=True, help='Path to INI config file')
    parser.add_argument('--date', required=True, help='Restore date in ISO format (YYYY-MM-DDTHH:MM:SS)')
    parser.add_argument('--path', help='Relative path to restore (file or directory). If omitted, full restore.')
    parser.add_argument('--target', default='./restored_data', help='Destination directory (default: ./restored_data)')
    args = parser.parse_args()

    # Загружаем конфигурацию
    try:
        config = ConfigManager(args.config)
    except Exception as e:
        print(f"Configuration error: {e}")
        sys.exit(1)

    # Настраиваем логирование (будет и в консоль, и в файл backup_restore.log)
    logger = setup_logging('backup_restore.log', 'INFO', log_to_console=True, log_to_syslog=False)

    # Создаём движок восстановления
    try:
        restorer = RestoreEngine(config, logger)
    except Exception as e:
        print(f"Failed to initialize restore engine: {e}")
        sys.exit(1)

    # Выполняем восстановление
    try:
        if args.path:
            # Выборочное восстановление файла или папки
            success = restorer.restore_file(args.date, args.path, args.target)
            if success:
                print(f"Restored '{args.path}' to '{args.target}'")
            else:
                print(f"'{args.path}' not found in backup chain up to {args.date}")
        else:
            # Полное восстановление на заданную дату
            restorer.restore_full(args.date, args.target)
            print(f"Full restore completed to '{args.target}'")
    except Exception as e:
        print(f"Restore failed: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main()