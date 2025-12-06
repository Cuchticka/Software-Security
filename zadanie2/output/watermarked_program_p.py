# ----------------------------------------------------
# 9. poradie importov
# watermark spot 9
# ----------------------------------------------------
import sys
import os
import math
import random
import datetime
import json
import re


# ----------------------------------------------------
# 1. návratová hodnota (return x) vs (return (x))
# ----------------------------------------------------
def compute_value( x ):
    # watermark spot 1
    return x

def compute_value2( x , a ):
    # watermark spot 1
    return x+a

def compute_value3( x ):
    # watermark spot 1
    return x

def compute_value4( x , a ):
    # watermark spot 1
    return x+a


# ----------------------------------------------------
# 2. medzery okolo operátorov
# ----------------------------------------------------
def transform_number( y ):
    # watermark spot 2
    z=y+5
    z=y + 5
    return z


# ----------------------------------------------------
# 3. medzery v argumentoch funkcie
# ----------------------------------------------------
def combine( a , b ):
    # watermark spot 3
    result=compute_value2( a , b )
    result=compute_value2( a , b )
    return result

# ----------------------------------------------------
# 4. boolean rovnaký význam (True vs True)
# ----------------------------------------------------
def flag_status():
    # watermark spot 4
    flag=True
    flag=False
    flag=False
    flag=True
    return flag

# ----------------------------------------------------
# 5. ekvivalentné podmienky
# ----------------------------------------------------
def classify_value( x ):
    # watermark spot 5
    if not (x <= 0):
        return "positive"
    if not (x <= 0):
        return "positive"
    return "non-positive"


# ----------------------------------------------------
# 6. prehodený ternárny výraz
# ----------------------------------------------------
def choose_value( cond , a , b ):
    # watermark spot 6
    val=a if cond else b
    val=b if not cond else a
    return val


# ----------------------------------------------------
# 7. výpočet dĺžky: len( items ) vs sum( 1 for ... )
# ----------------------------------------------------
def count_items( items ):
    # watermark spot 7
    n=len( items )
    n=sum( 1 for _ in items )
    return n


# ----------------------------------------------------
# 8. Alternatívny typ úvodzoviek
# ----------------------------------------------------
def text():
    # watermark spot 8
    text='Hello'
    text="Hello"
    text="He said 'Hello'"
    text='She replied "Hi"'
    text="He said 'Python is \"great\"!'"
    return text


# ----------------------------------------------------
# 10. redundantné zátvorky v aritmetike
# ----------------------------------------------------
def arithmetic( a , b , c ):
    # watermark spot 10
    x=a + b * c
    x=a + (b * c)
    x=(a + b * c)
    return x


# ----------------------------------------------------
# main
# ----------------------------------------------------
def main():
    # nenápadné použitie importov, aby nepôsobili ako watermark
    current_file=sys.argv[0] if sys.argv else "__main__"
    parent_dir=os.path.dirname( os.path.abspath(current_file ))

    print( "running from:" , parent_dir )

    print( "compute_value:" , compute_value(5 ))
    print( "compute_value2:" , compute_value2(5 , 2 ))
    print( "compute_value3:" , compute_value3(5 ))
    print( "compute_value4:" , compute_value4(5 , 2 ))
    print( "transform_number:" , transform_number(10 ))
    print( "combine:" , combine(3 , 4 ))
    print( "flag_status:" , flag_status( ))
    print( "classify_value:" , classify_value(-1 ))
    print( "choose_value:" , choose_value(True , "A" , "B" ))
    print( "count_items:" , count_items([1 , 2 , 3] ))
    print( "text:" , text( ))
    print( "arithmetic:" , arithmetic(2 , 3 , 4 ))


if __name__ == "__main__":
    main()