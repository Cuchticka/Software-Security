#!/usr/bin/env python3
import os
import sys
import json
import logging
import smtplib
from datetime import datetime
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

from typing import Dict, Optional, Tuple

from fim_crypto import CryptoManager
from fim_database import DatabaseManager


class SecurityError(Exception):
    def __init__(self, message, hash_old=None, hash_new=None):
        self.message = message
        self.hash_old = hash_old
        self.hash_new = hash_new
        super().__init__(self.message)


class Config:
    def __init__(self, config_file: str = "config.json"):
        self.config_file = config_file
        self.load_config()

    def load_config(self):
        default_config = {
            "html_file": "index.html",
            "database": "fim.db",
            "log_file": "fim.log",
            "private_key": "private_key.pem",
            "public_key": "public_key.pem",
            "smtp_server": "smtp.gmail.com",
            "smtp_port": 587,
            "smtp_user": "your_email@gmail.com",
            "smtp_password": "your_password",
            "alert_email": "admin@example.com",
            "meniny_data": "meniny.json",
            "dynamic_div_id": "dynamic-content",
            "use_external_api": False
        }

        if os.path.exists(self.config_file):
            with open(self.config_file, 'r', encoding='utf-8') as f:
                loaded = json.load(f)
                default_config.update(loaded)
        else:
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(default_config, f, indent=4, ensure_ascii=False)

        self.__dict__.update(default_config)


