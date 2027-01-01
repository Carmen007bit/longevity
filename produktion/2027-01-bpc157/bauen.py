"""Baut das BPC-157-Reel: B-Roll mit Kamerafahrt, Overlays, Untertitel, Voiceover."""
import json, subprocess, os
R='roh'; FPS=30; END=85.8
szenen=[('b0',0,5.18),('b1',5.18,14.6),('b5',14.6,25.98),('b2',25.98,38.22),('b3',38.22,49.28),('b4',49.28,67.36),('b1',67.36,80.96),('b5',80.96,END)]
ov=[('o1',0.15,5.18),('o2',5.25,14.6),('o3',14.65,25.98),('o4',26.05,38.22),('o5',38.3,49.28),('o6',49.35,56.88),('o7',56.95,67.36),
    ('o8a',67.36,70.04),('o8b',70.04,71.62),('o8c',71.62,73.48),('o8d',73.48,75.26),('o8e',75.26,80.96),('o9',80.96,END)]
os.makedirs('tmp',exist_ok=True)
clips=[]
for i,(img,a,b) in enumerate(szenen):
    d=b-a; n=int(round(d*FPS)); out=f'tmp/s{i}.mp4'
    if os.path.exists(out): clips.append(out); continue
    zin = i%2==0
    z = f"'min(1+0.07*on/{n},1.07)'" if zin else f"'max(1.07-0.07*on/{n},1.0)'"
    vf=(f"scale=1620:2880,zoompan=z={z}:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={n}:s=1080x1920:fps={FPS},"
        f"eq=brightness=-0.04:saturation=1.05,format=yuv420p")
    subprocess.run(['ffmpeg','-v','error','-y','-loop','1','-i',f'{R}/{img}.png','-vf',vf,'-frames:v',str(n),'-c:v','libx264','-crf','18','-preset','veryfast',out],check=True)
    clips.append(out)
open('tmp/list.txt','w').write(''.join(f"file '{os.path.basename(c)}'\n" for c in clips))
subprocess.run(['ffmpeg','-v','error','-y','-f','concat','-safe','0','-i','tmp/list.txt','-c','copy','tmp/bg.mp4'],check=True)
# Untertitel
w=json.load(open(f'{R}/words.json'))
fix={'Ja':'ja','BPC':'BPC-','durch':'Durch','Blutung':'blutung','Entschieben':'Entschieden',"Schreibt's":'Schreib’s','Größere':'größere','Apothekenrezepturen':'Apotheken-Rezepturen','nächstes':'Nächstes'}
toks=[]
for t,s,e in w:
    base=t.rstrip('.,?!'); p=t[len(base):]
    toks.append([fix.get(base,base)+p,s,e])
# BPC- 157 zusammenziehen, Durch+blutung
m=[]
for t in toks:
    if m and (m[-1][0].endswith('BPC-') or m[-1][0]=='Durch'): m[-1]=[m[-1][0]+t[0],m[-1][1],t[2]]
    else: m.append(t)
chunks=[];cur=[]
for t in m:
    cur.append(t); txt=' '.join(x[0] for x in cur)
    nxt=len(txt)
    if t[0][-1] in '.?!' or (t[0][-1]==',' and nxt>12) or nxt>24: chunks.append(cur); cur=[]
if cur: chunks.append(cur)
# kurze Reste an den vorigen Block hängen
m2=[]
for c in chunks:
    if m2 and len(c)==1 and len(' '.join(x[0] for x in m2[-1]+c))<=34 and m2[-1][-1][0][-1] not in '.?!': m2[-1]=m2[-1]+c
    else: m2.append(c)
chunks=m2
def ts(x):
    h=int(x//3600);mi=int(x%3600//60);s=x%60;return f"{h}:{mi:02d}:{s:05.2f}"
ass=["[Script Info]","ScriptType: v4.00+","PlayResX: 1080","PlayResY: 1920","","[V4+ Styles]",
"Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
"Style: U,Manrope,62,&H00FAF3F1,&H00FAF3F1,&H00200C08,&H80200C08,-1,0,0,0,100,100,0,0,1,3,2,2,90,90,420,1","","[Events]","Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
for i,c in enumerate(chunks):
    a=c[0][1]; b=chunks[i+1][0][1] if i+1<len(chunks) and chunks[i+1][0][1]-c[-1][2]<0.6 else c[-1][2]+0.25
    ass.append(f"Dialogue: 0,{ts(a)},{ts(b)},U,,0,0,0,,{' '.join(x[0] for x in c)}")
open('tmp/untertitel.ass','w').write('\n'.join(ass)+'\n')
# Overlays + Untertitel + Ton
inp=['-i','tmp/bg.mp4']; fc=[]; last='[0:v]'
for k,(o,a,b) in enumerate(ov):
    inp+=['-loop','1','-t',str(END),'-i',f'ov/{o}.png']
    fade = 'fade=in:st=%.2f:d=0.35:alpha=1'%a if o not in('o8b','o8c','o8d','o8e') else 'null'
    fc.append(f"[{k+1}:v]format=rgba,{fade}[f{k}]")
    fc.append(f"{last}[f{k}]overlay=0:0:enable='between(t,{a},{b})'[v{k}]"); last=f'[v{k}]'
fc.append(f"{last}ass=tmp/untertitel.ass:fontsdir=../fonts[vout]")
inp+=['-i',f'{R}/vo.mp3']
a_idx=len(ov)+1
subprocess.run(['ffmpeg','-v','error','-y',*inp,'-filter_complex',';'.join(fc),'-map','[vout]','-map',f'{a_idx}:a',
  '-af','apad','-t',str(END),'-c:v','libx264','-crf','20','-preset','medium','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-movflags','+faststart','reel-bpc157-entwurf.mp4'],check=True)
print('ok', len(chunks), 'Untertitel')
# Musik unter die Stimme legen (leise, duckt unter der Stimme, Ausblenden am Ende)
if os.path.exists(f'{R}/musik.mp3'):
    af=(f"[1:a]aresample=48000,loudnorm=I=-15:TP=-1.5:LRA=11,apad,atrim=0:{END}[vo];[vo]asplit[vo1][vo2];"
        f"[2:a]aresample=48000,loudnorm=I=-29:TP=-9,atrim=0:{END},afade=t=in:st=0:d=1.5,afade=t=out:st={END-2.5}:d=2.5[mu];"
        f"[mu][vo1]sidechaincompress=threshold=0.05:ratio=4:attack=30:release=500[duck];"
        f"[vo2][duck]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.89[a]")
    subprocess.run(['ffmpeg','-v','error','-y','-i','reel-bpc157-entwurf.mp4','-i',f'{R}/vo.mp3','-i',f'{R}/musik.mp3',
      '-filter_complex',af,'-map','0:v','-map','[a]','-c:v','copy','-c:a','aac','-b:a','192k','-movflags','+faststart','tmp/mit-musik.mp4'],check=True)
    os.replace('tmp/mit-musik.mp4','reel-bpc157-entwurf.mp4')
    print('Musik gemischt')
