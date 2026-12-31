"""What a measure, diagram or written form looks like in the example sentence."""
from common import end, oval, rect, path, close
from basic500.ideas import (
    scene, at, dot, arrow, stroke, coin, check, sun, pin, table, seat, tree,
    house, heads, N, D, R, G, Y, S, M, B, L, H, P, W, V, F, A,
)
from basic500.places import block
from basic500.living import drop, bird, star, leaf
from basic500.objects import photo, screen
from actions import cloud, lake, STEEL


def paper():
    rect(214, 23, 372, 274, 13, W)


def ink(x,y,w=228,n=3,dy=27,col=N):
    for i in range(n):
        stroke(f'M{x} {y+dy*i}h{w if i<n-1 else int(.66*w)}',col,10)


def scale(x,y,s):
    at(x,y,s)
    rect(-106,-90,212,94,20,B)
    rect(-136,-101,272,24,10,N)
    dot(0,-44,39,W)
    for i in range(-60,61,30):
        at(0,-44,1,i)
        stroke('M0 -28V-21',N,5)
        close()
    stroke('M0 -44L18 -62',R,7)
    close()


def apple(x,y,s):
    at(x,y,s)
    dot(-17,0,36,R)
    dot(17,0,36,R)
    stroke('M0 -26L-9 -54',D,9)
    leaf(-4,-38,58,.46,G)
    close()


def text_pages():
    scene('information', M)
    paper()
    photo(332,117,.79)
    ink(253,211,198,3,27)
    dot(546,115,88,B)
    dot(546,73,14,W)
    rect(533,101,26,66,8,W)
    end('信息，资料','旅行资料页有风景照片和几行介绍，旁边是蓝色信息图标。','想了解行程，先读一读这份资料。')

    scene('headline',V)
    paper()
    rect(238,47,323,52,8,R)
    stroke('M260 73H538',W,18)
    photo(325,183,.71)
    ink(429,144,116,4,25)
    arrow(687,74,105,180)
    end('大标题','报纸最上面一行又粗又醒目，下方是小字和新闻图片。','翻开报纸，第一眼看到最上面的大字。')

    scene('paragraph',H)
    paper()
    rect(247,43,306,92,8,'#FFE898')
    ink(267,63,242,3,24)
    ink(267,175,253,4,28,STEEL)
    stroke('M226 44H194V135H226',R,13)
    end('段落','白纸上两组文字分开排列，第一组被黄底和红色括线标出。','从开头读到第一处换段，这就是第一段。')

    scene('passage',M)
    paper()
    ink(259,54,266,4,21)
    ink(259,159,266,3,21)
    for x in (280,367,454):
        dot(x,255,15,B)
        stroke(f'M{x+24} 255h32',STEEL,7)
    arrow(135,133,91)
    end('短文，文章片段','白纸上是一小段连续的阅读材料，下面排着三道问题。','先读上面的短文，再回答下方的问题。')

    scene('record',S)
    paper()
    for y in (74,125,177,228):
        dot(270,y,11,G)
        stroke(f'M300 {y}h100m46 0h64',N,11)
    stroke('M421 42V257',STEEL,6)
    coin(570,216,1.08)
    end('记录','账本上的每行都列着项目和金额，旁边有一枚金币。','每花一笔钱，就在账本上多记一行。')

    scene('vocabulary',V)
    for i in range(3):
        for j in range(1+2*i):
            x=141+i*175
            y=208-j*41
            rect(x,y,163,43,8,W)
            rect(x+12,y+11,20,20,4,[R,G,P][j%3])
            stroke(f'M{x+44} {y+21}h94',N,9)
    arrow(179,148,241,-24)
    end('词汇量','单词卡一排比一排多，箭头朝右上方延伸。','每天读书多认识几个词，积累的词越来越多。')

    c=scene('handwriting', H)
    paper()
    for y in (87,159,231):
        stroke(f'M247 {y}h301',S,5)
        for x in range(254,477,74):
            stroke(f'M{x} {y-8}q35 -65 10 -20t24 -6q12 34 35 5',B,6)
    c.pencil((505,201),(654,58),w=31,reg=True)
    end('笔迹，书写','铅笔留下一行行整齐连贯的蓝色笔迹，行距均匀。','同一只手写下的线条，有自己独特的样子。')

    scene('calligraphy',A)
    rect(212,27,352,266,7,F)
    for x in (234,386,542):stroke(f'M{x} 41V274','#F3B5A0',4)
    for y in (42,158,274):stroke(f'M235 {y}H542','#F3B5A0',4)
    path('M278 93Q362 94 460 69L491 94Q349 98 309 128Z',N)
    path('M386 105Q379 238 267 239Q359 205 353 118Z',N)
    rect(485,215,39,37,2,R)
    stroke('M467 192L639 40',TAN,25)
    stroke('M461 199L500 162',N,31)
    path('M475 209Q449 182 410 235Q443 220 475 209',N)
    end('书法','毛笔尖蘸着墨，方格纸上有浓淡粗细不同的笔画和红印。','拿起毛笔，一笔一画练出墨色和力度。')

    scene('programme',M)
    screen(402,142,414,214,S,True)
    bird(411,151,R,P,.86)
    stroke('M291 228H506',D,14)
    path('M237 83V157L298 121Z',W)
    end('电视节目','电视屏幕里是一只停在树枝上的鸟，左边有播放标志。','按下播放，今天的动物节目开始了。')


