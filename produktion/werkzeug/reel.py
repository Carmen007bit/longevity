"""Zellquelle-Reel bauen (Standard-Workflow).
Ein Reel-Ordner enthält: voiceover.txt, roh/vo.mp3, roh/words.json (faster-whisper), roh/*.png, overlays.html (Sektionen mit id),
bauen.py mit SZENEN und OVERLAYS. Zeiten werden über Textstellen im Sprechtext bestimmt: zeit('Satzanfang').
Untertitel kommen aus dem Sprechtext (richtige Schreibweise), getimt über die Whisper-Wörter."""
import json, subprocess, os, re, difflib
HIER=os.path.dirname(os.path.abspath(__file__)); FONTS=os.path.join(HIER,'..','fonts'); MUSIK=os.path.join(HIER,'..','2027-01-bpc157','roh','musik.mp3')
FPS=30

def norm(w): return re.sub(r'[^0-9a-zäöüß]','',w.lower())

class Reel:
    def __init__(self, ordner):
        self.d=ordner
        self.text=open(f'{ordner}/voiceover.txt').read().split()
        self.w=json.load(open(f'{ordner}/roh/words.json'))
        self._align()
        self.ende=self.w[-1][2]+1.6
    def _align(self):
        a=[norm(t) for t in self.text]; b=[norm(t) for t,_,_ in self.w]
        # Whisper-Wörter zu Zeichenketten zusammenfassen, damit Teilwörter passen
        sa=''.join(a); sb=''.join(b)
        # Zeit je Zeichen in sb
        tz=[]
        for (t,s,e) in self.w:
            n=len(norm(t)) or 1
            for k in range(len(norm(t))): tz.append(s+(e-s)*k/n)
        m=difflib.SequenceMatcher(None,sa,sb,autojunk=False)
        ca=[None]*len(sa)
        for i,j,n in m.get_matching_blocks():
            for k in range(n): ca[i+k]=tz[j+k]
        # fehlende Zeiten auffüllen
        last=0.0
        for i in range(len(ca)):
            if ca[i] is None: ca[i]=last
            last=ca[i]
        self.zeiten=[]; p=0
        for t in a:
            st=ca[p] if p<len(ca) else last; en=ca[p+len(t)-1] if t and p+len(t)-1<len(ca) else st
            self.zeiten.append((st,en+0.12)); p+=len(t)
    def zeit(self, stelle):
        s=stelle.split(); n=len(s)
        for i in range(len(self.text)-n+1):
            if [norm(x) for x in self.text[i:i+n]]==[norm(x) for x in s]: return round(self.zeiten[i][0],2)
        raise ValueError('nicht gefunden: '+stelle)
    def untertitel(self):
        chunks=[];cur=[]
        for i,t in enumerate(self.text):
            cur.append(i); txt=' '.join(self.text[j] for j in cur)
            if t[-1] in '.?!:' or (t[-1] in ',–' and len(txt)>12) or len(txt)>24: chunks.append(cur);cur=[]
        if cur: chunks.append(cur)
        m2=[]
        for c in chunks:
            if m2 and len(c)==1 and len(' '.join(self.text[j] for j in m2[-1]+c))<=34 and self.text[m2[-1][-1]][-1] not in '.?!': m2[-1]=m2[-1]+c
            else: m2.append(c)
        def ts(x): return f"0:{int(x//60):02d}:{x%60:05.2f}"
        L=["[Script Info]","ScriptType: v4.00+","PlayResX: 1080","PlayResY: 1920","","[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        "Style: U,Manrope,62,&H00FAF3F1,&H00FAF3F1,&H00200C08,&H80200C08,-1,0,0,0,100,100,0,0,1,3,2,2,90,90,420,1","","[Events]","Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
        for k,c in enumerate(m2):
            a=self.zeiten[c[0]][0]; e=self.zeiten[c[-1]][1]+0.2
            if k+1<len(m2): nxt=self.zeiten[m2[k+1][0]][0]; e=nxt if nxt-e<0.6 else e
            txt=' '.join(self.text[j] for j in c).replace('–','–')
            L.append(f"Dialogue: 0,{ts(a)},{ts(e)},U,,0,0,0,,{txt}")
        os.makedirs(f'{self.d}/tmp',exist_ok=True)
        open(f'{self.d}/tmp/untertitel.ass','w').write('\n'.join(L)+'\n')
    def overlays_rendern(self, ids):
        os.makedirs(f'{self.d}/ov',exist_ok=True)
        js=("const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1080,height:1920}});"
            f"await p.goto('file://{os.path.abspath(self.d)}/overlays.html');await p.waitForTimeout(3000);"
            f"for(const id of {json.dumps(ids)})await p.locator('#'+id).screenshot({{path:'{os.path.abspath(self.d)}/ov/'+id+'.png',omitBackground:true}});await b.close();}})()")
        subprocess.run(['node','-e',js],check=True)
    def bauen(self, szenen, overlays, ausgabe, ohne_fade=()):
        d=self.d; END=self.ende; os.makedirs(f'{d}/tmp',exist_ok=True)
        self.untertitel(); self.overlays_rendern([o for o,_,_ in overlays])
        clips=[]
        for i,(img,a,b) in enumerate(szenen):
            b=END if b is None else b; n=int(round((b-a)*FPS)); out=f'{d}/tmp/s{i}.mp4'
            if os.path.exists(out): clips.append(out); continue
            z=f"'min(1+0.07*on/{n},1.07)'" if i%2==0 else f"'max(1.07-0.07*on/{n},1.0)'"
            vf=f"scale=1620:2880,zoompan=z={z}:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={n}:s=1080x1920:fps={FPS},eq=brightness=-0.04:saturation=1.05,format=yuv420p"
            subprocess.run(['ffmpeg','-v','error','-y','-loop','1','-i',img,'-vf',vf,'-frames:v',str(n),'-c:v','libx264','-crf','18','-preset','veryfast',out],check=True)
            clips.append(out)
        open(f'{d}/tmp/list.txt','w').write(''.join(f"file '{os.path.basename(c)}'\n" for c in clips))
        subprocess.run(['ffmpeg','-v','error','-y','-f','concat','-safe','0','-i',f'{d}/tmp/list.txt','-c','copy',f'{d}/tmp/bg.mp4'],check=True)
        inp=['-i',f'{d}/tmp/bg.mp4']; fc=[]; last='[0:v]'
        for k,(o,a,b) in enumerate(overlays):
            b=END if b is None else b
            inp+=['-loop','1','-t',str(END),'-i',f'{d}/ov/{o}.png']
            fade='null' if o in ohne_fade else 'fade=in:st=%.2f:d=0.35:alpha=1'%a
            fc.append(f"[{k+1}:v]format=rgba,{fade}[f{k}]"); fc.append(f"{last}[f{k}]overlay=0:0:enable='between(t,{a},{b})'[v{k}]"); last=f'[v{k}]'
        fc.append(f"{last}ass={d}/tmp/untertitel.ass:fontsdir={FONTS}[vout]")
        n=len(overlays)
        inp+=['-i',f'{d}/roh/vo.mp3','-i',MUSIK]
        fc.append(f"[{n+1}:a]aresample=48000,loudnorm=I=-15:TP=-1.5:LRA=11,apad,atrim=0:{END}[vo];[vo]asplit[vo1][vo2]")
        fc.append(f"[{n+2}:a]aresample=48000,loudnorm=I=-29:TP=-9,atrim=0:{END},afade=t=in:st=0:d=1.5,afade=t=out:st={END-2.5}:d=2.5[mu]")
        fc.append("[mu][vo1]sidechaincompress=threshold=0.05:ratio=4:attack=30:release=500[duck]")
        fc.append("[vo2][duck]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.89[a]")
        subprocess.run(['ffmpeg','-v','error','-y',*inp,'-filter_complex',';'.join(fc),'-map','[vout]','-map','[a]','-t',str(END),
            '-c:v','libx264','-crf','20','-preset','medium','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-movflags','+faststart',f'{d}/{ausgabe}'],check=True)
        print('fertig',ausgabe,round(END,1),'s')
