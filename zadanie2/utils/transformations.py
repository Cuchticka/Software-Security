import re

class Transformations:
    @staticmethod
    def spaces_in_assign(bit, source_code):
        ''' Pridanie alebo odstránenie medzier okolo operátora priradenia '''
        if bit == '1':
            print("Pridávam medzery okolo operátora priradenia...")
            return re.sub(r'(\S)=(\S)', r'\1 = \2', source_code)
            
        else:
            print("Odstraňujem medzery okolo operátora priradenia...")
            return re.sub(r'(\S) = (\S)', r'\1=\2', source_code)

    @staticmethod
    def redundant_ternary(bit, source_code):
        """ Transformácia redudantného ternárneho zápisu """
        if bit == '1':
            print("Konvertujem ternárny výraz na redundantný zápis...")
            pattern = r'(\w+)\s*=\s*(\w+)\s+if\s+(.+?)\s+else\s+(\w+)'
            return re.sub(pattern, r'\1 = \4 if not \3 else \2', source_code)
        else:
            print("Revertím ternárny výraz na kanonický zápis...")
            pattern = r'(\w+)\s*=\s*(\w+)\s+if\s+not\s+(.+?)\s+else\s+(\w+)'
            return re.sub(pattern, r'\1 = \4 if \3 else \2', source_code)