#!/usr/bin/env python3
"""
Скрипт для автоматизированного тестирования производительности.
Запускает резервное копирование с различными параметрами и записывает результаты в CSV.
"""
import os
import sys
import csv
import time
import shutil
import tempfile
from config import ConfigManager
from core import BackupCore
from logger_setup import setup_logging
from restore import RestoreEngine

def benchmark(config_path, output_csv):
    config = ConfigManager(config_path)
    logger = setup_logging('benchmark.log', 'INFO')
    core = BackupCore(config, logger)
    formats = ['zip', 'tar.gz', 'tar.bz2']
    levels = [0, 1, 3, 5, 7, 9]
    with open(output_csv, 'w', newline='') as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow(['format', 'level', 'create_time', 'archive_size', 'compression_ratio'])
        for fmt in formats:
            for lvl in levels:
                # Переопределяем конфигурацию на ходу
                overrides = [('backup', 'archive_format', fmt), ('backup', 'compression_level', str(lvl))]
                cfg = ConfigManager(config_path, overrides)
                core = BackupCore(cfg, logger)
                start = time.perf_counter()
                success = core.run_backup('full')
                if not success:
                    print(f"Backup failed for {fmt} level {lvl}")
                    continue
                # Получаем данные из последней записи каталога
                catalog_path = cfg.catalog_path
                import json
                with open(catalog_path) as f:
                    cat = json.load(f)
                last = cat['entries'][-1]
                create_time = time.perf_counter() - start
                writer.writerow([fmt, lvl, f"{create_time:.2f}", last['archive_size'],
                                 f"{last['archive_size'] / sum(os.path.getsize(f) for f in ...):.2f}"])
    print(f"Benchmark finished, results in {output_csv}")

if __name__ == '__main__':
    if len(sys.argv) < 3:
        print("Usage: python benchmark.py config.ini results.csv")
        sys.exit(1)
    benchmark(sys.argv[1], sys.argv[2])