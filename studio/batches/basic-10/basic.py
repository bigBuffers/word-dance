"""Run from the word-dance project root with studio/.venv/bin/python -B PATH/basic.py NEW_DIRECTORY."""
import hashlib, json, math, pathlib, sys
sys.path.insert(0, str(pathlib.Path.cwd()/'studio'))
import kit
words = json.loads(pathlib.Path(__file__).with_name('words.json').read_text())
out = pathlib.Path(sys.argv[1])
(out/'cards').mkdir(parents=True)
entries = {}
def start(w,top,bottom):
    global c
    c=kit.new(w,'window',(54,325,746,475),brief=words[w],s=.86)
    rect(0,0,800,500,0,c.lin('baseSky',0,top,1,bottom))
def end(sense,alt,hook):
    w=c.word
    c.write()
    raw=c.svg().encode()
    (out/'cards'/(w+'.svg')).write_bytes(raw)
    entries[w]=dict(display=words[w]['display'],first_example=words[w]['first_example'],expected_old_sha256=None,
        sha256=hashlib.sha256(raw).hexdigest(),license='generated',composition='contain',sense_zh=sense,
        alt_zh=alt,hook_zh=hook,note_zh='',approved=False)
def rect(x,y,w,h,r,col):
    c.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{col}"/>')
def oval(x,y,a,b,col,op=1):
    c.add(f'<ellipse cx="{x}" cy="{y}" rx="{a}" ry="{b}" fill="{col}" opacity="{op}"/>')
def path(d,col,w=0):
    pen=f'fill="none" stroke="{col}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"' if w else f'fill="{col}"'
    c.add(f'<path d="{d}" {pen}/>')
