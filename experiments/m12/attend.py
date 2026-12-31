"""Selective attention: turns the full object list into what matters for the task.
Decoration is dropped, items are ranked against the goal, and the rest is given by name only (the agent can ask for it)."""
import re
from collections import defaultdict,Counter
STOP=set('the and then with from into its own use using using call called named name add one two this that them your you are for app page click piece target type press end typed text enter convert create move set make to of in on a an it is at by'.split())
NEAR,ASKED=100,25 # a question about a point covers this many pixels; most items per answer
ALWAYS,FILL,MOST,NAMES=3,1100,90,40 # score that is always sent; characters for the rest; hard limit; names listed without position
words=lambda t:re.findall(r'[a-z0-9]+',t.lower())
class Attention:
    def __init__(s,goal,ids):
        s.ids=ids;s.quoted={q.lower() for q in re.findall(r'"([^"]+)"',goal)};s.goal={w for w in words(goal) if len(w)>2 and w not in STOP};s.sent={};s.known={};s.all={};s.first=True;s.f=None
    def match(s,t):
        t=t.lower()
        if any(q in t for q in s.quoted):return True
        return any(a==b or (min(len(a),len(b))>=4 and (a.startswith(b) or b.startswith(a))) for a in words(t) for b in s.goal)
    def items(s,new,live):
        """Objects -> items with a label and a click point. Thin lines, shadows, frames and parts of drawings are left out."""
        texts={};out={}
        for i,b in new.items():
            if b['k']!='t' or not b['t'] or (len(b['t'])>12 and sum(ch.isalnum() for ch in b['t'])<.3*len(b['t'])):continue # empty, or a drawing made of characters
            o=live[i];size=o['style'][1] or 14;w=max(4,o['w']-(size if o['h']!=14 else 0))
            dup=next((j for j,t in texts.items() if t['t']==b['t'] and abs(t['x']-b['x'])<=3 and abs(t['y']-b['y'])<=3),None)
            if dup:texts.pop(dup)
            texts[i]=dict(t=b['t'],x=b['x'],y=b['y'],w=w,cx=round(b['x']+w/2),cy=round(b['y']-size*.35),m=b['m'],c=b['c'])
        B={i:b for i,b in new.items() if b['k']=='b' and min(b['w'],b['h'])>4 and max(b['w'],b['h'])>=8}
        holds=lambda b,x,y:b['x']-1<=x<=b['x']+b['w']+1 and b['y']-1<=y<=b['y']+b['h']+1
        inside=defaultdict(list)
        for i,t in texts.items():
            c=[(b['w']*b['h'],-j) for j,b in B.items() if holds(b,t['x'],t['cy'])]
            if c:inside[-min(c)[1]].append(i)
        used=set()
        for j,v in inside.items():
            b=B[j];v.sort(key=lambda i:texts[i]['x'])
            if b['h']<=72 and len(v)<=3 and max(texts[i]['cy'] for i in v)-min(texts[i]['cy'] for i in v)<=6 and all(texts[q]['x']-texts[p]['x']-texts[p]['w']<=20 for p,q in zip(v,v[1:])):
                out[j]=dict(k='c',t=' '.join(texts[i]['t'] for i in v),x=b['x']+b['w']//2,y=b['y']+b['h']//2,c=b['c'],m=next((texts[i]['m'] for i in v if texts[i]['m']!='plain'),'plain'),w=b['w'],h=b['h']);used|=set(v)
        for i,t in texts.items():
            if i not in used:out[i]=dict(k='t',t=t['t'],x=t['cx'],y=t['cy'],c=t['c'],m=t['m'],w=0,h=0,l=t['x'],r=t['x']+t['w'])
        kept=[]
        for j,b in sorted(B.items(),key=lambda z:-z[1]['w']*z[1]['h']):
            if j in out or b['w']*b['h']>=.85*700000:continue
            r=lambda z:holds(b,z['x'],z['y'])
            if any(r(z) for z in out.values() if z['k']!='u'):continue # a frame around labelled things
            within=[c for i,c in B.items() if i!=j and c['w']*c['h']<b['w']*b['h'] and holds(b,c['x'],c['y']) and holds(b,c['x']+c['w'],c['y']+c['h'])]
            area=b['w']>=200 and b['h']>=150 # a work area stays listed, and so do the things drawn on it
            if within and b['h']>64 and not area:continue
            if any(holds(p,b['x'],b['y']) and holds(p,b['x']+b['w'],b['y']+b['h']) for p in kept):continue # part of a drawing
            if any(z['k']=='c' and z['w']*z['h']>b['w']*b['h'] and abs(z['x']-b['x'])<=z['w']/2 and abs(z['y']-b['y'])<=z['h']/2 and b['w']<8 for z in out.values()):continue
            if not area:kept.append(b)
            out[j]=dict(k='u',t='',x=b['x']+b['w']//2,y=b['y']+b['h']//2,c=b['c'],m='plain',w=b['w'],h=b['h'],s=b['s'])
        n=defaultdict(Counter)
        for z in out.values():
            if z['k']=='c':n[z['h']][z['c']]+=1
        for z in out.values():z['odd']=z['k']=='c' and sum(n[z['h']].values())>=3 and n[z['h']][z['c']]==1
        s.boxes=[b for b in B.values() if b['w']>=100 and b['h']>=60 and b['w']*b['h']<.85*700000]
        return out
    def score(s,I,focus,at):
        hit={i for i,z in I.items() if z['t'] and s.match(z['t'])};region=None
        for i in hit: # the smallest panel that holds a match
            c=[b for b in s.boxes if b['x']<=I[i]['x']<=b['x']+b['w'] and b['y']<=I[i]['y']<=b['y']+b['h']]
            if c:
                b=min(c,key=lambda b:b['w']*b['h'])
                region=(region or [])+[b]
        R={}
        for i,z in I.items():
            v={'c':2,'t':1,'u':0}[z['k']]
            if i in hit:v+=4
            if z['k']=='u' and z['w']>=200 and z['h']>=150:v+=3 # an empty work area, such as a canvas
            if region and any(b['x']<=z['x']<=b['x']+b['w'] and b['y']<=z['y']<=b['y']+b['h'] for b in region):v+=1 if z['k']=='u' else 3
            if at and abs(z['x']-at[0])<=150 and abs(z['y']-at[1])<=150:v+=2
            if z['k']=='u' and max(z['w'],z['h'])<20:v-=2
            if i==focus:v+=5
            R[i]=v
        return R
    @staticmethod
    def cutoff(t):return t if len(t)<=80 else t[:77]+'...'
    def line(s,i,z):
        t=s.cutoff(z['t']).replace('"',"'");m='' if z['m']=='plain' else ' '+z['m']
        if z['k']=='t':return f'{i} "{t}" {z["x"]},{z["y"]}{m}'
        if z['k']=='c':return f'{i} [{t}] {z["x"]},{z["y"]}{m}'+(f' {z["c"]}' if z['odd'] else '')
        return f'{i} [] {z["x"]},{z["y"]} {z["w"]}x{z["h"]} {z["c"]}'+(' '+z['s'] if z.get('s') else '')
    def tell(s,ids,I):
        L=[];same=defaultdict(list)
        for i in sorted(ids,key=lambda i:(I[i]['y']//12,I[i]['x'])):
            z=I[i];s.sent[i]=dict(z)
            if z['k']=='u':same[z['w'],z['h'],z.get('s') or ''].append(i)
            else:L.append(s.line(i,z))
        for (w,h,sh),v in same.items():
            cs={I[i]['c'] for i in v}
            L.append(s.line(v[0],I[v[0]]) if len(v)==1 else f'[] {w}x{h}'+(f' {I[v[0]]["c"]}' if len(cs)==1 else '')+(' '+sh if sh else '')+': '+' '.join(f'{i}@{I[i]["x"]},{I[i]["y"]}'+(f' {I[i]["c"]}' if len(cs)>1 else '') for i in v))
        return L
    def typing(s,I,c):
        """The item that holds the text cursor: the smallest box around it, or else text on the same line."""
        x,y=c;B=[(z['w']*z['h'],i) for i,z in I.items() if z['w'] and abs(x-z['x'])<=z['w']/2+2 and abs(y-z['y'])<=z['h']/2+2 and z['h']<=80]
        if B:return min(B)[1]
        X=[(abs(z['y']-y),i) for i,z in I.items() if z['k']=='t' and abs(z['y']-y)<=10 and z['l']-8<=x<=z['r']+20]
        return min(X)[1] if X else None
    def update(s,new,live,focus,at,caret=None):
        I=s.items(new,live)
        if caret:focus=s.typing(I,caret)
        R=s.score(I,focus,at);L=[];s.all=I
        gone=[i for i in s.sent if i not in I]
        if gone:L.append('gone '+s.ids(gone))
        for i in gone:s.sent.pop(i)
        mv=defaultdict(list);st=defaultdict(list)
        for i,a in s.sent.items():
            b=I[i]
            if (a['x'],a['y'])!=(b['x'],b['y']):mv[b['x']-a['x'],b['y']-a['y']].append(i)
            if a['t']!=b['t'] or a['k']!=b['k']:L.append(f'{i}="'+s.cutoff(b['t']).replace('"',"'")+'"')
            if a['c']!=b['c']:st['color '+b['c']].append(i)
            if a['m']!=b['m']:st[b['m']].append(i)
            if a.get('s')!=b.get('s') and b['k']=='u':st['shape '+(b.get('s') or 'box')].append(i)
            s.sent[i]=dict(b)
        L+=[f'move {s.ids(v)} {x:+d},{y:+d}' for (x,y),v in mv.items()]
        fresh=[i for i in I if i not in s.sent and (s.first or i not in s.known or s.known[i]!=I[i]['t'] or R[i]>=ALWAYS+2)]
        rank=sorted(fresh,key=lambda i:(-R[i],I[i]['y'],I[i]['x']));keep=[];room=FILL
        for i in rank[:MOST]:
            if R[i]<ALWAYS:room-=20 if I[i]['k']=='u' else len(s.line(i,I[i]))
            if R[i]>=ALWAYS or room>=0:keep.append(i)
        L+=s.tell(keep,I)+[f'{s.ids(v)} {k}' for k,v in st.items()]
        rest=[i for i in rank if i not in s.sent];names=list(dict.fromkeys(I[i]['t'][:30] for i in rest if I[i]['t']))
        if names:L.append('also: '+' | '.join(names[:NAMES])+(f' | {len(names)-NAMES} more' if len(names)>NAMES else ''))
        if blank:=[I[i] for i in rest if not I[i]['t']]:
            X=[z['x'] for z in blank];Y=[z['y'] for z in blank];L.append(f'{len(blank)} unlabelled shapes not listed, between {min(X)},{min(Y)} and {max(X)},{max(Y)}')
        s.known={i:z['t'] for i,z in I.items()};s.first=False
        f=focus if focus in s.sent else ('at',caret[1]) if caret else None
        if f!=s.f:L.append(f'focus at {caret[0]},{caret[1]}' if isinstance(f,tuple) else f'focus {f or "none"}')
        s.f=f;lost=[i for i in s.sent if s.sent[i]!=I[i]]
        return L,f'attention out of date {lost[:4]}' if lost else ''
    def look(s,q):
        """The agent asked for something: a label, or a point [x,y]. Answers are limited in size."""
        if isinstance(q,list):
            d=lambda z:max(abs(q[0]-z['x'])-z['w']/2,abs(q[1]-z['y'])-z['h']/2,0);v=sorted((i for i,z in s.all.items() if d(z)<=NEAR),key=lambda i:d(s.all[i]))
        else:
            t=q.lower().strip();w=set(words(q));v=[i for i,z in s.all.items() if t and t in z['t'].lower()] or [i for i,z in s.all.items() if w&set(words(z['t']))]
        L=s.tell(v[:ASKED],s.all) if v else ['nothing found']
        return L+([f'{len(v)-ASKED} more not listed'] if len(v)>ASKED else [])
    def points(s):return [[i,z['x'],z['y'],z['w'],z['h'],z['t']] for i,z in s.sent.items()]
