import sys
import os


# ----------------------------------------------------
# 1. návratová hodnota (return x) vs (return (x))
# ----------------------------------------------------
def compute_value(x):
    # watermark spot 1
    return x


# ----------------------------------------------------
# 2. medzery okolo operátorov
# ----------------------------------------------------
def transform_number(y):
    # watermark spot 2
    z=y+5
    return z


# ----------------------------------------------------
# 3. medzery v argumentoch funkcie
# ----------------------------------------------------
def combine(a, b):
    # watermark spot 3
    result = func_inner(a,b)
    return result


def func_inner(x, y):
    return x * y


# ----------------------------------------------------
# 4. boolean rovnaký význam (True vs not False)
# ----------------------------------------------------
def flag_status():
    # watermark spot 4
    flag = True
    return flag


# ----------------------------------------------------
# 5. ekvivalentné podmienky
# ----------------------------------------------------
def classify_value(x):
    # watermark spot 5
    if x > 0:
        return "positive"
    return "non-positive"


# ----------------------------------------------------
# 6. prehodený ternárny výraz
# ----------------------------------------------------
def choose_value(cond, a, b):
    # watermark spot 6
    val = a if cond else b
    return val


# ----------------------------------------------------
# 7. výpočet dĺžky: len(items) vs sum(1 for ...)
# ----------------------------------------------------
def count_items(items):
    # watermark spot 7
    n = len(items)
    return n


# ----------------------------------------------------
# 8. medzery v indexovaní
# ----------------------------------------------------
def first_item(lst):
    # watermark spot 8
    return lst[0]


# ----------------------------------------------------
# 9. poradie importov
# (watermark spot 9 – využívame os aj sys, aby neboli „unused“)
# ----------------------------------------------------


# ----------------------------------------------------
# 10. redundantné zátvorky v aritmetike
# ----------------------------------------------------
def arithmetic(a, b, c):
    # watermark spot 10
    x = a + b * c
    return x


# ----------------------------------------------------
# main
# ----------------------------------------------------
def main():
    # nenápadné použitie importov, aby nepôsobili ako watermark
    current_file = sys.argv[0] if sys.argv else "__main__"
    parent_dir = os.path.dirname(os.path.abspath(current_file))

    print("running from:", parent_dir)

    print("compute_value:", compute_value(5))
    print("transform_number:", transform_number(10))
    print("combine:", combine(3, 4))
    print("flag_status:", flag_status())
    print("classify_value:", classify_value(-1))
    print("choose_value:", choose_value(True, "A", "B"))
    print("count_items:", count_items([1, 2, 3]))
    print("first_item:", first_item([10, 20, 30]))
    print("arithmetic:", arithmetic(2, 3, 4))


if __name__ == "__main__":
    main()