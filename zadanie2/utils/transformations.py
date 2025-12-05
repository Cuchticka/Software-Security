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
