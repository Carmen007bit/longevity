import sys,os; os.chdir(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0,'../werkzeug'); from reel import Reel
r=Reel('.'); z=r.zeit; B='../2027-01-bpc157/roh/'
t=[0,z('Es geht um'),z('Im Juli'),z('Ende Oktober'),z('Heißt das'),z('Und für Deutschland'),z('Was es zeigt'),z('Welches der sechs')]
szenen=[('roh/b3.png',t[0],t[1]),('roh/b0.png',t[1],t[2]),('roh/b1.png',t[2],t[3]),('roh/b2.png',t[3],t[4]),(B+'b5.png',t[4],t[5]),('roh/b4.png',t[5],t[7]),(B+'b1.png',t[7],None)]
ov=[('o1',0.15,t[1]),('o2',t[1]+.05,t[2]),('o3',t[2]+.05,t[3]),('o4',t[3]+.05,t[4]),('o5',t[4]+.05,t[5]),('o6',t[5]+.05,t[6]),('o7',t[6]+.05,t[7]),('o9',t[7],None)]
print(t); r.bauen(szenen,ov,'reel-news-usa-entwurf.mp4')
