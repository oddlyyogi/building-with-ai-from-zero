"""samples.py: made-up customer emails for Shelf Help."""

LATE = """Hi, I ordered The Night Library two weeks ago (order SH-1042)
and it still hasn't arrived. It's a birthday present for Saturday.
Can you help? Priya"""

DAMAGED = """The copy of Salt and Stars I got today has a ripped cover
and three pages are loose. Order SH-1077. Not happy, it was a gift.
Tom"""

QUESTION = """Hello! Do you have any large-print editions of Agatha
Christie? My dad finds normal print hard now. Thanks, Ana"""

EMAILS = [LATE, DAMAGED, QUESTION]

ORDERS = """<orders>
SH-1042: posted Mon 1 Dec, takes 5-7 working days, needed by Sat 13 Dec
SH-1077: posted Thu 4 Dec, takes 3-6 working days, needed by Wed 10 Dec
SH-1090: posted Fri 5 Dec, takes 2-4 working days, needed by Thu 11 Dec
SH-1101: posted Tue 9 Dec, takes 1-2 working days, needed by Thu 11 Dec
</orders>"""
