import random
import re
import os

def load_alternatives_from_file(filename="alternatives.txt"):
    """
    Načíta pravidlá transformácií zo súboru
    """
    alternatives = []
    try:
        with open(filename, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#'): 
                    parts = line.split(':', 3)
                    if len(parts) == 4:
                        description = parts[0].strip()
                        pattern = parts[1].strip()
                        replace_0 = parts[2].strip()
                        replace_1 = parts[3].strip()
                        
                        try:
                            re.compile(pattern)
                            alternatives.append({
                                'description': description,
                                'pattern': pattern,
                                'replace_0': replace_0,
                                'replace_1': replace_1
                            })
                        except re.error as e:
                            print(f"CHYBA: Neplatný regex v pravidle '{description}': {e}")
                            print(f"  Pattern: {pattern}")
        
        print(f"Načítané {len(alternatives)} pravidiel zo súboru {filename}")
        return alternatives
    except FileNotFoundError:
        print(f"Súbor {filename} nebol nájdený.")
        return None
    except Exception as e:
        print(f"Chyba pri čítaní súboru {filename}: {e}")
        return None

def load_source_code(filename="program_p.py"):
    """
    Načíta zdrojový kód programu P
    """
    try:
        with open(filename, 'r', encoding='utf-8') as f:
            source_code = f.read()
        print(f"Načítaný zdrojový kód z {filename} ({len(source_code)} znakov)")
        return source_code
    except FileNotFoundError:
        print(f"CHYBA: Súbor {filename} nebol nájdený!")
        print("Uistite sa, že súbor program_p.py existuje v aktuálnom priečinku.")
        return None
    except Exception as e:
        print(f"Chyba pri čítaní súboru {filename}: {e}")
        return None

def apply_transformation(source_code, transformation, bit):
    """
    Aplikuje jednu transformáciu na zdrojový kód podľa bitu
    """
    try:
        pattern = transformation['pattern']
        description = transformation['description']
        
        if 'Formát čísel' in description:
            if bit == 0:
                return source_code
            else:
                def hex_replace(match):
                    number = int(match.group(1))
                    return f'0x{number:X}'
                return re.sub(pattern, hex_replace, source_code)
        
        elif 'Typ úvodzoviek' in description:
            if bit == 0:
                def to_single_quotes(match):
                    content = match.group(2)  
                    if match.group(1) == '"':
                        content = content.replace("'", '"')
                        return "'" + content + "'"
                    elif match.group(1) == "'":
                        content = content.replace('"', "'")
                        return "'" + content + "'"
                    return match.group(0)
                
                return re.sub(r'(["\'])([^\1]*?)\1', to_single_quotes, source_code)
            else:
                def to_double_quotes(match):
                    content = match.group(2)  
                    if match.group(1) == "'":
                        content = content.replace('"', "'")
                        return '"' + content + '"'
                    elif match.group(1) == '"':
                        content = content.replace("'", '"')
                        return '"' + content + '"'
                    return match.group(0)
                
                return re.sub(r'(["\'])([^\1]*?)\1', to_double_quotes, source_code)
        
        elif 'Medzery pri priradení' in description:
            if bit == 0:
                return re.sub(pattern, r'\1 = \2', source_code)
            else:
                return re.sub(pattern, r'\1=\2', source_code)
        
        elif 'Zátvorky okolo výrazov' in description:
            if bit == 0:
                return re.sub(r'\((\w+\s*[\+\-\*\/]\s*\w+)\)', r'\1', source_code)
            else:
                return re.sub(pattern, r'(\1)', source_code)
        
        elif 'Názvy premenných temp/tmp' in description:
            if bit == 0:
                return source_code  
            else:
                return re.sub(pattern, 'tmp', source_code)
        
        elif 'Zbytočný príkaz pass' in description:
            if bit == 0:
                return source_code
            else:
                lines = source_code.split('\n')
                new_lines = []
                i = 0
                while i < len(lines):
                    line = lines[i]
                    new_lines.append(line)
                    
                    if re.match(r'def \w+.*:', line.strip()):
                        if i + 1 < len(lines) and not lines[i + 1].strip().startswith((' ', '\t')):
                            new_lines.append('    pass')
                    
                    i += 1
                return '\n'.join(new_lines)
        
        elif 'Komentáre za príkazom' in description:
            if bit == 0:
                return re.sub(pattern, r'\1 # \2', source_code)
            else:
                def move_comment(match):
                    code = match.group(1).strip()
                    comment = match.group(2).strip()
                    return f"# {comment}\n{code}"
                return re.sub(pattern, move_comment, source_code)
        
        elif 'Zátvorky v podmienkach while' in description:
            if bit == 0:
                return re.sub(r'while\s*\((\w+)\):', r'while \1:', source_code)
            else:
                return re.sub(r'while (\w+):', r'while(\1):', source_code)
        
        elif 'Medzery okolo operátorov porovnania' in description:
            if bit == 0:
                return re.sub(pattern, r'\1 \2 \3', source_code)
            else:
                return re.sub(pattern, r'\1\2\3', source_code)
        
        elif 'Zátvorky pri vytváraní n-tice' in description:
            if bit == 0:
                return re.sub(r'\((\w+),\s*(\w+)\)', r'\1, \2', source_code)
            else:
                return re.sub(pattern, r'(\1, \2)', source_code)
        
        elif 'Formát príkazu return' in description:
            if bit == 0:
                return re.sub(r'return\s*\((\w+)\)', r'return \1', source_code)
            else:
                return re.sub(pattern, r'return(\1)', source_code)
        
        else:
            replace_text = transformation['replace_0'] if bit == 0 else transformation['replace_1']
            return re.sub(pattern, replace_text, source_code)
    
    except Exception as e:
        print(f"  Chyba pri aplikovaní transformácie '{description}': {e}")
        return source_code


def embed_watermark(source_code, num_bits, alternatives, watermark_bits=None):
    """
    Vloží watermark do zdrojového kódu pomocou transformačných pravidiel
    """
    if watermark_bits is None:
        watermark_bits = [random.randint(0, 1) for _ in range(num_bits)]
    
    print(f"\nWatermark bits: {watermark_bits}")
    print("Aplikujem transformácie...")
    
    watermarked_code = source_code
    
    for i, bit in enumerate(watermark_bits):
        if i < len(alternatives):
            transformation = alternatives[i]
            
            print(f"Transformácia {i+1}: {transformation['description']} -> bit {bit}")
            
            new_code = apply_transformation(watermarked_code, transformation, bit)
            
            if new_code != watermarked_code:
                print(f"Transformácia aplikovaná")
                watermarked_code = new_code
            else:
                print(f"Žiadna zmena")
    
    return watermarked_code, watermark_bits

def get_num_bits(num_alternatives):
    """
    Získa od používateľa počet bitov
    """
    print(f"\nMáte k dispozícii {num_alternatives} transformačných pravidiel.")
    
    while True:
        try:
            num_bits = int(input(f"Zadajte počet bitov watermarku (1-{num_alternatives}): "))
            
            if num_bits < 1:
                print("Počet bitov musí byť aspoň 1.")
            elif num_bits > num_alternatives:
                print(f"Počet bitov nemôže byť väčší ako {num_alternatives}.")
            else:
                return num_bits
        except ValueError:
            print("Zadajte platné celé číslo.")

def get_watermark_type(num_bits):
    """
    Získa od používateľa typ watermarku (náhodný alebo konkrétny)
    """
    print(f"\nPre {num_bits} bitový watermark môžete zvoliť:")
    print("  1) Náhodné bity (generované náhodne)")
    print("  2) Konkrétne bity (zadáte sekvenciu 0 a 1)")
    
    while True:
        choice = input("Zadajte '1' pre náhodné bity alebo '2' pre konkrétne bity: ").strip()
        
        if choice == '1':
            return 'random', None
        elif choice == '2':
            # Získaj konkrétne bity
            while True:
                bits_input = input(f"Zadajte {num_bits} bitov (sekvenciu 0 a 1, napr. '10110'): ").strip()
                
                if len(bits_input) != num_bits:
                    print(f"Musíte zadať presne {num_bits} bitov! Zadaných {len(bits_input)}.")
                    continue
                
                if all(c in '01' for c in bits_input):
                    watermark_bits = [int(bit) for bit in bits_input]
                    return 'specific', watermark_bits
                else:
                    print("Sekvencia môže obsahovať iba znaky 0 a 1!")
        else:
            print("Neplatný vstup. Zadajte '1' alebo '2'.")

def main():
    print("=" * 60)
    print("WATERMARKING SYSTÉM - Vkladanie watermarku do zdrojového kódu")
    print("=" * 60)
    
    try:
        # Načítanie pravidiel transformácií
        print("\nNačítavam pravidlá transformácií...")
        alternatives = load_alternatives_from_file()
        
        if alternatives is None or len(alternatives) == 0:
            print("Neboli nájdené žiadne pravidlá v súbore.")
            return
        
        # Načítanie zdrojového kódu
        print("\nNačítavam zdrojový kód programu P...")
        source_code = load_source_code()
        
        if source_code is None:
            return
        
        # Získanie počtu bitov od používateľa
        num_bits = get_num_bits(len(alternatives))
        
        # Získanie typu watermarku od používateľa
        watermark_type, watermark_bits = get_watermark_type(num_bits)
        
        # Ak sú náhodné bity, vygeneruj ich
        if watermark_type == 'random':
            watermark_bits = [random.randint(0, 1) for _ in range(num_bits)]
            print(f"\nVygenerované náhodné bity: {watermark_bits}")
        else:
            print(f"\nPoužité konkrétne bity: {watermark_bits}")
        
        # Zobrazenie pravidiel
        print("\nPoužité transformácie:")
        for i, alt in enumerate(alternatives[:num_bits]):
            print(f"  {i+1}: {alt['description']}")
        
        # Potvrdenie pokračovania
        input("\nStlačte Enter pre pokračovanie v watermarkingu...")
        
        # Vloženie watermarku
        watermarked_code, watermark = embed_watermark(source_code, num_bits, alternatives, watermark_bits)
        
        # Výstup
        print("\n" + "=" * 60)
        print("VÝSLEDOK WATERMARKINGU")
        print("=" * 60)
        print(f"WATERMARK BITS: {watermark}")
        print("=" * 60)
        print("UPRAVENÝ KÓD:")
        print("=" * 60)
        print(watermarked_code)
        
        # Uloženie do súboru
        output_filename = 'watermarked_program.py'
        with open(output_filename, 'w', encoding='utf-8') as f:
            f.write(watermarked_code)
        print(f"\nKód uložený do súboru '{output_filename}'")
        
        # Uloženie watermarku do súboru pre budúce dekódovanie
        with open('watermark_key.txt', 'w', encoding='utf-8') as f:
            f.write(f"Watermark bits: {watermark}\n")
            f.write(f"Number of bits: {len(watermark)}\n")
            f.write(f"Watermark type: {watermark_type}\n")
            f.write(f"Transformations used:\n")
            for i, alt in enumerate(alternatives[:num_bits]):
                f.write(f"{i+1}: {alt['description']}\n")
        
        print(f"Watermark bol uložený do súboru 'watermark_key.txt'")
        
    except ValueError as e:
        print(f"Chyba vstupu: {e}")
    except KeyboardInterrupt:
        print("\nOperácia prerušená používateľom.")
    except Exception as e:
        print(f"Došlo k neočakávanej chybe: {e}")

if __name__ == '__main__':
    main()