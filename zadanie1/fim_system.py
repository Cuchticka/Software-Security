#!/usr/bin/env python3
"""
File Integrity Monitoring System s generovaním HTML stránky s meninami
Autor: FIM System
Verzia: 1.0
"""

import os
import sys
import json
import hashlib
import sqlite3
import logging
import smtplib
from datetime import datetime
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from pathlib import Path
from typing import Dict, Optional, Tuple

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa, padding
from cryptography.hazmat.backends import default_backend


class Config:
    """Konfiguračná trieda pre FIM systém"""

    def __init__(self, config_file: str = "config.json"):
        self.config_file = config_file
        self.load_config()

    def load_config(self):
        """Načíta konfiguráciu zo súboru"""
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
            "meniny_data": "meniny.json"
        }

        if os.path.exists(self.config_file):
            with open(self.config_file, 'r', encoding='utf-8') as f:
                loaded_config = json.load(f)
                default_config.update(loaded_config)
        else:
            # Vytvor default config
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(default_config, f, indent=4, ensure_ascii=False)

        self.__dict__.update(default_config)


class CryptoManager:
    """Správa kryptografických operácií"""

    def __init__(self, private_key_path: str, public_key_path: str):
        self.private_key_path = private_key_path
        self.public_key_path = public_key_path
        self.private_key = None
        self.public_key = None
        self._initialize_keys()

    def _initialize_keys(self):
        """Inicializuje kryptografické klúče"""
        if not os.path.exists(self.private_key_path) or not os.path.exists(self.public_key_path):
            self._generate_keys()
        else:
            self._load_keys()

    def _generate_keys(self):
        """Vygeneruje nový pár RSA klúčov"""
        self.private_key = rsa.generate_private_key(
            public_exponent=65537,
            key_size=2048,
            backend=default_backend()
        )
        self.public_key = self.private_key.public_key()

        # Ulož privátny klúč
        with open(self.private_key_path, 'wb') as f:
            f.write(self.private_key.private_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PrivateFormat.PKCS8,
                encryption_algorithm=serialization.NoEncryption()
            ))

        # Ulož verejný klúč
        with open(self.public_key_path, 'wb') as f:
            f.write(self.public_key.public_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PublicFormat.SubjectPublicKeyInfo
            ))

    def _load_keys(self):
        """Načíta existujúce klúče"""
        with open(self.private_key_path, 'rb') as f:
            self.private_key = serialization.load_pem_private_key(
                f.read(),
                password=None,
                backend=default_backend()
            )

        with open(self.public_key_path, 'rb') as f:
            self.public_key = serialization.load_pem_public_key(
                f.read(),
                backend=default_backend()
            )

    def sign_data(self, data: bytes) -> bytes:
        """Podpíše data privátnym klúčom"""
        signature = self.private_key.sign(
            data,
            padding.PKCS1v15(),
            hashes.SHA256()
        )
        return signature

    def verify_signature(self, data: bytes, signature: bytes) -> bool:
        """Overí podpis verejným klúčom"""
        try:
            self.public_key.verify(
                signature,
                data,
                padding.PKCS1v15(),
                hashes.SHA256()
            )
            return True
        except Exception:
            return False

    @staticmethod
    def calculate_hash(data: bytes) -> str:
        """Vypočíta SHA256 hash"""
        return hashlib.sha256(data).hexdigest()


