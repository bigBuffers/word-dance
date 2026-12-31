"""Compose Tiaotiao with the objects and visual relationships chosen for a word."""
from hashlib import sha256
import re
from rabbit import POSES, rabbit

POSE = dict(zip('wyjptrsuqhbkcfloaziv', POSES, strict=True))
VERBS = dict(zip(POSES, ['挥手','举起双爪欢呼','跳了起来','伸爪指向一旁','托着下巴思考',
    '捧着书','露出难过的表情','吃了一惊','担心地看着前方','露出喜爱的神情','伸出双爪用力推',
    '迈步奔跑','裹紧围巾','戴着安全帽拿扳手','竖起耳朵倾听','朝前看','生气地皱眉',
    '闭眼休息','用放大镜观察','举起奖杯'],strict=True))
# Sky, horizon, distant objects, ground. A warm blank apron is reserved for the type.
LIGHT = {
 'o': ('#B9DEFB','#FFEBCE','#73A6CE','#E8B07C'),
 'g': ('#9EDDF8','#FFF6CF','#8EC488','#B5DC85'),
 's': ('#A0DEDA','#E6F7DF','#53A7A4','#F6C580'),
 'd': ('#A2DDF9','#FFE5BD','#81B6D6','#B9D1DE'),
 'm': ('#89D6EE','#FFF2D2','#64A7A8','#B2D073'),
 'n': ('#454599','#AAA6E4','#635FA3','#A3A3DD'),
 'w': ('#80DAFB','#FFF9D0','#3BA9D4','#F6D795'),
 'h': ('#FFDEA8','#FFEFDA','#E59E84','#EDBA88'),
 'l': ('#93D8EA','#E2FEFD','#6AB4CE','#B6DFE9'),
 'p': ('#D0C6F8','#FFF2ED','#AD94D2','#F9D3B1'),
 'x': ('#89B5EC','#D8F6FF','#96C3DD','#E1F6FF'),
}

def parse(code):
    pose, room, *expr = code.replace(' ','').replace('\ufe0f','')
    if pose not in POSE or room not in LIGHT:
        raise ValueError(code)
    parts = re.split('([+>/=!?~*])', ''.join(expr))
    op = parts[1::2]
    keys = [k for k in parts[::2] if k]
    if len(keys) not in (1,2,3) or (op and op[0] in '*?' and len(keys)!=1):
        raise ValueError(code)
    return POSE[pose],room,keys,op


def oval(x,y,a,b,c,opacity=1):
    return f'<ellipse cx="{x}" cy="{y}" rx="{a}" ry="{b}" fill="{c}" opacity="{opacity}"/>'

def rect(x,y,w,h,c,r=0):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{c}" rx="{r}"/>'

def path(d,c,w=0):
    if w:
        return f'<path d="{d}" fill="none" stroke="{c}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"/>'
    return f'<path d="{d}" fill="{c}"/>'

def star(x,y,s,c='#FFF'):
    return f'<g transform="translate({x} {y}) scale({s})">'+path('M0 -13 Q2 -2 11 0 Q2 2 0 13 Q-2 2 -11 0 Q-2 -2 0 -13Z',c)+'</g>'

def setting(card,room,seed):
    top,base,far,floor = LIGHT[room]
    sky=card.lin('air',0,top,1,base)
    turf=card.lin('ground',0,floor,1,'#FFF6E6')
    add=card.add
    add(rect(0,0,800,500,'#FFF6E6'))
    add(rect(0,0,800,300,sky))
    add('<g opacity=".68">')
    if room in 'dngmwx':
        sx=665+seed[0]%80
        sy=40+seed[1]%40
        add(oval(sx,sy,60,60,'#FFF8DA',.36)+oval(sx,sy,38,38,'#FFF4BC'))
        if room=='n':
            add(oval(sx-13,sy-14,34,34,'#7772BB'))
            for i in range(0,18,2):
                add(star(10+seed[i]*3,10+seed[i+1]%154,.3+(seed[i+3]%5)/10))
        else:
            for x,y in [(32+seed[2]%94,67),(310+seed[3],34),(729,103)]:
                add(path(f'M{x-60} {y}q6 -19 25 -15q20 -48 51 -7q28 -11 43 22Z','#FFF'))
        if room in 'dn':
            for i in range(12):
                h=43+seed[i+1]%104
                x=i*69-9
                add(rect(x,246-h,73,h,far,6))
                add(path(''.join(f'M{x+12} {256-h+y}h10m15 0h10' for y in range(5,h-15,24)), '#FFF1BE' if room=='n' else '#D8F1FB',7))
        elif room=='w':
            add(rect(0,160,800,130,far))
            for i in range(15):
                add(rect(seed[i]*3,170+seed[i+4]%71,22+seed[i+2]%45,5,'#CAFCFF',3))
            add(path('M0 261Q195 225 341 251T800 235V299H0Z','#FFF'))
        else:
            if room in 'mx':
                for x,y in [(72,77),(349,138),(602,87),(775,114)]:
                    add(path(f'M{x-179} 253L{x} {y}L{x+184} 253Z',far))
                    add(path(f'M{x-47} {y+47}L{x} {y}l48 47l-25 -6l-17 9l-16 -12Z','#F4FEFF'))
            add(path('M0 190 Q119 158 273 217T541 201T800 189V297H0Z',far))
            for x in [15,51,753,795]:
                h=40+seed[x%24]%62
                add(rect(x-4,238-h,8,h,'#946E56',3))
                add(oval(x,219-h,29,39,'#EBFAFF' if room=='x' else '#519F77'))
            if room=='x':
                for i in range(18):
                    add(oval(12+seed[i]*3,15+seed[i+4]%203,4,4,'#FFF'))
    elif room=='p':
        for x,y,s in [(65,54,89),(770,199,147),(537,22,80)]:
            add(oval(x,y,s,s,'#FFF',.27))
        add(path('M262 0H501L699 265H56Z','#FAEDFF'))
    else:
        # A side window, its sunbeam, and a small indication of the room's purpose.
        add(rect(-24,-38,292,247,'#FFF8EA',20))
        add(rect(-25,-38,277,231,'#B3E4FB',16))
        add(path('M0 118Q59 103 113 132T252 102V193H0Z','#83C3B5'))
        add(path('M0 75H252M93 0V195','#FFFAEE',11))
        add(path('M60 0H236L557 266H249Z','#FFF3D7'))
        if room=='l':
            for x in range(295,816,57):
                add(path(f'M{x} 0V251M{x} 42H800', '#F2FEFF',2))
        if room in 'shl':
            for x in [675,696,717,738,759,780]:
                h=38+seed[x%21]%43
                add(rect(x,124-h,18,h,[far,'#FFF2B6','#F78465','#76BAAA'][seed[x%23]%4],3))
                add(rect(x+2,107,14,5,'#FFF8EF',1))
            add(rect(656,124,159,10,'#996E63',5))
        if room=='o':
            add(rect(658,29,120,84,'#FFF6DB',10))
            add(path('M671 91L704 70L724 78L762 45',far,7))
        for x in [0,796]:
            add(rect(x-71,229,141,24,far,8))
    add('</g>')
    add(path('M0 258 Q258 239 449 251T800 244V348H0Z',turf))
    if room in 'mgx':
        for n in range(8):
            x=seed[n]*3
            y=263+seed[n+4]%60
            add(path(f'M{x} {y}l-7 -11m9 10l6 -13', '#FFFFFF' if room=='x' else '#83B661',3))
    if room in 'solh':
        add(path('M0 261Q380 246 800 258','#FFF3D6',5))
    # Glaze over the distance, keeping the two subjects clear.
    add(oval(498,156,249,148,'#FFFFF9',.22))
    for x,y,i in [(45,63,5),(733,122,9),(306,56,17)]:
        add(star(x+seed[i]%38,y+seed[i+1]%33,.8))


