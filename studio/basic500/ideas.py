"""Directions, comparisons, calendars, transactions and visual clues to abstract terms."""
from math import cos, sin, radians
from common import start, end, oval, rect, path, group, close
N='#203D62'
R='#EF543E'
G='#008978'
Y='#FFBB35'
B='#3989DA'
L='#95DA64'
W='#FFFFFF'
D='#86533B'
P='#8569CC'
S='#A6E8FB'
M='#AFEACD'
H='#FFE1A9'
V='#D4D7FC'
A='#FFCEC0'
F='#FFF6E3'
K='#63946C'


def scene(w,sky=S,floor=F):
    return start(w,sky,floor)


def at(x,y,s=1,a=0):
    group(f'translate({x} {y}) rotate({a}) scale({s})')


def dot(x,y,r,c): oval(x,y,r,r,c)


def stroke(d,c=N,w=8): path(d,c,w)


def arrow(x,y,len_,a=0,c=R,dual=False):
    at(x,y,1,a)
    k=min(24,len_*.24)
    stroke(f'M0 0 H{len_} m-{k} -{k} l{k} {k} -{k} {k}',c,11)
    if dual:stroke(f'M{k} -{k} L0 0 {k} {k}',c,11)
    close()


def tree(x,y,s=1):
    at(x,y,s)
    oval(0,0,65,8,K,.36)
    rect(-10,-101,20,103,6,D)
    dot(-26,-91,34,G);dot(24,-90,37,G);dot(0,-124,43,'#72C441')
    dot(-25,-130,20,L)
    stroke('M0 -45 V-100 M0 -65 L25 -87 M0 -78 L-19 -94',D,8)
    close()


def house(x,y,s=1,col=R):
    at(x,y,s)
    rect(-75,-103,150,103,5,W)
    path('M-93 -97L0 -160 93 -97Z',col)
    rect(-18,-53,36,53,3,N)
    for dx in (-61,34):rect(dx,-74,26,36,2,B)
    dot(6,-26,3,Y)
    close()


def sun(x,y,s=1):
    at(x,y,s)
    dot(0,0,36,Y)
    for a in range(0,360,45):
        at(0,0,1,a);stroke('M0 51V64',Y,8);close()
    close()


def moon(x,y,s=1):
    at(x,y,s)
    path('M12 -49 A52 52 0 1 0 47 22 Q-17 36 12 -49',Y)
    for dx,dy in [(64,-47),(27,-19),(-51,-61)]:
        path(f'M{dx} {dy}l4 9 9 4 -9 4 -4 9 -4 -9 -9 -4 9 -4Z',W)
    close()


def heads(x,y,s,col=G):
    at(x,y,s)
    rect(-29,-41,58,49,19,col)
    dot(0,-69,24,col)
    close()


def panel(color=W):
    rect(121,18,558,284,20,color)


def check(x,y,s=1,col=G):
    at(x,y,s);stroke('M-30 0L-8 24 34 -26',col,14);close()


def cross(x,y,s=1,col=R):
    at(x,y,s);stroke('M-26 -26L26 26M26 -26L-26 26',col,13);close()


def cat(x,y,s=1):
    at(x,y,s)
    path('M-50 0 L-55 -59 -18 -37 H17L55 -59 50 0 A50 40 0 0 1 -50 0',Y)
    for i in [-1,1]:
        dot(20*i,0,5,N)
        stroke(f'M{i*32} 12l{i*30} -6m{-i*30} 12l{i*30} 4',N,3)
    dot(0,10,5,R)
    stroke('M-12 21 Q-6 26 0 17 Q6 26 12 21',N,3)
    close()


def pin(x,y,s=1,col=R):
    at(x,y,s);path('M0 0 Q-43 -48 -43 -74 A43 43 0 0 1 43 -74 Q43 -48 0 0',col);dot(0,-73,17,W);close()


