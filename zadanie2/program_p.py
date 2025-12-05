# Testovací program pre watermarking
# Tento kód obsahuje rôzne konštrukcie pre testovanie transformácií

import sys

# Test medzier pri priradení
x = 5
y=10
z = x + y

# Test úvodzoviek
str1 = "Hello"
str2 = 'World'
str3 = "Test 'nested' quotes"
str4 = 'Another "nested" example'

# Test aritmetických výrazov (pre zátvorky)
a = 5 + 3
b = 10 / 2
c = a * b
d = c - 1

# Test premennej temp (pre názvy premenných)
temp = 100
temp = temp * 2

# Test funkcií (pre pass a return)
def func1():
    # Táto funkcia je prázdna - pre pass test
    pass

def func2(x):
    if x > 0:
        return x * 2
    else:
        return -x

def func3():
    # Funkcia bez pass - pre vloženie pass
    return "test"

# Test čísel (pre hex formát)
num1 = 123
num2 = 456
num3 = 789

# Test komentárov za príkazom
counter = 0  # inicializácia počítadla
counter += 1  # inkrementácia
result = 100  # výsledok výpočtu

# Test while cyklu (pre zátvorky)
i = 0
while i < 5:
    print(i)
    i += 1

# Test porovnania s medzerami (pre odstránenie medzier)
value = 10
if a == b:
    print("Rovnaké")
if x != y:
    print("Rôzne")
if a < b:
    print("Menšie")
if x > y:
    print("Väčšie")
if value <= 20:
    print("Menej alebo rovné")
if value >= 5:
    print("Viac alebo rovné")

# Test n-tíc (pre zátvorky)
pair1 = 1, 2
pair2 = 3, 4
coords = 10, 20
point = x, y

# Test return s/bez zátvoriek
def get_value():
    return 100

def get_pair():
    return 1, 2

def calculate():
    result = 5 * 3
    return result

# Test viacnásobného priradenia
x = y = z = 0
a, b = 1, 2

# Test pre temp/tmp v rôznych kontextoch
def process_data():
    temp = "temporary data"
    temp2 = temp.upper()
    return temp2

# Ďalšie testy pre while
def count_down():
    counter = 5
    while counter > 0:
        print(counter)
        counter -= 1
    return "Hotovo!"

# prehodenie ternárneho zápisu (pre redundantný ternárny zápis)
def choose_value(cond, a, b):
    # watermark spot 6
    val = a if cond else b
    return val

# Hlavná funkcia
def main():
    print("Spúštam testy...")
    result = func1()
    print(f"func1 vráti: {result}")
    val = get_value()
    print(f"get_value vráti: {val}")
    p1, p2 = get_pair()
    print(f"get_pair vráti: {p1}, {p2}")
    
    # Testovanie while
    count_down()
    
    # Testovanie temp
    temp_var = process_data()
    print(f"Temp data: {temp_var}")
    
    return 0

if __name__ == "__main__":
    sys.exit(main())