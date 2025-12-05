import re

class Transformations:

    def spaces_in_assign(curr_alt, bit, source_code):
        ''' Pridanie alebo odstránenie medzier okolo operátora priradenia '''
        if bit == '1':
            print("Pridávam medzery okolo operátora priradenia...")
            print("Source code before transformation:\n", source_code)
            transformed_code = re.sub(r'(\S)=(\S)', r'\1 = \2', source_code)
            print("Source code after transformation:\n", transformed_code)
            return transformed_code
        else:
            print("Odstraňujem medzery okolo operátora priradenia...")
            transformed_code = re.sub(r'(\S) = (\S)', r'\1=\2', source_code)
            print("Source code after transformation:\n", transformed_code)
            return transformed_code