def direction():
    c=scene('above')
    tree(389,286,1.04)
    path('M328 53 Q362 38 399 62 Q436 26 471 40 Q418 54 399 87 Q370 58 328 53',N)
    arrow(561,169,109,-90)
    end('在上方','飞鸟掠过树梢，箭头朝上。','抬头越过最高的树叶，鸟还在上面。')

    scene('beyond')
    house(463,146,.73)
    path('M55 257Q225 -66 497 267Z',K)
    path('M255 266Q502 -15 749 253Z','#78C54C')
    arrow(206,81,151,-13)
    end('在更远处','越过前方的绿色山丘，后面露出村屋。','先看山，再往远看，红屋顶就在山那边。')

    for w,label,alt,hint in [
        ('through','穿过','红箭头从树木中间横穿公园。','从这头进去，从另一头出来。'),
        ('around','环绕','弧形箭头绕着一座小花园。','沿外围跑一圈，始终绕着花园。'),
        ('nearby','在附近','小房子旁边紧挨一片有绿树的小公园。','推开家门，几步就到小公园。')]:
        scene(w,M)
        if w=='nearby':
            house(244,241,1.03);tree(544,224,.96);tree(608,238,.69)
            oval(560,254,115,15,L)
            arrow(344,193,106,0,R,True)
        else:
            oval(400,164,245,129,L)
            for x,y in [(265,131),(423,126),(535,131),(329,267),(486,262)]:tree(x,y,.48)
            if w=='through':arrow(88,171,624)
            else:stroke('M641 215 C779 5 98 -38 132 175 C143 294 441 324 591 264 M570 244L597 263 585 291',R,12)
        end(label,alt,hint)

    for w in ('along','parallel','broad','across','ahead','curve'):
        scene(w,M)
        if w=='along':
            stroke('M98 150Q208 36 393 122T712 88',B,86)
            stroke('M121 249Q226 150 398 230T713 189 M672 190L718 186 717 221',R,13)
            end('沿着','红色路线紧贴河岸，随河流一起转弯。','河流往哪弯，脚步就顺着河岸往哪走。')
        if w=='parallel':
            for y,col in ((92,B),(205,N)):
                rect(100,y,600,55,19,col)
                arrow(202,y+28,392,0,W)
            end('平行的','蓝色河道和深色公路笔直延伸，始终相隔相同距离。','两条线肩并肩向前走，始终不相交。')
        if w=='broad':
            path('M86 39Q401 129 711 30V246Q471 322 86 245Z',B)
            arrow(411,102,162,90,W,True)
            for x in [199,255,311]:house(x,67,.31)
            end('宽阔的','镇边的河水横跨画面，双箭头标出两岸间的距离。','河面这么宽，对岸的屋子显得很小。')
        if w in ('across','ahead'):
            rect(294,20,212,286,4,N)
            for y in range(28,287,50):rect(396,y,9,28,2,W)
            if w=='across':
                arrow(163,163,479)
                end('横过','横向箭头从公路一侧指向另一侧。','从这一边走到对面，横穿马路。')
            else:
                arrow(456,262,203,-90,Y)
                for x,y in [(225,186),(595,252),(580,124)]:tree(x,y,.59)
                end('向前','路中箭头沿着道路直指前方。','眼睛顺着行车方向，往前看。')
        if w=='curve':
            stroke('M142 252C252 -137 558 505 669 83',N,63)
            def point(t):
                u=1-t
                x=142*u**3+3*252*t*u**2+3*558*t*t*u+669*t**3
                y=252*u**3-3*137*t*u**2+3*505*t*t*u+83*t**3
                return f'{x:.1f} {y:.1f}'
            for i in range(16):stroke('M'+point(i/16)+'L'+point((i+.47)/16),W,5)
            arrow(409,33,99,90)
            end('弯道','道路弯成波浪，箭头指向中间的弯曲段。','路不再直，方向在这里发生变化。')

    scene('edge')
    path('M82 114H424V280L88 237Z',D)
    path('M82 114L158 55H476L424 114Z',L)
    stroke('M424 117V280',N,7)
    arrow(627,68,162,165)
    end('边缘','箭头指着草地与陡峭岩壁相接的地方。','再往前一步就没有路了，这里是悬崖边。')
    scene('gap')
    for x in [95,165,235,521,591,661]:
        path(f'M{x} 276v-159l27 -47 27 47v159Z','#BC7547')
    cat(403,207,1.16);arrow(316,65,185,0,N,True)
    end('空隙','猫从两排木栅栏之间的缺口探出头。','两边的木板没挨紧，猫能钻过去。')

    scene('inside',V)
    house(502,279,1.64)
    for x in range(159,309,41):
        for y in (62,108,154):stroke(f'M{x} {y}l-12 20',B,6)
    arrow(174,244,325)
    end('到里面','外面在下雨，箭头从屋外指入敞开的门。','下雨了，穿过门口，进屋里去。')

    c=scene('onto',H)
    c.sofa(534,209,325)
    cat(163,238,1.13)
    stroke('M214 147Q348 -66 498 134M459 121L499 137 496 100',R,10)
    end('到上面','猫的跳跃轨迹从地面弯向沙发座垫。','从地面起跳，落到沙发上。')

    scene('upwards')
    rect(310,211,173,75,6,D);rect(295,202,205,20,3,'#B97048')
    for x,y,s in [(398,173,18),(355,128,25),(388,75,34),(332,50,31)]:dot(x,y,s,'#8796AC')
    arrow(545,239,177,-90)
    end('向上','一团团灰烟从烟囱口向上飘。','眼睛跟着烟，一直往上看。')

    for w in ['steep','downwards']:
        scene(w)
        if w=='steep':
            path('M99 282H690V62H426L312 282Z',G);house(546,83,.41)
            arrow(250,265,216,-62)
            end('陡峭的','小屋在高处，通往它的坡道很陡。','水平只走一点，坡却升高了一大截。')
        else:
            path('M78 115L590 252H78Z',K)
            oval(579,246,145,27,B)
            arrow(145,95,393,14)
            end('向下','一条缓坡通向下方的蓝色湖面。','从高处出发，顺着小路往下走。')

    for w,a,zh,hint in [('northeast',-45,'东北方','上是北，右是东，朝右上走。'),('northwest',-135,'西北方','向北又向西，风暴移向左上角。'),
                        ('southeast',45,'东南方','图上朝右是东、向下是南，合起来走右下。'),('southwest',135,'西南方','左是西，下是南，风暴来自左下方。'),
                        ('east',0,'东方','面向地图，右侧是太阳升起的东方。'),('south',90,'南方','把北放在上方，南就正好朝下。')]:
        scene(w,V)
        dot(400,161,145,W);dot(400,161,137,'#D4EDFA')
        for r in range(0,360,45):
            at(400,161,1,r)
            path('M-9 -36L0 -118 9 -36Z',N if r==0 else '#A4BCCC')
            close()
        arrow(400,161,116,a)
        dot(400,161,14,N)
        if w in ('east','south'):sun(598 if w=='east' else 197,161 if w=='east' else 246,.82)
        else:
            x=196 if a in (135,-135) else 607
            y=225 if a>0 else 87
            for dx,dy,r in [(-30,0,25),(5,-8,35),(33,2,24)]:dot(x+dx,y+dy,r,N)
            path(f'M{x} {y+13}l-20 35h19l-9 32 40 -51h-19l8 -16Z',Y)
        end(zh,'上北下南的罗盘，红箭头指向'+zh+'。',hint)

    scene('sideways',H)
    oval(400,173,98,65,R)
    for s in (-1,1):
        at(400,144)
        group(f'scale({s} 1)')
        for i in range(3):stroke(f'M71 {22+18*i} l47 21 23 36',R,10)
        stroke('M80 2L143 -48',R,17)
        path('M157 -30Q204 -34 191 -76L155 -51 146 -89Q99 -60 157 -30Z',R)
        dot(38,-27,18,W);dot(39,-32,9,N)
        close();close()
    arrow(249,279,300,0,N,True)
    end('横着','红螃蟹面朝前，两侧有横向移动的提示。','脸朝着你，脚却横着向两边挪。')

    scene('backwards',V)
    rect(110,43,227,178,8,D);rect(125,58,197,148,0,S)
    path('M125 206L209 89 321 206Z',K)
    heads(452,255,1.75,N)
    dot(428,126,7,W);path('M417 128l-19 13 28 3Z',N)
    arrow(509,242,151)
    for x in [532,593,655]:oval(x,282,21,10,G)
    end('向后','人站在画前，箭头指向远离画的方向。','面向画，退几步，把整幅画收入眼中。')


def table(x,y,w,h):
    rect(x,y,w,36,9,D)
    for a in (x+19,x+w-39):rect(a,y+32,20,h-32,3,'#AE6B46')


def book(x,y,w,col,angle=0):
    at(x,y,1,angle)
    rect(0,0,w,32,11,col)
    rect(9,6,w-10,20,6,W)
    close()