class HTMLContentGenerator:
    def __init__(self, meniny_file: str, use_external_api: bool = False):
        self.meniny_file = meniny_file
        self.use_external_api = use_external_api
        self.meniny_data = self._load_meniny()

    def _load_meniny(self) -> Dict:
        default_meniny = {
            "1": {"1": "Nový rok", "2": "Alexandra", "3": "Daniela"},
            "11": {"15": "Leopold", "16": "Agnesa", "17": "Klaudia"}
        }

        if os.path.exists(self.meniny_file):
            with open(self.meniny_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        else:
            with open(self.meniny_file, 'w', encoding='utf-8') as f:
                json.dump(default_meniny, f, indent=4, ensure_ascii=False)
            return default_meniny

    def get_meniny_for_date(self, date: datetime) -> str:
        month = str(date.month)
        day = str(date.day)
        if month in self.meniny_data and day in self.meniny_data[month]:
            return self.meniny_data[month][day]
        return "Bez mena"

    def generate_dynamic_content(self) -> str:
        now = datetime.now()
        day_names_sk = ["Pondelok", "Utorok", "Streda", "Štvrtok", "Piatok", "Sobota", "Nedeľa"]
        day_name = day_names_sk[now.weekday()]
        date_str = f"{day_name}, {now.day}. {self._get_month_name(now.month)} {now.year}"
        meniny = self.get_meniny_for_date(now)

        if self.use_external_api:
            dynamic_content = f'''        <div class="date">{date_str}</div>
        <div class="meniny-label">Meniny má:</div>
        <div class="meniny-name">
            <script src="https://calendar.zoznam.sk/embed1/sk/sk/" type="text/javascript"></script>
        </div>'''
        else:
            dynamic_content = f'''        <div class="date">{date_str}</div>
        <div class="meniny-label">Meniny má:</div>
        <div class="meniny-name">{meniny}</div>'''

        return dynamic_content

    def inject_content_into_html(self, html_file: str, div_id: str) -> str:
        if not os.path.exists(html_file):
            raise FileNotFoundError(f"HTML súbor {html_file} neexistuje!")

        with open(html_file, 'r', encoding='utf-8') as f:
            html_content = f.read()

        new_content = self.generate_dynamic_content()
        start_pattern = f'<div id="{div_id}">'
        start_idx = html_content.find(start_pattern)

        if start_idx == -1:
            raise ValueError(f"DIV s id='{div_id}' nebol nájdený v HTML súbore!")

        search_start = start_idx + len(start_pattern)
        depth = 1
        i = search_start
        while i < len(html_content) and depth > 0:
            next_open = html_content.find('<div', i)
            next_close = html_content.find('</div>', i)
            if next_close == -1:
                raise ValueError(f"Nezatvorený DIV s id='{div_id}'!")
            if next_open != -1 and next_open < next_close:
                depth += 1
                i = next_open + 4
            else:
                depth -= 1
                if depth == 0:
                    end_idx = next_close
                    break
                i = next_close + 6

        updated_html = (
            html_content[:start_idx] +
            f'<div id="{div_id}">\n{new_content}\n    </div>' +
            html_content[end_idx + 6:]
        )

        with open(html_file, 'w', encoding='utf-8') as f:
            f.write(updated_html)

        return html_file

    @staticmethod
    def _get_month_name(month: int) -> str:
        months = {
            1: "január", 2: "február", 3: "marec", 4: "apríl",
            5: "máj", 6: "jún", 7: "júl", 8: "august",
            9: "september", 10: "október", 11: "november", 12: "december"
        }
        return months.get(month, "")


class AlertManager:
    def __init__(self, config: Config, logger: logging.Logger):
        self.config = config
        self.logger = logger

    def send_alert(self, subject: str, message: str):
        try:
            msg = MIMEMultipart()
            msg['From'] = self.config.smtp_user
            msg['To'] = self.config.alert_email
            msg['Subject'] = f"[FIM ALERT] {subject}"

            body = f"""
            File Integrity Monitoring Alert
            ================================

            Čas: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

            {message}

            ================================
            Toto je automatická správa z FIM systému.
            """

            msg.attach(MIMEText(body, 'plain'))

            with smtplib.SMTP(self.config.smtp_server, self.config.smtp_port) as server:
                server.starttls()
                server.login(self.config.smtp_user, self.config.smtp_password)
                server.send_message(msg)

            self.logger.info(f"Alert odoslaný: {subject}")
        except Exception as e:
            self.logger.error(f"Chyba pri odosielaní alertu: {e}")


class FIMSystem:
    def __init__(self, config_file: str = "config.json"):
        self.config = Config(config_file)
        self._setup_logging()
        self.crypto = CryptoManager(self.config.private_key, self.config.public_key)
        self.db = DatabaseManager(self.config.database)
        self.content_gen = HTMLContentGenerator(self.config.meniny_data, self.config.use_external_api)
        self.alert = AlertManager(self.config, self.logger)

    def _setup_logging(self):
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(self.config.log_file, encoding='utf-8'),
                logging.StreamHandler(sys.stdout)
            ]
        )
        self.logger = logging.getLogger(__name__)

    def update_and_sign(self) -> str:
        self.logger.info("Spúšťam aktualizáciu HTML súboru...")

        try:
            html_file = self.content_gen.inject_content_into_html(
                self.config.html_file,
                self.config.dynamic_div_id
            )
            self.logger.info(f"HTML súbor aktualizovaný: {html_file}")

            with open(html_file, 'rb') as f:
                content = f.read()

            file_hash = self.crypto.calculate_hash(content)
            signature = self.crypto.sign_data(content)

            self.db.save_baseline(html_file, file_hash, signature)
            self.db.log_event(html_file, "UPDATE", "SUCCESS", None, file_hash,
                              "Súbor aktualizovaný a podpísaný")

            self.logger.info(f"Súbor podpísaný. Hash: {file_hash[:16]}...")
            return html_file
        except Exception as e:
            self.logger.error(f"Chyba pri aktualizácii: {e}")
            self.db.log_event(self.config.html_file, "UPDATE", "ERROR", None, None, str(e))
            raise

    def verify_integrity(self) -> bool:
        self.logger.info("Spúšťam kontrolu integrity...")
        html_file = self.config.html_file

        if not os.path.exists(html_file):
            error_msg = f"Súbor {html_file} neexistuje!"
            self.logger.error(error_msg)
            self.db.log_event(html_file, "CHECK", "ERROR", None, None, "Súbor neexistuje")
            raise SecurityError(error_msg)

        baseline = self.db.get_baseline(html_file)
        if not baseline:
            self.logger.warning("Baseline neexistuje. Vytváram nový...")
            self.update_and_sign()
            return True

        baseline_hash, baseline_signature = baseline

        with open(html_file, 'rb') as f:
            current_content = f.read()

        current_hash = self.crypto.calculate_hash(current_content)

        if current_hash != baseline_hash:
            if self.crypto.verify_signature(current_content, baseline_signature):
                self.logger.info("Súbor sa zmenil, ale podpis je platný (plánovaná zmena)")
                self.db.log_event(html_file, "CHECK", "CHANGED_AUTHORIZED",
                                  baseline_hash, current_hash,
                                  "Autorizovaná zmena (platný podpis)")
                return True
            else:
                error_msg = "Neautorizovaná zmena súboru detekovaná!"
                self.logger.error(error_msg)
                self.db.log_event(html_file, "CHECK", "CHANGED_UNAUTHORIZED",
                                  baseline_hash, current_hash,
                                  "Neautorizovaná zmena (neplatný podpis)")

                self.alert.send_alert(
                    "Neautorizovaná zmena súboru",
                    f"Súbor {html_file} bol neoprávnene zmenený!\n\n"
                    f"Baseline hash: {baseline_hash}\n"
                    f"Aktuálny hash: {current_hash}\n\n"
                    f"Podpis súboru je neplatný!"
                )

                raise SecurityError(
                    "Neautorizovaná zmena súboru detekovaná",
                    baseline_hash,
                    current_hash
                )
        else:
            self.logger.info("Integrita súboru OK")
            self.db.log_event(html_file, "CHECK", "OK",
                              baseline_hash, current_hash,
                              "Integrita v poriadku")
            return True

    def create_initial_baseline(self) -> str:
        import fcntl

        self.logger.info("Vytváram prvotný baseline...")
        html_file = self.config.html_file

        if not os.path.exists(html_file):
            raise FileNotFoundError(f"HTML súbor {html_file} neexistuje! Vytvorte ho najprv.")

        try:
            with open(html_file, 'r+b') as f:
                try:
                    fcntl.flock(f.fileno(), fcntl.LOCK_EX)
                except Exception as e:
                    self.logger.error(f"Nepodarilo sa získať zámok: {e}")
                    raise

                try:
                    f.seek(0)
                    current_content = f.read()
                    file_hash = self.crypto.calculate_hash(current_content)
                    signature = self.crypto.sign_data(current_content)

                    self.db.save_baseline(html_file, file_hash, signature)
                    self.db.log_event(html_file, "BASELINE_CREATED", "SUCCESS",
                                      None, file_hash,
                                      "Prvotný baseline vytvorený")

                    self.logger.info(f"Baseline vytvorený. Hash: {file_hash[:16]}...")
                    return html_file
                finally:
                    fcntl.flock(f.fileno(), fcntl.LOCK_UN)

        except Exception as e:
            self.logger.error(f"Chyba pri vytváraní baseline: {e}")
            self.db.log_event(html_file, "BASELINE_CREATED", "ERROR", None, None, str(e))
            raise

    def run_daily_update(self):
        self.logger.info("=== DENNÁ AKTUALIZÁCIA ===")
        try:
            integrity_ok = self.verify_integrity()
            if integrity_ok:
                self.update_and_sign()
                self.logger.info("=== AKTUALIZÁCIA DOKONČENÁ ===")
            else:
                self.logger.error("=== AKTUALIZÁCIA ZRUŠENÁ - ZLYHANIE INTEGRITY ===")
        except SecurityError as e:
            self.logger.error(f"=== AKTUALIZÁCIA ZRUŠENÁ - BEZPEČNOSTNÝ PROBLÉM: {e.message} ===")
            raise
        except Exception as e:
            self.logger.error(f"=== AKTUALIZÁCIA ZLYHALA: {str(e)} ===")
            raise

    def run_integrity_check(self):
        self.logger.info("=== KONTROLA INTEGRITY ===")
        result = self.verify_integrity()
        self.logger.info("=== KONTROLA DOKONČENÁ ===")
        return result

    def close(self):
        self.db.close()


def main():
    import argparse

    parser = argparse.ArgumentParser(description='File Integrity Monitoring System')
    parser.add_argument('--update', action='store_true', help='Aktualizuje HTML súbor a podpíše ho')
    parser.add_argument('--check', action='store_true', help='Skontroluje integritu súboru')
    parser.add_argument('--config', default='config.json', help='Cesta ku konfiguračnému súboru')

    args = parser.parse_args()

    fim = FIMSystem(args.config)

    try:
        if args.update:
            fim.run_daily_update()
        elif args.check:
            result = fim.run_integrity_check()
            sys.exit(0 if result else 1)
        else:
            print("Použitie:")
            print("  --update  : Aktualizuje a podpíše HTML súbor")
            print("  --check   : Skontroluje integritu súboru")
            print("  --config  : Cesta ku konfiguračnému súboru")
    finally:
        fim.close()


if __name__ == "__main__":
    main()
