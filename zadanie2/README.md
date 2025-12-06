# Alternatívy fragmentov pre kódovanie bitov

Každá dvojica predstavuje dva syntakticky odlišné, no funkčne rovnaké spôsoby zápisu.
Výber verzie predstavuje uloženie bitu:

### 1. Redundantné zátvorky pri návrate hodnoty

Bit 0:
```bash 
    return x
```

Bit 1:
```bash 
    return (x)
```
### 2. Alternatívny typ úvodzoviek

Bit 0:
```bash 
   'Hello'
```

Bit 1:
```bash 
    "Hello"
```
### 3. Poradie importov (bez závislostí)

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
### 4. Alternatívny zápis boolean hodnoty

Bit 0:
```bash 
  flag = True
```

Bit 1:
```bash 
    flag = not False
```
### 5. Logicky ekvivalentné podmienky

Bit 0:
```bash 
  if x > 0:
```

Bit 1:
```bash 
  if not (x <= 0):
```
### 6. Redundantný ternárny zápis

Bit 0:
```bash 
    val = a if cond else b
```

Bit 1:
```bash 
    val = b if not cond else a
```
### 7. Alternatívne výrazy pre dĺžku

Bit 0:
```bash 
    n = len(items)
```

Bit 1:
```bash 
    n = sum(1 for _ in items)
```
### 8. Medzery okolo operátorov priradenia

Bit 0:
```bash 
    y=x+5
```

Bit 1:
```bash 
    y = x+5
```
### 9. Medzery v argumentoch funkcie

Bit 0:
```bash 
    result = func(x,y)
```

Bit 1:
```bash 
    result = func( x , y )
```
### 10. Redundantné zátvorky v aritmetickom výraze

Bit 0:
```bash 
  x = a + b * c
```

Bit 1:
```bash 
 x = a + (b * c)
```