TAN='#A65E33'


def draw():
    scene('area',S)
    rect(109,36,577,242,8,W)
    for i in range(3):
        for j in range(2):
            rect(120+i*190,48+j*115,174,103,8,'#D5DEEC')
    rect(310,48,174,103,8,L)
    house(368,131,.46)
    tree(433,128,.44)
    pin(412,125,.9)
    end('区域','街区图中有六块地，绿树小屋所在的那一块标成绿色。','在城里圈出一小片，这就是一个区域。')

    scene('side',V)
    rect(211,24,383,47,5,N)
    for x,col in [(188,STEEL),(330,G),(472,R),(614,STEEL)]:
        seat(x,278,.97,col)
    heads(332,211,1.16,N)
    arrow(466,88,80,90)
    end('旁边，一侧','电影银幕前有一排座椅，红箭头指着观众右边紧挨的空位。','靠着朋友坐，就坐在他旁边。')

    scene('position',H)
    for x,c in ((245,STEEL),(584,G)):
        stroke(f'M{x-83} 204H{x+46}V275',N,29)
        stroke(f'M{x+46} 205l{80 if c==STEEL else 0} -139',c,41)
    arrow(368,146,95)
    check(488,74,.68)
    end('位置，姿势','左边座椅椅背后倾，调节后右边的椅背直立。','把椅背调回来，看它停在什么位置。')

    scene('surface',V)
    table(189,147,412,146)
    path('M189 147L288 76H690L601 147Z','#F3AC4A')
    arrow(428,22,79,90)
    for x,y in [(279,132),(556,102)]:
        star(x,y,19,W)
    end('表面','桌面上有白色亮光，红箭头指着平整的上层。','手轻轻摸到的那一层，就是桌子的表面。')

    scene('angle',M)
    photo(421,127,1.14)
    for x in (174,634):
        stroke(f'M{x} 259L421 148',B,8)
        oval(x,257,59,29,W)
        dot(x,257,21,N)
    stroke('M335 189Q421 278 505 187',R,12)
    end('角度，视角','两只眼睛从左右两个方向看向同一幅风景照，视线之间有一段弧线。','换个方向看照片，视角也跟着变了。')

    scene('diagram',H)
    rect(133,26,535,274,9,D)
    rect(148,41,505,244,5,G)
    cloud(417,98,.62)
    sun(237,103,.64)
    oval(410,246,133,21,S)
    for x in (479,523):drop(x,168,17)
    arrow(312,209,75,-65,W)
    arrow(571,127,89,79,W)
    arrow(443,245,81,180,W)
    end('示意图','黑板上有太阳、云朵、雨滴和水面，箭头标出水循环方向。','用图形和箭头把变化过程画清楚。')

    scene('geometry',V)
    path('M183 263L363 42 604 263Z',W)
    stroke('M183 263L363 42 604 263Z',N,9)
    stroke('M247 184Q293 211 289 263',R,12)
    dot(184,263,10,R)
    for x in range(349,569,34):
        stroke(f'M{x} 256V230',B,5)
    end('几何学','三角形有三条清晰的边，左下角用红色弧线标出要测量的角。','研究图形、边和角，就是在学几何。')

    scene('kilogram',M)
    scale(410,292,1.17)
    for i in range(4):apple(313+i*65,147,.73)
    for i in range(3):apple(348+i*65,96,.67)
    end('千克，公斤','一堆红苹果放在秤上，指针向右偏。','买一大袋苹果，常要用公斤来称。')

    scene('mile',S)
    house(155,185,.91)
    block(564,52,139,136,G)
    stroke('M149 230H644',N,32)
    for x in range(172,620,36):stroke(f'M{x} 230h17',W,5)
    for x in (155,397,639):stroke(f'M{x} 212v42',R,11)
    for x in (167,409):arrow(x,282,211,0,B,True)
    end('英里','从家到学校的路被三根标记分成相等的两段。','长长的两段路，每一段代表一英里。')

    c=scene('centimeter',V)
    rect(139,156,518,105,8,Y)
    for i in range(151):
        x=170+i*3
        stroke(f'M{x} 157v{57 if i%10==0 else (39 if i%5==0 else 24)}',N,3 if i%10==0 else 1.5)
    c.pencil((170,111),(620,111),w=33,reg=True)
    arrow(366,32,47,90,R)
    stroke('M350 157H380',R,12)
    end('厘米','一支铅笔平放在尺边，尺上两条相邻长刻度之间标了一小段红线。','尺子上相邻的整厘米刻线，相隔一厘米。')

    scene('gram',H)
    scale(413,289,.94)
    path('M327 144Q327 52 415 42Q487 60 498 144Z',W)
    path('M289 119H533Q503 198 412 198Q317 198 289 119Z',B)
    for x in (327,357,470):dot(x,101,6,F)
    end('克','一小碗白面粉放在厨房秤上。','称量做点心的少量面粉，常常用克。')

    scene('depth',S)
    lake(94)
    stroke('M105 299H692',N,8)
    arrow(420,113,163,90,W,True)
    stroke('M148 234V43Q148 8 184 46M235 234V43Q235 8 271 46',N,13)
    for y in (79,130,182,231):stroke(f'M148 {y}H235',N,8)
    end('深度','泳池中央的白色双箭头从水面垂直指到池底。','从上面往下量，量到池底就是水深。')

    scene('quantity',M)
    path('M200 189H601Q541 299 400 299T200 189',N)
    oval(400,187,198,31,Y)
    stroke('M431 70L610 28',D,16)
    oval(408,81,69,25,STEEL)
    for x,y in [(382,73),(401,71),(422,66),(405,121),(391,150)]:
        dot(x,y,11,W)
    end('量，数量','一只勺子里只有几粒白盐，正往热汤里撒。','同一锅汤，可以多加，也可以只放一点。')

    scene('contrast',V)
    for x in (150,246):house(x,253,.63)
    tree(320,254,.89)
    for i,h in enumerate([157,230,186]):block(446+88*i,256-h,77,h,B,2,4)
    stroke('M397 50V274',R,8)
    end('对比，反差','红线左边是低矮的小房子，右边是高耸的楼群。','把两边摆在一起，高低差异一下就看出来了。')

    scene('mass',S)
    sun(222,106,1.05)
    for x,y,s in [(284,132,1.32),(508,151,1.54),(425,106,1.25)]:
        for dx,dy in [(-57,0),(4,-11),(64,5)]:
            dot(x+s*dx,y+s*dy,s*55,N)
    tree(195,282,.44)
    house(558,289,.43)
    end('一大团','几团乌云连成黑压压的一大片，下面的房子和树显得很小。','云越聚越厚，合成一大团。')

    scene('division',H)
    for i in range(8):dot(154+54*(i%4),129+60*(i//4),20,R)
    arrow(351,158,79)
    for j in range(2):
        rect(463,37+139*j,224,109,14,W)
        for i in range(4):dot(496+52*i,92+139*j,19,R)
    end('除法','八个红点平均分到两个白框里，每个白框各有四个。','八个平均分成两份，每份有四个。')
    text_pages()
