"""The whole Nauctis line: every store title -> exactly the one product it is (link rule, checkout's words)."""
import sys,os; D=os.path.abspath(sys.argv[1]); sys.path.insert(0,D); import tempfile; os.chdir(tempfile.mkdtemp())
import products,finder
import importlib; ab=importlib.import_module('amazon_buy')
L=[('Nauctis Collector Booster Box','box'),('Nauctis Play Booster Box','play_booster_box'),('Nauctis Collector Booster','pack'),('Nauctis Bundle','bundle'),('Nauctis Secret Lair Bundle','bundle'),('Nauctis Draft Night Box','bundle')]+[(f'Nauctis {d} Precon Commander Deck','commander_deck') for d in('Merfolk Regiment','Terrors of the Abyss','Blood in the Water','Seal the Deal')]+[(f'Nauctis {d} Premium Commander Deck','commander_deck') for d in('Merfolk Regiment','Terrors of the Abyss','Blood in the Water','Seal the Deal')]
W="Wizards of The Coast - Magic: The Gathering Nauctis: The Sunken Realm "; A="Magic: The Gathering Nauctis: The Sunken Realm "
T=[(W+"Collector Booster Box (12 Packs)",0),(A+"Collector Booster Display | 12 Packs + 1 Sunken Treasures Box Topper Card",0),(W+"Booster Box (30 Packs)",1),(A+"Booster Display | 30 Packs + 1 Sunken Treasures Box Topper Card",1),(A+"Collector Booster",2),(A+"Bundle | 9 Booster Packs, 30 Lands, 1 Foil Alt-Art Promo Card + Exclusive Accessories",3),(A+"Secret Lair Bundle",4),(A+"Draft Night | 1 Collector Booster, 12 Booster Packs, 90 Lands",5),(A+"Draft Night Box",5)]
for i,d in enumerate(('Merfolk Regiment','Terrors of the Abyss','Blood in the Water','Seal the Deal')): T+=[(W+"Commander Deck - "+d,6+i),("Nauctis: The Sunken Realm Commander Deck - "+d+" | 100-Card Magic: The Gathering Deck + Accessories",6+i),("Magic: The Gathering Nauctis, the Sunken Realm Commander Deck: "+d,6+i),(W+"Premium Edition Commander Deck - "+d,10+i)]
T+=[(A+"Commander Deck Bundle | Includes All 4 Decks (Merfolk Regiment, Terrors of the Abyss, Blood in the Water, Seal the Deal)",None),("Nauctis: The Sunken Realm Premium Edition Commander Deck Bundle | All 4 Decks in Traditional Foil (Merfolk Regiment, Terrors of the Abyss, Blood in the Water, Seal the Deal)",None),(A+"Collector Booster Omega Box",None),(A+"Prerelease Pack",None),("Magic: The Gathering The Hobbit Collector Booster Box",None),("Ultra Pro Nauctis Commander Deck Box Merfolk Regiment sleeves",None)]
R=[dict(id=n,match_name=n,kind=k,url='https://www.bestbuy.com/x',max_price=500) for n,k in L]
def words(t,x):
    tk,fb=ab._bb_words(t); x=x.lower(); return all(any(a in x for a in w.split('|')) for w in tk) and not any(f in x for f in fb)
bl=bw=0
for x,i in T:
    want=set() if i is None else {i}; g={j for j,t in enumerate(R) if finder.pick('bestbuy',[('https://www.bestbuy.com/p/1','1',x)],t)}; w={j for j,t in enumerate(R) if words(t,x)}
    if g!=want: bl+=1; print('LINK ',x[:95],'->',[L[j][0] for j in g],'wanted',[L[j][0] for j in want])
    if not want<=w or (w&g)-want: bw+=1; print('WORDS',x[:95],'->',[L[j][0] for j in w],'wanted',[L[j][0] for j in want])
print(len(T),'titles x',len(R),'products; wrong links',bl,'; checkout would stop or pass wrongly',bw)
