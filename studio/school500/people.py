"""People, health, work, school and feelings in the school vocabulary set."""
from common import end, oval, path, rect, group, close
from basic500.ideas import (
    N, R, G, Y, B, L, W, D, P, S, M, H, V, A, F, K, scene, at, dot, stroke, arrow,
    house, sun, heads, check, cross, cat, book, calendar, clock, burst, coin,
    shop, heart, bolt,
)
from basic500.living import star, flower, pup
from basic500.places import RUN_LEGS, walker, car, train, run, gold_cup, bag, crown


SKIN = '#FFBA78'
TAN = '#C98255'
PINK = '#D83C70'
GREY = '#A5B5CA'
HAIR = '#492F41'


def face(x, y, s=1, hair='crop', mood='smile', skin=SKIN):
    at(x, y, s)
    tint = {'elder': GREY, 'crop': D, 'braid': HAIR, 'curl': N}.get(hair, HAIR)
    if hair == 'bob':
        rect(-51, -50, 102, 99, 32, tint)
    if hair == 'braid':
        for sign in (-1, 1):
            oval(sign*49, 12, 16, 31, tint)
            dot(sign*43, -13, 8, R)
    oval(0, 1, 50, 12, skin)
    dot(0, 0, 44, skin)
    if hair == 'baby':
        stroke('M-2 -28 Q-9 -49 8 -48 Q19 -44 9 -36', D, 6)
    elif hair == 'curl':
        for i in range(5):
            dot(i*16-32, -40+3*(i-2)**2, 16, tint)
    elif hair == 'elder':
        oval(-35, -22, 14, 19, tint)
        oval(35, -22, 14, 19, tint)
        oval(0, -39, 33, 13, tint)
    else:
        path('M-46 -3 C-57 -69 59 -68 45 1 Q27 -9 18 -29 Q-3 -10 -35 -15Z', tint)
    if hair == 'elder':
        for x in (-18, 18):
            dot(x, 1, 16, N)
            dot(x, 1, 13, F)
        stroke('M-4 1H4', N, 4)
    for u in (-18, 18):
        if mood in ('laugh', 'sleep'):
            h = -13 if mood=='laugh' else 11
            stroke(f'M{u-8} 3q8 {h} 16 0', N, 5)
        elif mood == 'hurt':
            stroke(f'M{u+u//2} -5L{u-u//4} 1l{u*0.7} 5', N, 5)
        else:
            if mood == 'shock':
                dot(u, 0, 11, W)
            dot(u, 0, 5, N)
        if mood in ('sad', 'hurt', 'worried'):
            stroke(f'M{u*1.38} -11L{u*.58} -18', N, 4)
    if mood == 'laugh':
        path('M-16 15H16Q0 47 -16 15', HAIR)
    elif mood in ('shock', 'talk'):
        oval(0, 21, 7, 9, HAIR)
    elif mood in ('hurt', 'sad', 'worried'):
        stroke('M-10 26Q0 15 10 26', HAIR, 4)
    elif mood == 'sleep':
        oval(0, 22, 5, 3, D)
    else:
        stroke('M-11 18Q0 30 11 18', HAIR, 4)
    close()


def bust(x, y, s=1, col=B, hair='crop', mood='smile', skin=SKIN, tie=False):
    at(x, y, s)
    path('M-59 115V91Q-59 46 0 46Q59 46 59 91V115Z', col)
    rect(-13, 30, 26, 35, 10, skin)
    face(0, 0, 1, hair, mood, skin)
    if tie:
        path('M-26 51L0 63 26 51 0 97Z', W)
        path('M-9 62H9L5 74 11 96 0 108 -11 96 -5 74Z', R)
    close()


def ring(x, y, r, col=Y):
    stroke(f'M{x-r} {y}a{r} {r} 0 1 0 {r*2} 0a{r} {r} 0 1 0 {-2*r} 0', col, max(5, r*.18))


def speech(x, y, s=1, col=W, side=1, symbol=True):
    at(x, y, s)
    rect(-77, -38, 154, 76, 28, col)
    path(f'M{-56*side} 31l{-14*side} 28 {48*side} -27', col)
    if symbol:
        for i in (-1, 0, 1):
            dot(i*30, 0, 8, N if col==W else W)
    close()


def rays(x, y, s=1, col=R):
    at(x, y, s)
    stroke('M0 -27V-60M25 -13L53 -41M28 13L58 21', col, 9)
    close()


def page(x, y, s=1, angle=0, color=W):
    at(x, y, s, angle)
    rect(-71, -90, 142, 180, 10, color)
    for i in range(5):
        rect(-49, -64+26*i, 98 if i%2==0 else 77, 9, 4, N if i==0 else GREY)
    close()


