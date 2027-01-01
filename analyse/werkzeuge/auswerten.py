"""Apify-Reel-Export auswerten: Median und Faktor je Account, Werbung markieren, neue Ausreißer listen.
Aufruf: python3 -I analyse/werkzeuge/auswerten.py <reels.json> <datum YYYY-MM-DD>
Schreibt analyse/daten/reels-<datum>.csv (Passung/Säule/Format leer – bewertet Claude danach) und
gibt neue Reels (Link nicht in früheren CSVs) mit Faktor >= 2 aus."""
import json, sys, csv, re, glob, statistics as st
src, datum = sys.argv[1], sys.argv[2]
alt = set()
for f in glob.glob('analyse/daten/reels-*.csv'):
    if datum not in f:
        alt |= {r.get('link') or r.get('url') for r in csv.DictReader(open(f))}
def account(x):
    m = re.search(r'instagram\.com/([^/?]+)', x.get('inputUrl') or '')
    return (m.group(1) if m else x.get('ownerUsername') or '').lower()
je = {}
for x in json.load(open(src)):
    if not x.get('error'):
        je.setdefault(account(x), []).append(x)
zeilen = []
for a, xs in je.items():
    views = [x.get('videoPlayCount') or x.get('videoViewCount') or 0 for x in xs]
    med = st.median(views) if views else 0
    for x, v in zip(xs, views):
        cap = (x.get('caption') or '').replace('\n', ' ').strip()
        m = re.match(r'(.{20,}?[.!?])(\s|$)', cap)
        werbung = bool(re.search(r'#(ad|anzeige|werbung)\b|anzeige|werbung|sponsored|paid partnership|code\s+\w+', cap, re.I)) or bool(x.get('isSponsored'))
        zeilen.append(dict(account=a, link=x.get('url'), datum=(x.get('timestamp') or '')[:10], views=v,
            likes=x.get('likesCount'), kommentare=x.get('commentsCount'), median=int(med),
            faktor=round(v / med, 1) if med else 0, hook=m.group(1) if m else cap[:120], format='', saeule='',
            passung='', laenge=round(x.get('videoDuration') or 0), werbung='ja' if werbung else '',
            caption=cap[:300], neu=x.get('url') not in alt))
felder = ['account','link','datum','views','likes','kommentare','median','faktor','hook','format','saeule','passung','laenge','werbung']
w = csv.DictWriter(open(f'analyse/daten/reels-{datum}.csv', 'w', newline=''), fieldnames=felder, extrasaction='ignore')
w.writeheader(); w.writerows(zeilen)
neu = {}
for z in zeilen:
    if z['neu']: neu[z['account']] = neu.get(z['account'], 0) + 1
print('Neue Reels je Account:', neu)
print('Median je Account:', {a: next(z['median'] for z in zeilen if z['account'] == a) for a in je})
for z in sorted([z for z in zeilen if z['neu'] and z['faktor'] >= 2], key=lambda z: -z['faktor']):
    print(f"{z['account']:18} F{z['faktor']:<5} {z['views']:>9}v {z['kommentare']}k {z['link']}")
