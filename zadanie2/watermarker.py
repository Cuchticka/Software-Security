import re
import difflib
from colorama import init
import utils.transformations as transformations

alternatives = {
    '1' : 'Redundantné zátvorky pri návrate hodnoty',
    '2' : 'Pridanie alebo odstránenie medzier okolo operátora priradenia',
    '3' : 'Medzery v argumentoch funkcie',
    '4' : 'Alternatívny zápis boolean hodnoty',
    '5' : 'Logicky ekvivalentné podmienky',
    '6' : 'Redundantný ternárny zápis',
    '7' : 'Alternatívne výrazy pre dĺžku',
    '8' : 'Alternatívny typ úvodzoviek',
    '9' : 'Poradie importov (bez závislostí)',
    '10' : 'Redundantné zátvorky v aritmetickom výraze',
}

def load_source_code(file_path):
    ''' Načítanie zdrojového kódu zo súboru '''
    with open(file_path, 'r', encoding='utf-8') as file:
        return file.read()

def save_output(file_path, source_code):
    ''' Uloženie upraveného zdrojového kódu do súboru '''
    with open(file_path, 'w', encoding='utf-8') as file:
        file.write(source_code)

def choose_menu():
    ''' Vyber možností watermarku od používateľa '''
    print("Vyberte možnosti watermarku:")
    for key, desc in alternatives.items():
        print(f"{key}: {desc}")

    num_bits = input("Zadajte počet bitov pre watermark (1-10): ")
    while not re.match(r'^[1-9]$|^10$', num_bits):
        print("Neplatný vstup. Zadajte číslo medzi 1 a 10.")
        num_bits = input("Zadajte počet bitov pre watermark (1-10): ")


    bit_sequence = input("Zadajte bitovú sekvenciu (reťazec 0 a 1): ")
    while not re.match(r'^[01]{' + num_bits + r'}$', bit_sequence):
        print(f"Neplatný vstup. Zadajte reťazec obsahujúci presne {num_bits} bitov (0 a 1).")
        bit_sequence = input("Zadajte bitovú sekvenciu (reťazec 0 a 1): ")
    
    return int(num_bits), bit_sequence

def parse_choices(num_bits, bit_sequence, source_code):
    ''' Parsovanie a vykonanie vybraných alternatív podľa bitovej sekvencie '''
    for i in range(num_bits):
        curr_alt = list(alternatives.keys())[i]
        bit = bit_sequence[i]
        source_code = parsing_alternatives(curr_alt, bit, source_code)

    return source_code
        
def parsing_alternatives(curr_alt, bit, source_code):
    ''' Parsovanie a vykonanie vybraných alternatív podľa bitovej sekvencie '''
    match curr_alt:
        case '1':
            print(f"Vykonavam alternatívu 1 ...")
            return transformations.Transformations.redudant_parentheses_in_return(bit, source_code)
        case '2':
            print("Vykonavam alternatívu 2 ...")
            return transformations.Transformations.spaces_in_assign(bit, source_code)
        case '3':
            print("Vykonavam alternatívu 3 ...")
            return transformations.Transformations.spaces_in_function_args(bit, source_code)
        case '4':
            print("Vykonavam alternatívu 4 ...")
            return transformations.Transformations.boolean_alternative(bit, source_code)
        case '5':
            print("Vykonavam alternatívu 5 ...")
            return transformations.Transformations.logical_conditions(bit, source_code)
        case '6':
            print("Vykonavam alternatívu 6 ...")
            return transformations.Transformations.redundant_ternary(bit, source_code)
        case '7':
            print("Vykonavam alternatívu 7 ...")
            return transformations.Transformations.length_expression(bit, source_code)
        case '8':
            print("Vykonavam alternatívu 8 ...")
            return transformations.Transformations.quote_type(bit, source_code)
        case '9':
            print("Vykonavam alternatívu 9 ...")
            return transformations.Transformations.import_order_change(bit, source_code)
        case '10':
            print("Vykonavam alternatívu 10 ...")
            return transformations.Transformations.redundant_parentheses_in_arithmetic(bit, source_code)

def main():
    init(autoreset=True)
    load_path = 'program_p.py'
    save_path = 'output/watermarked_program_p.py'
    diff_path = 'output/diff.md'
    
    source_code = load_source_code(load_path)
    numb_bits, bit_sequence = choose_menu()
    transformed_code = parse_choices(numb_bits, bit_sequence, source_code)
    save_output(save_path, transformed_code)

    # Generate unified diff
    diff = difflib.unified_diff(
        source_code.splitlines(keepends=True),
        transformed_code.splitlines(keepends=True),
        fromfile='Original',
        tofile='Transformed'
    )
    
    # Create Markdown formatted diff
    with open(diff_path, 'w', encoding='utf-8') as md_file:
        md_file.write("# Code Transformation Diff\n\n")
        md_file.write("```diff\n")
        for line in diff:
            md_file.write(line)
        md_file.write("```\n")
    
    print(f"\nMarkdown diff saved to: {diff_path}")
    print("Open in VS Code or GitHub to see syntax-highlighted diff")

if __name__ == '__main__':
    main()