def home():
    scene('wife', A)
    bust(258, 133, 1.24, B, 'curl', skin=TAN)
    bust(506, 116, 1.43, R, 'bob')
    heart(374, 87, .64)
    ring(330, 230, 36, Y)
    ring(371, 230, 36, Y)
    arrow(687, 113, 85, 180)
    end('妻子', '婚戒相扣，红箭头指向夫妻中穿红衣的妻子。', '一对戒指连着两个人，箭头指向他的妻子。')

    scene('daughter', M)
    bust(255, 110, 1.45, G, 'bob')
    bust(539, 110, 1.45, P, 'curl')
    bust(397, 186, 1, R, 'braid')
    heart(397, 95, .68)
    end('女儿', '红衣小女孩站在父母中间，他们头顶有一颗心。', '站在爸妈中间的小女孩，是他们的女儿。')

    scene('adult')
    walker(339, 284, 1.32, 'M-19 -112L-52 -73M19 -112L81 -58', col=G)
    walker(488, 284, .78, 'M-20 -112L-53 -97M19 -112L46 -67', col=Y)
    arrow(151, 130, 99)
    end('成年人', '身材较高的成年人牵着孩子的手，红箭头指向大人。', '小孩不能独自进去，要有大人陪着。')

    scene('generation', H)
    path('M107 80L392 16 686 80 685 96 394 40 109 97Z', D)
    stroke('M134 279H668', D, 10)
    for x, y, s, h, c in [(225, 140, 1.20, 'elder', P), (400, 135, 1.24, 'crop', G), (555, 181, .84, 'braid', R)]:
        bust(x,y,s,c,h)
    end('一代人', '老年人、中年人和孩子三代站在同一屋檐下。', '从祖辈到父辈再到孩子，一代接一代。')

    scene('partner', V)
    bust(248, 173, 1.02, B, 'bob','talk')
    bust(549, 173, 1.02, G, 'curl','talk', TAN)
    speech(325, 75, .99)
    speech(487, 75, .99, G, -1)
    arrow(342, 208, 109, 0, R, True)
    end('搭档', '两个人之间有双向箭头，头顶各有一个对话框。', '你一句，我一句，和搭档练对话。')

    scene('guest', H)
    rect(138, 24, 215, 268, 6, D)
    rect(151, 40, 188, 252, 2, S)
    walker(246, 278, 1.07, 'M-23 -110L-54 -76M19 -112L53 -144', col=P)
    bag(185, 227, Y, .67)
    path('M339 40L411 73V280L339 292Z', '#B07755')
    dot(390, 184, 9, Y)
    bust(571, 130, 1.31, G, 'bob', 'laugh')
    stroke('M522 220L452 158',SKIN,24)
    end('客人', '门打开了，来客提着礼物，屋内的人挥手欢迎。', '站在门口，提着礼物来做客。')

    scene('neighbour')
    for x, col in [(216, B),(576, R)]:
        house(x, 213, 1.14, col)
    for x in range(351,474,35):
        rect(x,186,22,93,5,D)
    rect(337,206,152,12,4,D)
    walker(308, 290, .94,'M-14 -112L-41 -66M23 -112L94 -112')
    stroke('M394 171L421 196',SKIN,18)
    rect(398,184,56,43,9,G)
    path('M446 211L492 180 459 227Z',G)
    for i in range(3):
        dot(491+i*12,196+12*i,5,B)
    flower(545,244,.39,R)
    rect(517,271,56,24,6,D)
    end('邻居', '两户人家隔着栅栏，一个人伸手越过栅栏为另一家的花浇水。', '住在隔壁的邻居帮忙照看花。')

    scene('twin', V)
    for x in (276,524):
        bust(x,118,1.50,R,'braid','laugh')
        star(x,245,25,Y)
    stroke('M370 148H430M370 178H430',N,11)
    end('双胞胎之一', '两张一样的笑脸，发辫和衣服上的星星也成双成对。', '同样的脸、同样的笑，原来是双胞胎。')

    scene('birth',H)
    sun(600,88,.88)
    oval(379,187,119,113,W)
    path('M271 162Q377 170 495 131Q504 240 388 293Q297 286 271 162',S)
    path('M264 142Q390 181 473 240Q355 355 267 209Z',B)
    face(377,112,1.56,'baby','sleep')
    heart(389,229,.55)
    end('出生', '太阳升起，一个刚出生的宝宝裹在蓝色襁褓里。', '宝宝来到世界上的第一天。')

    scene('youth', M)
    for x,y,s,col,h in [(207,209,.64,Y,'baby'),(400,123,1.31,R,'curl'),(593,174,.93,N,'elder')]:
        bust(x,y,s,col,h)
    arrow(245,170,68,0,N)
    arrow(484,170,61,0,N)
    star(312,66,22,R)
    star(494,95,27,R)
    end('青年时代', '人生从婴儿走到老年，中间的年轻人被星光突出。', '小时候之后、变老之前，那段年轻的日子。')

    scene('grandparent', S)
    for y in (196,231,266):
        stroke(f'M139 {y}q48 -19 96 0t96 0t96 0t96 0t96 0t96 0',B,12)
    for x,hue in [(286,G),(501,P)]:
        bust(x,117,1.38,hue,'elder','smile')
    bust(391,207,.78,Y,'braid')
    end('祖父或祖母', '海浪前，两位戴眼镜的白发老人和孙辈依偎在一起。', '孩子身后是爸爸妈妈的父母。')

    scene('ancestor',H)
    stroke('M400 275V123M400 187L247 128M400 187L551 128',D,15)
    for x,y in [(250,76),(398,69),(557,76)]:
        dot(x,y,52,'#D59F60')
        face(x,y,.85,'elder','smile')
    bust(400,233,.6,B,'crop')
    arrow(490,258,68,-90)
    end('祖先', '一棵家族树上，箭头从孩子指向上方的前辈肖像。', '沿着家族树往上追，看看家族从哪里来。')

    scene('bride',V)
    path('M194 280Q279 58 398 39Q516 27 610 280Z',W)
    bust(400,113,1.51,W,'bob')
    for x in range(353,463,24):
        flower(x,54,.18,PINK)
    for x in (361,400,439):
        stroke(f'M{x} 211L399 279',G,10)
        flower(x,211-19*(x==400),.40,R if x==400 else PINK)
    end('新娘', '白色头纱盖在新娘的头上，胸前捧着一束鲜花。', '披上头纱，捧起花束，今天要出嫁。')

    scene('bridegroom', A)
    bust(396,110,1.63,N,'crop')
    path('M345 187L396 282 450 187 395 210Z',W)
    path('M361 199L431 225V199L361 225Z',PINK)
    flower(461,226,.28,R)
    ring(591,181,39)
    star(630,141,29,W)
    end('新郎', '正装男子佩戴领结和鲜花，身旁有闪亮的婚戒。', '礼服胸口别着花，他正等着迎接新娘。')

    for w, zh, girl in [('nephew','侄子',False),('niece','侄女',True)]:
        scene(w, S if girl else M)
        stroke('M287 56V39H517V56M517 132V191', N, 8)
        for x,hair in ((287,'bob'),(517,'crop')):
            bust(x,89,.69,B if x==287 else G,hair)
        bust(517,211,.78,R,'braid' if girl else 'crop')
        arrow(313,227,119)
        if girl:
            cat(642,237,.64)
        else:
            rect(602,241,93,45,8,P)
            for i in range(5):
                rect(612+i*16,214,6,27,3,R)
                dot(615+i*16,205,5,Y)
        end(zh,'家谱上，箭头从我这边指向兄弟家的'+('小女孩和她画的小猫。' if girl else '小男孩和生日蛋糕。'),
            '顺着家谱找到兄弟的'+('女儿，她是我的侄女。' if girl else '儿子，他是我的侄子。'))

    scene('granddaughter')
    for x,col in [(245,G),(547,P)]:
        bust(x,111,1.20,col,'elder')
    heart(397,62,.48)
    bust(395,187,1,R,'braid','laugh')
    arrow(265,282,57,-32)
    end('孙女', '两位白发老人中间有个小姑娘，箭头指着她。', '爷爷奶奶等着小孙女来过周末。')

    scene('pupil',M)
    rect(210,38,382,193,8,D)
    rect(224,53,354,163,3,G)
    path('M256 153L296 96 328 153Z',W,7)
    ring(510,113,33,W)
    bust(397,164,1.18,B,'crop')
    for dx in (-1,1):
        x=397+dx*54
        rect(x-5,227,13,69,5,Y)
    book(330,250,137,R)
    end('小学生', '小学生站在画着几何图形的黑板前，肩上有书包带，手里有本书。','背起书包到学校上课。')

    scene('crowd',H)
    for j in range(3):
        for i in range(6+j):
            x=400+(i-(5+j)*.5)*74
            heads(x,130+j*81,1.05,[B,N,G,R,P][(i+2*j)%5])
    end('人群', '三排人影密密地挤在一起，越往前人数越多。','好多人聚在一起，挤成一大群。')

    scene('owner',M)
    walker(267,288,1.36,'M-19 -112L-55 -87M18 -112L68 -80',col=G)
    stroke('M360 177Q406 258 466 226',N,10)
    pup(529,174,.74,'')
    rect(471,246,120,16,6,R)
    dot(531,273,13,Y)
    end('主人', '一条狗绳连接着散步的人和戴红项圈的小狗。','看狗绳的另一头，就找到狗主人。')

    scene('citizen',V)
    rect(140,57,166,167,8,W)
    for x in (140,266):
        rect(x,57,40,167,1,R)
    path('M222 83L231 105 241 98 236 132 251 115 253 124 265 122 258 142 264 145 234 166 237 177 222 173 206 177 209 166 179 145 186 142 179 122 191 124 193 115 208 132 203 98 213 105Z',R)
    stroke('M222 158V200',R,6)
    rect(313,107,350,177,17,N)
    bust(389,177,.72,G,'bob')
    for y in (148,183,218):
        rect(467,y,154,12,5,W)
    dot(622,247,49,G)
    check(622,247,.81,W)
    end('公民', '加拿大枫叶旗旁边的身份卡上画着人物头像和对勾。','她拥有了这个国家的公民身份。')

    scene('anniversary',V)
    calendar(159,43,1,[17])
    heart(346,216,.58,R)
    ring(501,195,68)
    ring(590,195,68)
    star(623,113,27,W)
    end('周年纪念日', '月历上的一颗心旁边，两枚婚戒扣在一起。','记住日历上结婚那天，每年回来庆祝。')

    scene('housework',M)
    house(396,259,1.44,G)
    stroke('M198 47L252 216',D,18)
    path('M211 181L278 159 330 250 207 284Z',Y)
    for i in range(3):
        stroke(f'M{228+i*31} {270-i*8}l-8 -28',D,8)
    stroke('M481 214A63 79 0 0 1 607 214',N,9)
    path('M473 186H618L595 286H497Z',B)
    star(625,114,26,W)
    star(658,193,15,W)
    end('家务', '房子前放着一把扫帚和一只水桶。','扫地、拖地，把家打扫干净。')

    scene('service', H)
    bust(262,125,1.46,N,'curl','laugh',TAN,True)
    stroke('M330 250Q420 286 518 242', N, 26)
    rect(386,218,301,22,11,D)
    path('M408 209A130 130 0 0 1 668 209Z',GREY)
    dot(538,72,19,N)
    stroke('M435 179Q445 140 484 118', W, 13)
    end('服务', '微笑的餐厅服务员正托着盖有圆形餐盖的托盘。','带着笑容把菜送到面前。')

    scene('portrait', M)
    rect(253,24,294,277,7,D)
    rect(264,35,272,255,4,Y)
    rect(276,46,248,233,2,V)
    bust(400,124,1.35,P,'curl','smile',TAN)
    end('肖像', '金边画框里是一幅人物半身像。','把一个人的模样画进画框。')


def plus(x, y, s=1, col=R):
    at(x,y,s)
    path('M-14 -43H14V-14H43V14H14V43H-14V14H-43V-14H-14Z',col)
    close()


