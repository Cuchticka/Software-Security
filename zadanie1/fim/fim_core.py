import json
import fcntl
from pathlib import Path

from utils.crypto_utils import ensure_keys, sha256, sign_data, verify_signature
from utils.db_utils import init_db, load_baseline, save_baseline, log_event, close_db
from utils.html_utils import load_meniny_data, generate_dynamic_html, inject_dynamic_html


class FIMSystem:
    def __init__(self, config_path: str):
        self._load_config(config_path)

        self.private_key, self.public_key = ensure_keys(
            self.config["private_key"], self.config["public_key"]
        )

        self.db = init_db(self.config["database"])
        self.meniny_data = load_meniny_data(self.config["meniny_data"])

    def _load_config(self, path: str):
        with open(path, "r", encoding="utf-8") as f:
            self.config = json.load(f)

    def run_integrity_check(self):
        """Wrapper for verify_integrity."""
        return self.verify_integrity()

    def run_daily_update(self):
        """Daily update with integrity check first."""

        html_path = Path(self.config["html_file"])

        with open(html_path, 'r+b') as f:
            fcntl.flock(f.fileno(), fcntl.LOCK_EX)
            try:
                # read current content for integrity check
                content = f.read()
                current_hash = sha256(content)
                baseline = load_baseline(self.db, str(html_path))

                if not baseline:
                    log_event(self.db, str(html_path), "verify", "missing_baseline")
                    return

                old_hash, signature = baseline

                # verify integrity
                if old_hash != current_hash or not verify_signature(self.public_key, old_hash.encode(), signature):
                    log_event(self.db, str(html_path), "verify", "modified", old_hash, current_hash)
                    return

                log_event(self.db, str(html_path), "verify", "ok")

                # update HTML
                html = content.decode("utf-8")
                new_block = generate_dynamic_html(self.meniny_data)
                updated_html = inject_dynamic_html(html, self.config["dynamic_div_id"], new_block)

                # write updated content
                f.seek(0)
                f.write(updated_html.encode("utf-8"))
                f.truncate()

                # update baseline
                new_hash = sha256(updated_html.encode("utf-8"))
                signature = sign_data(self.private_key, new_hash.encode("utf-8"))
                save_baseline(self.db, str(html_path), new_hash, signature)
                log_event(self.db, str(html_path), "update", "ok")

            finally:
                fcntl.flock(f.fileno(), fcntl.LOCK_UN)

    def create_initial_baseline(self):
        """Create initial baseline with file locking."""

        html_path = Path(self.config["html_file"])

        if not html_path.exists():
            raise FileNotFoundError(f"HTML súbor {html_path} neexistuje!")

        try:
            with open(html_path, 'r+b') as f:
                fcntl.flock(f.fileno(), fcntl.LOCK_EX) # exclusive lock
                try:
                    content = f.read()
                    file_hash = sha256(content)
                    signature = sign_data(self.private_key, file_hash.encode("utf-8"))

                    save_baseline(self.db, str(html_path), file_hash, signature)
                    log_event(self.db, str(html_path), "baseline_created", "success")

                    return str(html_path)
                finally:
                    fcntl.flock(f.fileno(), fcntl.LOCK_UN) # release lock
        except Exception as e:
            log_event(self.db, str(html_path), "baseline_created", "error")
            raise

    def create_baseline(self):
        html_path = Path(self.config["html_file"])
        html = html_path.read_text(encoding="utf-8")

        file_hash = sha256(html.encode("utf-8"))
        signature = sign_data(self.private_key, file_hash.encode("utf-8"))

        save_baseline(self.db, str(html_path), file_hash, signature)
        log_event(self.db, str(html_path), "baseline", "ok")

    def verify_integrity(self):
        html_path = Path(self.config["html_file"])
        html = html_path.read_text(encoding="utf-8")

        current_hash = sha256(html.encode("utf-8"))
        baseline = load_baseline(self.db, str(html_path))

        if not baseline:
            log_event(self.db, str(html_path), "verify", "missing_baseline")
            return False

        old_hash, signature = baseline

        if old_hash == current_hash and verify_signature(self.public_key, old_hash.encode(), signature):
            log_event(self.db, str(html_path), "verify", "ok")
            return True

        log_event(self.db, str(html_path), "verify", "modified", old_hash, current_hash)
        return False

    def update_html(self):
        html_path = Path(self.config["html_file"])
        html = html_path.read_text(encoding="utf-8")

        new_block = generate_dynamic_html(self.meniny_data)
        updated_html = inject_dynamic_html(html, self.config["dynamic_div_id"], new_block)

        html_path.write_text(updated_html, encoding="utf-8")

        new_hash = sha256(updated_html.encode("utf-8"))
        signature = sign_data(self.private_key, new_hash.encode("utf-8"))

        save_baseline(self.db, str(html_path), new_hash, signature)
        log_event(self.db, str(html_path), "update", "ok")

    def close(self):
        close_db(self.db)