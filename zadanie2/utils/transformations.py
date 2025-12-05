import re

class Transformations:

    def spaces_in_assign(bit, source_code):
        ''' Pridanie alebo odstránenie medzier okolo operátora priradenia '''
        if bit == '1':
            print("Pridávam medzery okolo operátora priradenia...")
            return re.sub(r'(\S)=(\S)', r'\1 = \2', source_code)
            
        else:
            print("Odstraňujem medzery okolo operátora priradenia...")
            return re.sub(r'(\S) = (\S)', r'\1=\2', source_code)

    def spaces_in_function_args(bit, source_code):
        ''' Pridanie alebo odstránenie medzier okolo argumentov funkcií '''
        if bit == '1':
            print("Pridávam medzery okolo argumentov funkcií...")
            return re.sub(r'(\w+)\(([^)]+)\)', lambda m: m.group(1) + '( ' + 
                          re.sub(r'\s*,\s*', ' , ', m.group(2).strip()) + ' )', 
                          source_code)
        else:
            print("Odstraňujem medzery okolo argumentov funkcií...")
            return re.sub(r'(\w+)\s*\(\s*([^)]+)\s*\)', lambda m: m.group(1) + '(' + 
                          re.sub(r'\s*,\s*', ',', m.group(2).strip()) + ')', 
                          source_code)
        