def cluster(x,y,n,col):
    for i in range(n):dot(x+(i%2)*50,y+i//2*50,21,col)


def marks():
    for w in ('width','length','low'):
        scene(w,M)
        if w=='low':
            table(191,225,283,69);table(499,121,145,173)
            arrow(304,48,149,90)
            end('低的，矮的','两张桌子一高一低，箭头指向矮桌。','桌腿短得多，桌面也低得多。')
        else:
            path('M144 153L276 68H673L541 153Z','#DB965D')
            table(144,151,400,142);rect(634,89,18,136,3,D)
            if w=='width':
                arrow(574,163,155,-33,R,True)
                end('宽度','桌面的短边旁有一条斜向双箭头。','量过长边，再看看从前沿到后沿有多宽。')
            else:
                arrow(270,40,409,0,R,True)
                end('长度','双向箭头从桌面长边的一头延到另一头。','让箭头沿着长边，量量从头到尾有多长。')
    scene('large')
    house(291,280,1.62);house(583,280,.58);tree(685,284,.85)
    end('大的','大房子旁有一座小得多的房子。','两座屋子挨着，左边这座显得格外大。')
    scene('enormous')
    tree(398,292,1.64);heads(548,289,.48,N)
    end('巨大的','树冠高高撑开，树下的人显得很小。','人只到树干底部，这棵树大得惊人。')

    for w in ('horizontal','straight','rectangle','dot'):
        c=scene(w,H);panel()
        if w=='horizontal':
            stroke('M170 161H626',R,14)
            end('水平的','红线从左到右，和纸张上下边平行。','两头一样高，像平静的水面。')
        if w=='straight':
            stroke('M203 247L497 84',N,10)
            at(191,236,.92,-29)
            rect(0,-52,390,50,4,Y)
            for i in range(31):rect(10+12*i,-20 if i%5 else -33,4,16 if i%5 else 29,1,D)
            close()
            c.pencil((498,87),(615,198),w=23,reg=True)
            end('直的','尺子斜放在纸上，沿尺边画了一条笔直的线。','线可以斜着走，只要中间没有弯。')
        if w=='rectangle':
            rect(220,70,360,180,0,G);rect(235,85,330,150,0,M)
            stroke('M235 106H256V85 M392 243H408',N,6)
            end('长方形','绿色四边形长边是短边的两倍，左上角标出直角。','四个角都是直角，两条长边一样长。')
        if w=='dot':
            rect(376,127,48,143,14,N)
            dot(400,76,26,R);arrow(562,76,110,180)
            end('点','深色短竖上面有个突出的红色圆点。','把笔尖轻轻一点，竖杆上多出一个圆点。')

    scene('circular',A)
    dot(400,162,115,D);dot(400,162,106,H)
    for i in range(8):
        at(400,162,1,i*45);rect(-25,-143,50,22,10,N);close()
    end('圆形的','从正上方看，八把椅子围着一张圆桌。','沿桌边绕一圈，找不到一个角。')
    scene('vertical')
    path('M250 34H560V289H250Z','#E8FCFF')
    for i in range(4):path(f'M{250+72*i} 35l37 239 29 -239Z',S)
    arrow(604,273,226,-90)
    stroke('M562 44V290H652',N,8);stroke('M562 266H587V290',N,5)
    end('竖直的','冰壁从地面直立而起，旁边的箭头竖直向上。','冰壁和地面成直角，一路向上。')
    scene('symmetry',V)
    for i in (-1,1):
        group(f'translate(400 166) scale({i} 1)')
        path('M0 0C196 -280 294 -45 108 3C251 147 44 174 0 13',P)
        oval(143,-63,45,30,Y)
        dot(99,68,31,A)
        stroke('M0 -18Q18 -80 57 -104',N,5)
        close()
    rect(390,96,20,156,10,N)
    for y in range(16,298,19):rect(396,y,7,11,3,W)
    end('对称','蝴蝶两侧的花纹沿身体中线左右对应。','沿虚线对折，两边翅膀正好重合。')

    scene('row',V)
    for j in range(3):
        for i in range(7):
            x=150+i*82
            rect(x,59+j*83,63,55,13,'#9CA1CD' if j else R)
            rect(x-5,94+j*83,73,21,7,N if j else '#BD3924')
    rect(241,19,474,23,5,D)
    arrow(44,84,79)
    end('排','音乐厅里座椅一排排，最前一排标成了红色。','并排的椅子连成一条横线。')
    scene('stack',A)
    table(169,250,470,51)
    for i,col in enumerate([P,G,Y,R,B,G]):book(288+(-1)**i*8,52+33*i,218,col)
    end('一摞','六本书平放，一本压着一本叠在桌上。','横着放，上下叠，越摞越高。')
    c=scene('several',H)
    for i,col in enumerate([R,G,B]):
        c.book(235+i*164,164,127,181,(col,col,N),deg=i*12-12)
    end('几本，几个','三本不同颜色的书在桌上分开摆放。','一本、两本、三本，有几本书。')
    scene('bundle',M)
    for i in range(6):
        y=118+i*26
        rect(201+(i%2)*20,y,393,30,14,D)
        dot(580,y+15,14,H)
    stroke('M330 103V286M470 103V286 M330 105Q400 -51 470 105',N,14)
    end('一捆','几根柴火被两道绳子牢牢捆在一起。','散开的木柴一扎，就能整捆提起。')
    scene('amount',V)
    for i,y in enumerate([218,171,94,48]):
        x=154+i*132
        rect(x,21,115,261,18,W)
        rect(x+9,y,97,274-y,8,B)
        for j in range(4):rect(x+78,68+j*51,23,5,2,N)
    end('量，数量','一样高的量杯里，水量从左到右逐渐增加。','杯子不变，水位越高，里面的水就越多。')
    scene('shrink')
    for x,s in [(196,1.17),(601,.56)]:
        at(x,189,s)
        path('M-59 -93H-26Q0 -54 26 -93H59L112 -17 83 8 53 -30V77H-53V-30L-83 8 -112 -17Z',P)
        stroke('M-51 53H51M-51 29H51',V,7)
        close()
    arrow(356,190,112)
    for x,y in [(573,55),(640,91),(602,81)]:dot(x,y,15,W)
    end('缩水，缩小','同一件条纹毛衣，水泡旁的那件小了许多。','下水前宽大，洗完后缩成小小一件。')
    scene('expand',H)
    rect(295,30,210,50,12,N)
    rect(183,168,434,59,12,B)
    arrow(308,124,113,180);arrow(492,124,113)
    for x in range(248,561,58):path(f'M{x} 299q-26 -22 0 -63q-2 30 12 31q18 21 -12 32',R)
    end('膨胀','受热后的金属条比上方原来的长，箭头指向两端。','一加热，两端都向外伸。')
    scene('ratio',V)
    for i in (0,1):heads(187+i*86,212,1.24,B)
    for i in range(3):heads(460+86*i,212,1.24,R)
    for y in (133,184):dot(363,y,10,N)
    end('比例','左边两个人，右边三个人，中间有一对圆点。','分组数一数，两个人对三个人。')
    scene('sum',H)
    cluster(128,142,3,R);cluster(336,142,4,G)
    stroke('M227 166H279 M253 140V192 M447 155H496 M447 177H496',N)
    for i in range(7):dot(557+i%4*49,141+i//4*50,20,R if i<3 else G)
    end('总和','三个红圆和四个绿圆合在一起共有七个。','把两组都放进来，数出总共多少。')
    for w,n,zh in [('majority',8,'大多数'),('minority',2,'少数')]:
        scene(w,M)
        for i in range(10):
            x=202+(i%5)*99;y=140+136*(i//5)
            heads(x,y,1.12,R if i<n else '#93A6A3')
        end(zh,f'十个人里有{n}个人被标成红色，其余为灰色。','看红色的人，占了十个中的'+('八个。' if n==8 else '两个。'))
    scene('double',A)
    rect(210,27,380,257,23,D)
    rect(220,54,360,232,18,'#8AC6E0')
    for x in (246,419):rect(x,65,136,61,16,W)
    rect(218,135,364,142,13,B);rect(218,135,364,33,9,S)
    end('双人的','俯看客房里的一张宽床，床头并排放着两个枕头。','一床双枕，房间能住两个人。')


def calendar(x,y,s,active=(),color=R):
    at(x,y,s)
    rect(0,0,374,248,18,W)
    rect(0,0,374,53,11,color)
    for j in (56,316):rect(j-8,-16,16,47,7,N)
    for i in range(28):
        rect(16+50*(i%7),68+44*(i//7),42,36,8,color if i in active else '#D6E5ED')
    close()


def clock(x,y,s=1,h=12,m=0):
    at(x,y,s)
    dot(0,0,115,N);dot(0,0,102,W)
    for i in range(12):
        at(0,0,1,i*30);stroke('M0 -88V-78',N,6);close()
    at(0,0,1,h*30+m*.5);stroke('M0 0V-52',N,15);close()
    at(0,0,1,m*6);stroke('M0 0V-75',R,8);close()
    dot(0,0,9,N);close()


def flag(x,y,s=1):
    at(x,y,s)
    stroke('M0 0V-160',N,9)
    path('M5 -157H113L83 -120 113 -84H5Z',R)
    close()


def burst(x,y,s,col):
    at(x,y,s)
    for i in range(14):
        at(0,0,1,i*360/14)
        stroke('M0 -27L0 -84',col,8);dot(0,-104,6,col);close()
    dot(0,0,10,W)
    close()


def time_cards():
    for w,zh,days,hook in [
            ('date','日期',[16],'在整个月里圈出今天这一天。'),
            ('weekday','工作日',[i for i in range(28) if i%7<5],'每周上班五天，周末两天留白。'),
            ('weekly','每周一次的',range(0,28,7),'每周一开会，四排的第一格都亮了。'),
            ('schedule','日程表',(), '不同颜色的安排，填满了这一周。')]:
        scene(w,V)
        calendar(213,43,1,days)
        if w=='date':
            pin(350,165,.91,Y)
        if w=='schedule':
            for i in range(21):
                rect(229+50*(i%7),111+44*(i//7),42,36,7,[B,G,Y,P,R][i%5])
            clock(608,218,.68,4,15)
        end(zh,{'date':'月历中只有一个红色日期，上方有一枚定位标记。',
                'weekly':'月历上每一周的第一天都被标红。',
                'weekday':'月历每周的前五天是红色，最后两天是灰色。',
                'schedule':'彩色的小格子在日程表上排满，右下角是时钟。'}[w],hook)

    scene('monthly',M)
    for i in range(3):
        calendar(69+225*i,77,.54,[0],[G,B,P][i])
        dot(89+225*i,125,7,Y)
        if i<2:arrow(234+225*i,247,87)
    end('每月的','三张连续的月历用不同颜色标出每个月的第一天。','月历翻一页，就又要交房租了。')
    for w in ('annual','yearly'):
        scene(w,H)
        for row in range(2):
            for i in range(12):
                x=87+i*53;y=79+row*127
                rect(x,y,43,51,6,G if i==(4 if w=='annual' else 6) else W)
                rect(x,y,43,12,4,N)
            if w=='annual':
                flag(315,y-2,.37)
                stroke(f'M298 {y+65}h52',R,6)
            else:sun(426,y-32,.41)
        if w=='annual':end('一年一度的','两排各十二个月，每年五月上方都插着运动会的旗。','十二个月转一圈，运动会的旗又升起来。')
        else:end('每年一次的','两年的月历各有十二格，夏天同一格上都出现太阳。','夏天一到，就又到了每年出游的时候。')

    scene('hourly',S)
    for i in range(3):
        clock(195+i*204,139,.79,8+i)
        if i<2:arrow(248+i*204,256,96)
    end('每小时一次的','三只钟的分针都指向正上方，时针从八点依次走到十点。','分针跑一圈，下一班车又来了。')
    scene('deadline',H)
    calendar(150,42,1,[11]);flag(569,286,1.45)
    stroke('M580 287H680',N)
    clock(490,211,.82,11,55)
    end('截止日期','日历旁竖着终点旗，钟面上只差五分钟就到十二点。','赶在指针到顶、日期翻页前交上去。')
    scene('postpone')
    calendar(94,119,.66,[7]);calendar(458,119,.66,[12],G)
    for dx,dy,r in [(166,57,29),(210,56,39),(254,59,27)]:dot(dx,dy,r,N)
    for x in range(150,280,27):stroke(f'M{x} 97l-11 17',B,6)
    sun(593,68,.75);arrow(356,197,85)
    end('推迟','雨云下的日历指向晴天下的日历，标记从这周第一天移到了第六天。','往后挪几天，等天晴再去野餐。')
    scene('midnight',N,V)
    moon(179,133,1.2);clock(440,160,1.21)
    end('午夜','弯月下时钟的长短针同时指向十二点。','月亮出来了，两根针在最高处重合。')
    for w in ('tonight','daylight'):
        day=w=='daylight'
        scene(w,S if day else N,H if day else V)
        (sun if day else moon)(251,103,1.27)
        path('M60 282Q290 171 750 263L750 297H60Z',K if day else N)
        house(514,265,1.3,R if day else N)
        if not day:
            for x in (435,558):rect(x,169,34,47,2,Y)
            end('今晚','弯月和星星已经升起，小屋两扇窗透出灯光。','今天太阳落下，窗里的灯就亮起来。')
        else:
            tree(289,255,.88)
            end('日光','太阳高悬在树和房顶上方，草地十分明亮。','趁太阳还照着大地，早早动身。')

    for w,zh,days,hook in [
        ('seldom','很少',[8],'四周才亮一格，很少发生。'),
        ('usually','通常',[i for i in range(28) if i not in (2,6,13,15,23)],'大多数日子都一样，偶尔有例外。'),
        ('once','一次',[3],'一整周里，只去了一次。'),
        ('regularly','有规律地',[i for i in range(28) if i%7 in (0,2,4)],'每周一三五，一直按这个节奏练。')]:
        scene(w,M)
        n=7 if w=='once' else 28
        panel()
        for i in range(n):
            dx,dy=184+72*(i%7),160 if n==7 else 62+65*(i//7)
            dot(dx,dy,27,G if i in days else '#D7E1EC')
            if i in days:check(dx,dy,.42,W)
        end(zh,f'{n//7}周的记录里，共有{len(days)}天打了绿色对勾。',hook)
    scene('fireworks',N,V)
    burst(227,151,1.03,R);burst(432,177,1.18,Y);burst(601,105,.79,S)
    end('烟花','夜空中三朵烟花在不同高度向四周绽开。','从一点炸开，满天都是彩色火花。')
    scene('urgent',A)
    rect(175,65,377,211,16,W)
    stroke('M182 79L364 209 544 79',N,11)
    dot(560,130,105,R);rect(547,54,26,95,10,W);dot(560,185,15,W)
    end('紧急的','信封上出现了醒目的红色感叹号。','看到这个红色提醒，现在就要处理。')
    scene('later',V)
    clock(229,154,1,2);arrow(366,152,79);clock(583,153,1,4,30)
    end('稍后','时钟从两点走到了四点半，箭头指向后一个时刻。','现在两点，等作业做完再打电话。')
    for w in ('beginning','end'):
        first=w=='beginning'
        scene(w,S);rect(102,60,596,188,18,N)
        for i in range(18):
            for y in [70,227]:rect(118+i*32,y,17,10,2,W)
        for i in range(4):
            x=118+i*144
            rect(x,92,132,123,3,S)
            dot(x+21+i*26,169-i*15,17,Y)
            path(f'M{x} 214l42 -59 30 29 19 -20 41 50Z',G)
        rect(115,271,574,14,7,W);dot(130 if first else 676,278,22,R)
        arrow(183 if first else 612,18,56,90)
        if first:end('开头','电影胶片左边的第一帧被箭头指出，播放进度在最左端。','播放键刚按下，第一幅画面出现。')
        else:end('结尾','箭头指向电影胶片最右边的最后一帧，进度条走到了尽头。','播放进度到头，电影结束。')
    for w in ('final','underline','error'):
        scene(w,H);panel()
        if w=='final':
            for i in range(4):
                y=70+59*i;col=R if i==3 else N
                dot(205,y,20,col);stroke(f'M260 {y}h245',col,18)
                if i<3:check(579,y,.59)
                else:arrow(620,y,72,180)
            end('最后的','前三道题都打了勾，箭头指向最下面尚未完成的红色题目。','再做完这一道，就没有下一题了。')
        elif w=='underline':
            for j in range(4):
                y=73+j*56
                for i in range(3):rect(175+i*157,y,131-i*5,16,8,N)
            stroke('M331 164H457',R,12)
            end('在下方划线','白纸上一段深色文章，只有第二行中间的词下面有一道红线。','从关键词底下划过去。')
        else:
            heads(256,223,1.44,B)
            for y in (80,159):
                rect(351,y,268,60,14,'#E6EDF0')
                for i in range(6):dot(391+36*i,y+30,9,N)
            dot(612,212,66,R);cross(612,212,1,W)
            end('错误','登录窗口的输入框上弹出一个红色叉号。','密码输错了，登录框立刻报错。')


def coin(x,y,s=1,style='dollar'):
    at(x,y,s)
    copper=style=='penny'
    dot(0,0,70,D if copper else '#E48727')
    dot(0,0,61,'#DF854C' if copper else Y)
    if style=='dollar':
        stroke('M21 -23C-20 -55 -47 -1 -2 0S24 55 -24 22M0 -45V44',N,9)
    elif copper:
        dot(-1,-14,21,D)
        path('M-21 -15L-30 -3 -18 0L-14 25 -36 34H34L14 11V-16Z',D)
        for a in range(0,360,20):
            at(0,0,1,a);dot(50,0,2.5,F);close()
    elif style=='euro':
        stroke('M24 -31C-36 -68 -36 68 24 31M-35 -9H13M-35 9H13',N,7)
    elif style=='yen':stroke('M-29 -36L0 -2 29 -36M0 -2V37M-23 1H23M-23 20H23',N,9)
    close()


def cash(x,y,s=1,a=0):
    at(x,y,s,a)
    rect(-157,-80,314,160,14,G);rect(-141,-65,282,130,14,'#9FE5A3')
    dot(0,0,51,G);heads(0,31,.77,M)
    for i in (-1,1):
        dot(97*i,0,20,G);dot(97*i,0,12,L)
    close()


def shop(x,y,s=1,col=R):
    at(x,y,s);rect(-144,-171,288,171,7,W)
    rect(-124,-125,132,97,6,S);rect(32,-125,88,125,4,N)
    dot(53,-59,7,Y);stroke('M-154 0H154',D,11)
    for i in range(8):
        shade=col if i%2==0 else F
        rect(-156+39*i,-207,39,53,0,shade);dot(-136.5+i*39,-154,19.5,shade)
    close()


def tag(x,y,s=1):
    at(x,y,s,-12)
    stroke('M-132 0Q-246 -141 -232 -13T-132 0',D)
    path('M-178 0L-96 -91H171V91H-96Z',R)
    dot(-129,0,13,W)
    close()


def heart(x,y,s=1,col=R):
    at(x,y,s)
    path('M0 77C-169 -33 -38 -119 0 -45C38 -119 169 -33 0 77',col)
    close()


def bank(x,y,s=1):
    at(x,y,s)
    rect(-176,-10,352,20,3,N)
    for i in range(4):
        x=-126+84*i
        rect(x-20,-157,40,141,6,W)
        rect(x-27,-33,54,19,5,B)
    path('M-180 -150L0 -243 180 -150Z',B);dot(0,-186,20,W)
    close()


def receipt(x,y,s=1):
    at(x,y,s)
    rect(-103,-129,206,244,6,W)
    for i in range(6):path(f'M{-103+34*i} 112l17 16 17 -16Z',W)
    stroke('M-41 -99H41M-70 45H70',N,9)
    for j in range(4):stroke(f'M-70 {-65+27*j}h80m33 0h27',N,7)
    stroke('M14 78H70',R,14)
    close()


def money():
    from places import car,boat
    from living import pup
    scene('cash',H)
    cash(371,127,1,-11);cash(383,170);coin(559,221,1.06);coin(632,249,.65)
    end('现金','两张绿色纸钞和两枚闪亮的硬币放在一起。','掏出口袋里能摸到的钱，纸钞加硬币。')
    c=scene('dollar',M)
    coin(294,159,1.92)
    c.pencil((498,247),(620,61),w=33,reg=True)
    end('美元','一枚刻有美元符号的大金币旁边是一支铅笔。','这支笔一美元，记住中间那道竖线。')
    scene('currency',V)
    for i,style in enumerate(['dollar','euro','yen']):coin(199+i*201,151,1.22,style)
    arrow(251,270,103,0,G,True);arrow(450,270,103,0,G,True)
    end('货币','三枚硬币分别带有美元、欧元和日元符号，下面有双向兑换箭头。','出国换钱，硬币上的符号也换了。')
    scene('price')
    tag(433,157,1.08);coin(474,160,1.04)
    end('价格','红色吊牌上挂着一个金色的钱币标志。','看一眼商品挂着的价签，就知道要多少钱。')
    scene('discount',M)
    tag(358,161,1.02);arrow(623,64,190,90)
    at(386,157,1,-12)
    stroke('M-33 58L40 -57',W,16)
    dot(-37,-33,21,W);dot(40,33,21,W);close()
    end('折扣','红色标签上有百分比符号，粗箭头直指下方。','价格往下走，打折后少花钱。')
    scene('receipt',V)
    receipt(394,160,1.1);check(563,245,1.47)
    end('收据','一张白色小票下沿带锯齿，列着商品和合计，旁边打了勾。','结账后拿好这张小票，退货用得上。')
    scene('deposit')
    bank(548,272,.97);cash(197,171,.72);arrow(292,153,126)
    end('存款','一张纸币沿红色箭头进入银行。','钱往银行里走，账户里就多了一笔。')
    scene('salary',H)
    calendar(83,59,.89,[24])
    arrow(434,175,82);cash(626,143,.65);cash(619,187,.65)
    end('月薪','日历第四周的第四格亮起，箭头指向一叠纸币。','每月二十五号，这一笔工资准时到账。')
    scene('wage',M)
    clock(242,162,1.12,1);arrow(399,163,95);coin(611,161,1.41)
    end('工钱，时薪','一只时钟和一枚金币用箭头连接。','干满一小时，就挣到一小时的工钱。')

    for w in ['rent','mortgage']:
        scene(w,V)
        house(194,248,1.28)
        if w=='rent':
            calendar(483,49,.74,[0]);coin(598,213,1.19)
            arrow(344,148,111)
            end('房租','小屋右侧是一张标记了付款日期的月历和一枚金币。','又翻过一页月历，又要为住的房子付钱。')
        else:
            bank(602,248,.78)
            arrow(477,115,172,180);cash(384,173,.42);arrow(306,228,170,0,G)
            end('住房按揭贷款','房屋与银行之间有一张钞票，一上一下两条箭头方向相反。','先借银行的钱买房，再分期还给银行。')
    scene('insurance',V)
    path('M400 18Q495 57 574 55Q581 233 400 302Q219 233 226 55Q305 57 400 18Z',B)
    car(400,216,.87,Y);check(587,211,1.55)
    end('保险','一辆小汽车被蓝色盾牌包围，旁边是绿色对勾。','给车买保险，像给它加一道保护盾。')
    scene('payment',S)
    rect(161,69,334,202,19,N);rect(161,103,334,38,0,B)
    rect(189,173,67,53,10,Y)
    for x in (311,361,411):dot(x,198,11,W)
    dot(536,164,104,G);check(536,164,1.9,W)
    end('付款','银行卡右侧亮起绿色的大对勾。','刷卡后绿勾亮起，钱付出去了。')
    scene('donation',H)
    rect(239,151,322,143,16,W);stroke('M316 172H484',N,15)
    heart(400,235,.65);coin(397,81,.92);arrow(536,39,87,90)
    end('捐款','一枚硬币正投向画着红心的捐款箱。','把一份心意投进箱子。')
    scene('shopping',V)
    for x,y,col in [(233,273,B),(542,267,G),(386,301,R)]:
        stroke(f'M{x-50} {y-160}v-30a50 50 0 0 1 100 0v30',N,11)
        rect(x-101,y-168,202,168,10,col);heart(x,y-84,.52,F)
    end('购物','三只颜色鲜艳、有提手的购物袋摆在一起。','逛完商场，手里多了大包小包。')
    scene('product',M)
    stroke('M167 274H633',D,24)
    for i,col in enumerate((G,R,B)):
        at(251+i*151,261)
        path('M-54 0V-120L-26 -150V-203H26V-150L54 -120V0Z',W)
        rect(-32,-212,64,26,6,col);rect(-54,-103,108,64,0,col);dot(0,-70,20,F)
        close()
    end('产品','三种包装的瓶装奶整齐陈列在货架上。','从农场送到货架，做出来出售的就是产品。')
    scene('business',H)
    shop(355,273,1.14);coin(575,214,1.1)
    end('生意','挂着红白条纹遮阳篷的小店旁摆着一枚金币。','开起小店，做起生意。')
    c=scene('invest',S)
    coin(163,166,1.28);arrow(267,166,90);shop(542,267,1.04,G)
    c.cup(478,217,s=2.5,drink=D)
    end('投资','金币旁的箭头指向橱窗里摆着咖啡杯的小店。','把积蓄投进咖啡店，期待日后有回报。')
    scene('budget',M)
    receipt(263,161,1.03)
    for i,col in enumerate([G,B,R]):
        y=90+i*79
        rect(420,y-34,249,66,19,col)
        for j in range(3-i):coin(458+73*j,y,.4)
    end('预算','清单右边的三栏分别分配了三枚、两枚和一枚金币。','钱有限，先分好每一项能花多少。')
    scene('import')
    rect(64,247,673,40,15,B);boat(214,207,.94)
    rect(504,230,237,59,6,D)
    for x in (546,628):
        rect(x,106,69,122,10,N)
        for y in [131,192]:rect(x-4,y,77,10,3,'#7B9DB3')
        path(f'M{x+35} 142q-22 27 0 32q22 -5 0 -32',Y)
    arrow(301,112,181)
    end('进口','货船驶向码头，红箭头朝岸上两桶原油的方向指。','从国外运来，在本国码头卸下。')
    scene('fee',H)
    bank(530,265,.97);coin(196,166,1.24);arrow(283,165,85)
    heads(350,284,1.24,G)
    end('费用','参观者站在博物馆的石柱前，一枚硬币指向入口。','想进门，先付一笔入场费。')
    scene('differ',V)
    for i,col in enumerate((G,R)):
        x=204+i*398
        shop(x,206,.83,col)
        for j in range(1+2*i):coin(x+(j-i)*76,256,.53)
    stroke('M352 137H448M352 173H448M437 104L363 203',N,12)
    end('不同','两家店下方分别是一枚和三枚金币，中间是不等号。','同一件东西，这家和那家的价格不一样。')
    c=scene('penny',H)
    coin(400,158,2.03,'penny')
    c.glint(259,76,31);c.glint(546,208,19)
    end('一分硬币','一枚铜色硬币上压着侧面人像，边缘环绕一圈小圆点。','人行道上捡到一枚小铜币，只值一美分。')
    scene('wealthy',M)
    house(355,254,1.41)
    for i in range(3):
        for j in range(3+i):rect(419+i*87,267-22*j,83,19,8,'#E69319')
    coin(580,170,1.24);coin(496,225,.88)
    end('富有的','大房子前面堆起一摞摞金币。','家底丰厚，钱能摞成小山。')
    scene('reward')
    rect(136,24,287,269,15,W)
    pup(279,161,.88,'')
    arrow(452,150,77);coin(625,151,1.23)
    end('悬赏金','寻狗启事旁一支箭头指向金币。','找回这只走失的小狗，就能领到赏金。')


def bolt(x,y,s=1,col=Y):
    at(x,y,s)
    path('M-9 -98L-71 17H-10L-29 106 71 -18H13L49 -98Z',col)
    close()


def vapour(x,y,s=1):
    at(x,y,s)
    for i,r in enumerate([21,30,36,43]):
        dot(21*(i%2),-40*i,r,'#4B5364')
    close()


def seat(x,y,s=1,col=B):
    at(x,y,s)
    stroke('M-41 -40V0M41 -40V0',N,12)
    rect(-48,-126,96,80,18,col)
    rect(-61,-57,122,24,9,N)
    close()


def science():
    from living import head,sapling
    scene('power',V)
    rect(166,118,180,147,44,N)
    for x in (201,283):rect(x,47,30,100,12,N)
    stroke('M256 259V283H448Q480 283 480 245',N,23)
    bolt(493,132,1.1,R)
    end('电力','一只大插头的电线伸向红色闪电形标志。','插上电源，电就能沿着线送过来。')
    scene('electric')
    for x in [230,570]:
        dot(x,213,89,N);dot(x,213,71,W);dot(x,213,12,N)
    stroke('M230 213L366 76 419 213H230M419 213L511 75 570 213M365 76H511',G,15)
    stroke('M332 76H387M511 75L496 42H546',N,15)
    rect(339,152,114,93,14,B);bolt(394,196,.4)
    end('电动的','自行车架上安装了一块蓝色电池，印有黄色闪电标志。','车轮中间多了电池，蹬起来更轻松。')
    scene('ray',N,V)
    rect(144,38,211,188,6,W);rect(157,51,185,162,0,S)
    sun(217,97,.63)
    path('M218 88L481 293H715L264 88Z','#FFDF77')
    stroke('M249 46V217M153 132H346',W,12)
    end('光线','明亮的黄色阳光透过窗格，斜斜地落在地面。','顺着光，从窗户一直看到地板。')
    scene('flash',V)
    for x,y,r in [(290,105,61),(393,89,74),(493,108,58)]:dot(x,y,r,N)
    rect(285,98,210,67,10,N)
    bolt(398,199,1)
    for i in (-1,1):
        for j in range(3):
            x=400+i*(135+j*46);stroke(f'M{x} 186l-19 55',B,9)
    end('闪光','深色雨云下，一道明亮的闪电划过雨幕。','天空突然亮了一下，转眼就消失。')
    scene('steam',B,S)
    path('M216 168H584Q562 293 400 293T216 168',N)
    oval(400,165,184,41,F);oval(400,165,169,29,Y)
    for x in (311,398,485):stroke(f'M{x} 130c50 -59 -52 -60 0 -104',W,14)
    end('蒸汽','一碗热汤上有三缕白汽向上飘。','汤刚出锅，白汽打着卷儿往上跑。')
    scene('gas',V)
    stroke('M197 286H596',N,24)
    for i in range(6):
        x=270+52*i
        path(f'M{x} 265q-39 -19 2 -75q42 61 -2 75',B)
        path(f'M{x} 263q-15 -8 2 -33q21 27 -2 33',S)
    rect(222,54,351,132,36,N);rect(163,61,474,22,7,N)
    rect(352,25,94,24,8,D);stroke('M241 47H557',B,15)
    end('燃气','锅子下方的炉头上，一圈蓝色火苗正在燃烧。','拧开燃气灶，锅底冒出蓝色火苗。')
    scene('chemical',V)
    path('M358 43H442V112L547 264Q556 291 518 295H281Q244 292 254 264L358 112Z',W)
    path('M337 184Q387 165 467 183L523 269H277Z',P)
    stroke('M342 43H458',N,13)
    for x,y,r in [(386,224,14),(427,194,9),(396,137,11),(408,95,6),(391,61,8)]:
        dot(x,y,r,M if y>150 else G)
    end('化学品','实验室锥形瓶里装着正在冒泡的紫色液体。','看清瓶里的化学品，戴好手套再操作。')
    scene('oxygen',S)
    sun(187,87,.88)
    sapling(315,290,1)
    for x,y in [(510,218),(581,129),(658,60)]:
        for j in (0,1):
            dot(x+j*44,y+j*8,26,B);dot(x-6+j*44,y-6+j*8,9,W)
    arrow(449,157,106,-48,G)
    end('氧气','阳光下的绿植旁，成对的蓝色小球向上飘，代表氧气分子。','绿叶在光照下释放氧气，两个氧原子成一对。')
    scene('pollution','#ABB1B9')
    for i,h in enumerate([120,180,136,181,110,155]):
        x=100+102*i
        rect(x,287-h,95,h,3,N)
        for j in range(3):
            for k in range(2):rect(x+15+k*36,302-h+29*j,23,15,2,S)
    for i in range(7):oval(145+i*82,83+(i%2)*27,95,65,'#62656A',.64)
    end('污染','城市楼群上方弥漫着厚厚的灰黑色烟雾。','烟雾盖住整座城市，连空气都脏了。')
    scene('smoke')
    rect(313,173,154,122,5,D);rect(298,155,184,35,4,R)
    vapour(392,143,.76)
    end('烟','一团团深灰色的烟从红砖烟囱里升起。','顺着黑烟往下看，烟囱在这里。')
    scene('darkness',N,V)
    rect(162,22,476,276,17,'#0C1A38')
    rect(218,72,161,161,6,N);moon(303,148,.74)
    stroke('M456 26V104',W,6);dot(456,126,37,'#536589')
    cross(493,165,.8)
    end('黑暗','房间里一片漆黑，灯泡旁有个叉，窗外只剩一点月光。','突然断电，眼前一下子黑了。')
    for w in ['graph','decline','average']:
        scene(w,M)
        panel()
        stroke('M175 58V264H627',N)
        heights={'average':[110,180,70,120],'graph':[39,60,185,192],'decline':[190,169,75,31]}[w]
        for i,h in enumerate(heights):rect(218+99*i,260-h,62,h,6,G if w=='average' else B)
        if w=='graph':
            stroke('M249 203L348 182 447 57 546 50',R,9)
            for i in [0,1,2,3]:dot(249+i*99,242-heights[i],11,R)
            end('图表','柱形和折线图显示，第三根柱子比前两根高出一大截。','把数字画出来，第三个月的增长一眼可见。')
        elif w=='decline':
            arrow(305,48,289,30)
            end('下降','蓝色柱子从左到右越来越低，箭头也斜着往下。','柱子一根比一根矮，数量在下降。')
        else:
            stroke('M195 140H608',R,12)
            end('平均值','四根高低不同的柱子上，红线标出四者的平均高度。','把高处多出的部分填到低处，就齐到红线。')
    scene('solid',V)
    path('M175 197Q119 175 221 47Q323 175 267 197Q220 237 175 197',B)
    arrow(327,160,93)
    path('M456 96L565 42 677 96 564 150Z',W)
    path('M456 96L564 150V275L456 220Z',S)
    path('M677 96L564 150V275L677 220Z',B)
    stroke('M481 151L538 181M481 180L521 201',W,9)
    end('固体','一滴水经箭头指向棱角分明的冰块。','水会流，冻成冰就能保持形状。')
    scene('reflection',H)
    rect(407,25,252,272,25,D);rect(421,39,224,244,22,S)
    head(259,162,.87,'open','smile');head(534,166,.69,'open','smile')
    stroke('M588 85L620 54M598 109L632 75',W,10)
    end('倒影','一张笑脸旁边的玻璃中映出同一张笑脸，玻璃斜角处有反光。','对着橱窗一笑，玻璃里的你也笑了。')
    scene('symbol',A)
    heart(264,166,1.48)
    stroke('M407 142H481M407 177H481',N,14)
    heads(560,249,1.16,B);heads(655,249,1.16,G)
    heart(605,92,.75)
    end('象征','红心与相爱的人之间画着等号。','看到一颗红心，就想起爱。')
    scene('hole',H)
    path('M354 34H530V211Q524 294 450 294H284Q203 281 239 206Q257 170 354 168Z',B)
    rect(341,25,198,54,12,N)
    oval(314,237,39,32,H)
    for a in range(0,360,45):
        at(314,237,1,a);stroke('M0 -29V-42',W,6);close()
    end('洞','一只蓝袜子前端破了个圆洞，洞边有几根断线。','布破了，透过洞能看见后面。')
    for w in ['vacant','absent','none']:
        scene(w,S)
        if w=='vacant':
            rect(320,24,160,132,5,W)
            rect(331,35,138,110,4,B);sun(399,87,.61)
        for i in range(3):
            x=201+i*199
            if w!='none':seat(x,283,1.23,R if i==1 else B)
            if w=='none' or i!=1:heads(x,216,1.68,G)
            if w=='none':cross(x,262,.95)
        if w=='vacant':
            arrow(397,120,90,90,Y)
            end('空着的','两人中间有一把靠窗的红色空椅子，黄箭头指向座位。','窗边没人坐，正好有位子。')
        elif w=='absent':
            cross(400,87,1.45);stroke('M116 209H684',D,23)
            end('缺席的','同学们坐在课桌后，中间的座位空着，上方标了红叉。','上课点名，中间的同学没来。')
        else:end('一个也没有','三个朋友下方各有一个红叉，谁都没空。','挨个问一遍，连一个有空的人也没有。')
    scene('choose',H)
    for i,col in enumerate((B,R,G)):
        x=155+i*174;y=119 if i==1 else 78
        rect(x,y,138,178,7,col);rect(x+18,y+25,104,37,4,F);rect(x+6,y+6,6,165,3,N)
    arrow(397,22,74,90);check(394,239,.81,W)
    end('挑选','三本书中，红色的那一本被抽了出来，上面打着对勾。','从一排书中抽出你要的那本。')
    c=scene('choice',V)
    c.cup(211,234,s=4,drink=G)
    c.cup(548,234,s=4,drink=D)
    stroke('M380 61L419 265',N,11)
    end('选择','左边一杯绿茶，右边一杯咖啡，斜线把两者分开。','两种饮料摆在你面前，你有两种选择。')
    for w in ('agree','disagree'):
        scene(w,M if w=='agree' else A)
        for i,x in enumerate([276,524]):
            heads(x,284,1.29,B if i==0 else P)
            rect(x-101,28,202,112,31,W)
            path(f'M{x-45} 138l40 27 18 -30',W)
            if w=='disagree' and i:cross(x,84,1.17)
            else:check(x,84,1.17)
        if w=='agree':end('同意','两人头上的对话框里都是绿色的对勾。','你觉得好，我也觉得好。')
        else:end('不同意','两人的意见一个打勾，一个打叉。','你点头，他摇头，意见不一致。')


def draw():
    direction()
    marks()
    time_cards()
    money()
    science()
