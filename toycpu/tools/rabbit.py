"""Rabbit-hole marks for the pages no other tool generates: the slides and the whole-CPU drawing.

    python3 rabbit.py --deck deck

Each slide's title gets a <span class="rh rhN">🐇Ⅲ</span> (styled in deck.css), and
datapath-control.svg the same pill as the generated drawings. The levels are modlib.RABBIT.
Safe to run again: old marks are replaced.
"""
import argparse, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from modlib import RABBIT, RH_NUM, RH_WHAT, rabbit, rabbit_mark

ap = argparse.ArgumentParser()
ap.add_argument('--deck', required=True)
ARGS = ap.parse_args()

deck = json.load(open(os.path.join(ARGS.deck, 'deck.json'), encoding='utf-8'))
for sid in deck['order']:
    p = os.path.join(ARGS.deck, 'slides', sid + '.html')
    s = open(p, encoding='utf-8').read()
    s = re.sub(r'<span class="rh rh\d"[^>]*>[^<]*</span>', '', s)
    n = rabbit('slide/' + sid)
    if n:
        s = re.sub(r'(<h[12][^>]*>)(.*?)(</h[12]>)',
                   lambda m: f'{m.group(1)}{m.group(2)}<span class="rh rh{n}" title="Rabbit hole {RH_NUM[n]}: {RH_WHAT[n]}">🐇{RH_NUM[n]}</span>{m.group(3)}',
                   s, count=1, flags=re.S)
    open(p, 'w', encoding='utf-8').write(s)
p = os.path.join(ARGS.deck, 'project', 'datapath-control.svg')
s = rabbit_mark(open(p, encoding='utf-8').read(), 'datapath-control')   # read it all before writing
open(p, 'w', encoding='utf-8').write(s)
print('rabbit: marked', sum(1 for sid in deck['order'] if rabbit('slide/' + sid)), 'slides and datapath-control.svg')
