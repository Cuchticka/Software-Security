#!/usr/bin/env python3
import json
import logging
import os
import signal
import sys
import threading
import time
from datetime import datetime, date
from typing import List

from zadanie1.archived.fim_core import FIMSystem

try:
    from watchdog.observers import Observer
    from watchdog.events import FileSystemEventHandler
    _HAS_WATCHDOG = True
except Exception:
    Observer = None
    FileSystemEventHandler = object
    _HAS_WATCHDOG = False


DEFAULT_CONFIG = {
    "check_interval_seconds": 300,
    "update_times": ["03:00"],
    "config_file": "config.json",
    "watch_paths": [],
    "watch_debounce_seconds": 2
}


def load_config(path: str) -> dict:
    if not os.path.exists(path):
        with open(path, "w", encoding="utf-8") as f:
            json.dump(DEFAULT_CONFIG, f, indent=4, ensure_ascii=False)
        return DEFAULT_CONFIG.copy()

    with open(path, "r", encoding="utf-8") as f:
        try:
            cfg = json.load(f)
        except Exception:
            return DEFAULT_CONFIG.copy()

    out = DEFAULT_CONFIG.copy()
    out.update(cfg)
    uts = out.get("update_times")
    if isinstance(uts, str):
        out["update_times"] = [uts]
    elif isinstance(uts, list):
        out["update_times"] = uts
    else:
        out["update_times"] = DEFAULT_CONFIG["update_times"]

    return out


