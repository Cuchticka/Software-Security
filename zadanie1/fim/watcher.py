#!/usr/bin/env python3
import json
import logging
import os
import signal
import sys
import threading
import time
import smtplib
import ssl
from email.message import EmailMessage
from datetime import datetime, date
from pathlib import Path
from typing import List

from fim_core import FIMSystem
from utils.alerts import AlertManager

try:
    from watchdog.observers import Observer
    from watchdog.events import FileSystemEventHandler
    _HAS_WATCHDOG = True
except ImportError:
    Observer = None
    FileSystemEventHandler = object
    _HAS_WATCHDOG = False


class Watcher:
    def __init__(self, config_path: str = "config.json"):
        # Resolve absolute path to config
        config_dir = os.path.dirname(os.path.abspath(config_path))
        self.config_path = str(Path(config_path).resolve())

        # Load watcher-specific config
        self._load_watcher_config()

        # Setup logging first
        self._setup_logging()

        # Initialize FIM system
        self.fim = FIMSystem(self.config_path)

        # Threading control
        self.stop_event = threading.Event()
        self.check_thread = None

        # Scheduled update tracking
        self.last_update_dates = {t: None for t in self.update_times}

        # File watching (optional)
        self._observer = None
        self._polling_thread = None
        self._watched_mtimes = {}
        self._last_watch_run = {}
        # alert manager handles email / phone logging policy — instantiate with FIM config + logger
        self.alert = AlertManager(self.fim.config, self.logger)

    def _load_watcher_config(self):
        """Load watcher-specific configuration from config.json"""
        with open(self.config_path, 'r', encoding='utf-8') as f:
            config = json.load(f)

        # Extract watcher settings with defaults
        self.check_interval = int(config.get("check_interval_seconds", 300))

        # Parse update times
        update_times = config.get("update_times", ["03:00"])
        if isinstance(update_times, str):
            update_times = [update_times]
        self.update_times = [t.strip() for t in update_times if t]

        # Watch paths (optional)
        # Accept a single string for html_file and ensure watch_paths is a list
        _wp = config.get("html_file", [])
        if isinstance(_wp, str):
            self.watch_paths = [_wp]
        else:
            self.watch_paths = _wp or []
        self.watch_debounce_seconds =  2

    def _setup_logging(self):
        """Setup watcher-specific logger"""
        with open(self.config_path, 'r', encoding='utf-8') as f:
            config = json.load(f)

        self.logger = logging.getLogger("fim-watcher")
        self.logger.setLevel(logging.INFO)

        # add handlers only if not already present
        if not self.logger.handlers:
            # Console handler
            console_handler = logging.StreamHandler()
            console_handler.setFormatter(logging.Formatter(
                '%(asctime)s [%(levelname)s] %(message)s',
                datefmt='%Y-%m-%d %H:%M:%S'
            ))
            self.logger.addHandler(console_handler)

            # File handler
            file_handler = logging.FileHandler(config.get("log_file", "fim.log"), encoding='utf-8')
            file_handler.setFormatter(logging.Formatter(
                '%(asctime)s [%(levelname)s] %(message)s',
                datefmt='%Y-%m-%d %H:%M:%S'
            ))
            self.logger.addHandler(file_handler)

    def start(self):
        """Start watcher with all monitoring threads"""
        self.logger.info("=== WATCHER START ===")
        self.logger.info("Check interval: %s seconds", self.check_interval)
        self.logger.info("Update times: %s", self.update_times)

        # Initial baseline/integrity check
        self._initial_check()

        # Start periodic integrity check thread
        self.logger.info("Starting periodic check thread...")
        self.check_thread = threading.Thread(
            target=self._run_checks_loop,
            name="check-loop",
            daemon=True
        )
        self.check_thread.start()

        # Start file watching if configured
        if self.watch_paths:
            self._start_file_watching()

        # Main loop - scheduled updates
        self.logger.info("Entering scheduled update loop...")
        try:
            self._run_update_loop()
        except KeyboardInterrupt:
            self.logger.info("Interrupted by user")
        finally:
            self.stop()

    def _initial_check(self):
        """Perform initial baseline check or creation"""
        try:
            # Use utils/db_utils to load baseline
            from utils.db_utils import load_baseline

            baseline = load_baseline(self.fim.db, self.fim.config["html_file"])

            if not baseline:
                self.logger.info("No baseline found - creating initial baseline...")
                self.fim.create_initial_baseline()
                self.logger.info("Initial baseline created successfully")
            else:
                self.logger.info("Baseline exists - verifying integrity...")
                ok = self.fim.run_integrity_check()
                if ok:
                    self.logger.info("Initial integrity check: OK")
                else:
                    self.logger.warning("Initial integrity check: FAILED")
        except Exception as e:
            self.logger.exception("Error during initialization: %s", e)

    def _run_checks_loop(self):
        """Periodic integrity check loop (runs in separate thread)"""
        while not self.stop_event.is_set():
            try:
                self.logger.info("Running scheduled integrity check...")
                ok = self.fim.run_integrity_check()
                self.logger.info("Integrity check result: %s", "OK" if ok else "FAIL")
                # delegate alerting to AlertManager
                if self.alert:
                    self.alert.handle_result(ok)
            except Exception as e:
                self.logger.exception("Error during integrity check: %s", e)

            # Sleep with interrupt check
            for _ in range(self.check_interval):
                if self.stop_event.is_set():
                    return
                time.sleep(1)

    def _run_update_loop(self):
        """Main loop - scheduled updates at specific times"""
        while not self.stop_event.is_set():
            now = datetime.now()
            current_time = now.strftime("%H:%M")

            # Check each configured update time
            for update_time in self.update_times:
                if current_time == update_time:
                    # Only run once per day for this time
                    if self.last_update_dates[update_time] != date.today():
                        self._run_scheduled_update(update_time)
                        self.last_update_dates[update_time] = date.today()

            # Sleep with interrupt check
            for _ in range(60):
                if self.stop_event.is_set():
                    return
                time.sleep(1)

    def _run_scheduled_update(self, update_time: str):
        """Execute scheduled update with integrity check first"""
        try:
            self.logger.info("=== SCHEDULED UPDATE: %s ===", update_time)

            # Check integrity before update
            self.logger.info("Verifying integrity before update...")
            integrity_ok = self.fim.run_integrity_check()

            if integrity_ok:
                self.logger.info("Integrity OK - proceeding with update...")
                self.fim.run_daily_update()
                self.logger.info("Update completed successfully")
            else:
                self.logger.error("INTEGRITY CHECK FAILED - Update aborted!")

        except Exception as e:
            self.logger.exception("Error during scheduled update: %s", e)

    def _start_file_watching(self):
        """Start file system watching if watchdog is available, otherwise polling"""
        if not _HAS_WATCHDOG:
            self.logger.warning(
                "watch_paths configured but watchdog not installed - using polling fallback"
            )
            self._start_polling()
        else:
            self.logger.info("Starting filesystem observer for: %s", self.watch_paths)
            self._start_observer()

    def _start_observer(self):
        """Start watchdog observer for file system monitoring"""
        if not _HAS_WATCHDOG:
            return

        class EventHandler(FileSystemEventHandler):
            def __init__(self, watcher):
                self.watcher = watcher

            def on_modified(self, event):
                self.watcher._on_file_event(event.src_path)

            def on_created(self, event):
                self.watcher._on_file_event(event.src_path)

        try:
            handler = EventHandler(self)
            observer = Observer()

            for path in self.watch_paths:
                abs_path = os.path.abspath(path)
                if os.path.isdir(abs_path):
                    observer.schedule(handler, abs_path, recursive=False)
                else:
                    observer.schedule(handler, os.path.dirname(abs_path) or '.', recursive=False)

            observer.daemon = True
            observer.start()
            self._observer = observer
            self.logger.info("Filesystem observer started")
        except Exception as e:
            self.logger.exception("Failed to start filesystem observer: %s", e)

    def _start_polling(self):
        """Start simple polling-based file monitoring (fallback)"""
        # Initialize modification times
        for path in self.watch_paths:
            abs_path = os.path.abspath(path)
            try:
                self._watched_mtimes[abs_path] = os.path.getmtime(abs_path)
            except Exception:
                self._watched_mtimes[abs_path] = None

        # Start polling thread
        self._polling_thread = threading.Thread(
            target=self._run_polling_loop,
            name="polling-loop",
            daemon=True
        )
        self._polling_thread.start()
        self.logger.info("Polling file watcher started")

    def _run_polling_loop(self):
        """Polling loop for file change detection"""
        while not self.stop_event.is_set():
            for path in self.watch_paths:
                abs_path = os.path.abspath(path)

                try:
                    current_mtime = os.path.getmtime(abs_path)
                except Exception:
                    current_mtime = None

                last_mtime = self._watched_mtimes.get(abs_path)

                # Detect change
                if last_mtime is not None and current_mtime is not None:
                    if current_mtime != last_mtime:
                        self._on_file_event(abs_path)
                        self._watched_mtimes[abs_path] = current_mtime

            # Check every second
            time.sleep(1)

    def _on_file_event(self, src_path: str):
        """Handle file change event with debouncing"""
        now = time.time()

        # Check if this path matches any watched path
        for watch_path in self.watch_paths:
            abs_watch = os.path.abspath(watch_path)
            abs_src = os.path.abspath(src_path)

            if abs_watch == abs_src or os.path.basename(abs_watch) == os.path.basename(abs_src):
                # Debounce check
                last_run = self._last_watch_run.get(abs_watch, 0)
                if now - last_run < self.watch_debounce_seconds:
                    return

                self._last_watch_run[abs_watch] = now

                # Run integrity check in separate thread
                threading.Thread(
                    target=self._check_after_file_change,
                    args=(abs_watch,),
                    daemon=True
                ).start()
                break

    def _check_after_file_change(self, path: str):
        """Run integrity check after detected file change"""
        try:
            self.logger.info("File change detected (%s) - running integrity check...", path)
            ok = self.fim.run_integrity_check()
            self.logger.info("Integrity check after file change: %s", "OK" if ok else "FAIL")
            # delegate alerting to AlertManager
            if self.alert:
                self.alert.handle_result(ok)
        except Exception as e:
            self.logger.exception("Error checking integrity after file change: %s", e)

    def stop(self):
        """Stop all watcher threads and cleanup"""
        self.logger.info("Stopping watcher...")
        self.stop_event.set()

        # Stop observer
        if self._observer:
            try:
                self._observer.stop()
                self._observer.join(timeout=2)
            except Exception:
                pass

        # Stop polling thread
        if self._polling_thread and self._polling_thread.is_alive():
            try:
                self._polling_thread.join(timeout=2)
            except Exception:
                pass

        # Stop check thread
        if self.check_thread and self.check_thread.is_alive():
            try:
                self.check_thread.join(timeout=2)
            except Exception:
                pass

        # Close FIM system (closes DB via utils/db_utils.close_db)
        try:
            self.fim.close()
        except Exception:
            pass

        self.logger.info("=== WATCHER STOPPED ===")


def main():
    config_path = "config.json"
    if len(sys.argv) > 1:
        config_path = sys.argv[1]

    watcher = Watcher(config_path)

    # Signal handlers
    def signal_handler(signum, frame):
        watcher.logger.info("Signal %s received - shutting down", signum)
        watcher.stop()
        sys.exit(0)

    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    # Start watcher
    watcher.start()


if __name__ == "__main__":
    main()