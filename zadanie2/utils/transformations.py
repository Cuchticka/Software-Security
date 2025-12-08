import re

class Transformations:

    # 1. Redundantné zátvorky pri návrate hodnoty
    def redudant_parentheses_in_return(bit, source_code):
        ''' Pridanie alebo odstránenie zbytočných zátvoriek v príkaze return.'''
        if bit == '1':
            # Match everything after return, strip trailing whitespace before wrapping
            pattern_add = r'(?m)^(\s*return\s+)(?!\()([^\n]+?)(\s*)$'
            print("Pridávam zbytočné zátvorky v príkaze return...")
            return re.sub(pattern_add, r'\1(\2)\3', source_code)
        else:
            # Remove outer parentheses, preserve whitespace
            pattern_remove = r'(?m)^(\s*return\s*)\(\s*([^\n]+?)\s*\)(\s*)$'
            print("Odstraňujem zbytočné zátvorky v príkaze return...")
            return re.sub(pattern_remove, r'\1\2\3', source_code)

    # 2. Alternatívny typ úvodzoviek
    def quote_type(bit, source_code):
        """
        Mení typ úvodzoviek.
        bit == '1' => single → double
        bit == '0' => double → single
        """

        pattern = r"""(['"])(?:(?!\1).|\\.)*?\1"""

        def replacer(match):
            text = match.group(0)
            quote = text[0]
            inner = text[1:-1]

            if bit == '1':
                # single → double
                if quote == "'":
                    inner = inner.replace('"', '\\"')  # escape "
                    return f"\"{inner}\""
                else:
                    return text
            else:
                # double → single
                if quote == '"':
                    inner = inner.replace("'", "\\'")  # escape '
                    return f"'{inner}'"
                else:
                    return text

        return re.sub(pattern, replacer, source_code)

    # 3. Poradie importov (bez závislostí)
    def import_order_change(bit, source_code):
        ''' Zmena poradia importov v súbore.'''
        import_pattern = r'(?m)^(import .+|from .+ import .+)$'
        imports = re.findall(import_pattern, source_code)

        if len(imports) < 2:
            return source_code  # Not enough imports to change order

        if bit == '1':
            print('Menim poradie importov vzostupne...')
            sorted_imports = sorted(imports)
        else:
            print('Menim poradie importov zostupne...')
            sorted_imports = sorted(imports, reverse=True)

        # Replace all imports at once
        def replacer(match):
            return sorted_imports.pop(0)

        return re.sub(import_pattern, replacer, source_code)

    # 4. Alternatívny zápis boolean hodnoty
    def boolean_alternative(bit, source_code):
        ''' Alternatívny zápis boolean hodnoty '''

        if bit == '1':
            print("Mením True/False na not False/not True...")
            source_code = re.sub(r'(?<!not\s)True\b', 'not False', source_code)
            source_code = re.sub(r'(?<!not\s)False\b', 'not True', source_code)

            return source_code

        else:
            print("Mením not False/not True späť na True/False...")
            source_code = re.sub(r'\bnot\s+False\b', 'True', source_code)
            source_code = re.sub(r'\bnot\s+True\b', 'False', source_code)

            return source_code

    # 5. Logicky ekvivalentné podmienky
    @staticmethod
    def logical_conditions(bit, source_code):
        if bit == '1':
            print("Konvertujem podmienky na negovaný tvar...")
            ops = {'>': '<=', '<': '>=', '>=': '<', '<=': '>', '==': '!=', '!=': '=='}
            return re.sub(r'if\s+(\w+)\s*([><=!]=?)\s*(\w+):',
                          lambda m: f"if not ({m.group(1)} {ops[m.group(2)]} {m.group(3)}):",
                          source_code)
        else:
            print("Konvertujem podmienky na priamy tvar...")
            ops = {'<=': '>', '>=': '<', '<': '>=', '>': '<=', '!=': '==', '==': '!='}
            return re.sub(r'if\s+not\s+\((\w+)\s*([><=!]=?)\s*(\w+)\):',
                          lambda m: f"if {m.group(1)} {ops[m.group(2)]} {m.group(3)}:",
                          source_code)

    #. 6. Redundantný ternárny zápis
    @staticmethod
    def redundant_ternary(bit, source_code):
        """ Transformácia redundantného ternárneho zápisu """
        if bit == '1':
            print("Konvertujem ternárny výraz na redundantný zápis...")
            source_code = re.sub(r'(\w+)\s*=\s*(\w+)\s+if\s+(?!not\s)(.+?)\s+else\s+(\w+)',
                                 r'\1 = \4 if not \3 else \2', source_code)
            return re.sub(r'(\w+)\s*=\s*(\w+)\s+if\s+not\s+(.+?)\s+else\s+(\w+)', r'\1 = \2 if not \3 else \4',
                          source_code)
        else:
            print("Revertujem ternárny výraz na kanonický zápis...")
            source_code = re.sub(r'(\w+)\s*=\s*(\w+)\s+if\s+not\s+(.+?)\s+else\s+(\w+)', r'\1 = \4 if \3 else \2',
                                 source_code)
            return re.sub(r'(\w+)\s*=\s*(\w+)\s+if\s+(?!not\s)(.+?)\s+else\s+(\w+)', r'\1 = \2 if \3 else \4',
                          source_code)

    # 7. Alternatívne výrazy pre dĺžku
    @staticmethod
    def length_expression(bit, source_code):
        """ Transformácia výrazov pre dĺžku """
        if bit == '1':
            print("Konvertujem len() na sum() výraz...")
            # n = len(items)  ->  n = sum(1 for _ in items)
            pattern = r'(\w+)\s*=\s*len\((\w+)\)'
            return re.sub(pattern, r'\1 = sum(1 for _ in \2)', source_code)
        else:
            print("Konvertujem sum() výraz na len()...")
            # n = sum(1 for _ in items)  ->  n = len(items)
            pattern = r'(\w+)\s*=\s*sum\(1\s+for\s+_\s+in\s+(\w+)\)'
            return re.sub(pattern, r'\1 = len(\2)', source_code)

    # 8. Medzery okolo operátorov priradenia
    def spaces_in_assign(bit, source_code):
        ''' Pridanie alebo odstránenie medzier okolo operátora priradenia (=, +=, -=, *=, /=)
            Nepridáva/neodstraňuje medzery v porovnávacích operátoroch (==, !=, <=, >=)
        '''
        if bit == '1':
            print("Pridávam medzery okolo operátora priradenia...")
            # Don't match if = is part of ==, !=, <=, >=
            return re.sub(r'(\S)(?<![=!<>])\s*([\+\-\*\/]?=)(?!=)\s*(?=\S)', r'\1 \2 ', source_code)

        else:
            print("Odstraňujem medzery okolo operátora priradenia...")
            # Don't match if = is part of ==, !=, <=, >=
            return re.sub(r'(\S)(?<![=!<>])\s*([\+\-\*\/]?=)(?!=)\s*(?=\S)', r'\1\2', source_code)

    # 9. Medzery v argumentoch funkcie
    def spaces_in_function_args(bit, source_code):
        ''' Pridanie alebo odstránenie medzier okolo argumentov funkcií '''
        if bit == '1':
            print("Pridávam medzery okolo argumentov funkcií...")
            return re.sub(r'(?<!not\s)(\w+)\(([^)]+)\)',
                          lambda m: m.group(1) + '( ' + re.sub(r'\s*,\s*', ' , ', m.group(2).strip()) + ' )',
                          source_code)
        else:
            print("Odstraňujem medzery okolo argumentov funkcií...")
            return re.sub(r'(?<!not\s)(\w+)\s*\(\s*([^)]+)\s*\)',
                          lambda m: m.group(1) + '(' + re.sub(r'\s*,\s*', ',', m.group(2).strip()) + ')',
                          source_code)

    # 10. Redundantné zátvorky v aritmetickom výraze
    def redundant_parentheses_in_arithmetic(bit, source_code):
        ''' Pridanie alebo odstránenie zbytočných zátvoriek v aritmetických výrazoch.'''
        if bit == '1':
            # Match: start of line, variable, =, arithmetic expression (not already in parens)
            # Capture trailing whitespace separately
            pattern_add = r'(?m)^(\s*\w+\s*=\s*)(?!\()([^\n]*?[\+\-\*\/][^\n]*?)(\s*)$'
            print("Pridávam zbytočné zátvorky v aritmetických výrazoch...")
            return re.sub(pattern_add, r'\1(\2)\3', source_code)
        else:
            # Match: start of line, variable, =, parenthesized arithmetic expression
            # Preserve trailing whitespace
            pattern_remove = r'(?m)^(\s*\w+\s*=\s*)\(\s*([^\n]*?[\+\-\*\/][^\n]*?)\s*\)(\s*)$'
            print("Odstraňujem zbytočné zátvorky v aritmetických výrazoch...")
            return re.sub(pattern_remove, r'\1\2\3', source_code)