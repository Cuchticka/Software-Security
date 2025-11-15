# File Integrity Monitoring s generovaním menín

Systém generuje každý deň `index.html` s aktuálnym dátumom a slovenskými meninami a kontroluje integritu súborov.

## Inštalácia

```bash
pip install cryptography
```
## Použitie
Generovanie HTML a baseline
``` bash
python3 fim_system.py --generate
```

Kontrola integrity
``` bash
python3 fim_system.py --check
```

Použitie vlastného config súboru
``` bash
python3 fim_system.py --generate --config /cesta/k/config.json
```

## Súbory po prvom spustení
``` bash
.
├─ fim_system.py     # hlavný Python skript
├─ index.html        # vygenerovaná stránka s dátumom a meninami
├─ config.json       # konfigurácia systému
├─ meniny.json       # databáza slovenských menín
├─ private_key.pem   # privátny RSA kľúč
├─ public_key.pem    # verejný RSA kľúč
├─ fim.db            # databáza baseline a audit logov
└─ fim.log           # log súbor
```

## Konfigurácia
``` json
{
    "html_file": "index.html",
    "database": "fim.db",
    "log_file": "fim.log",
    "smtp_server": "smtp.gmail.com",
    "smtp_port": 587,
    "smtp_user": "vas_email@gmail.com",
    "smtp_password": "vase_app_heslo",
    "alert_email": "admin@example.com"
}
```

## Ako to funguje

- `--generate`: vytvorí HTML s dátumom a meninami, vypočíta SHA-256 hash, podpíše privátnym kľúčom, uloží baseline do databázy

- `--check`: načíta baseline, porovná hash, overí podpis, pri zmene odošle email alert