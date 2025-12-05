import re

class Transformations:

    def spaces_in_assign(curr_alt, bit, source_code):
        ''' Pridanie alebo odstránenie medzier okolo operátora priradenia '''
        if bit == '1':
            print("Pridávam medzery okolo operátora priradenia...")
            return re.sub(r'(\S)=(\S)', r'\1 = \2', source_code)
            
        else:
            print("Odstraňujem medzery okolo operátora priradenia...")
            return re.sub(r'(\S) = (\S)', r'\1=\2', source_code)