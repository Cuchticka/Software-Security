# File Integrity Monitoring System s generovaním slovenských menín

Systém na jednoduché monitorovanie integrity súborov doplnený o generovanie a vkladanie dynamických prvkov do HTML stránky, ktorá zobrazuje aktuálny dátum a slovenské meniny. Celé riešenie je implementované v Pythone ako modelová ukážka základných princípov monitorovania súborov a automatickej aktualizácie obsahu.

## Prehľad projektu

Tento projekt kombinuje tri kľúčové komponenty:

1. **File Integrity Monitoring (FIM)** - kryptograficky zabezpečený systém na detekciu neoprávnených zmien v súboroch
2. **Automatické generovanie obsahu** - každodenná aktualizácia prvkov HTML stránky s dátumom a meninami (možnosť online cez API alebo offline z lokálneho JSON súboru)
3. **Nepretržité monitorovanie** - watchdog systém s periodicým overovaním integrity a plánovanými aktualizáciami

### Technológie

- **Jazyk**: Python 3.12.3
- **Kryptografia**: RSA-2048 podpisy, SHA-256 hash funkcia (knižnica `cryptography`)
- **Databáza**: SQLite3 pre baseline a audit logy
- **Monitorovanie**: watchdog pre detekciu zmien súborov v reálnom čase
- **Dizajn**: Moderné CSS3 s dark theme a pekným dizajnom

## Architektúra systému

### Bezpečnostný model

Systém implementuje kryptograficky zabezpečený File Integrity Monitoring založený na týchto princípoch:

#### 1. Kryptografické zabezpečenie integrity

- **SHA-256 hash**: Každý monitorovaný súbor má vypočítaný kryptografický odtlačok
- **RSA-2048 digitálny podpis**: Hash je podpísaný privátnym kľúčom, čo zabezpečuje autenticitu a integritu baseline
- **Asymetrická kryptografia**: Používame pár kľúčov (private/public), kde privátny kľúč podpisuje a verejný overuje

#### 2. Proces overovania integrity

```
1. Načítanie aktuálneho súboru z disku
2. Výpočet SHA-256 hash z obsahu
3. Načítanie baseline z databázy (starý hash + podpis)
4. Porovnanie hashov:
   - Zhodujú sa? → Pokračuj
   - Líšia sa? → MODIFIED
5. Overenie RSA podpisu:
   - Platný? → INTEGRITY OK
   - Neplatný? → SIGNATURE INVALID (možný útok)
```

Tento dvojstupňový proces zabezpečuje, že:
- Detekujeme zmeny v obsahu súboru (hash)
- Overíme, že baseline nebola sfalšovaná (podpis)

#### 3. Atomické operácie a ochrana proti race conditions

Pri vytváraní baseline a aktualizácii súborov používame **file locking** mechanizmus:

```python
import fcntl

with open(file_path, 'r+b') as f:
    fcntl.flock(f.fileno(), fcntl.LOCK_EX)  # exkluzívny zámok
    try:
        # atomická operácia: čítanie + hash + podpis
        content = f.read()
        file_hash = sha256(content)
        signature = sign_data(private_key, file_hash)
        save_baseline(db, file_path, file_hash, signature)
    finally:
        fcntl.flock(f.fileno(), fcntl.LOCK_UN)  # uvoľnenie zámku
```

**Výhody atomického prístupu:**
- Zabráňuje súbežnému prístupu viacerých procesov
- Eliminuje race conditions pri čítaní/zápise
- Zabezpečuje konzistenciu medzi súborom a baseline
- Garantuje, že hash zodpovedá presne tomu obsahu, ktorý bol podpísaný

### Modulárna štruktúra

```
.
├── fim_core.py              # Jadro FIM systému
├── watcher.py               # Watchdog daemon
├── utils/
│   ├── crypto_utils.py      # Kryptografické funkcie
│   ├── db_utils.py          # Databázové operácie
│   └── html_utils.py        # Generovanie HTML
├── config.json              # Konfigurácia
└── monitored_site/
    ├── index.html           # Monitorovaná stránka
    └── meniny.json          # Lokálny meninový súbor
```

## Inštalácia

### Závislosti

Závislosti sa dajú nainštalovať dvomi spôsobmi, buď priamo cez _pip_, alebo pomocou requirements.txt.

**Priama inštalácia:**
```bash
pip install cryptography watchdog
```

**Alebo pomocou requirements.txt:**
```bash
pip install -r requirements.txt
```


### Inicializácia projektu

Projekt je možné inicializovať manuálne alebo automaticky.
Pri spustení `watcher.py` prebehne kompletná inicializácia (vytvorenie kľúčov, databázy aj baseline) bez potreby ďalších krokov.

**Manuálna inicializácia:**

1. Vytvorenie RSA kľúčov a databázy:

```bash
python3 fim_core.py
```

2. Vytvorenie počiatočného baseline:

```bash
python3 -c "from fim_core import FIMSystem; fim = FIMSystem('config.json'); fim.create_initial_baseline()"
```

## Použitie