def germ(x,y,s=1,col=P):
    at(x,y,s)
    for i in range(10):
        at(0,0,1,i*36)
        stroke('M0 -45V-76',col,8)
        dot(0,-80,11,col)
        close()
    dot(0,0,59,col)
    for dx,dy in [(-22,-17),(18,-29),(14,8),(-18,23)]:
        dot(dx,dy,10,W)
    close()


def bandage(x,y,s=1,a=-25):
    at(x,y,s,a)
    rect(-91,-31,182,62,30,'#DD885C')
    rect(-29,-26,58,52,6,F)
    plus(0,0,.42)
    for dx in (-63,-46,46,63):
        for dy in (-9,9):dot(dx,dy,3,D)
    close()


def doctor(x,y,s=1,col=W,hair='bob',skin=SKIN):
    at(x,y,s)
    bust(0,0,1,col,hair,'smile',skin)
    stroke('M-26 51Q-26 86 0 86Q26 86 26 51M0 86V99H25',N,5)
    dot(27,98,8,N)
    dot(27,98,4,G)
    plus(-33,96,.23)
    close()


def hurt(x, y, s=1):
    at(x,y,s)
    for a in (-51,0,51):
        at(0,0,1,a)
        stroke('M0 -38L-8 -64 4 -61 -4 -81',R,9)
        close()
    close()


def bed(x,y,s=1,color=B):
    at(x,y,s)
    for dx in (-120,120):rect(dx-7,-59,14,83,6,N)
    rect(-118,-55,236,50,13,W)
    rect(-118,-34,236,57,5,color)
    rect(-81,-84,162,43,14,F)
    face(0,-91,.73,'crop','sleep')
    stroke('M-137 -8H137',N,15)
    close()


def health():
    scene('blood',A)
    path('M302 29C274 111 205 154 205 205A97 91 0 0 0 399 205Q399 149 302 29Z','#DB304D')
    stroke('M277 131Q224 199 259 237',W,15)
    ring(547,161,116,W)
    dot(547,161,106,'#FF907E')
    for x,y,a in [(500,121,-21),(588,143,39),(520,202,20),(593,214,-23)]:
        at(x,y,1,a)
        oval(0,0,38,24,'#B62348')
        oval(0,0,24,13,R)
        close()
    end('血液', '一滴鲜红的血旁边，放大镜下能看到盘状红细胞。','一滴血里藏着许多运送氧气的小圆盘。')

    scene('skin', S)
    sun(601,91,.87)
    stroke('M161 239L534 204',SKIN,93)
    oval(585,203,92,51,SKIN)
    stroke('M567 197L612 141',SKIN,41)
    stroke('M339 192Q394 155 428 197',W,20)
    rect(229,27,91,102,12,B)
    rect(252,129,41,20,4,N)
    sun(274,79,.46)
    arrow(484,86,80,106)
    end('皮肤','阳光下，裸露的前臂皮肤上抹了一道白色防晒霜。','手臂外面这一层皮肤，出门前要记得防晒。')

    scene('throat',V)
    rect(336,137,128,122,36,SKIN)
    path('M217 293Q216 227 334 209Q396 262 467 209Q583 220 583 293Z',G)
    face(400,97,1.40,'crop','hurt')
    oval(400,191,40,24,R)
    arrow(616,191,143,180)
    end('喉咙','脖子正中、下巴下方的一块红色区域被箭头指出。','吞咽时痛的地方，就在下巴下方。')

    scene('chest', M)
    bust(392,109,1.56,B,'curl','hurt')
    ring(394,230,42,W)
    bolt(394,230,.36,R)
    arrow(646,229,158,180)
    end('胸口','箭头指向上身正面的胸口，红色闪电表示一阵剧痛。','脖子以下、肚子以上，胸口突然一痛。')

    scene('lung',S)
    rect(386,26,28,110,10,N)
    for i in (-1,1):
        group(f'translate(400 170) scale({i} 1)')
        path('M18 -74C18 -165 150 -74 159 70Q168 139 96 110L19 74Z',PINK)
        stroke('M0 -61L51 -17 86 13M51 -17L54 46M76 4L106 -19M78 5L108 47',W,10)
        close()
    stroke('M389 49H411M389 72H411',W,4)
    end('肺','左右两片肺连着同一根气管，白色支气管像树枝一样分开。','吸一口气，空气沿着分叉的管道进入两肺。')

    scene('wrist', H)
    stroke('M138 178H474',SKIN,104)
    rect(441,108,112,131,43,SKIN)
    for i in range(4):
        stroke(f'M529 {123+i*33}h{[111,145,125,91][i]}',SKIN,32)
    stroke('M494 159L554 66',SKIN,37)
    rect(390,117,47,122,13,B)
    dot(414,157,39,N)
    dot(414,157,30,W)
    stroke('M415 139V157H433',N,7)
    arrow(414,27,71,90)
    end('手腕','一只手从前臂伸出，箭头落在手掌和小臂之间的表带上。','戴手表的这一圈，就是手腕。')

    scene('ankle',V)
    path('M310 20H453V155L602 208Q646 217 639 260H324Q274 251 307 185Z',SKIN)
    path('M291 189Q409 205 484 162L543 179 529 206Q649 201 659 254V287H288Z',B)
    rect(279,261,389,29,12,W)
    stroke('M509 173L489 206M465 178L450 207',W,10)
    ring(355,158,37,R)
    arrow(165,159,126)
    end('脚踝','红圈圈住小腿和脚交接处、运动鞋上方的骨头。','跑步时脚一扭，疼的是鞋帮上方的脚踝。')

    scene('jaw',H)
    face(380,145,2.22,'crop','hurt')
    stroke('M286 181L307 232 362 262H399L453 232 474 181',R,16)
    arrow(618,258,122,200)
    end('下颌','脸部下方，红线从两侧沿着下巴勾出下颌轮廓。','从耳朵下方沿着脸摸到下巴。')

    scene('waist',S)
    path('M286 35Q341 163 264 290H540Q461 163 520 35Z',B)
    path('M299 206H502L538 290H264Z',N)
    stroke('M293 163Q402 190 509 163',R,43)
    path('M388 170L334 277 388 262 401 181 432 290 482 268 419 163Z',R)
    dot(397,173,35,PINK)
    arrow(653,156,104,180)
    end('腰','一件红毛衣的袖子绕着身体的中段打了结。','上身和裤子之间，毛衣正好系在腰上。')

    scene('fist',M)
    rect(343,176,126,117,11,SKIN)
    rect(297,82,227,157,48,SKIN)
    for i in range(4):
        x=301+i*55
        rect(x,43+abs(i-1)*9,56,117,27,D)
        rect(x+3,42+abs(i-1)*9,50,110,25,SKIN)
    path('M331 213Q238 158 302 94H419Q462 116 427 145H370L366 168Z',SKIN)
    stroke('M292 112Q292 92 316 92H416Q460 107 428 147H368L365 166',D,6)
    rays(555,145,1.12)
    end('拳头','四根手指弯曲握紧，拇指压在外侧。','把五指收拢，手掌就变成拳头。')

    scene('style',M)
    for i,col in enumerate((P,R,B)):
        at(224+176*i,90)
        rect(-39,-44,19,42,7,col)
        rect(20,-44,19,42,7,col)
        path(f'M-40 -15H40V40L{[58,79,50][i]} 173H-{[58,79,50][i]}L-40 40Z',col)
        stroke('M-39 42H39',W,14)
        if i==1:
            heart(0,2,.2,W)
            stroke('M-61 140H63',W,9)
        if i==2:
            for j in range(4):stroke(f'M-41 {71+j*26}h82',S,13)
        close()
    star(492,61,21,Y)
    end('款式','三条裙子并排展示，中央的红裙有爱心装饰和宽摆。','裙摆、腰带和花纹搭在一起，就是这条裙子的款式。')

    scene('disease',S)
    for x in (201,599):
        bust(x,160,1.12,G if x==201 else B,'crop','hurt' if x==201 else 'smile')
    for x,y in ((289,118),(355,129),(421,139)):
        germ(x,y,.29)
    path('M468 71L550 96Q545 212 468 244Q388 212 386 96Z',G)
    check(468,150,1.35,W)
    end('疾病','病人旁边的病原体被绿色盾牌挡住，另一侧的人保持健康。','勤洗手，给疾病传播的路加道屏障。')

    scene('patient',S)
    bed(475,240,1.24)
    doctor(215,143,1.21)
    arrow(570,39,70,122)
    end('病人','医生在病床旁，箭头指向躺在床上的人。','医生来查房，床上那个人正在接受照顾。')

    scene('illness',V)
    bust(303,116,1.49,P,'bob','hurt')
    rect(370,35,18,93,9,W)
    dot(379,136,15,R)
    rect(375,67,8,72,3,R)
    calendar(471,71,.58,list(range(18)))
    cross(588,238,1.22)
    end('生病','一个人皱着眉，体温计的红柱升高，日历上连续许多天被标出。','一直不舒服，好多天都没去上学。')

    scene('pain',H)
    stroke('M151 102H371Q434 104 434 159V267',SKIN,72)
    rect(122,50,167,103,22,B)
    hurt(450,107,.86)
    ring(423,130,31,R)
    end('疼痛','弯曲膝盖周围出现红色锯齿，像突然刺过来的痛。','膝盖猛地一抽，痛得像被针扎。')

    scene('stomachache', V)
    bust(391,85,1.26,G,'bob','hurt')
    rect(317,183,149,109,19,G)
    oval(392,232,47,36,R)
    bolt(393,232,.34,Y)
    stroke('M320 186L281 244 352 251M465 186L507 243 435 251',SKIN,21)
    end('肚子疼','一个人皱眉用双手捂着腹部，腹部出现闪电标记。','吃完饭捂着肚子，疼得直不起腰。')

    scene('virus',S)
    germ(401,160,1.53,PINK)
    for x,y in [(179,92),(591,210),(641,88)]:
        germ(x,y,.52,P)
    end('病毒','多个球形小颗粒的表面布满突出的尖刺。','记住这种带着一圈突起的小颗粒。')

    scene('breath',M)
    face(253,152,1.88,'bob','talk')
    for i in (-1,0,1):
        stroke(f'M301 {191+i*11}Q435 {166+i*52} 568 {185+i*64}',B,12)
    arrow(474,185,144,180,W)
    end('一口气','三道蓝色气流汇向张开的嘴。','慢慢吸进一口气，再放松。')

    scene('assistant', M)
    bust(162, 126, 1.36, B, 'bob')
    arrow(162, 22, 37, 90)
    calendar(276, 87, .55, [4, 9, 20], G)
    arrow(502, 155, 76)
    bust(669, 129, 1.16, N, 'crop', tie=True)
    end('助理', '红箭头指着蓝衣人，日程表从这个人手里传给了领带男士。', '整理好日程再发给对方，是助理的一项工作。')

    scene('aid',S)
    rect(180,107,234,163,21,W)
    stroke('M243 104V66H346V104',N,15)
    plus(296,188,1.3)
    bandage(543,153,1.37)
    end('帮助，救助（first aid 指急救）','白色急救箱旁放着一块创可贴。','受伤后立刻打开急救箱，先帮他处理伤口。')

    scene('injury',M)
    stroke('M169 108H380Q453 108 453 175V262',SKIN,72)
    rect(126,57,168,96,16,G)
    bandage(435,130,.93,34)
    rect(409,173,88,54,6,F)
    stroke('M417 185H493M417 212H493',GREY,5)
    end('受伤','膝盖贴着大块创可贴，小腿上端缠着白色绷带。','膝盖受了伤，只好暂停比赛。')

    scene('treatment', H)
    doctor(206,137,1.27,W,'crop')
    arrow(305,180,68)
    bust(473,138,1.19,G,'bob','smile')
    bandage(542,225,.59)
    check(613,100,1.31)
    end('治疗','医护人员旁边的病人贴上敷料，露出微笑。','接受治疗后，身体舒服多了。')

    scene('surgeon', M)
    bust(400,114,1.56,G,'crop')
    path('M310 93Q291 17 401 28Q512 17 489 93Z',B)
    rect(332,119,136,68,16,W)
    stroke('M356 141H444M356 161H444',S,7)
    stroke('M268 269L236 203',N,16)
    path('M245 217Q181 186 198 119L256 210Z',GREY)
    oval(266,252,27,38,B)
    plus(399,240,.75,W)
    end('外科医生','医生戴着手术帽、口罩和手套，手里握着手术刀。','进入手术室，一切准备就绪。')

    scene('astronomer', V)
    rect(121, 19, 558, 280, 26, N)
    for x, y, r in [(185, 86, 17), (335, 59, 19), (586, 89, 21), (628, 64, 10), (556, 210, 13)]:
        star(x, y, r, Y)
    bust(280, 174, 1.05, G, 'curl')
    stroke('M406 149L356 296M406 149L459 296', W, 13)
    dot(406, 147, 20, R)
    at(329, 167, 1, -29)
    rect(-24, -12, 73, 24, 4, GREY)
    rect(23, -24, 183, 48, 5, W)
    rect(177, -34, 39, 68, 7, B)
    rect(206, -35, 12, 70, 5, S)
    close()
    end('天文学家', '星空下，一位观察者正通过支架上的长筒望远镜看星星。', '用天文望远镜研究星星的人就是天文学家。')

    scene('ward', S)
    rect(190,31,420,117,9,W)
    plus(400,75,.85)
    for i,col in enumerate((B,G,P)):
        bed(196+204*i,260,.72,col)
    end('病房','墙上有医疗标志，下面整齐摆着三张住着病人的床。','把医院里安置病床的房间称作病房。')