def prop(icon, x, y, size, angle=0, ground=True):
    s=size/32
    shadow=oval(x,293,round(size*.42),9,'#433D63',.14) if ground else ''
    return shadow+f'<g transform="translate({x} {y}) rotate({angle}) scale({s}) translate(-16 -16)" filter="url(#lift)">{icon}</g>'


def link(op,x,y=166,scale=1):
    ink='#285577'
    d={'>':'M-24 0H23M5 -18L23 0L5 18','/':'M10 -40L-10 40',
       '=':'M-22 -10H22M-22 10H22','!':'M-22 -22L22 22M22 -22L-22 22'}
    if op not in d:return ''
    return f'<g transform="translate({x} {y}) scale({scale})">'+path(d[op],'#FFFAEB',21)+path(d[op],ink,10)+'</g>'


def paint(card, code, assets):
    pose,room,keys,ops=parse(code)
    seed=sha256(card.word.encode()).digest()
    setting(card,room,seed)
    card.define('lift','<filter id="lift" x="-20%" y="-25%" width="140%" height="155%"><feDropShadow dx=".25" dy=".6" stdDeviation=".45" flood-color="#493347" flood-opacity=".25"/></filter>')
    add=card.add
    icons=[assets[k] for k in keys]
    count=len(icons)
    # Vary the staging of portraits. In diagrams keep cause and effect in reading order.
    wide = keys[0].startswith('@')
    reverse = not wide and count == 1 and not ops and seed[11] < 128
    x=150 if count==3 or wide else 179 if count==2 else 205
    if pose=='push':x+=40
    if reverse:x=800-x
    y=160 if pose in ('cheer','jump') else 171
    add(oval(x,295,89 if pose!='jump' else 57,10,'#594573',.17))
    if pose in ('run','jump','push'):
        sign=1 if reverse else -1
        add(path(f'M{x+102*sign} 222h{24*sign}m{-24*sign} 17h{39*sign}m{-51*sign} 16h{19*sign}', '#FFFEFF',5))
    add(rabbit(pose,x,y,1.01,flip=reverse,uid='bny'))
    if wide:
        add('<g transform="translate(279 42)">'+icons[0]+'</g>')
    elif count==3:
        for i,(cx,icon) in enumerate(zip([335,509,685],icons,strict=True)):
            add(prop(icon,cx,175,141 if '>' in ops else 168))
            if i and ops[i-1]=='>':add(link('>',cx-87,174,.65))
    elif ops==['*']:
        for cx,cy,size in [(404,207,161),(633,207,162),(517,125,168)]:
            add(prop(icons[0],cx,cy,size,ground=cy>145))
    elif count==1 or ops==['~']:
        add(prop(icons[0],304 if reverse else 496,161,261))
        if ops==['~'] or ops==['?']:
            add(oval(638,89,63,63,'#FFFDF4'))
            add(prop(icons[1] if count==2 else assets['❓'],638,89,111,ground=False))
        else:
            add(star(150 if reverse else 650,69,1.4,'#FFCB41')+star(133 if reverse else 667,94,.65))
    else:
        ordered=ops[0] in ('>','=','/')
        a,b=(381,653) if ordered else (408,638)
        size=208 if ordered else 222
        add(prop(icons[0],a,173,size))
        add(prop(icons[1],b,173,size))
        if ops[0]=='!':
            add(f'<circle cx="{b}" cy="173" r="108" fill="none" stroke="#E53C3D" stroke-width="12"/>')
            add(path(f'M{b-76} 97l152 152','#E53C3D',12))
        else:
            add(link(ops[0],517))
    return '跳跳'+VERBS[pose]
