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