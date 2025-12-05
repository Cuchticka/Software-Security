# Alternatívy fragmentov pre kódovanie bitov

Každá dvojica predstavuje dva syntakticky odlišné, no funkčne rovnaké spôsoby zápisu.
Výber verzie predstavuje uloženie bitu:

### 1. Ekvivalentné priradenia

Bit 0:
```bash
  x = x + 1
```

Bit 1:
```bash
  x += 1
``` 
### 2. Reverzné poradie v podmienke

Bit 0:
```bash
  if a == b:
```

Bit 1:
```bash
  if b == a:
```

### 3. Rôzne spôsoby inkrementácie

Bit 0:
```bash
  i = i + 1
```

Bit 1:
```bash
  i += 1
```
### 4. Logicky ekvivalentné podmienky

Bit 0:
```bash
  if x > 0:
```

Bit 1:
```bash
  if not (x <= 0):
```
### 5. Dve formy nastavenia boolean hodnoty

Bit 0:
```bash
  flag = True
```

Bit 1:
```bash
  flag = not False
```
### 6. Ekvivalentné návratové hodnoty

Bit 0:
```bash
  return x
```

Bit 1:
```bash
  return (x)
```
### 7. Rôzne spôsoby výpočtu dĺžky

Bit 0:
```bash
  n = len(items)
```

Bit 1:
```bash
    n = sum(1 for _ in items)
```
### 8. Získanie hodnoty z dict-u

Bit 0:
```bash
    value = config.get("threshold", 10)
```

Bit 1:
```bash
  value = config["threshold"] if "threshold" in config else 10
```
### 9. Poradie importov v module


Bit 0:
```bash
  import sys
  import os
```

Bit 1:
```bash
  import os
  import sys
```

### 10. Kontrola prázdnosti

Bit 0:
```bash
  if items:
      ...
```

Bit 1:
```bash
  if len(items) > 0:
      ...
```