# Alternatívy fragmentov pre kódovanie bitov

Každá dvojica predstavuje dva syntakticky odlišné, no funkčne rovnaké spôsoby zápisu.
Výber verzie predstavuje uloženie bitu:

### 1. Redundantné zátvorky pri návrate hodnoty

Bit 0:
```
  return x
```

Bit 1:
``` 
  return (x)
```
### 2. Medzery okolo operátorov

Bit 0:
``` 
  y=x+5
```

Bit 1:
```
  y = x + 5
```
### 3. Medzery v argumentoch funkcie

Bit 0:
``` 
  result = func(x,y)
```

Bit 1:
``` 
  result = func( x , y )
```
### 4. Alternatívny zápis boolean hodnoty

Bit 0:
```
  flag = True
```

Bit 1:
``` 
  flag = not False
```
### 5. Logicky ekvivalentné podmienky

Bit 0:
```
  if x > 0:
```

Bit 1:
``` 
  if not (x <= 0):
```
### 6. Redundantný ternárny zápis

Bit 0:
```
  val = a if cond else b
```

Bit 1:
```
  val = b if not cond else a
```
### 7. Alternatívne výrazy pre dĺžku

Bit 0:
``` 
  n = len(items)
```

Bit 1:
```
  n = sum(1 for _ in items)
```
### 8. Medzery v indexovaní

Bit 0:
```
  lst[0]
```

Bit 1:
``` 
  lst[ 0 ]
```
### 9. Poradie importov (bez závislostí)

Bit 0:
```
  import sys
  import os
```

Bit 1:
```
  import os
  import sys
```
### 10. Redundantné zátvorky v aritmetickom výraze

Bit 0:
```
  x = a + b * c
```

Bit 1:
```
  x = a + (b * c)
```