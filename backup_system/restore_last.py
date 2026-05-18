#!/usr/bin/env python3
"""
Восстановление из последней (самой свежей) резервной копии.
Использование:
  python restore_last.py --config config.ini [--target ./restored_data]
"""
import argparse
import sys
from config import ConfigManager
from restore import RestoreEngine
from logger_setup import setup_logging
import json
import os

def main():
    parser = argparse.ArgumentParser(description='Restore latest backup')
    parser.add_argument('--config', required=True, help='Path to INI config file')
    parser.add_argument('--target', default='./restored_data',
                        help='Destination directory (default: ./restored_data)')
    args = parser.parse_args()

    # Загружаем конфиг
    try:
        config = ConfigManager(args.config)
    except Exception as e:
        print(f"Configuration error: {e}")
        sys.exit(1)

    logger = setup_logging('backup_restore.log', 'INFO',
                           log_to_console=True, log_to_syslog=False)

    # Ищем последнюю копию в служебном журнале
    catalog_path = config.catalog_path
    if not os.path.exists(catalog_path):
        print("Catalog file not found. No backups available.")
        sys.exit(1)

    with open(catalog_path, 'r', encoding='utf-8') as f:
        catalog = json.load(f)

    entries = catalog.get('entries', [])
    if not entries:
        print("No backup entries in catalog. Run a backup first.")
        sys.exit(1)

    # Сортируем по дате и берём самую позднюю
    entries.sort(key=lambda x: x['timestamp'])
    latest = entries[-1]
    latest_date = latest['timestamp']
    print(f"Latest backup: {latest['type']} at {latest_date}")

    # Восстанавливаем на эту дату
    restorer = RestoreEngine(config, logger)
    try:
        restorer.restore_full(latest_date, args.target)
        print(f"Full restore completed to '{args.target}'")
    except Exception as e:
        print(f"Restore failed: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main()