class DatabaseManager:
    """Správa databázy pre FIM"""

    def __init__(self, db_path: str):
        self.db_path = db_path
        self.conn = None
        self._initialize_database()

    def _initialize_database(self):
        """Vytvorí databázové tabuľky"""
        self.conn = sqlite3.connect(self.db_path)
        cursor = self.conn.cursor()

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS file_baseline (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                file_path TEXT UNIQUE NOT NULL,
                hash TEXT NOT NULL,
                signature BLOB NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS integrity_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                file_path TEXT NOT NULL,
                event_type TEXT NOT NULL,
                hash_old TEXT,
                hash_new TEXT,
                status TEXT NOT NULL,
                message TEXT,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        self.conn.commit()

    def save_baseline(self, file_path: str, file_hash: str, signature: bytes):
        """Uloží baseline súboru"""
        cursor = self.conn.cursor()
        cursor.execute('''
            INSERT OR REPLACE INTO file_baseline (file_path, hash, signature, updated_at)
            VALUES (?, ?, ?, CURRENT_TIMESTAMP)
        ''', (file_path, file_hash, signature))
        self.conn.commit()

    def get_baseline(self, file_path: str) -> Optional[Tuple[str, bytes]]:
        """Získa baseline súboru"""
        cursor = self.conn.cursor()
        cursor.execute('SELECT hash, signature FROM file_baseline WHERE file_path = ?', (file_path,))
        result = cursor.fetchone()
        return result if result else None

    def log_event(self, file_path: str, event_type: str, status: str,
                  hash_old: str = None, hash_new: str = None, message: str = None):
        """Zaloguje udalosť"""
        cursor = self.conn.cursor()
        cursor.execute('''
            INSERT INTO integrity_log (file_path, event_type, hash_old, hash_new, status, message)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (file_path, event_type, hash_old, hash_new, status, message))
        self.conn.commit()

    def close(self):
        """Zatvorí databázové spojenie"""
        if self.conn:
            self.conn.close()


class HTMLGenerator:
    """Generátor HTML stránky s meninami"""

    def __init__(self, meniny_file: str):
        self.meniny_file = meniny_file
        self.meniny_data = self._load_meniny()

    def _load_meniny(self) -> Dict:
        """Načíta údaje o meninách"""
        default_meniny = {
            "1": {"1": "Nový rok", "2": "Alexandra", "3": "Daniela"},
            "11": {"15": "Leopold", "16": "Agnesa", "17": "Klaudia"}
            # Doplniť všetky dni v roku
        }

        if os.path.exists(self.meniny_file):
            with open(self.meniny_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        else:
            with open(self.meniny_file, 'w', encoding='utf-8') as f:
                json.dump(default_meniny, f, indent=4, ensure_ascii=False)
            return default_meniny

    def get_meniny_for_date(self, date: datetime) -> str:
        """Získa meniny pre daný dátum"""
        month = str(date.month)
        day = str(date.day)

        if month in self.meniny_data and day in self.meniny_data[month]:
            return self.meniny_data[month][day]
        return "Bez mena"

    def generate_html(self, output_file: str) -> str:
        """Vygeneruje HTML súbor"""
        now = datetime.now()
        day_names_sk = ["Pondelok", "Utorok", "Streda", "Štvrtok", "Piatok", "Sobota", "Nedeľa"]
        day_name = day_names_sk[now.weekday()]

        date_str = f"{day_name}, {now.day}. {self._get_month_name(now.month)} {now.year}"
        meniny = self.get_meniny_for_date(now)

        html_content = f'''<!DOCTYPE html>
<html lang="sk">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Dátum a Meniny - {now.strftime("%d.%m.%Y")}</title>
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}

        body {{
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: #24272F;
            min-height: 100vh;
            display: flex;
            justify-content: center;
            align-items: center;
            padding: 20px;
        }}

        .card {{
            background: #24272F;
            border-radius: 20px;
            padding: 60px 100px;
            box-shadow: 40px 40px 96px rgba(0, 0, 0, 0.5);
            text-align: center;
            min-width: 700px;
        }}

        .date {{
            color: #ffffff;
            font-size: 2em;
            font-weight: 300;
            margin-bottom: 30px;
            letter-spacing: 1px;
        }}

        .meniny-label {{
            color: #8b9dc3;
            font-size: 1.2em;
            margin-bottom: 15px;
            text-transform: uppercase;
            letter-spacing: 2px;
            font-weight: 300;
        }}

        .meniny-name {{
            color: #4ade80;
            font-size: 3em;
            font-weight: 600;
            text-shadow: 0 0 30px rgba(74, 222, 128, 0.5);
            letter-spacing: 2px;
        }}
    </style>
</head>
<body>
    <div class="card">
        <div class="date">{date_str}</div>
        <div class="meniny-label">Meniny má:</div>
        <div class="meniny-name">{meniny}</div>
    </div>
</body>
</html>'''

        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(html_content)

        return output_file

    @staticmethod
    def _get_month_name(month: int) -> str:
        """Vráti slovenský názov mesiaca"""
        months = {
            1: "január", 2: "február", 3: "marec", 4: "apríl",
            5: "máj", 6: "jún", 7: "júl", 8: "august",
            9: "september", 10: "október", 11: "november", 12: "december"
        }
        return months.get(month, "")


class AlertManager:
    """Správa alertov"""

    def __init__(self, config: Config, logger: logging.Logger):
        self.config = config
        self.logger = logger

    def send_alert(self, subject: str, message: str):
        """Odošle email alert"""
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
    """Hlavný systém File Integrity Monitoring"""

    def __init__(self, config_file: str = "config.json"):
        self.config = Config(config_file)
        self._setup_logging()
        self.crypto = CryptoManager(self.config.private_key, self.config.public_key)
        self.db = DatabaseManager(self.config.database)
        self.html_gen = HTMLGenerator(self.config.meniny_data)
        self.alert = AlertManager(self.config, self.logger)

    def _setup_logging(self):
        """Nastaví logovanie"""
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(self.config.log_file, encoding='utf-8'),
                logging.StreamHandler(sys.stdout)
            ]
        )
        self.logger = logging.getLogger(__name__)

    def generate_and_sign(self) -> str:
        """Vygeneruje HTML a podpíše ho"""
        self.logger.info("Spúšťam generovanie HTML súboru...")

        # Vygeneruj HTML
        html_file = self.html_gen.generate_html(self.config.html_file)
        self.logger.info(f"HTML súbor vygenerovaný: {html_file}")

        # Načítaj obsah
        with open(html_file, 'rb') as f:
            content = f.read()

        # Vypočítaj hash
        file_hash = self.crypto.calculate_hash(content)

        # Podpíš
        signature = self.crypto.sign_data(content)

        # Ulož baseline
        self.db.save_baseline(html_file, file_hash, signature)
        self.db.log_event(html_file, "GENERATE", "SUCCESS", None, file_hash,
                          "Súbor vygenerovaný a podpísaný")

        self.logger.info(f"Súbor podpísaný. Hash: {file_hash[:16]}...")

        return html_file

    def verify_integrity(self) -> bool:
        """Overí integritu súboru"""
        self.logger.info("Spúšťam kontrolu integrity...")

        html_file = self.config.html_file

        if not os.path.exists(html_file):
            self.logger.error(f"Súbor {html_file} neexistuje!")
            self.db.log_event(html_file, "CHECK", "ERROR", None, None,
                              "Súbor neexistuje")
            return False

        # Načítaj baseline
        baseline = self.db.get_baseline(html_file)
        if not baseline:
            self.logger.warning("Baseline neexistuje. Vytváram nový...")
            self.generate_and_sign()
            return True

        baseline_hash, baseline_signature = baseline

        # Načítaj aktuálny súbor
        with open(html_file, 'rb') as f:
            current_content = f.read()

        current_hash = self.crypto.calculate_hash(current_content)

        # Porovnaj hash
        if current_hash != baseline_hash:
            # Overí podpis
            if self.crypto.verify_signature(current_content, baseline_signature):
                self.logger.info("Súbor sa zmenil, ale podpis je platný (plánovaná zmena)")
                self.db.log_event(html_file, "CHECK", "CHANGED_AUTHORIZED",
                                  baseline_hash, current_hash,
                                  "Autorizovaná zmena (platný podpis)")
                return True
            else:
                self.logger.error("NEAUTORIZOVANÁ ZMENA SÚBORU DETEKOVANÁ!")
                self.db.log_event(html_file, "CHECK", "CHANGED_UNAUTHORIZED",
                                  baseline_hash, current_hash,
                                  "Neautorizovaná zmena (neplatný podpis)")

                # Odošli alert
                self.alert.send_alert(
                    "Neautorizovaná zmena súboru",
                    f"Súbor {html_file} byl neoprávnene zmenený!\n\n"
                    f"Baseline hash: {baseline_hash}\n"
                    f"Aktuálny hash: {current_hash}\n\n"
                    f"Podpis súboru je neplatný!"
                )

                return False
        else:
            self.logger.info("Integrita súboru OK")
            self.db.log_event(html_file, "CHECK", "OK", baseline_hash, current_hash,
                              "Integrita v poriadku")
            return True

    def run_daily_update(self):
        """Denná aktualizácia - vygeneruje nový súbor"""
        self.logger.info("=== DENNÁ AKTUALIZÁCIA ===")
        self.generate_and_sign()
        self.logger.info("=== AKTUALIZÁCIA DOKONČENÁ ===")

    def run_integrity_check(self):
        """Spustí kontrolu integrity"""
        self.logger.info("=== KONTROLA INTEGRITY ===")
        result = self.verify_integrity()
        self.logger.info("=== KONTROLA DOKONČENÁ ===")
        return result

    def close(self):
        """Zatvorí systém"""
        self.db.close()


def main():
    """Hlavná funkcia"""
    import argparse

    parser = argparse.ArgumentParser(description='File Integrity Monitoring System')
    parser.add_argument('--generate', action='store_true',
                        help='Vygeneruje nový HTML súbor a podpíše ho')
    parser.add_argument('--check', action='store_true',
                        help='Skontroluje integritu súboru')
    parser.add_argument('--config', default='config.json',
                        help='Cesta ku konfiguračnému súboru')

    args = parser.parse_args()

    fim = FIMSystem(args.config)

    try:
        if args.generate:
            fim.run_daily_update()
        elif args.check:
            result = fim.run_integrity_check()
            sys.exit(0 if result else 1)
        else:
            print("Použitie:")
            print("  --generate  : Vygeneruje a podpíše nový HTML súbor")
            print("  --check     : Skontroluje integritu súboru")
            print("  --config    : Cesta ku konfiguračnému súboru (default: config.json)")
    finally:
        fim.close()


if __name__ == "__main__":
    main()