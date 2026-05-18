import logging
import logging.handlers
import sys

def setup_logging(log_file, log_level='INFO', log_to_console=False, log_to_syslog=False):
    """Настраивает корневой логгер пакета."""
    logger = logging.getLogger('backup')
    logger.setLevel(log_level)
    formatter = logging.Formatter('%(asctime)s [%(levelname)s] %(name)s: %(message)s')

    # Файловый обработчик с ротацией
    fh = logging.handlers.RotatingFileHandler(log_file, maxBytes=1_000_000, backupCount=5)
    fh.setFormatter(formatter)
    logger.addHandler(fh)

    # Консольный вывод
    if log_to_console:
        ch = logging.StreamHandler(sys.stdout)
        ch.setFormatter(formatter)
        logger.addHandler(ch)

    # Syslog (только Linux)
    if log_to_syslog and sys.platform == 'linux':
        try:
            sh = logging.handlers.SysLogHandler(address='/dev/log')
            sh.setFormatter(formatter)
            logger.addHandler(sh)
        except Exception as e:
            logger.warning(f"Cannot setup syslog: {e}")

    return logger