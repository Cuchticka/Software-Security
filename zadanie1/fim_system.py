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
from datetime import datetime
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Dict, Optional, Tuple
import threading
import urllib.request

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
            # Try to fetch the name server-side from the embed URL. This will
            # attempt a plain HTTP GET and a simple regex extraction. If the
            # widget requires client-side JS to render the name, this may fail
            # and return an empty string.
            name = self.fetch_meniny_name_from_embed()
            # If we got nothing, leave the field empty (client may fill it),
            # otherwise insert the extracted name directly.
            dynamic_content = f'''        <div class="date">{date_str}</div>
        <div class="meniny-label">Meniny má:</div>
        <div class="meniny-name">{name}</div>'''
        else:
            dynamic_content = f'''        <div class="date">{date_str}</div>
        <div class="meniny-label">Meniny má:</div>
        <div class="meniny-name">{meniny}</div>'''

        return dynamic_content

    def fetch_meniny_name_from_embed(self) -> str:
        """Attempt to fetch the meniny name from the external embed URL.

        This performs a simple HTTP GET and searches the response HTML for an
        element with class `calwid_name1` or id `calwid_name1`. If the embed
        requires client-side rendering (JS) this may return an empty string.
        """
        url = "https://calendar.zoznam.sk/embed1/sk/sk/"
        try:
            with urllib.request.urlopen(url, timeout=5) as resp:
                html = resp.read().decode('utf-8', errors='ignore')

            # Try class-based match first
            m = re.search(r'class=["\']calwid_name1["\'][^>]*>([^<]+)<', html)
            if m:
                return m.group(1).strip()

            # Try id-based match
            m = re.search(r'id=["\']calwid_name1["\'][^>]*>([^<]+)<', html)
            if m:
                return m.group(1).strip()

            # Try a looser search for the token calwid_name1 followed by text
            m = re.search(r'calwid_name1[^>]*>\s*([^<\n]+)', html)
            if m:
                return m.group(1).strip()
        except Exception:
            # Network or parsing error — return empty and let the caller decide
            return ""

        return ""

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
            # Always verify integrity before updating. Do NOT create a baseline
            # during this check; if the check fails, abort the update to avoid
            # overwriting a potentially tampered file.
            html_file = self.config.html_file
            ok = self._verify_integrity(create_baseline_if_missing=False)
            if not ok:
                self.logger.error("Aborting update: integrity check failed")
                self.db.log_event(html_file, "UPDATE", "ABORTED", None, None,
                                  "Aborted update because integrity check failed")
                # send alert about attempted update while integrity is compromised
                try:
                    self.alert.send_alert("Update aborted - integrity issue",
                                         f"Update aborted for {html_file} because integrity check failed.")
                except Exception:
                    self.logger.exception("Failed to send alert about aborted update")
                raise RuntimeError("Integrity check failed - update aborted")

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
        return self._verify_integrity(create_baseline_if_missing=True)

    def _verify_integrity(self, create_baseline_if_missing: bool = True) -> bool:
        """Internal integrity check. If create_baseline_if_missing is True,
        a missing baseline will cause an automatic baseline creation via
        update_and_sign(). If False, the check will fail when baseline is
        missing (useful to prevent accidental baseline creation before an
        update)."""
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
            if create_baseline_if_missing:
                self.logger.warning("Baseline neexistuje. Vytváram nový...")
                self.update_and_sign()
                return True
            else:
                self.logger.error("Baseline neexistuje. Kontrola zlyhala (baseline missing)")
                self.db.log_event(html_file, "CHECK", "ERROR", None, None,
                                  "Baseline neexistuje")
                return False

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
                    f"Súbor {html_file} bol neoprávnene zmenený!\n\n"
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
        """Denná aktualizácia - aktualizuje obsah"""
        self.logger.info("=== DENNÁ AKTUALIZÁCIA ===")
        self.update_and_sign()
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