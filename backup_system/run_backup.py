#!/usr/bin/env python3
"""
Главный скрипт для запуска резервного копирования.
Использование:
  python run_backup.py --config config.ini [--method full|differential|incremental]
"""
import argparse
import sys
from config import ConfigManager, ConfigError
from logger_setup import setup_logging
from core import BackupCore
from scheduler import Scheduler

def main():
    parser = argparse.ArgumentParser(description='Backup System')
    parser.add_argument('--config', required=True, help='Path to INI config file')
    parser.add_argument('--method', choices=['full', 'differential', 'incremental'], help='Override backup method')
    args = parser.parse_args()

    overrides = []
    if args.method:
        overrides.append(('backup', 'method', args.method))

    try:
        config = ConfigManager(args.config, overrides)
    except ConfigError as e:
        print(f"Configuration error: {e}")
        sys.exit(1)

    # Настройка логирования
    logger = setup_logging(config.log_file, config.log_level,
                           config.log_to_console, config.log_to_syslog)
    # Создаём ядро и планировщик
    core = BackupCore(config, logger)
    sched = Scheduler(config, core, logger)
    sched.run()

if __name__ == '__main__':
    main()