### Základné operácie

#### Manuálna kontrola integrity

```bash
python3 -c "from fim_core import FIMSystem; fim = FIMSystem('config.json'); print('OK' if fim.verify_integrity() else 'FAIL')"
```

#### Manuálna aktualizácia HTML

```bash
python3 -c "from fim_core import FIMSystem; fim = FIMSystem('config.json'); fim.run_daily_update()"
```

#### Spustenie watchdog daemonu

```bash
python3 watcher.py
```

Alebo s vlastnou konfiguráciou:

```bash
python3 watcher.py /path/to/config.json
```

### Watchdog režim

Watcher poskytuje tri typy monitorovania:

1. **Periodické kontroly integrity** - každých N sekúnd (tie sú nastaviteľné v config)
2. **Plánované aktualizácie** - v presne definovaných časoch (napr. 00:17, 03:00) alebo presne o polnoci, ak je využitá externá API služba
3. **Real-time monitorovanie** - detekcia zmien súborov pomocou watchdog alebo pollingu

#### Správanie watchera

- Pri spustení overí existenciu baseline (ak neexistuje, vytvorí)
- Pravidelne kontroluje integritu (podľa `check_interval_seconds`)
- V čase definovanom v `update_times` vykoná plánovanú aktualizáciu (alebo o polnoci pri využití API)
- Pred každou aktualizáciou overí integritu
- Ak integrita zlyhá, aktualizácia sa nevykoná a je zaznamenaná chyba

## Konfigurácia

### config.json

```json
{
    "html_file": "../monitored_site/index.html",
    "meniny_data": "../monitored_site/meniny.json",
    "database": "fim.db",
    "log_file": "fim.log",
    "private_key": "private_key.pem",
    "public_key": "public_key.pem",
    "smtp_server": "smtp.gmail.com",
    "smtp_port": 587,
    "smtp_user": "your_email@gmail.com",
    "smtp_password": "your_app_password",
    "alert_email": "admin@example.com",
    "dynamic_div_id": "dynamic-content",
    "use_external_api": false,
    "check_interval_seconds": 120,
    "update_times": ["00:17", "03:00", "18:30"] // príklady časov pre plánované aktualizácie
}
```

### Parametre

- **html_file**: Cesta k monitorovanému HTML súboru
- **meniny_data**: JSON súbor s databázou slovenských menín
- **database**: SQLite databáza pre baseline a logy
- **log_file**: Súbor pre textové logy
- **private_key / public_key**: RSA kľúče pre podpisovanie
- **smtp_***: Nastavenia pre email notifikácie (budúca funkcionalita)
- **dynamic_div_id**: ID elementu v HTML, kde sa vkladá generovaný obsah
- **check_interval_seconds**: Interval periodických kontrol (v sekundách)
- **update_times**: Zoznam časov pre plánované aktualizácie (formát "HH:MM")

## Databázová štruktúra

### Tabuľka: baselines

```sql
CREATE TABLE baselines (
    file_path TEXT PRIMARY KEY,
    hash TEXT NOT NULL,
    signature TEXT NOT NULL,
    created_at TEXT DEFAULT (datetime('now')),
    updated_at TEXT DEFAULT (datetime('now'))
);
```

### Tabuľka: audit_log

```sql
CREATE TABLE audit_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TEXT DEFAULT (datetime('now')),
    file_path TEXT,
    action TEXT,
    status TEXT,
    old_hash TEXT,
    new_hash TEXT
);
```

## Dizajn webovej stránky

Vygenerovaná HTML stránka využíva moderný, minimalistický dizajn:

### Vizuálne vlastnosti