def pizza(w,slices,focus,caption):
    start(w,'#FFCE93','#FFF2DA')
    for x in [80,680]:
        rect(x,0,28,500,0,'#FFBC80')
        rect(x+35,0,5,500,0,'#FFF7E0')
    oval(400,181,173,152,'#BF754A',.23)
    oval(400,168,171,151,'#FFFBEE')
    oval(400,165,153,137,'#D6ECE7')
    for i in range(slices):
        deg=360*i/slices
        gap=0 if slices==1 else 6 if slices==4 else 15
        a=math.radians(deg+180/slices)
        if focus and i==0:gap=34
        x,y=400+gap*math.sin(a),167-gap*math.cos(a)
        c.add(f'<g transform="translate({x:.2f} {y:.2f}) rotate({deg:.1f})">')
        for r,col in [(123,'#CA672C'),(118,'#FFAC45'),(106,'#DB5229'),(101,'#FFDE6C')]:
            if slices==1: oval(0,0,r,r,col)
            else:
                theta=2*math.pi/slices
                path(f'M0 0 L0 -{r} A{r} {r} 0 0 1 {r*math.sin(theta):.2f} {-r*math.cos(theta):.2f}Z',col)
        for j in range(8//slices):
            c.add(f'<g transform="rotate({j*45})">')
            oval(29,-71,16,16,'#E35038')
            oval(25,-75,6,4,'#FF8361')
            oval(15,-36,6,6,'#FFF39A')
            path('M50 -57 Q70 -67 61 -79 Q44 -75 50 -57','#418451')
            c.add('</g>')
        c.add('</g>')
    if focus:
        path('M630 47 Q571 30 506 80 M515 47 L506 80 L543 84','#A33523',9)
    elif slices==8:
        path('M558 160 H623 M598 137 L623 160 L598 183 M242 160 H177 M202 137 L177 160 L202 183','#994322',8)
    end(*caption)
pizza('whole',1,False,('整个的','盘子里是一张完整的圆披萨，没有切口。','一刀没切，一块没少，整个披萨都在。'))
pizza('quarter',4,True,('四分之一','披萨切成四等份，箭头指向移开的一份。','四块一样大，只拿走其中的一块。'))
pizza('divide',8,False,('分开，分成','八块披萨从圆心向外分开，两侧有向外的箭头。','沿着切口向外拉，把整张披萨分成八份。'))
def apple(x,y,s):
    c.add(f'<g transform="translate({x} {y}) scale({s})">')
    oval(3,51,50,8,'#BC7051',.22)
    path('M0 -28 Q-28 -51 -46 -27 C-67 2 -36 62 -12 48 Q-1 43 11 48 C38 62 66 0 45 -27 Q27 -51 0 -28','#DB4035')
    oval(-10,-1,33,35,'#FA5740')
    oval(-22,-13,9,13,'#FFB18D')
    path('M0 -24 Q3 -47 15 -56','#613D2B',7)
    path('M4 -39 Q-21 -32 -30 -60 Q-4 -63 4 -39','#429853')
    c.add('</g>')
def group(center,n):
    for j in range(n):
        cols=3 if n==6 else min(5,n)
        apple(center+((j%cols)-(cols-1)/2)*43,168+(j//cols-.5)*66 if n>5 else 168,.39)
for word,a,b,caption in [
    ('single',1,0,('单独的，只有一个的','空旷的木桌上只有一个红苹果。','扫一遍整张桌子，只有这一个苹果。')),
    ('plus',2,3,('加上','两个苹果加上三个苹果，一共五个。','把左右两组苹果合起来，二加三是五。')),
    ('minus',10,4,('减去','十个苹果减去四个，剩下六个。','从十个里拿走四个，数一数剩下的六个。'))]:
    start(word,'#A7DED2','#FFF8DC')
    rect(0,220,800,280,0,c.lin('tableColor',0,'#F8C382',1,'#FFE9C2'))
    if b==0: apple(400,159,1.99)
    else:
        rect(15,64,770,204,32,'#FFFAEC')
        x=286 if a==10 else 213
        group(139,a)
        group(400 if a==10 else 330,b)
        group(659 if a==10 else 637,a-b if a==10 else a+b)
        rect(x-21,162,42,12,6,'#1B5B63')
        if a==2:rect(x-6,147,12,42,6,'#1B5B63')
        for y in (149,175):rect(494 if a==10 else 435,y,38,10,5,'#1B5B63')
    end(*caption)
for word,colors,caption in [
    ('rise',('#80CCEF','#FFE6A3','#48AEBD','#C3F1DA'),('升起','金色的太阳刚刚升出海面，箭头向上。','从海面往上看，太阳一点点升起来。')),
    ('sunset',('#775991','#FF814D','#9F5887','#FDD0A1'),('日落','红日一半沉入海中，余晖洒在沙滩上。','太阳沉进海里，沙滩上只剩橘红的晚霞。')),
    ('horizon',('#82C8EB','#FFE3C4','#2F869F','#BDE1E6'),('地平线','两侧箭头指着远处海天相接的一条直线。','海的尽头和天的下沿，在远处连成一条线。')),
    ('cloud',('#57B7E5','#D2F6FD','#7DB4AE','#E4F3D4'),('云','蓝天上一朵蓬松的大白云，下面是起伏的青山。','蓝天里飘着一团蓬松的白棉花。'))]:
    a,b,d,e=colors
    start(word,a,b)
    rect(0,0,800,260,0,c.lin('skyTone',0,a,1,b))
    if word=='cloud':
        path('M0 252 Q120 151 326 285 Q600 157 800 251 V500 H0Z',c.lin('hills',0,d,1,e))
        for x,y,r in [(273,148,57),(385,118,92),(492,137,68),(550,164,35)]:oval(x,y,r,r,'#FFFFFA')
        rect(252,140,292,62,31,'#FFFFFA')
        for x,y in [(105,95),(613,159)]:path(f'M{x} {y} h75','#EBFCFF',6)
    else:
        x,y={'rise':(345,134),'sunset':(445,204),'horizon':(391,236)}[word]
        for rad,al in [(131,.17),(102,.25),(75,1)]:oval(x,y,rad,rad,'#FFF3A6',al)
        rect(0,209,800,291,0,c.lin('sea',0,d,1,e))
        for j in range(6):
            dx=73-j*9
            oval(x+(-1)**j*10,219+j*16,dx,4,'#FFF0AE',.85-j*.08)
        if word=='rise':path('M480 178 V50 M450 82 L480 50 L510 82','#145278',13)
        if word=='horizon':
            path('M0 209 H800','#145278',5)
            for j in (156,643):path(f'M{j} 106 v84 m-20 -22 l20 22 l20 -22','#153F65',11)
        if word=='sunset':
            path('M0 219 Q160 222 252 275 T800 348 V500 H0Z','#FFE2A2')
            path('M0 218 Q160 221 252 274 T800 347','#FFEFD8',9)
            for z in (239,295):path(f'M{z} 106 q13 -2 23 11 q5 -17 23 -20','#59355E',5)
    end(*caption)
(out/'manifest.json').write_text(json.dumps(dict(release_id='basic-local-01',prompt_version='memo-1',model='codex-studio-kit',cards=entries),ensure_ascii=False,indent=2)+'\n')