def counter(x, y, w, h, col=D):
    rect(x,y,w,h,10,col)
    rect(x-10,y-8,w+20,18,6,N)


def mic(x,y,s=1,a=0):
    at(x,y,s,a)
    rect(-12,0,24,105,10,N)
    dot(0,0,27,N)
    rect(-23,-11,46,9,4,GREY)
    dot(0,55,6,R)
    close()


def key(x,y,s=1,a=0):
    at(x,y,s,a)
    ring(0,0,32,Y)
    stroke('M36 0H145V25M112 0V28',Y,15)
    close()


def deskbell(x,y,s=1):
    at(x,y,s)
    path('M-67 0A67 60 0 0 1 67 0Z',Y)
    stroke('M-74 0H74',N,14)
    rect(-14,-75,28,15,5,D)
    close()


def curtains():
    for i in (1,-1):
        group(f'translate(400 0) scale({i} 1)')
        path('M170 28H319V290H221Q228 214 257 180Q175 116 170 28Z',R)
        stroke('M253 181H315',Y,21)
        stroke('M230 44Q227 81 274 158M272 205L253 273',PINK,10)
        close()
    rect(81,23,638,23,10,PINK)


def soccer(x,y,s=1):
    at(x,y,s)
    dot(0,0,45,N)
    dot(0,0,41,W)
    for i in range(5):
        at(0,0,1,i*72)
        stroke('M0 -11V-37',N,4)
        path('M-18 -37L0 -28 16 -37Q0 -47 -18 -37',N)
        close()
    path('M0 -16L16 -6 10 14H-10L-16 -6Z',N)
    close()