- **Dark theme**: Tmavé pozadie (#24272F) pre príjemné zobrazenie
- **Gradient efekty**: Jemné tiene a glow efekty pre text
- **Responzívny dizajn**: Prispôsobí sa rôznym veľkostiam obrazoviek
- **Typografia**: Segoe UI font s rôznymi váhami pre hierarchiu
- **Farebná paleta**:
  - Zelená (#4ade80) pre meniny - symbolizuje sviatok
  - Modrá (#8b9dc3) pre popisné texty
  - Biela (#ffffff) pre dátum

### Štruktúra

**Preddefinovaný HTML súbor s dynamickým prvkom pripraveným na vloženie generovaného výstupu:**
```html
<body>
    <div class="card">
        <div id="dynamic-content">
        <!-- Sem sa vkladá dynamický obsah -->
        <div class="date">Načítavam...</div>
        <div class="meniny-label">Meniny má:</div>
        <div class="meniny-name">...</div>
    </div>
    </div>
</body>
```

**HTML štruktúra s ukážkou už vloženého generovanýého dynamického prvku:**
```html
<div class="card">
    <div id="dynamic-content">
        <div class="date">Sobota, 29. november 2025</div>
        <div class="meniny-label">Meniny má:</div>
        <div class="meniny-name">Vratislav</div>
    </div>
</div>
```

Obsah v `#dynamic-content` je každý deň regenerovaný s aktuálnymi údajmi.

## Bezpečnostné aspekty

### Ochrana proti útokom

1. **Detekcia neoprávnených zmien**: Každá modifikácia súboru je detekovaná
2. **Ochrana baseline**: Digitálny podpis znemožňuje falšovanie baseline v databáze
3. **Audit trail**: Všetky operácie sú logované do databázy, logovacieho súboru aj terminálu s časovými značkami
4. **Atomické operácie**: File locking zabezpečuje konzistenciu dát

### Scenáre útokov

| Scenár                      | Reakcia systému         | Dôvod |
|-----------------------------|-------------------------|-------|
| Zmena HTML súboru           | Deteguje zmenu          | Hash sa zmení |
| Modifikácia baseline v DB   | Deteguje manipuláciu    | Podpis nebude validný |
| Nahradenie celého DB súboru | Deteguje neplatný obsah | Nové baseline nemajú platný podpis |
| TOCTOU útok*                | Zabraňuje útoku         | File locking zabezpečuje atomicitu |

*TOCTOU (Time-of-Check to Time-of-Use) je chyba spôsobená tým, že stav súboru alebo zdroja sa overí v čase kontroly, ale medzi kontrolou a jeho použitím sa stav môže zmeniť, čo môže viesť k neočakávaným výsledkom.

## Workflow systému

### Denná aktualizácia

```
1. Watcher čaká na definovaný čas (napr. 00:17)
2. Overenie integrity pred aktualizáciou:
   - Načítanie aktuálneho HTML
   - Výpočet hashu
   - Porovnanie s baseline
   - Overenie podpisu
3. Ak integrita OK:
   - Generovanie nového obsahu (dátum + meniny)
   - Injektovanie do HTML
   - Zápis na disk
   - Výpočet nového hashu
   - Podpísanie novým podpisom
   - Uloženie nového baseline
4. Ak integrita FAIL:
   - Aktualizácia sa neprevede
   - Log error
```

### Periodická kontrola

```
1. Každých N sekúnd (check_interval_seconds)
2. Načítanie súboru z disku
3. Výpočet SHA-256 hash
4. Porovnanie s baseline
5. Overenie RSA podpisu
6. Log výsledku (OK/FAIL)
```

## Logovanie

Systém loguje všetky dôležité udalosti:

```
2025-11-29 00:17:00 [INFO] === SCHEDULED UPDATE: 00:17 ===
2025-11-29 00:17:00 [INFO] Verifying integrity before update...
2025-11-29 00:17:01 [INFO] Integrity OK - proceeding with update...
2025-11-29 00:17:01 [INFO] Update completed successfully
```

Logy sú zapisované:
- Do konzoly (stdout)
- Do súboru (fim.log)
- Do databázy (audit_log tabuľka)

## Rozšíriteľnosť

Systém je navrhnutý modulárne a umožňuje jednoduché rozšírenia:

### Pridanie nového monitorovaného súboru

1. Pridať cestu do config.json
2. Vytvoriť baseline pre nový súbor
3. Watcher automaticky začne monitorovať

### Integrácia email notifikácií

SMTP konfigurácia je už pripravená v config.json, stačí implementovať `send_alert()` funkciu v `utils/email_utils.py`.

### Vlastné generátory obsahu

HTML generovanie je oddelené v `utils/html_utils.py`, čo umožňuje jednoduché vytvorenie vlastných generátorov.

## Technické detaily

### Výkon

- Hash operácia: ~1ms pre typický HTML súbor
- RSA podpis: ~5ms (2048-bit kľúč)
- Overenie podpisu: ~1ms
- Databázový dotaz: <1ms

### Kapacita

- SQLite databáza: teoreticky neobmedzený počet baseline
- Audit log: periodické čistenie starších záznamov je na réži používateľa
- File locking: podporuje ľubovoľný počet súbežných procesov

## Troubleshooting

### Watchdog sa nespustí

Problém: `ModuleNotFoundError: No module named 'watchdog'`

Riešenie:
```bash
pip install watchdog
```

### Integrita stále zlyháva

Problém: Po každej aktualizácii zlyháva ďalšia kontrola integrity

Riešenie: Uistite sa, že watcher má výhradný prístup k súboru. Nekontrolujte ani nemodifikujte súbor manuálne počas behu watchera.

### Baseline neexistuje

Problém: `missing_baseline` v logoch

Riešenie:
```bash
python3 -c "from fim_core import FIMSystem; fim = FIMSystem('config.json'); fim.create_initial_baseline()"
```

## Licencia a autori

Tento projekt bol vytvorený ako demonštrácia pokročilých konceptov v oblasti:
- File Integrity Monitoring
- Kryptografického podpisovania
- Atomických operácií a race condition prevention
- Automatizovaného generovania obsahu
- Moderného web dizajnu

Systém nie je pripravený na produkčné nasadenie a zrejme nespĺňa štandardy enterprise bezpečnosti.

Autori: Badovská Monika, Hamborová Simona, Hovancová Slávka, TUKE 

Licencia: MIT License

Copyright ©  2025 TUKE