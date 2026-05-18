import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import logging

class Notifier:
    """Отправка уведомлений по электронной почте."""
    def __init__(self, config, logger=None):
        self.config = config
        self.logger = logger or logging.getLogger('backup.notifier')

    def send(self, subject, body):
        """Отправляет письмо, если настроено."""
        if self.config.notify_on == 'never':
            return
        smtp_cfg = self.config.smtp_config
        if not smtp_cfg['server'] or not smtp_cfg['to']:
            self.logger.warning("SMTP not configured, skipping notification.")
            return
        msg = MIMEMultipart()
        msg['From'] = smtp_cfg['from']
        msg['To'] = smtp_cfg['to']
        msg['Subject'] = subject
        msg.attach(MIMEText(body, 'plain', 'utf-8'))
        try:
            server = smtplib.SMTP(smtp_cfg['server'], smtp_cfg['port'], timeout=10)
            if smtp_cfg['use_tls']:
                server.starttls()
            if smtp_cfg['user'] and smtp_cfg['password']:
                server.login(smtp_cfg['user'], smtp_cfg['password'])
            server.sendmail(smtp_cfg['from'], [smtp_cfg['to']], msg.as_string())
            server.quit()
            self.logger.info("Notification sent successfully.")
        except Exception as e:
            self.logger.error(f"Failed to send notification: {e}")

    def send_success(self, method, file_count, size, elapsed):
        if self.config.notify_on == 'always':
            subject = f"[Backup] SUCCESS - {method}"
            body = f"Backup method: {method}\nFiles: {file_count}\nSize: {size} bytes\nDuration: {elapsed:.2f}s"
            self.send(subject, body)

    def send_failure(self, method, error_msg):
        if self.config.notify_on in ('always', 'on_error'):
            subject = f"[Backup] FAILED - {method}"
            body = f"Backup method: {method}\nError: {error_msg}"
            self.send(subject, body)