def work():
    scene('director', V)
    bust(249,113,1.44,G,'curl',skin=TAN)
    rect(355,142,261,121,7,N)
    rect(350,114,273,31,5,W)
    for i in range(5):
        path(f'M{354+54*i} 114h26l18 31h-27Z',N)
    at(352,113,1,-14)
    rect(0,-33,263,34,3,N)
    for i in range(5):
        path(f'M{13+i*52} -33h27l-16 33H{52*i}Z',W)
    close()
    stroke('M397 182H561M397 221H473',W,8)
    gold_cup(637,288,.60)
    end('导演','一名电影导演在打板器旁，边上还有一座奖杯。','开拍前一声令下，电影导演指挥全场。')

    scene('manager',M)
    shop(368,275,1.19,G)
    bust(514,153,1.19,N,'bob',tie=True)
    rect(539,248,40,23,4,W)
    stroke('M457 242L398 177',SKIN,20)
    rays(389,130,.61)
    end('店长','店门口一位系领带、佩名牌的店长正挥手。','店门一开，负责管理店铺的人来迎客。')

    scene('actor',H)
    curtains()
    bust(396,144,1.23,G,'crop','laugh')
    crown(399,103,.78)
    stroke('M334 222L267 171M459 223L521 241',SKIN,19)
    end('演员','拉开的红色幕布前，一名演员戴上王冠扮演国王。','戴上道具王冠，走到舞台中央表演。')

    scene('boss', M)
    stroke('M399 129V165H186V204M399 165H609V204M400 165V206',G,8)
    bust(399,61,.75,N,'bob',tie=True)
    for i in range(3):
        bust(185+213*i,211,.73,[R,B,P][i],['crop','curl','bob'][i])
    heart(540,76,.49)
    end('老板','组织图最上方的老板微笑着连向三位员工，旁边有颗心。','往组织图最上面看，是关心员工的老板。')

    scene('businessman', H)
    bust(290,117,1.54,N,'crop',tie=True)
    bag(508,277,D,1.53)
    stroke('M450 220H569',Y,5)
    rect(498,210,21,21,5,Y)
    coin(559,96,.89)
    end('商人','一个身穿正装的男人旁边有皮公文包和金币。','带上公文包出门谈生意。')

    scene('clerk', S)
    bust(254,109,1.13,P,'bob',tie=True)
    stroke('M307 195L413 172',SKIN,24)
    key(426,161,.89,11)
    counter(130,248,533,46)
    deskbell(579,231,.93)
    end('前台职员','旅馆接待台上有一只铃，前台职员正递出一把钥匙。','办好入住，柜台后的人把房间钥匙递给你。')

    scene('librarian', V)
    for y in (127,239):
        for i in range(12):
            rect(139+i*43,y-92,39,90,4,[R,B,G,Y,P][(i+y)%5])
            rect(149+i*43,y-77,19,6,2,W)
        rect(124,y-5,551,17,6,D)
    bust(391,144,1.28,G,'curl',skin=TAN)
    book(426,219,157,Y)
    book(433,186,131,P)
    stroke('M455 230L467 256 509 251',TAN,19)
    end('图书管理员','图书管理员站在满墙书架前，把两本书拿了出来。','书架上那么多书，他能帮你找对那一本。')

    scene('inventor',M)
    bust(248,163,1.12,B,'elder')
    dot(247,57,36,Y)
    stroke('M231 102H263',N,14)
    rays(305,65,.69)
    rect(398,116,239,139,23,G)
    for x,r in ((470,42),(571,31)):
        for i in range(8):
            at(x,186,r/42,i*45)
            rect(-8,-51,16,24,3,W)
            close()
        dot(x,186,r,W)
        dot(x,186,r*.45,G)
    rect(455,71,126,45,22,R)
    for x in (446,586):dot(x,259,29,N)
    end('发明家','发明家头上亮起灯泡，旁边是装有齿轮的新机器。','把脑中的新点子变成能用的机器。')

    scene('captain', M)
    for x in (188,611):
        bust(x,143,1.03,B,'bob')
    bust(394,119,1.44,B,'curl','laugh',TAN)
    rect(438,212,49,25,7,Y)
    star(463,225,11,R)
    arrow(541,90,88,122)
    soccer(337,255,1.08)
    end('队长','三名球员穿同色球衣，箭头指向中间球员的金色队长袖标。','同队球员里，谁戴着队长袖标？')

    scene('poet', S)
    bust(254,131,1.33,G,'crop')
    page(474,177,1.23)
    path('M498 239Q539 52 661 45Q654 181 498 239Z',P)
    stroke('M492 245L616 101',N,6)
    flower(390,215,.47,R)
    end('诗人','诗人的面前有一朵花、一支羽毛笔和一张写着短句的纸。','一朵花也能让他写出几行诗。')

    for w,hair,col,zh in [('emperor','crop',R,'皇帝'),('empress','bob',P,'女皇')]:
        scene(w,H)
        for x in (174,616):
            rect(x,94,40,194,5,W)
            rect(x-21,64,83,39,8,Y)
            rect(x-19,264,80,26,6,Y)
        rect(261,90,278,199,35,D)
        bust(398,144,1.32,col,hair)
        crown(398,100,.97)
        path('M333 213L399 254 462 213 456 242 399 279 343 239Z',Y)
        dot(399,258,14,G)
        if hair=='crop':
            path('M366 168Q398 179 430 168L399 210Z',D)
        else:
            for x in (338,458):
                dot(x,166,11,Y)
                flower(x,104,.27,PINK)
        end(zh,f'{zh}戴着金色皇冠，身穿华服坐在宫殿的宝座上。','头戴皇冠，坐在帝国最高的宝座上。')

    scene('principal', H)
    bust(399,76,.98,N,'elder',tie=True)
    counter(299,156,202,101)
    mic(471,119,.62,18)
    for i in range(7):heads(174+i*75,287,.84,G if i%2==0 else B)
    end('校长','头发花白的校长在讲台前，下面是整排学生。','全校集合，校长在台上发言。')

    scene('operator', V)
    path('M138 270L291 37H641V62H320L184 290Z',Y)
    stroke('M619 63V173C655 223 565 237 589 181',N,10)
    rect(248,88,216,170,7,Y)
    rect(262,99,187,143,3,S)
    bust(362,151,.77,G,'crop')
    stroke('M287 236L310 197',N,9)
    dot(311,197,10,R)
    rect(137,250,358,45,17,N)
    arrow(493,146,78,180)
    end('操作员','起重机有长臂和吊钩，箭头指向驾驶室里控制机器的人。','手握操纵杆，机器听他指挥。')

    scene('novelist', M)
    bust(256,126,1.35,P,'bob')
    for i in range(4):
        book(381+i%2*11,251-34*i,212,[N,G,Y,B][i])
    page(525,101,.75,11)
    ring(605,133,53,N)
    stroke('M642 171L688 218',N,21)
    end('小说家','小说家面前堆着书和稿纸，放大镜提示她创作推理故事。','把推理故事写成一本又一本小说。')

    scene('chemist',V)
    bust(270,118,1.51,W,'bob')
    for x in (242,298):ring(x,119,26,N)
    stroke('M214 115H201M325 115H337',N,7)
    path('M515 57H581V138L665 279H427L515 138Z',W)
    path('M488 198Q543 184 607 198L648 265H445Z',G)
    for x,y,r in [(534,215,9),(550,176,13),(544,124,6),(553,74,8),(544,36,12)]:
        dot(x,y,r,B if y<202 else W)
    end('化学家','戴着护目镜、穿白大褂的化学家旁，有一瓶冒泡的溶液。','在实验室里观察化学反应。')

    scene('salesman',S)
    bust(248,119,1.4,N,'crop',tie=True)
    stroke('M323 224L376 184',SKIN,21)
    for i in range(3):car(510+i*39,108+90*i,.59,[R,G,Y][i])
    end('男销售员','一名男子正向顾客介绍三辆不同颜色的小汽车。','他正介绍车的特点，希望你买下其中一辆。')

    scene('saleswoman', V)
    bust(234,126,1.34,N,'bob',tie=True)
    stroke('M299 217L376 156',SKIN,22)
    for j,col in enumerate((R,G)):
        y=40+130*j
        rect(403,y,235,97,21,col)
        rect(431,y+14,179,53,11,W)
        rect(386,y+56,267,55,14,col)
        stroke(f'M402 {y+110}v11M637 {y+110}v11',N,10)
    end('女销售员','一位女售货员正在向顾客展示红色和绿色的沙发。','要买沙发，听听她的介绍。')

    scene('receptionist',M)
    bust(388,116,1.18,B,'curl',skin=TAN,tie=True)
    counter(140,225,518,67)
    deskbell(238,206,.92)
    page(565,198,.75,9)
    end('接待员','接待员站在前台，桌上放着接待铃和登记表。','一到前台，先找接待员登记。')

    scene('chairwoman', S)
    bust(391,87,1.05,N,'bob','talk')
    clock(557,84,.52,9)
    for x in (176,615):
        bust(x,172,.91,G,'crop')
    oval(394,233,245,65,D)
    mic(422,154,.87,16)
    end('女主席','九点的钟面旁，女主席坐在会议桌正中宣布开会。','九点整，由她主持会议。')

    scene('customer', H)
    shop(258,258,.97,R)
    bust(569,134,1.30,G,'crop')
    bag(459,277,B,1.14)
    arrow(689,41,71,128)
    end('顾客','商店门外，一位顾客提着购物袋，箭头指向他。','走进店里买东西的人。')

    scene('interview',V)
    bust(218,127,1.08,N,'bob',tie=True)
    bust(580,137,1.1,G,'crop','worried')
    page(395,169,.75)
    counter(149,233,493,57)
    speech(393,67,.78)
    end('面试','桌子两边坐着面试官和紧张的应聘者，中间有一张简历。','带着简历坐下，回答面试官的问题。')

    scene('meeting', M)
    for x,c,h in [(198,R,'crop'),(329,G,'bob'),(466,N,'curl'),(607,P,'elder')]:
        bust(x,109+abs(400-x)*.21,.97,c,h,'talk' if x==329 else 'smile')
    oval(400,240,262,57,D)
    for i in range(3):
        page(268+130*i,235,.42,14*i-12)
    speech(405,54,.64,G)
    end('会议','四个人围坐在会议桌前，桌上备有文件，其中一人正在发言。','大家围坐一桌，共同商量事情。')

    scene('speech',S)
    bust(392,99,1.29,P,'bob','talk')
    counter(237,205,314,90)
    mic(482,123,1.00,15)
    for i in range(3):
        stroke(f'M{540+i*35} {92-i*13}q{29+i*8} {31+i*11} 0 {66+i*18}',N,9)
    end('演讲','一位女士站在讲台前对着麦克风说话，声波向外传开。','站到台前，把想说的话讲给大家听。')

    scene('lecture', H)
    rect(144,32,386,226,12,D)
    rect(156,44,362,202,3,G)
    germ(307,146,.88,L)
    bust(598,131,1.21,B,'crop','talk')
    stroke('M560 224L396 150',N,8)
    end('讲座，讲课','讲师用教鞭指着黑板上的生物示意图。','听老师在讲台上讲解一个主题。')


