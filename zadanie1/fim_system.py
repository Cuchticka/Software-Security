#!/usr/bin/env python3
"""
File Integrity Monitoring System s priamym vkladaním do existujúceho HTML
Autor: FIM System
Verzia: 3.0
"""

import os
import sys
import json
import hashlib
import sqlite3
import logging
import smtplib
import re
import threading
from datetime import datetime
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Dict, Optional, Tuple

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa, padding
from cryptography.hazmat.backends import default_backend


class SecurityError(Exception):
    """Výnimka pre bezpečnostné porušenia"""
    def __init__(self, message, hash_old=None, hash_new=None):
        self.message = message
        self.hash_old = hash_old
        self.hash_new = hash_new
        super().__init__(self.message)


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
            "meniny_data": "meniny.json",
            "dynamic_div_id": "dynamic-content",
            "use_external_api": False
        }

        if os.path.exists(self.config_file):
            with open(self.config_file, 'r', encoding='utf-8') as f:
                loaded_config = json.load(f)
                default_config.update(loaded_config)
        else:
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

        with open(self.private_key_path, 'wb') as f:
            f.write(self.private_key.private_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PrivateFormat.PKCS8,
                encryption_algorithm=serialization.NoEncryption()
            ))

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
        # Lock to serialize DB access when the connection is used from
        # multiple threads (watcher runs checks/updates on different threads).
        self.lock = threading.RLock()
        self._initialize_database()

    def _initialize_database(self):
        """Vytvorí databázové tabuľky"""
        # Allow the SQLite connection to be used across threads and rely on
        # our own lock to serialize access.
        self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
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
        with self.lock:
            cursor = self.conn.cursor()
            cursor.execute('''
                INSERT OR REPLACE INTO file_baseline (file_path, hash, signature, updated_at)
                VALUES (?, ?, ?, CURRENT_TIMESTAMP)
            ''', (file_path, file_hash, signature))
            self.conn.commit()

    def get_baseline(self, file_path: str) -> Optional[Tuple[str, bytes]]:
        """Získa baseline súboru"""
        with self.lock:
            cursor = self.conn.cursor()
            cursor.execute('SELECT hash, signature FROM file_baseline WHERE file_path = ?', (file_path,))
            result = cursor.fetchone()
            return result if result else None

    def log_event(self, file_path: str, event_type: str, status: str,
                  hash_old: str = None, hash_new: str = None, message: str = None):
        """Zaloguje udalosť"""
        with self.lock:
            cursor = self.conn.cursor()
            cursor.execute('''
                INSERT INTO integrity_log (file_path, event_type, hash_old, hash_new, status, message)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (file_path, event_type, hash_old, hash_new, status, message))
            self.conn.commit()

    def close(self):
        """Zatvorí databázové spojenie"""
        with self.lock:
            if self.conn:
                try:
                    self.conn.close()
                finally:
                    self.conn = None


class HTMLContentGenerator:
    """Generátor dynamického obsahu pre HTML"""

    def __init__(self, meniny_file: str, use_external_api: bool = False):
        self.meniny_file = meniny_file
        self.use_external_api = use_external_api
        self.meniny_data = self._load_meniny()

    def _load_meniny(self) -> Dict:
        """Načíta údaje o meninách"""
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
        """Získa meniny pre daný dátum"""
        month = str(date.month)
        day = str(date.day)

        if month in self.meniny_data and day in self.meniny_data[month]:
            return self.meniny_data[month][day]
        return "Bez mena"

    def generate_dynamic_content(self) -> str:
        """Vygeneruje dynamický obsah pre vloženie do DIV"""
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
        """Vloží dynamický obsah do existujúceho HTML súboru"""
        if not os.path.exists(html_file):
            raise FileNotFoundError(f"HTML súbor {html_file} neexistuje!")

        # Načítaj existujúci HTML
        with open(html_file, 'r', encoding='utf-8') as f:
            html_content = f.read()

        # Vygeneruj nový dynamický obsah
        new_content = self.generate_dynamic_content()

        # Nájdi začiatok target divu
        start_pattern = f'<div id="{div_id}">'
        start_idx = html_content.find(start_pattern)

        if start_idx == -1:
            raise ValueError(f"DIV s id='{div_id}' nebol nájdený v HTML súbore!")

        # Začni hľadať od konca otváraceho tagu
        search_start = start_idx + len(start_pattern)

        # Počítaj vnorené divy
        depth = 1
        i = search_start

        while i < len(html_content) and depth > 0:
            # Hľadaj ďalší otváracú alebo zatváraciu značku
            next_open = html_content.find('<div', i)
            next_close = html_content.find('</div>', i)

            # Ak niet zatváracej značky, chyba
            if next_close == -1:
                raise ValueError(f"Nezatvorený DIV s id='{div_id}'!")

            # Ak je otváracá značka bližšie ako zatváracá
            if next_open != -1 and next_open < next_close:
                depth += 1
                i = next_open + 4
            else:
                depth -= 1
                if depth == 0:
                    # Našli sme správnu zatváraciu značku
                    end_idx = next_close
                    break
                i = next_close + 6

        # Zostav nový HTML
        updated_html = (
                html_content[:start_idx] +
                f'<div id="{div_id}">\n{new_content}\n    </div>' +
                html_content[end_idx + 6:]  # +6 pre dĺžku '</div>'
        )

        # Ulož aktualizovaný HTML
        with open(html_file, 'w', encoding='utf-8') as f:
            f.write(updated_html)

        return html_file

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
        self.content_gen = HTMLContentGenerator(self.config.meniny_data, self.config.use_external_api)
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

    def update_and_sign(self) -> str:
        """Aktualizuje HTML a podpíše ho"""
        self.logger.info("Spúšťam aktualizáciu HTML súboru...")

        try:
            # Vlož nový obsah do HTML
            html_file = self.content_gen.inject_content_into_html(
                self.config.html_file,
                self.config.dynamic_div_id
            )
            self.logger.info(f"HTML súbor aktualizovaný: {html_file}")

            # Načítaj obsah
            with open(html_file, 'rb') as f:
                content = f.read()

            # Vypočítaj hash
            file_hash = self.crypto.calculate_hash(content)

            # Podpíš
            signature = self.crypto.sign_data(content)

            # Ulož baseline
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
        """Overí integritu súboru"""
        self.logger.info("Spúšťam kontrolu integrity...")
        html_file = self.config.html_file

        if not os.path.exists(html_file):
            error_msg = f"Súbor {html_file} neexistuje!"
            self.logger.error(error_msg)
            self.db.log_event(html_file, "CHECK", "ERROR", None, None, "Súbor neexistuje")
            raise SecurityError(error_msg)

        # Načítaj baseline
        baseline = self.db.get_baseline(html_file)
        if not baseline:
            self.logger.warning("Baseline neexistuje. Vytváram nový...")
            self.update_and_sign()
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
                error_msg = "NEAUTORIZOVANÁ ZMENA SÚBORU DETEKOVANÁ!"
                self.logger.error(error_msg)
                self.db.log_event(html_file, "CHECK", "CHANGED_UNAUTHORIZED",
                                  baseline_hash, current_hash,
                                  "Neautorizovaná zmena (neplatný podpis)")

                # Odošli alert
                self.alert.send_alert(
                    "Neautorizovaná zmena súboru",
                    f"Súbor {html_file} bol neoprávnene zmenený!\n\n"
                    f"Baseline hash: {baseline_hash}\n"
                    f"Aktuálny hash: {current_hash}\n\n"
                    f"Podpis súboru je neplatný!"
                )

                # Vyhoď výnimku, aby sa zastavila aktualizácia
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
        """Vytvorí prvotný baseline bez zmeny obsahu súboru

        Používa sa pri prvom spustení - len podpíše existujúci súbor
        bez generovania nového obsahu.
        """
        import fcntl

        self.logger.info("Vytváram prvotný baseline...")
        html_file = self.config.html_file

        if not os.path.exists(html_file):
            raise FileNotFoundError(f"HTML súbor {html_file} neexistuje! Vytvorte ho najprv.")

        try:
            with open(html_file, 'r+b') as f:
                # Získaj exkluzívny zámok
                try:
                    fcntl.flock(f.fileno(), fcntl.LOCK_EX)
                except Exception as e:
                    self.logger.error(f"Nepodarilo sa získať zámok: {e}")
                    raise

                try:
                    # Prečítaj existujúci obsah (BEZ ZMENY)
                    f.seek(0)
                    current_content = f.read()

                    # Vypočítaj hash
                    file_hash = self.crypto.calculate_hash(current_content)

                    # Podpíš
                    signature = self.crypto.sign_data(current_content)

                    # Ulož baseline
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
        """Denná aktualizácia - aktualizuje obsah"""
        self.logger.info("=== DENNÁ AKTUALIZÁCIA ===")

        try:
            # Explicitná kontrola integrity pred aktualizáciou
            integrity_ok = self.verify_integrity()

            if integrity_ok:
                self.update_and_sign()
                self.logger.info("=== AKTUALIZÁCIA DOKONČENÁ ===")
            else:
                # Tento kód by sa nikdy nemal vykonať, pretože verify_integrity()
                # vyhodí výnimku v prípade problému, ale pre istotu:
                self.logger.error("=== AKTUALIZÁCIA ZRUŠENÁ - ZLYHANIE INTEGRITY ===")

        except SecurityError as e:
            self.logger.error(f"=== AKTUALIZÁCIA ZRUŠENÁ - BEZPEČNOSTNÝ PROBLÉM: {e.message} ===")
            raise  # Znovu vyhodenie výnimky, aby ju zachytil watcher
        except Exception as e:
            self.logger.error(f"=== AKTUALIZÁCIA ZLYHALA: {str(e)} ===")
            raise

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

    parser = argparse.ArgumentParser(description='File Integrity Monitoring System v3.0')
    parser.add_argument('--update', action='store_true',
                        help='Aktualizuje HTML súbor a podpíše ho')
    parser.add_argument('--check', action='store_true',
                        help='Skontroluje integritu súboru')
    parser.add_argument('--config', default='config.json',
                        help='Cesta ku konfiguračnému súboru')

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