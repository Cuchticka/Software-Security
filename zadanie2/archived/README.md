# Watermarking zdrojového kódu

Systém pre vkladanie digitálneho watermarku do zdrojového kódu programu pomocou syntaktických alternatív.

## Inštalácia

```bash
# Nie sú potrebné žiadne externé knižnice - stačí Python 3.6+
python --version

Príklad vstupu programu

Zadajte počet bitov watermarku: 3
Zadajte čísla alternatív (1-10) pre každý bit, oddelené čiarkou:
1,2,4
Zadajte zdrojový kód programu P (ukončite prázdnym riadkom):
# ALT1: Test
x = 5
# ALT2: Test
text = 'Hello'
# ALT4: Test
y = 10 + 5


Súbory po spustení
.
├─ watermarker.py          # hlavný program na vkladanie watermarku
├─ program_p.py            # ukážkový program pripravený na watermark
├─ watermarked_program.py  # výstupný kód s vloženým watermarkom
├─ watermarked_key.py      # 
└─ README.md               # táto dokumentácia


Alternatívy kódovania
ALT	    Popis	                            Bit 0	            Bit 1
1	    Medzery okolo operátorov	        a = b	            a=b
2	    Typ úvodzoviek	                    'text'	            "text"
3	    Poradie importov	                import os, sys	    import sys, os
4	    Zátvorky okolo výrazov	            a = b + c	        a = (b + c)
5	    Názvy premenných	                temp	            tmp
6	    Zbytočné príkazy	                žiadny pass	        pass
7	    Formát čísel	                    10	                0xA
8	    Typ koncoviek riadkov	            \n	                \r\n
9	    Poradie príkazov	                a=1; b=2	        b=2; a=1
10	    Pozícia komentárov	                a=1 # comment	    # comment\na=1