def note(x,y,s=1,color=N):
    at(x,y,s)
    stroke('M0 0V-63L64 -75V-11',color,10)
    oval(-13,0,19,14,color)
    oval(51,-11,19,14,color)
    close()


def magnifier(x,y,s=1):
    at(x,y,s)
    ring(0,0,65,N)
    stroke('M42 46L111 114',N,25)
    close()


def medal(x,y,s=1):
    at(x,y,s)
    path('M-18 9L-80 -115H-29L16 0Z',B)
    path('M-18 9L30 -115H79L19 9Z',R)
    dot(0,24,56,Y)
    ring(0,24,45,'#E18922')
    star(0,22,28,W)
    close()


def classroom():
    scene('player', M)
    bust(363,117,1.51,B,'curl',skin=TAN)
    for i in range(3):rect(283+28*i,208,14,69,6,W)
    soccer(499,211,1.63)
    star(527,71,37,Y)
    end('球员','一名穿条纹球衣的球员身边有一只大足球和金星。','穿上队服，带球上场。')

    scene('training',M)
    for i in range(4):
        x=160+i*150
        path(f'M{x} 285l27 -67 27 67Z',R)
        stroke(f'M{x+18} 251h21',W,10)
    run(350,220,1.01,B)
    soccer(468,228,.79)
    stroke('M162 142H232M180 170H208',B,9)
    end('训练','一名球员带球跑过一排红色训练标志筒。','绕过一个又一个标志筒，反复练习带球。')

    scene('competition', V)
    for x,col,y in [(228,B,143),(396,R,85),(562,G,165)]:
        bust(x,y,.94,col,'bob','talk')
        mic(x+47,y+16,.56,11)
        rect(x-79,y+106,157,190-y,4,col)
    gold_cup(380,271,.39)
    end('比赛','三名歌手站在高低不同的台子上，中间最高的台子上有奖杯。','同场比一比，谁能站上第一名的位置？')

    scene('victory', H)
    burst(187,117,.73,R)
    burst(611,94,.65,P)
    gold_cup(400,198,.92)
    for i in range(5):
        x=216+i*91
        y=244+(-1)**i*9
        stroke(f'M{x-26} {y+13}l-17 -53M{x+26} {y+13}l20 -53',SKIN,11)
        bust(x,y,.44,G,'crop','laugh')
    end('胜利','球员们围在高举的奖杯下欢呼，空中绽开烟花。','赢下比赛，大家一起庆祝胜利。')

    scene('army',S)
    for j in range(2):
        for i in range(5):
            x=157+111*i+j*44
            y=88+j*114
            bust(x,y,.67,'#426F51','crop')
            path(f'M{x-39} {y-9}a39 39 0 0 1 78 0Z',K)
            stroke(f'M{x-42} {y-10}h84','#385C40',8)
            star(x,y-30,9,Y)
    end('军队','一队戴着相同军盔、穿着绿色制服的士兵列队站立。','一个人是士兵，许多士兵列队组成军队。')

    scene('enemy', A)
    cat(226,154,1.54)
    pup(569,159,.93,'')
    bolt(390,152,1.12,R)
    end('敌人，天敌','一只猫和一只狗分站两侧，中间隔着锯齿形闪电。','猫和狗互不相让，像一对天敌。')

    scene('search', M)
    for x,y in ((185,103),(170,221),(546,112)):key(x,y,.65,7)
    dot(378,134,96,W)
    key(347,144,.69,-23)
    magnifier(378,134,1.49)
    end('寻找','几把钥匙散在四周，放大镜聚焦其中一把。','要找哪一把？仔细看，别漏掉。')

    scene('rugby',S)
    at(338,164,1,-18)
    oval(0,0,163,81,D)
    stroke('M-90 -63V63M90 -63V63',W,16)
    stroke('M-62 0H62',W,8)
    for x in range(-50,56,20):stroke(f'M{x} -16v32',W,7)
    close()
    stroke('M553 62V275M671 62V275M553 163H671',N,13)
    end('橄榄球','一只两头尖的棕色橄榄球旁有高高的球门。','球是椭圆形，形状像颗大橄榄。')

    scene('award', V)
    medal(412,176,1.36)
    mic(204,138,1.31,18)
    note(608,190,1.01,P)
    star(505,237,28,W)
    end('奖项，奖章','麦克风与音符中间悬挂着一枚大金牌。','唱得出色，这枚金牌就是给歌手的奖励。')

    scene('courage',H)
    bust(368,122,1.25,B,'bob','worried')
    heart(371,220,.60,R)
    mic(476,142,1.11,4)
    for i in range(7):heads(169+i*77,299,.75,N)
    rays(462,91,.73,R)
    end('勇气','面对同学和麦克风，她虽然紧张，胸前的心却闪着光。','即使有点怕，还是站到了全班面前。')

    scene('hero',S)
    bust(385,145,1.31,R,'crop')
    path('M296 124Q295 33 384 33Q477 33 479 124Z',Y)
    rect(280,115,218,17,8,'#E69E19')
    star(385,80,31,W)
    for x in (235,539):
        bust(x,193,.81,G,'braid','laugh')
        heart(x,93,.47,R)
    end('英雄','戴消防头盔的救援者站在获救的孩子中间，两旁浮着红心。','救下大家的人，就是大家心里的英雄。')

    scene('performance',V)
    curtains()
    for x in (281,400,519):
        bust(x,148,.88,B,'bob','talk')
        book(x-61,207,120,N)
    note(349,109,.55,G)
    note(472,100,.51,P)
    stroke('M156 263H646',N,17)
    end('表演','红色幕布拉开，台上三个人捧着歌本放声唱歌。','合唱团走上舞台，精彩演出开始了。')

    scene('drama',H)
    curtains()
    for x,sign,col in ((323,1,B),(481,-1,G)):
        at(x,167,1,sign*12)
        path('M-72 -78Q0 -52 72 -78V1Q65 86 0 104Q-65 86 -72 0Z',col)
        for dx in (-31,31):oval(dx,-12,20,11,W)
        stroke(f'M-32 {40-15*sign}Q0 {40+28*sign} 32 {40-15*sign}',W,11)
        close()
    end('戏剧','幕布前一张面具在笑，另一张面具在哭。','喜剧和悲剧，都能在舞台上演出来。')

    scene('cartoon',V)
    rect(183,42,446,224,16,N)
    rect(203,61,405,182,9,S)
    stroke('M351 283H461',N,16)
    cat(337,158,1.22)
    speech(478,123,.82,W,1,False)
    heart(477,124,.35,R)
    end('动画片','电视屏幕里一只卡通小猫说着带爱心的话。','打开电视，画出来的小猫也会说话。')

    scene('trick',V)
    for i in range(3):
        at(372,244,1,(i-1)*29)
        rect(-61,-193,121,189,11,W)
        heart(0,-109,.51,R if i!=1 else N)
        close()
    stroke('M505 248L664 102',N,23)
    stroke('M625 137L656 109',W,23)
    star(606,61,32,Y)
    star(172,112,28,Y)
    end('戏法','魔术棒一挥，三张扑克牌在星光中展开。','注意看魔术师的牌，戏法就藏在里面。')

    c=scene('exam',S)
    page(346,163,1.53)
    for i in range(3):dot(268,103+42*i,10,B)
    clock(581,98,.65,9)
    c.pencil((452,266),(592,172),w=29,reg=True)
    end('考试','一张有题目的白色试卷旁放着铅笔和计时钟。','钟开始走，拿起笔在试卷上作答。')

    scene('grade', H)
    page(393,155,1.42)
    for y in (93,144,195):check(481,y,.47,R)
    for x in (306,398,485):star(x,250,27,Y)
    end('成绩','批改后的试卷上有三个红勾和三颗金星。','满纸的勾和星星，看来这次考得很好。')

    scene('silence', M)
    face(353,146,2.26,'crop','smile')
    rect(336,174,34,120,17,'#FFDAAE')
    for i in range(3):
        stroke(f'M{505+i*28} {125-17*i}q{31+12*i} {36+15*i} 0 {75+34*i}',N,11)
    stroke('M493 240L630 66',R,17)
    end('安静','手指竖在嘴前，旁边的声波被红线划去。','嘘，教室里一下子没了声音。')

    scene('collection',V)
    rect(158,33,488,253,18,N)
    for i in range(8):
        coin(226+117*(i%4),100+115*(i//4),.68,['penny','yen','euro','dollar'][i%4])
    end('收藏品','八枚不同图案的硬币整齐放在深色收藏盒里。','一枚枚收集起来，装满一整盒。')

    scene('knowledge', H)
    for i,col in enumerate((G,B,P)):
        book(222+i%2*14,252-i*35,315,col)
    dot(383,88,66,Y)
    stroke('M359 151V171H402V151',N,16)
    stroke('M358 83L383 130 412 83',W,9)
    for sign in (-1,1):
        stroke(f'M{389+113*sign} 88l{39*sign} -18M{389+105*sign} 128l{46*sign} 23',Y,13)
    end('知识','一摞书上方亮起一只灯泡，光芒向两旁散开。','读书让脑子里的灯泡亮起来。')

    scene('term',H)
    for i in range(3):calendar(121+i*189,75,.47,[0] if not i else [])
    stroke('M129 213V236H657V213',G,11)
    bag(395,269,R,.73)
    end('学期','连续三页月历下面有一条连线，中央放着书包。','从开学到放假，这段上课的时间是一学期。')

    scene('rule',S)
    rect(157,34,486,252,13,W)
    rect(263,22,276,40,11,N)
    check(245,129,.81,G)
    cross(245,219,.76)
    for i in range(2):
        rect(321,116+i*90,259,24,9,[G,R][i])
    end('规则','一张告示上分成两行，绿勾表示允许，红叉表示禁止。','哪些能做，哪些不能做，先看规定。')

    scene('instruction',V)
    page(258,156,1.44)
    for i in range(3):
        dot(409,90+73*i,21,[R,B,G][i])
        arrow(445,90+73*i,83)
    check(611,168,1.65)
    end('说明，指示','纸上的三个步骤分别由箭头引向完成的绿勾。','照着说明，一步一步完成。')

    scene('secret',A)
    face(244,162,1.65,'bob','talk')
    face(569,162,1.65,'crop','smile')
    for i in range(5):dot(308+i*42,179,7,N)
    stroke('M381 98V75A26 26 0 0 1 433 75V98',N,10)
    rect(366,92,83,63,9,Y)
    dot(408,117,10,N)
    stroke('M408 117V134',N,7)
    end('秘密','一个人向另一人说悄悄话，话语上方有一把小锁。','这句话要锁在心里，不能传出去。')

    scene('habit', M)
    calendar(142,49,.88,range(21),G)
    rect(543,117,33,148,14,B)
    rect(530,58,59,84,17,B)
    for i in range(6):
        stroke(f'M580 {64+i*13}h57',W,11)
    check(280,178,1.51,W)
    end('习惯','一连三周的日历被标亮，旁边有一把牙刷。','每天都做同一件事，久了就成了习惯。')


def thought(x,y,s=1,col=W):
    at(x,y,s)
    dot(-74,68,12,col)
    dot(-98,92,8,col)
    for dx,dy,r in ((-64,5,47),(-17,-13,63),(47,-2,50)):
        dot(dx,dy,r,col)
    close()


def tear(x,y,s=1):
    at(x,y,s)
    path('M0 0C-2 12 -24 20 -17 37A19 19 0 0 0 17 37C28 20 6 12 0 0',B)
    close()


def feelings():
    scene('voice', S)
    face(256,149,1.97,'bob','talk')
    for i in range(4):
        x=389+i*48
        stroke(f'M{x} {159-i*25}q{21+8*i} {33+20*i} 0 {65+40*i}',[G,G,B,B][i],13)
    end('嗓音','一张说话的脸旁，柔和的弧线从嘴边渐渐向外扩散。','闭上眼睛听她说话，听见的是她的嗓音。')

    scene('sound', V)
    path('M541 251V185Q504 159 510 110C522 25 659 42 651 128Q646 175 616 189L595 242Q582 266 541 251Z',SKIN)
    stroke('M541 127Q541 65 599 88Q647 110 593 148Q558 160 576 203',D,12)
    for i,h in enumerate([44,83,157,87,32,119,197,91,44]):
        x=145+i*36
        stroke(f'M{x} {146-h/2}v{h}',P if i%2==0 else B,16)
    arrow(200,268,245,0,N)
    end('声音','一排高低起伏的声波传向一只耳朵。','外面的声音一响，耳朵就听见了。')

    scene('conversation',M)
    bust(236,172,1.07,G,'curl','talk',TAN)
    bust(574,171,1.05,B,'bob','talk')
    speech(319,80,1.1,W,1,False)
    sun(316,77,.45)
    speech(493,98,1.03,B,-1,False)
    for y in (87,106):stroke(f'M445 {y}q12 15 24 0t24 0t24 0t24 0',W,5)
    end('交谈','两个人相对而坐，一边说起阳光，另一边说起海浪。','从阳光聊到海滩，你来我往聊了好久。')

    scene('dialog', V)
    for i in range(3):
        col=[B,G,B][i]
        x=[216,578,216][i]
        y=67+92*i
        face(x,y,.76,'crop' if i!=1 else 'bob','talk')
        rect(285,y-33,229,66,27,col)
        path(f'M{291 if i!=1 else 499} {y-9}l{-23 if i!=1 else 27} 9 23 13Z',col)
        for j in range(3):dot(351+j*43,y,8,W)
    end('对话','两个角色的头像与对话气泡交替出现，蓝色一句、绿色一句。','照着气泡轮流读，你一句、我一句。')

    scene('luck',M)
    stroke('M400 144Q390 246 460 277',G,17)
    for i in range(4):
        at(400,151,.81,45+90*i)
        heart(0,-74,1,G if i%2 else '#52AD4D')
        close()
    dot(400,151,13,Y)
    for x,y in ((202,81),(625,210),(246,271)):star(x,y,31,Y)
    end('好运','四片心形叶子连成一棵幸运草，周围闪着金色星星。','送你一棵四叶草，祝你考试好运。')

    scene('taste',H)
    face(242,136,1.69,'bob','laugh')
    oval(291,155,21,8,PINK)
    path('M392 165H674Q639 278 533 278T392 165Z',B)
    oval(533,166,141,35,W)
    oval(533,166,124,24,Y)
    for x,y in [(471,162),(528,171),(592,153)]:oval(x,y,17,8,G)
    stroke('M725 53L583 167',N,13)
    star(441,76,32,R)
    heart(341,61,.38)
    end('尝起来','一碗热汤旁，有人尝过后笑着舔舔嘴角。','舌头尝过，才知道这碗汤有多美味。')

    scene('feeling',S)
    bust(274,148,1.13,B,'bob','worried')
    thought(511,124,1.18)
    for x,y,r in [(471,98,18),(500,87,29),(531,101,19)]:
        dot(x,y,r,N)
    for x in (471,501,531):stroke(f'M{x} 131l-8 16',B,6)
    end('预感','她抬眼想着一团正在下雨的乌云。','天还没下雨，心里却预感快要下了。')

    scene('surprise', V)
    face(288,142,1.95,'bob','shock')
    rays(399,118,.97)
    rect(464,164,169,124,7,R)
    rect(534,164,28,125,4,Y)
    at(557,77,1,-14)
    rect(-91,-15,182,37,7,R)
    rect(-13,-15,26,37,4,Y)
    close()
    star(527,126,23,Y)
    star(633,111,29,Y)
    end('惊喜','礼物盒的盖子弹开，星星飞出，她惊讶地睁大了眼。','没想到会收到礼物，惊得小嘴都圆了。')

    scene('mood',H)
    for x,mood in [(195,'sad'),(400,'laugh'),(614,'smile')]:
        face(x,165,2.13 if x==400 else 1.29,'bob',mood)
    star(274,66,28,Y)
    star(544,76,37,Y)
    end('心情','同一张脸出现三种神态，中间开怀大笑的表情最醒目。','看看脸上的笑容，今天心情真好。')

    scene('mind', S)
    face(394,204,1.51,'bob','smile')
    for x,y,r in [(337,100,42),(392,81,52),(450,97,45),(426,129,41),(352,135,33)]:
        dot(x,y,r,PINK)
    stroke('M397 53V116L424 137M350 88L376 104M438 95L418 112',W,9)
    rays(536,128,1.20,Y)
    end('头脑','笑脸上方的大脑轮廓里有几道弯曲的线，旁边亮起光芒。','脑筋转得快，想到好办法。')

    scene('doubt',V)
    bust(241,153,1.21,P,'crop','worried')
    clock(554,156,.95,9,5)
    for x in range(332,417,36):stroke(f'M{x} 66l-18 52',B,9)
    stroke('M347 173C346 114 453 136 394 190L379 206V223',R,15)
    dot(379,255,11,R)
    end('怀疑','一个人皱眉看着钟，雨线下面有个红色问号。','雨这么大，他真能按时到吗？')

    scene('trouble', M)
    bust(270,151,1.16,R,'curl','hurt',TAN)
    page(506,164,1.30)
    stroke('M389 174Q499 104 495 187T528 141Q531 53 458 139T575 226',R,10)
    cross(626,237,.81,R)
    end('困难','一个学生皱紧眉，面前的作业纸上画着一团乱线和叉号。','这道题绕来绕去，遇到麻烦了。')

    scene('spy', V)
    bust(389,124,1.49,N,'crop')
    rect(306,44,166,82,24,HAIR)
    rect(242,94,290,25,12,N)
    for x in (354,427):
        dot(x,136,33,N)
        stroke(f'M{x-9} 128l6 -8',W,7)
    stroke('M381 127H400',N,10)
    path('M279 166L389 215 495 165 473 270H308Z',N)
    page(548,247,.58,-12,F)
    end('间谍','一名戴深色眼镜的人压低帽檐，手中有一张文件。','藏起身份，秘密收集情报。')

    scene('confidence',S)
    bust(370,115,1.41,G,'bob','smile')
    stroke('M430 236L514 174',SKIN,23)
    mic(247,145,1.31,-10)
    star(551,117,35,Y)
    rays(541,93,.95)
    end('自信','她站在麦克风前微笑，抬起手从容地发言。','抬头微笑，相信自己能讲好。')

    scene('humor', H)
    bust(219,145,1.17,B,'crop','talk')
    speech(391,80,1.17,W,1,False)
    cat(391,80,.53)
    bust(558,153,1.10,G,'braid','laugh')
    rays(635,129,.71)
    end('幽默感','爸爸讲着小猫的故事，旁边的孩子被逗得哈哈大笑。','同一件事，他一讲出来就特别有趣。')

    scene('sorrow', V)
    face(249,154,1.82,'bob','sad')
    for x in (209,288):tear(x,186,.96)
    house(566,194,.84,P)
    bag(526,237,G,.88)
    arrow(558,269,115,0,N)
    end('悲伤','一边是房子、行李和离开的箭头，另一边是朋友流泪的脸。','老朋友搬走，心里难过得直掉泪。')

    scene('kindness',H)
    bed(281,260,1.04)
    bust(535,137,1.06,P,'bob')
    stroke('M491 211L414 186',SKIN,22)
    heart(393,92,.84,R)
    end('关心，善意','一个人照顾病床上的朋友，两人之间有颗红心。','生病时有人来照顾，心里暖暖的。')

    scene('delight',S)
    for x,y in ((164,102),(299,61),(451,95),(591,49),(662,157),(421,219),(147,237)):
        star(x,y,19,W)
    for x,y,c in ((283,292,R),(520,268,G)):
        walker(x,y,1.04,'M-17 -105L-83 -180M16 -105L82 -180',col=c)
        face(x,y-159,.65,'crop','laugh')
    end('喜悦','雪花落下，两个孩子笑着举起双手跳了起来。','下雪啦，开心得跳起来！')

    scene('panic', V)
    train(351,194,.82)
    clock(515,97,.64,10)
    face(244,149,1.49,'crop','shock')
    tear(159,131,.74)
    rays(336,122,.88)
    end('恐慌','火车和时钟旁，一个人睁大眼睛，急出汗来。','以为要赶不上车，心里一下子慌了。')

    scene('attention',H)
    bust(521,143,1.23,P,'crop','talk')
    speech(391,70,.99,W,-1)
    for x in (170,245,320):
        heads(x,278,1.00,G)
        arrow(x,177,63,-42,N)
    end('注意力','三位听众面朝老师，三个箭头一致朝向老师的发言。','耳朵听、眼睛看，把注意力集中在老师身上。')

    scene('strength',M)
    walker(399,285,.88,'M-18 -112L-87 -184M18 -112L91 -184',col=R)
    rect(277,24,243,100,7,D)
    rect(301,39,194,67,4,'#D1905C')
    stroke('M321 39L465 106M456 39L327 106',D,10)
    arrow(191,206,123,-90)
    arrow(595,206,123,-90)
    end('力气','一个人双手举起大木箱，两侧的箭头指向上方。','把这么重的箱子举过头顶，真有力气。')

    scene('balance',S)
    for x in (299,523):
        ring(x,238,58,N)
        dot(x,238,10,B)
    stroke('M299 238L376 163 427 238H299M376 163H491L523 238M427 238L491 163',G,13)
    stroke('M351 159H387M489 163V135H525',N,12)
    face(278,91,.84,'crop','shock')
    stroke('M302 128L374 166',R,32)
    stroke('M322 129L260 158 195 114M337 131L388 84 431 103',SKIN,14)
    stroke('M368 176L412 217',N,14)
    rays(202,82,.75)
    end('平衡','自行车上的人身子歪向一边，双臂张开努力稳住。','身子一歪，自行车就失去平衡了。')

    scene('pace',M)
    for i in range(5):
        x=152+i*120
        y=110+i%2*72
        oval(x,y,33,21,B)
        oval(x-48,y,15,17,B)
    for i in range(4):arrow(165+120*i,260,88,0,G,True)
    end('步伐','左右交错的脚印等距排列，双箭头标出相同的步距。','每一步都走得一样稳。')

    scene('relay', H)
    for i in range(2):stroke(f'M129 {241+i*44}H684',W,18)
    walker(252,251,1.14,'M-64 -79L-50 -112L-18 -109M18 -109L97 -115',RUN_LEGS,R)
    walker(527,239,1.10,'M-86 -126L-18 -109M18 -109L51 -84L71 -118',RUN_LEGS,B)
    stroke('M354 121L443 94',G,16)
    rays(389,86,.76)
    end('接力赛','两名跑步的运动员正在把绿色接力棒交到对方手里。','跑完自己这一段，把棒交给下一位。')

    scene('olympics', V)
    # The Olympic flame, a stadium and medals cue the event without an official emblem.
    oval(420,222,267,63,B)
    oval(420,225,245,39,S)
    medal(251,144,.83)
    medal(599,144,.83)
    path('M389 176Q333 114 398 55Q385 112 438 77Q480 49 455 24Q548 124 434 173Z',R)
    path('M384 176Q372 130 435 101Q412 162 472 132L433 186Z',Y)
    path('M365 211H469L434 294H405Z',N)
    path('M382 207Q322 176 377 146Q370 179 415 148Q466 122 463 153Q522 209 439 218Z',R)
    path('M393 208Q379 185 432 169Q476 198 425 212Z',Y)
    end('奥运会','一支圣火火炬在运动场中央燃烧，左右悬挂金色奖牌。','圣火点燃，世界各地的运动员相聚。')


def draw():
    home()
    health()
    work()
    classroom()
    feelings()
