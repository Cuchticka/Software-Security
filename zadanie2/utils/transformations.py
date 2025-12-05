import re

class Transformations:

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

    def redudant_parentheses_in_return(bit, source_code):
        ''' Pridanie alebo odstránenie zbytočných zátvoriek v príkaze return.'''
        if bit == '1':
            pattern_add = r'(?m)^(\s*return\s+)(?!\()(.+)$'
            print("Pridávam zbytočné zátvorky v príkaze return...")
            return re.sub(pattern_add, r'\1(\2)', source_code)
        else:
            pattern_remove = r'(?m)^(\s*return\s*)\(\s*(.+?)\s*\)(\s*)$'
            print("Odstraňujem zbytočné zátvorky v príkaze return...")
            return re.sub(pattern_remove, r'\1\2\3', source_code)

    def redundant_parentheses_in_arithmetic(bit, source_code):
        ''' Pridanie alebo odstránenie zbytočných zátvoriek v aritmetických výrazoch.'''
        if bit == '1':
            # Match: start of line, variable, =, arithmetic expression (not already in parens)
            pattern_add = r'(?m)^(\s*\w+\s*=\s*)(?!\()([^=\n]*[\+\-\*\/][^=\n]*)$'
            print("Pridávam zbytočné zátvorky v aritmetických výrazoch...")
            return re.sub(pattern_add, r'\1(\2)', source_code)
        else:
            # Match: start of line, variable, =, parenthesized arithmetic expression
            pattern_remove = r'(?m)^(\s*\w+\s*=\s*)\(\s*([^=\n]*[\+\-\*\/][^=\n]*?)\s*\)(\s*)$'
            print("Odstraňujem zbytočné zátvorky v aritmetických výrazoch...")
            return re.sub(pattern_remove, r'\1\2\3', source_code)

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

    def spaces_in_function_args(bit, source_code):
        ''' Pridanie alebo odstránenie medzier okolo argumentov funkcií '''
        if bit == '1':
            print("Pridávam medzery okolo argumentov funkcií...")
            return re.sub(r'(\w+)\(([^)]+)\)',
                          lambda m: m.group(1) + '( ' + re.sub(r'\s*,\s*', ' , ', m.group(2).strip()) + ' )',
                          source_code)
        else:
            print("Odstraňujem medzery okolo argumentov funkcií...")
            return re.sub(r'(\w+)\s*\(\s*([^)]+)\s*\)',
                          lambda m: m.group(1) + '(' + re.sub(r'\s*,\s*', ',', m.group(2).strip()) + ')',
                          source_code)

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
