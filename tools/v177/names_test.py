import sys,json,re; sys.path.insert(0,sys.argv[1]); import products,finder,push_listener as pl
new='raw' in products.title_matches.__code__.co_varnames
def T(n,k,s='bestbuy',c=500,**x): return dict(id=n,match_name=n,kind=k,url={'bestbuy':'https://www.bestbuy.com/x','target':'https://www.target.com/x','walmart':'https://www.walmart.com/x','amazon':'https://www.amazon.com/dp/x','gamestop':'https://www.gamestop.com/x'}[s],max_price=c,**x)
P=[T('Nauctis Collector Booster Box','box'),T('Nauctis Play Booster Box','play_booster_box'),T('Nauctis Secret Lair Bundle','bundle'),T('Nauctis Merfolk Regiment Precon Commander Deck','commander_deck'),T('Nauctis Seal the Deal Precon Commander Deck','commander_deck'),T('Nauctis Terrors of the Abyss Precon Commander Deck','commander_deck'),T('Nauctis Blood In the Water Commander Deck','commander_deck'),T('Nauctis Draft Night Box','bundle'),T('The Hobbit Collector Booster Box','box'),T('The Hobbit Collector Booster','pack'),T('The Hobbit Gift Bundle','bundle'),T('Star Trek Collector Booster Box','box'),T('Star Trek Collector Booster','pack'),T('Star Trek Beam Me Up Bundle','bundle'),T('Lorwyn Eclipsed Collector Booster Box','box'),T('Reality Fracture Collector Booster Box','box'),T('Reality Fracture Secret Lair Bundle','bundle'),T('Marvel Collector Booster Box','box'),T('Marvel Super Heroes Collector Booster Box','box'),T('Marvel Super Heroes Gift Bundle','bundle'),T('Kamigawa: Neon Dynasty Collector Booster Box','box')]
C=[ # what a store / tracker writes -> which products it is
("Magic: The Gathering Nauctis, the Sunken Realm Collector Booster Display",{'Nauctis Collector Booster Box'}),
("Magic: The Gathering - Nauctis: The Sunken Realm Collector Booster Box (12 packs)",{'Nauctis Collector Booster Box'}),
("Magic: The Gathering Nauctis: The Sunken Realm Secret Lair Bundle",{'Nauctis Secret Lair Bundle'}),
("Magic The Gathering | Nauctis: The Sunken Realm Play Booster Box | 30 Packs",{'Nauctis Play Booster Box'}),
("Magic: The Gathering Nauctis, the Sunken Realm Commander Deck: Seal the Deal",{'Nauctis Seal the Deal Precon Commander Deck'}),
("Magic: The Gathering Nauctis, the Sunken Realm Commander Deck: Terrors of the Abyss",{'Nauctis Terrors of the Abyss Precon Commander Deck'}),
("Magic: The Gathering Nauctis, the Sunken Realm Commander Deck: Merfolk Regiment",{'Nauctis Merfolk Regiment Precon Commander Deck'}),
("Magic: The Gathering Nauctis, the Sunken Realm Premium Commander Deck: Merfolk Regiment",set()),
("Magic: The Gathering Nauctis, the Sunken Realm Commander Deck",set()),
("Magic: The Gathering Nauctis, the Sunken Realm Collector Booster Omega Box",set()),
("Magic: The Gathering Nauctis, the Sunken Realm Collector Booster Pack",set()),
("Magic: The Gathering Nauctis: The Sunken Realm Bundle",set()),
("Magic: The Gathering Nauctis: The Sunken Realm Gift Bundle",set()),
("Magic: The Gathering Nauctis: The Sunken Realm Draft Night Box",{'Nauctis Draft Night Box'}),
("Magic: The Gathering Marvel Darkhold Destiny Collector Booster Box",set()),
("Magic: The Gathering Marvel Darkhold Destiny Arcanum Bundle Box",set()),
("Magic: The Gathering Marvel Super Heroes Gift Bundle",{'Marvel Super Heroes Gift Bundle'}),
("Magic: The Gathering Marvel Super Heroes Collector Booster Box",{'Marvel Super Heroes Collector Booster Box'}),
("Magic: The Gathering Lorwyn Eclipsed Collector Booster Omega Box",set()),
("Magic: The Gathering Lorwyn Eclipsed Play Booster",set()),
("Magic: The Gathering Star Trek Beam Me Up Bundle",{'Star Trek Beam Me Up Bundle'}),
("Magic: The Gathering Star Trek Commander Deck: Klingon Fury",set()),
("Magic: The Gathering Star Trek Draft Night Box",set()),
("Magic: The Gathering The Hobbit Collector Booster Box",{'The Hobbit Collector Booster Box'}),
("Magic: The Gathering The Hobbit Collector Booster",{'The Hobbit Collector Booster'}),
("Magic: The Gathering The Hobbit Scene Boxes Treasures of Smaug",set()),
("Magic: The Gathering Reality Fracture Secret Lair Bundle",{'Reality Fracture Secret Lair Bundle'}),
("Magic: The Gathering - Kamigawa: Neon Dynasty Collector Booster Box",{'Kamigawa: Neon Dynasty Collector Booster Box'}),
("Nauctis: The Sunken Realm Japanese Collector Booster Box",set()),
("Wizards of The Coast - Magic: The Gathering Nauctis: The Sunken Realm Booster Box (30 Packs)",{'Nauctis Play Booster Box'}),
("Magic: The Gathering Nauctis: The Sunken Realm Booster Display | 30 Packs + 1 Sunken Treasures Box Topper Card",{'Nauctis Play Booster Box'}),
("Wizards of The Coast - Magic: The Gathering Nauctis: The Sunken Realm Collector Booster Box (12 Packs)",{'Nauctis Collector Booster Box'}),
("Magic: The Gathering Nauctis: The Sunken Realm Collector Booster Display | 12 Packs + 1 Sunken Treasures Box Topper Card",{'Nauctis Collector Booster Box'}),
("Wizards of The Coast - Magic: The Gathering Nauctis: The Sunken Realm Premium Edition Commander Deck - Seal the Deal",set()),
("Wizards of The Coast - Magic: The Gathering Nauctis: The Sunken Realm Commander Deck - Seal the Deal",{'Nauctis Seal the Deal Precon Commander Deck'}),
("Wizards of The Coast - Magic: The Gathering Nauctis: The Sunken Realm Commander Deck - Blood in the Water",{'Nauctis Blood In the Water Commander Deck'}),
("Magic: The Gathering Nauctis: The Sunken Realm Commander Deck Bundle | Includes All 4 Decks (Merfolk Regiment, Terrors of the Abyss, Blood in the Water, Seal the Deal)",set()),
("Magic: The Gathering Nauctis: The Sunken Realm Bundle | 9 Booster Packs, 30 Lands, 1 Foil Alt-Art Promo Card",set()),
("Magic: The Gathering Nauctis: The Sunken Realm Draft Night | 1 Collector Booster, 12 Booster Packs, 90 Lands",{"Nauctis Draft Night Box"}),
("Star Trek: Nauctis Playmat for Collector Booster Box",set()),
]
bad=0
for text,want in C:
    got={t['match_name'] for t in P if finder.pick('bestbuy',[('https://www.bestbuy.com/p/1','1',text)],t)}
    al={t['match_name'] for t in pl.classify(f"{text} in stock at Best Buy $99.99",P)[0]}
    f = got==want; bad+=not f
    print('ok ' if f else 'BAD',text[:88],'| link:',sorted(got-want) and 'WRONG '+str(sorted(got-want)) or ('missing '+str(sorted(want-got)) if want-got else 'right'),'| alert:', 'right' if al==want else f'extra {sorted(al-want)} missing {sorted(want-al)}')
print('wrong links/misses:',bad,'of',len(C))
