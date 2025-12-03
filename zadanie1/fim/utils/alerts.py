import threading
import ssl
import smtplib
from email.message import EmailMessage
from typing import Any, Dict


class AlertManager:
    """
    Manage alerting: email every `email_every` consecutive failures,
    stop after `max_alert_emails` (last email has special message),
    and log a phone notification when `phone_notify_after_emails` reached.
    """

    def __init__(self, config: Dict[str, Any], logger):
        self.config = config or {}
        self.logger = logger

        self.email_every = int(self.config.get("email_every", 3))
        self.max_alert_emails = int(self.config.get("max_alert_emails", 5))
        self.phone_notify_after_emails = int(self.config.get("phone_notify_after_emails", 5))

        # internal state
        self._error_count = 0
        self._emails_sent = 0
        self._sms_notified = False
        self._lock = threading.Lock()

    def handle_result(self, ok: bool):
        """Call on each integrity result. Sends emails according to configured policy."""
        with self._lock:
            if ok:
                self._error_count = 0
                return

            self._error_count += 1
            # send on multiples of email_every (3,6,9,...)
            if self._error_count % self.email_every != 0:
                return

            # if we've already reached max emails, skip sending
            if self._emails_sent >= self.max_alert_emails:
                # if phone notify threshold not yet logged, do so now
                if not self._sms_notified and self._emails_sent >= self.phone_notify_after_emails:
                    self._sms_notified = True
                    self.logger.info(
                        "Phone notification threshold reached (%d emails) - logging SMS/phone notification",
                        self._emails_sent,
                    )
                return

            # prepare subject/body snapshot
            is_last = (self._emails_sent + 1) >= self.max_alert_emails
            subj_suffix = " - LAST EMAIL, no further emails will be sent" if is_last else ""
            subject = f"FIM alert: integrity failure ({self._error_count} consecutive fails){subj_suffix}"
            body = (
                f"Integrity check failed {self._error_count} times consecutively for "
                f"{self.config.get('html_file')}\n\nSee logs for details.\n"
            )
            if is_last:
                body += "\nThis is the last alert email. Further email alerts will be suppressed; check logs."

            # send asynchronously
            threading.Thread(
                target=self._send_email_and_handle_post, args=(subject, body), daemon=True
            ).start()

    def _send_email_and_handle_post(self, subject: str, body: str):
        # collect SMTP config safely
        with self._lock:
            server = self.config.get("smtp_server")
            port = int(self.config.get("smtp_port", 587))
            user = self.config.get("smtp_user")
            password = self.config.get("smtp_password")
            to_addr = self.config.get("alert_email")

        if not (server and port and user and password and to_addr):
            self.logger.error("SMTP not fully configured; cannot send alert email")
            return

        msg = EmailMessage()
        msg["From"] = user
        msg["To"] = to_addr
        msg["Subject"] = subject
        msg.set_content(body)

        try:
            context = ssl.create_default_context()
            with smtplib.SMTP(server, port, timeout=15) as smtp:
                smtp.ehlo()
                if port == 587:
                    smtp.starttls(context=context)
                    smtp.ehlo()
                smtp.login(user, password)
                smtp.send_message(msg)
            self.logger.info("Alert email sent to %s", to_addr)
            # update counters and maybe log phone notify
            with self._lock:
                self._emails_sent += 1
                emails_sent = self._emails_sent
                if emails_sent >= self.phone_notify_after_emails and not self._sms_notified:
                    self._sms_notified = True
                    self.logger.info(
                        "Phone notification threshold reached (%d emails) - logging SMS/phone notification",
                        emails_sent,
                    )
        except Exception as exc:
            self.logger.exception("Failed to send alert email: %s", exc)