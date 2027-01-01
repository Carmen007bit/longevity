import sys,os; os.chdir(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0,'../werkzeug'); from reel import Reel
r=Reel('.'); z=r.zeit; B='../2027-01-bpc157/roh/'; N='../2027-01-news-usa/roh/'
t=[0,z('In den Neunzigern'),z('Es wirkt ähnlich'),z('2005 wird'),z('2017 folgt'),z('Plötzlich weiß'),z('Aber es gibt'),z('Die meisten Hype-Peptide'),z('Das heißt nicht'),z('Welches Peptid interessiert')]
szenen=[('roh/b1.png',t[0],t[1]),('roh/b0.png',t[1],t[2]),('roh/b2.png',t[2],t[3]),('roh/b3.png',t[3],t[4]),(B+'b1.png',t[4],t[5]),(N+'b0.png',t[5],t[6]),(B+'b5.png',t[6],t[9]),(B+'b2.png',t[9],None)]
ov=[('o1',0.15,t[1]),('o2',t[1]+.05,t[2]),('o3',t[2]+.05,t[3]),('o4',t[3]+.05,t[4]),('o5',t[4]+.05,t[5]),('o6',t[5]+.05,t[6]),('o7a',t[6],t[7]),('o7b',t[7],t[8]),('o7c',t[8],t[9]),('o9',t[9],None)]
print(t); r.bauen(szenen,ov,'reel-hype-glp1-entwurf.mp4',ohne_fade=('o7b','o7c'))