class Watcher:
    def __init__(self, config_path: str = "config.json"):
        self.config_path = config_path
        self.config = load_config(config_path)

        self.logger = logging.getLogger("fim-watcher")
        self.logger.setLevel(logging.INFO)

        self.stop_event = threading.Event()
        self.fim = FIMSystem(config_file=self.config_path)

        self.check_interval = int(self.config.get("check_interval_seconds", 300))
        self.update_times: List[str] = [t.strip() for t in self.config.get("update_times", ["03:00"]) if t and isinstance(t, str)]
        self.last_update_dates = {t: None for t in self.update_times}

        self.watch_paths: List[str] = [p for p in self.config.get("watch_paths", []) if isinstance(p, str) and p]
        self.watch_debounce_seconds = float(self.config.get("watch_debounce_seconds", 2))
        self._last_watch_run = {}
        self._observer = None
        self._polling_thread = None
        self._watched_mtimes = {}

    def start(self):
        self.logger.info("Starting watcher: checks every %s seconds, updates at %s", self.check_interval, self.update_times)

        try:
            baseline = self.fim.db.get_baseline(self.fim.config.html_file)
            if not baseline:
                self.logger.info("No baseline found - creating initial baseline from existing file...")
                self.fim.create_initial_baseline()
                self.logger.info("Initial baseline created successfully")
            else:
                self.logger.info("Baseline exists - verifying integrity...")
                ok = self.fim.run_integrity_check()
                if ok:
                    self.logger.info("Initial integrity check: OK")
                else:
                    self.logger.warning("Initial integrity check: FAILED")
        except Exception:
            self.logger.exception("Error during initialization")

        self.check_thread = threading.Thread(target=self._run_checks_loop, name="check-loop", daemon=True)
        self.check_thread.start()

        if self.watch_paths:
            if not _HAS_WATCHDOG:
                self.logger.warning("watch_paths configured but watchdog is not installed; using polling fallback for file changes")
                try:
                    self._start_polling()
                except Exception:
                    self.logger.exception("Failed to start polling file watcher")
            else:
                try:
                    self._start_observer()
                except Exception:
                    self.logger.exception("Failed to start filesystem observer")

        try:
            self._run_update_loop()
        except KeyboardInterrupt:
            self.logger.info("Interrupted by user")
        finally:
            self.stop()

    def stop(self):
        self.logger.info("Stopping watcher...")
        self.stop_event.set()
        try:
            if self._observer:
                self._observer.stop()
                self._observer.join(timeout=2)
        except Exception:
            pass
        try:
            if self._polling_thread and self._polling_thread.is_alive():
                self._polling_thread.join(timeout=2)
        except Exception:
            pass
        try:
            if hasattr(self, "check_thread") and self.check_thread.is_alive():
                self.check_thread.join(timeout=2)
        except Exception:
            pass
        try:
            self.fim.close()
        except Exception:
            pass
        self.logger.info("Watcher stopped")

    def _run_checks_loop(self):
        while not self.stop_event.is_set():
            try:
                self.logger.info("Running scheduled integrity check...")
                ok = self.fim.run_integrity_check()
                self.logger.info("Integrity check result: %s", "OK" if ok else "FAIL")
            except Exception as e:
                self.logger.exception("Error during integrity check: %s", e)

            for _ in range(int(self.check_interval)):
                if self.stop_event.is_set():
                    return
                time.sleep(1)

    def _run_update_loop(self):
        self.logger.info("Entering update loop")
        while not self.stop_event.is_set():
            now = datetime.now()
            current_time = now.strftime("%H:%M")
            for t in self.update_times:
                if current_time == t:
                    last = self.last_update_dates.get(t)
                    if last != date.today():
                        try:
                            self.logger.info("Scheduled update time reached (%s). Checking integrity before update...", t)
                            integrity_ok = self.fim.run_integrity_check()
                            if integrity_ok:
                                self.logger.info("Integrity check OK. Proceeding with update...")
                                self.fim.run_daily_update()
                                self.last_update_dates[t] = date.today()
                                self.logger.info("Update completed for %s", t)
                            else:
                                self.logger.error("INTEGRITY CHECK FAILED: Update aborted!")
                                self.last_update_dates[t] = date.today()
                        except Exception as e:
                            from zadanie1.archived.fim_core import SecurityError
                            if isinstance(e, SecurityError):
                                self.logger.error("BEZPEČNOSTNÁ CHYBA: Aktualizácia zablokovaná kvôli kompromitovanému súboru!")
                                self.last_update_dates[t] = date.today()
                            else:
                                self.logger.exception("Error during scheduled update")
            for _ in range(60):
                if self.stop_event.is_set():
                    return
                time.sleep(1)

    def _start_observer(self):
        if not _HAS_WATCHDOG:
            return

        class _Handler(FileSystemEventHandler):
            def __init__(self, parent: 'Watcher'):
                self.parent = parent

            def on_modified(self, event):
                try:
                    self.parent._on_file_event(event.src_path)
                except Exception:
                    self.parent.logger.exception("Error handling file event")

            def on_created(self, event):
                try:
                    self.parent._on_file_event(event.src_path)
                except Exception:
                    self.parent.logger.exception("Error handling file event")

        event_handler = _Handler(self)
        obs = Observer()
        for p in self.watch_paths:
            path = os.path.abspath(p)
            if os.path.isdir(path):
                obs.schedule(event_handler, path, recursive=False)
            else:
                obs.schedule(event_handler, os.path.dirname(path) or '.', recursive=False)

        obs.daemon = True
        obs.start()
        self._observer = obs

    def _on_file_event(self, src_path: str):
        now = time.time()
        for p in self.watch_paths:
            abs_p = os.path.abspath(p)
            if abs_p == os.path.abspath(src_path) or os.path.basename(abs_p) == os.path.basename(src_path):
                last = self._last_watch_run.get(abs_p, 0)
                if now - last < self.watch_debounce_seconds:
                    return
                self._last_watch_run[abs_p] = now
                threading.Thread(target=self._run_check_from_watch, args=(abs_p,), daemon=True).start()

    def _start_polling(self):
        for p in self.watch_paths:
            try:
                self._watched_mtimes[os.path.abspath(p)] = os.path.getmtime(p)
            except Exception:
                self._watched_mtimes[os.path.abspath(p)] = None

        self._polling_thread = threading.Thread(target=self._run_polling_loop, name="polling-loop", daemon=True)
        self._polling_thread.start()

    def _run_polling_loop(self):
        while not self.stop_event.is_set():
            for p in self.watch_paths:
                abs_p = os.path.abspath(p)
                try:
                    mtime = os.path.getmtime(abs_p)
                except Exception:
                    mtime = None

                last_mtime = self._watched_mtimes.get(abs_p)
                if last_mtime is None:
                    self._watched_mtimes[abs_p] = mtime
                else:
                    if mtime is not None and last_mtime is not None and mtime != last_mtime:
                        now = time.time()
                        if now - self._last_watch_run.get(abs_p, 0) >= self.watch_debounce_seconds:
                            self._last_watch_run[abs_p] = now
                            threading.Thread(target=self._run_check_from_watch, args=(abs_p,), daemon=True).start()
                        self._watched_mtimes[abs_p] = mtime
                    elif mtime is not None and last_mtime is None:
                        now = time.time()
                        if now - self._last_watch_run.get(abs_p, 0) >= self.watch_debounce_seconds:
                            self._last_watch_run[abs_p] = now
                            threading.Thread(target=self._run_update_from_watch, args=(abs_p,), daemon=True).start()
                        self._watched_mtimes[abs_p] = mtime

            for _ in range(1):
                if self.stop_event.is_set():
                    return
                time.sleep(1)

    def _run_check_from_watch(self, path: str):
        try:
            self.logger.info("File change detected (%s) - running integrity check...", path)
            result = self.fim.run_integrity_check()
            self.logger.info("Integrity check from file change completed: %s", "OK" if result else "FAIL")
        except Exception:
            self.logger.exception("Error during integrity check triggered by file change")


def main():
    cfg_path = "config.json"
    if len(sys.argv) > 1:
        cfg_path = sys.argv[1]

    watcher = Watcher(config_path=cfg_path)

    def _sig_handler(signum, frame):
        watcher.logger.info("Signal %s received, shutting down", signum)
        watcher.stop()
        sys.exit(0)

    signal.signal(signal.SIGINT, _sig_handler)
    signal.signal(signal.SIGTERM, _sig_handler)

    watcher.start()


if __name__ == "__main__":
    main()
