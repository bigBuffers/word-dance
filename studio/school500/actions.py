"""Verbs in context, using gesture, physical clues and before/after sequences."""
from common import end, oval, rect, path, group, close
from basic500.ideas import (
    N, R, G, Y, B, L, W, D, P, S, M, H, V, A, F,
    at, dot, stroke, scene, arrow, heads, tree, house, sun, moon, pin, heart,
    check, cross, cat, clock, calendar, flag, burst, coin, bolt, book,
)
from basic500.living import head, toast, egg, flower, star, leaf, bird, pup, drop
from basic500.objects import photo, shoe, screen, bow
from basic500.places import walker, run, face, car, bag, plane, gold_cup

SK = '#FFC388'
T = '#9D542F'
PINK = '#F16694'
STEEL = '#8299B4'
ICE = '#E7FAFE'


def shine(x, y, s=1, col=R):
    at(x, y, s)
    stroke('M-30 -37L-48 -58M0 -50V-77M30 -37L48 -58', col, 11)
    close()


def page(x, y, s=1, a=0):
    at(x, y, s, a)
    rect(-91, -125, 182, 250, 9, W)
    for i in range(5):
        stroke(f'M-59 {-88+i*37}h{81 if i==4 else 118}', STEEL, 11)
    close()


def envelope(x, y, s=1, col=W):
    at(x, y, s)
    rect(-124, -81, 248, 162, 11, col)
    stroke('M-108 -64L0 17 108 -64', N, 9)
    heart(0, 19, .4)
    close()


def library(x, y, s=1):
    at(x, y, s)
    rect(-134, -171, 268, 181, 6, D)
    for j in range(2):
        rect(-124, -161+j*85, 248, 74, 1, T)
        for i, c in enumerate((R, Y, G, S, P, L, W, R)):
            if j==0 and i in (3, 4):
                continue
            rect(-121+i*30, -155+j*85+i%3*3, 28, 66-i%3*3, 3, c)
    close()


def package(x, y, s=1, gift=False):
    at(x, y, s)
    rect(-103, -77, 206, 154, 7, R if gift else '#DC8642')
    rect(-112, -80, 224, 41, 6, PINK if gift else '#F9AC59')
    rect(-15, -80, 30, 157 if gift else 82, 2, Y if gift else F)
    if gift:
        bow(0, -82, Y, .54)
    close()


def fist(x, y, s=1, a=0):
    at(x, y, s, a)
    rect(-75, -49, 123, 102, 24, SK)
    rect(-108, -48, 46, 99, 6, B)
    for j in range(4):
        rect(2, -55+j*28, 80-5*j, 25, 12, SK)
        stroke(f'M10 {-29+j*28}h{63-6*j}', T, 3)
    stroke('M-29 -31L36 -44 11 -2', T, 28)
    stroke('M-31 -35L34 -48 10 -7', SK, 28)
    close()


def card(x, y, s, col):
    at(x, y, s)
    rect(-58, -76, 116, 152, 9, W)
    if col==R:
        heart(0, 0, .46, col)
    else:
        path('M0 -47L37 0 0 47 -37 0Z', col)
    close()


def prop(x, y, s=1, flip=False):
    at(x, y, s)
    if flip:
        group('scale(-1 1)')
    stroke('M-115 69L-28 69 90 30Q118 15 87 8L18 23', SK, 34)
    stroke('M-101 59L-62 27H-1', SK, 33)
    rect(-150, 32, 50, 65, 5, B)
    if flip:
        close()
    close()


def jar(x, y, s=1, col=R):
    at(x, y, s)
    rect(-88, -85, 176, 194, 30, W)
    rect(-76, -60, 152, 156, 21, col)
    rect(-73, -114, 146, 42, 9, G)
    stroke('M-57 -35V17', ICE, 10)
    close()


def phone(x, y, s=1, col=ICE, a=0):
    at(x, y, s, a)
    rect(-72, -123, 144, 246, 20, N)
    rect(-60, -104, 120, 190, 9, col)
    dot(0, 104, 10, W)
    close()


def objects():
    scene('provide')
    oval(407, 170, 227, 76, B)
    oval(407, 160, 216, 64, W)
    toast(329, 130, .59)
    egg(475, 145, .78)
    prop(376, 188, 1.2)
    end('提供', '伸出的手托着餐盘，盘里有吐司和煎蛋。', '酒店把早餐端到你面前，这就是提供。')

    scene('send', M)
    envelope(240, 151, .97)
    arrow(366, 150, 101)
    rect(585, 167, 28, 132, 6, D)
    rect(501, 32, 190, 165, 24, R)
    rect(519, 77, 154, 31, 5, N)
    rect(551, 127, 91, 48, 5, F)
    end('寄出', '爱心信封沿箭头投向路边的红邮筒。', '把贺卡放进邮筒，寄给远方的奶奶。')

    scene('return', H)
    library(539, 268, 1.15)
    book(108, 117, 184, G, -12)
    arrow(292, 105, 77)
    end('归还', '一本绿色的书正沿箭头回到书架的空位。', '借出来的书，放回原来的地方。')

    scene('pick', V)
    for i in range(5):
        card(160+i*120, 104 if i==2 else 220, 1.02, R if i==2 else N)
    for x in (309, 490):
        arrow(x, 131, 79, -90)
    end('挑选', '五张纸牌中，只有红心牌被抽了出来。', '从一排牌里单独挑出一张。')

    scene('accept', M)
    package(315, 166, .93, True)
    prop(364, 204, 1.03, True)
    check(580, 120, 1.55)
    end('接受', '一只手接住了礼物，旁边亮起绿色对勾。', '礼物送到手里，点头收下。')

    c=scene('prepare', H)
    page(268, 162, 1)
    check(282, 236, .55)
    c.pencil((342, 225), (433, 48), w=28, reg=True)
    for i, col in enumerate([G, B, R]):
        book(476, 189+i*32, 159, col)
    clock(551, 103, .63, 8)
    end('准备', '钟下放着课本，旁边是做好的练习和铅笔。', '考试前先做好练习，备齐文具。')

    scene('break', S)
    path('M119 54H292L270 264H141Z', B)
    path('M132 66H279L258 249H153Z', ICE)
    path('M152 127H263L253 241H163Z', '#76D4EB')
    stroke('M162 84L174 201', W, 10)
    arrow(339, 162, 94)
    path('M478 62L543 68L575 128L509 210Z', B)
    path('M664 63L630 236L581 203L609 132L575 75Z', B)
    path('M519 244L563 167L559 226L598 269L528 273Z', B)
    path('M657 266L702 210L700 280Z M437 258L475 219L489 270Z', B)
    stroke('M554 79L542 35M579 59L590 23M616 53L646 30', R, 10)
    end('打碎', '完整的玻璃杯变成了散落的尖角碎片。', '杯子掉到地上，啪的一声碎成好几片。')

    scene('hang', H)
    stroke('M400 28V73Q400 116 442 83', N, 15)
    stroke('M418 87L408 124', G, 10)
    path('M263 243L235 195 307 126 363 112H443L508 126 570 195 536 242 487 197V291H314V197Z', B)
    path('M347 112L400 168 459 112Z', W)
    stroke('M400 168V290', N, 7)
    shine(474, 98, .69)
    end('悬挂', '一件蓝外套的挂环套在弯钩上，衣摆垂下。', '衣服挂住顶端，底下自然垂下来。')

    scene('shake', M)
    at(401, 162, .94, -18)
    rect(-32, -122, 64, 104, 14, W)
    rect(-75, -61, 150, 190, 24, W)
    rect(-36, -122, 72, 32, 6, G)
    path('M-63 109V-33Q-15 33 63 -24V109Z', Y)
    for x,y in [(-31, -18), (22, 47), (-8, -39), (-36, 70)]:
        dot(x, y, 10, Y if y<0 else W)
    close()
    for x in [236, 569]:
        arrow(x, 95, 128, 90, R, True)
    end('摇动', '果汁瓶斜着晃，瓶内液面起伏，瓶外有上下箭头。', '让瓶里的果汁翻上翻下，摇匀再倒。')

    scene('complete')
    for j in range(2):
        for i in range(4):
            card(256+i*96, 92+134*j, .81, [P, B, G, R][i])
    check(660, 162, 1.54)
    end('完整的', '两排各四张卡片，每种图案都成对，旁边打了勾。', '一张也不缺，整套齐了。')

    scene('stick', H)
    pup(242, 166, .88, '')
    at(530, 170, .96, -30)
    stroke('M-150 0H150M69 0L127 -41', D, 30)
    close()
    arrow(482, 38, 94, 90)
    end('木棍', '小狗看着前方的一根棕色木棍，箭头指着木棍。', '狗追的是这根长长的木棍。')

    scene('lift', V)
    oval(398, 280, 155, 17, STEEL, .52)
    package(400, 132, 1.2)
    for x in (184, 614):
        arrow(x, 237, 172, -90)
    end('抬起', '箱子离开了地上的影子，两侧箭头向上。', '箱底和影子分开，箱子被抬起来了。')

    scene('fit', M)
    path('M202 31H303V121L459 168Q512 191 485 228H202Z', SK)
    shoe(345, 203, .98)
    check(625, 145, 1.38)
    end('合脚', '脚穿进一只红鞋，后跟贴齐，旁边打了绿色对勾。', '脚和鞋大小正好，穿着合脚。')

    scene('connect')
    screen(532, 139, 306, 191, W, True)
    stroke('M98 263V190Q98 122 155 122H186', N, 18)
    rect(162, 89, 82, 69, 6, G)
    rect(244, 100, 43, 46, 4, N)
    rect(379, 99, 54, 48, 6, N)
    arrow(296, 121, 71)
    end('连接', '线缆的插头和屏幕旁的接口对齐，箭头指向接口。', '插头推进接口，线和电脑就连上了。')

    scene('knock', H)
    rect(446, 26, 199, 269, 6, D)
    rect(463, 44, 164, 251, 4, '#DD894A')
    dot(595, 193, 14, Y)
    fist(316, 152, 1.36)
    for x,y,a in [(432, 108, -30), (430, 185, 206)]:
        at(x, y, .66, a)
        shine(0, 0)
        close()
    end('敲', '握紧的拳头靠近木门，指节附近有红色震动线。', '指节碰门，咚咚两声。')

    scene('dig', S, H)
    oval(408, 247, 264, 55, Y)
    oval(411, 251, 149, 38, T)
    at(446, 205, .93, 34)
    stroke('M0 -166V0', D, 19)
    stroke('M-29 -198H29Q25 -153 0 -153Q-25 -153 -29 -198Z', G, 12)
    path('M-58 -34H58Q61 22 0 64Q-61 22 -58 -34', B)
    close()
    for x,y,r in [(226, 137, 14), (260, 115, 9), (291, 167, 21)]:
        dot(x, y, r, Y)
    end('挖', '一把铲子插进沙坑，沙粒被扬到旁边。', '铲子一下一下挖，沙地上就有个坑。')

    scene('dial', V)
    dot(401, 162, 141, W)
    dot(401, 162, 116, N)
    dot(401, 162, 93, STEEL)
    stroke('M401 162L462 93', W, 19)
    stroke('M200 164Q217 46 319 32M278 27L321 31 298 67', R, 12)
    end('旋钮', '圆形旋钮上有白色指针，弧形箭头绕着它转。', '捏住圆钮转个角度，调好烤箱温度。')

    scene('roast', A)
    rect(178, 26, 444, 269, 25, N)
    rect(201, 88, 398, 184, 10, H)
    for i in range(3):dot(264+134*i, 56, 17, W)
    oval(400, 232, 173, 29, W)
    oval(389, 187, 97, 55, T)
    stroke('M442 193L516 137', W, 16)
    oval(434, 194, 57, 29, '#D57D29')
    for x in (272, 513, 558):
        dot(x, 224, 19, Y)
    for x in (317, 373, 429):
        stroke(f'M{x} 123l10 -11', R, 6)
    end('烤', '烤箱里的鸡已经变成焦糖色，旁边放着金黄的小土豆。', '关上烤箱门，让热气把鸡烤香。')

    scene('reuse', M)
    jar(238, 163, 1.1)
    heart(238, 183, .58, W)
    arrow(357, 164, 83, 0, G)
    jar(566, 163, 1.1, S)
    for i in range(5):
        dot(523+i%3*42, 237-i//3*46, 18, [R, Y, P, B, G][i])
    end('重复使用', '同样的玻璃罐，原来装果酱，后来装彩色小物件。', '果酱吃完，把罐子留下来再用。')

    scene('fold', H)
    rect(105, 65, 260, 187, 12, G)
    for i in range(6):rect(232, 71+i*30, 6, 23, 2, W)
    stroke('M151 153Q224 48 316 146M280 141L317 148 313 112', W, 10)
    for x,y,c in [(503, 77, B), (494, 64, G)]:
        rect(x, y, 130, 187, 11, c)
    arrow(388, 158, 76)
    end('对折', '毛巾沿白色虚线对折后，宽度只剩原来的一半。', '左边翻过来，压在右边上。')

    scene('replace', S)
    clock(400, 168, 1.04, 8, 40)
    for x,c in [(174, R), (620, G)]:
        rect(x-30, 118, 60, 128, 7, N)
        rect(x-13, 105, 26, 16, 2, N)
        rect(x-22, 125, 44, 112, 5, W)
        rect(x-18, 231-(100 if c==G else 20), 36, 100 if c==G else 20, 3, c)
    arrow(312, 77, 114, 180)
    arrow(624, 77, 123, 180, G)
    end('更换', '左边红色空电池移出，右边绿色满电池移入钟表。', '旧的拿走，用新的顶上。')

    scene('contain', M)
    photo(303, 111, .95)
    photo(459, 130, 1.09)
    rect(216, 165, 369, 130, 11, D)
    rect(196, 143, 410, 45, 7, '#D99147')
    rect(343, 215, 115, 45, 5, W)
    end('装有', '敞开的棕色纸盒上方露出两张照片。', '朝盒子里看，它装着老照片。')

    scene('drag', V)
    stroke('M100 290H290V238H411V189H532V134H696', N, 15)
    bag(302, 224, R, 1.3)
    stroke('M345 135L462 61', D, 15)
    arrow(165, 150, 105, -31)
    end('拖', '行李箱卡在台阶边，拉杆斜着伸向高一级的台阶。', '箱底跟着楼梯蹭过去，一步步往上拖。')

    scene('grasp', M)
    for i in range(4):
        stroke(f'M106 {146+8*i}H688', T if i%2==0 else Y, 10)
    for x in (291, 457):fist(x, 152, 1.04, -90)
    arrow(220, 264, 149, 180)
    end('抓紧', '两只手紧握横着的绳子，一起向左拉。', '手指扣住绳子，抓紧了才好用力。')

    scene('shave')
    head(373, 162, 1, 'open', 'smile')
    stroke('M264 191Q338 344 460 227', W, 34)
    for x in (303, 321, 343, 364):dot(x, 257-(334-x)//3, 6, D)
    at(466, 214, .82, -32)
    rect(-12, 2, 24, 93, 9, G)
    rect(-54, -19, 108, 33, 7, N)
    close()
    end('刮胡子', '脸颊和下巴涂上了泡沫，剃须刀贴在一边。', '刀片轻轻划过，泡沫和胡茬一起去掉。')


def cloud(x, y, s=1, wet=False):
    at(x, y, s)
    col = N if wet else W
    for dx, dy, r in [(-76, 6, 42), (-21, -13, 59), (45, -4, 49), (89, 16, 32)]:
        dot(dx, dy, r, col)
    rect(-73, 6, 160, 42, 13, col)
    if wet:
        for i in range(6):
            stroke(f'M{-80+i*36} 67l-22 43', B, 11)
    close()


def lake(y):
    rect(85, y, 630, 300-y, 17, B)
    for x in (128, 222, 514, 610):
        stroke(f'M{x} {y+24}q19 8 30 0t30 0', W, 6)


def bone(x, y, s):
    at(x, y, s, -16)
    stroke('M-71 0H71', W, 29)
    for a in (-71, 71):
        for b in (-16,16):
            dot(a,b,17,W)
    close()


def grain(x, y, s=1, a=0):
    at(x, y, s, a)
    stroke('M0 0V-216', T, 7)
    for j in range(5):
        for side in (-1,1):
            at(0,-78-27*j,1,35*side)
            oval(0,-20,10,21,Y)
            close()
    oval(0,-211,12,21,Y)
    close()


def sprout(x, y, s=1):
    at(x, y, s)
    stroke('M0 0V-94', G, 9)
    leaf(0, -35, -53, .71, G)
    leaf(0, -59, 43, .78, L)
    close()


def nature():
    scene('appear', V)
    cloud(165, 139, .9, True)
    arrow(274, 153, 83)
    for i,col in enumerate((R,Y,G,B,P)):
        k=160-18*i
        stroke(f'M{557-k} 231a{k} {k} 0 0 1 {2*k} 0',col,19)
    cloud(415, 230, .52)
    cloud(661, 230, .52)
    end('出现', '左边还在下雨，右边云间已经露出一弯彩虹。', '刚才天上还没有，雨一停就出现了。')

    scene('build')
    for x in [185, 384, 608]:
        dot(x, 217, 78, W)
        if x>185:
            dot(x, 101, 57, W)
    for x in [273, 470]:
        arrow(x, 186, 48)
    for x in (588, 628):
        dot(x,94,7,N)
    path('M607 106L658 114 607 121Z', R)
    stroke('M559 154H652M637 154V198', R, 18)
    for y in [201,234]:dot(608,y,8,N)
    end('堆，建造', '一个大雪球加上一个小雪球，再加眼睛、鼻子和围巾，堆成雪人。', '一步步往上堆，从无到有。')

    scene('kill', S)
    for x in (202, 570):
        rect(x-77, 208, 154, 79, 17, T)
    sprout(202, 211, 1.48)
    stroke('M570 207Q555 98 607 115T637 167',D,12)
    oval(634,175,15,31,D)
    arrow(311,166,137)
    for a in range(0,360,60):
        at(379,81,1,a)
        stroke('M0 0V-54M-12 -39L0 -22 12 -39',W,7)
        close()
    cross(560,69,.83)
    end('使死亡', '寒潮来临后，鲜活嫩苗变成低垂的枯枝。', '严寒夺走了小苗的生命。')

    scene('cause', V)
    cloud(209, 123, 1.18, True)
    arrow(366,165,95)
    house(589,234,1.09)
    rect(469,187,258,95,14,B)
    for i in range(3):stroke(f'M{492+i*74} 211q15 -12 31 0t32 0',W,8)
    end('导致', '左边倾盆大雨，箭头指向右边被洪水淹到半截的小屋。', '左边是原因，右边是它带来的结果。')

    scene('observe', M)
    for x in (230, 352):
        path(f'M{x-56} 190l29 -112h59l24 112Z',N)
    rect(234,109,119,53,6,N)
    for x in (230,352):
        dot(x,205,68,N)
        dot(x,205,52,S)
        dot(x-14,190,15,W)
    bird(590,150,R,P,.89)
    stroke('M493 232H710',D,13)
    end('观察', '一副望远镜朝向枝头站着的小鸟。', '隔着一段距离，仔仔细细看鸟在做什么。')

    scene('explore', M)
    for x,y,s in [(162,199,1.02),(232,281,1.16),(476,161,.82),(572,231,1.22),(663,281,.93)]:
        tree(x,y,s)
    stroke('M420 287C205 200 519 154 324 67',W,34)
    bag(366,208,B,.57)
    walker(396,274,.81)
    pin(324,89,.58)
    end('探索', '小路弯入深林，背包客正向林子深处的标记走去。', '沿着没走过的小路，看看树林里有什么。')

    scene('attract', H)
    stroke('M546 286V179',G,10)
    leaf(546,264,54,.78)
    flower(546,140,1.42)
    for x in (183,233):oval(x,94,29,50,W)
    oval(204,161,83,48,Y)
    for x in (156,192,228):rect(x,125,16,72,8,N)
    dot(257,151,6,N)
    arrow(303,160,108)
    end('吸引', '小蜜蜂展开翅膀，朝着一朵鲜红的大花飞去。', '鲜花的颜色和香气，把蜜蜂引了过来。')

    scene('pollute', S)
    lake(209)
    rect(141,62,111,161,4,STEEL)
    path('M239 222V115L309 67V115L379 67V222Z', N)
    stroke('M287 167H460V213',STEEL,41)
    stroke('M460 213V266H590','#4A463E',32)
    oval(509,265,118,26,'#4A463E')
    for x in (161,204):
        rect(x,97,29,43,4,W)
    end('污染', '工厂的排水管把黑色污水排进清蓝的河流里。', '乌黑的水流进河，河水变脏了。')

    scene('emerge', M)
    for x in (220,358,471):
        dot(x,184,102,G)
    for x in (349, 426):
        oval(x,101,34,83,W)
        oval(x,104,16,64,PINK)
    oval(387,184,99,77,W)
    for x in [351,419]:dot(x,173,9,N)
    dot(386,194,11,R)
    for x in (189,284,487,573):
        dot(x,224 if x in (189,573) else 246,59,L)
    arrow(658,231,158,-90)
    end('钻出，显露', '绿叶之间露出一张兔脸和两只竖起的长耳朵。', '先看见耳朵，接着小兔的脑袋冒了出来。')

    scene('bury', M)
    pup(242,113,.77,'')
    rect(123,184,545,110,24,D)
    stroke('M116 189H674',G,18)
    bone(455,239,1.06)
    arrow(455,50,136,90)
    end('埋藏', '小狗趴在草地上，草地下的泥土中藏着一根白骨头。', '放进土坑，再用土盖住，就埋起来了。')

    scene('yield')
    from basic500.living import tree as orchard
    orchard(236,288,.97,True)
    arrow(365,176,82)
    for i in range(7):
        x,y=491+i%4*52,172-(i//4)*49
        dot(x,y,29,R)
        stroke(f'M{x} {y-24}l6 -17',D,6)
    rect(461,184,228,108,6,D)
    for y in (193,239):
        rect(474,y,202,36,4,'#D48B53')
    end('出产', '结满红苹果的果树旁，箭头指向一大箱采下来的苹果。', '果树结出的，正是农场出产的。')

    scene('sink', S)
    lake(88)
    oval(402,233,77,48,N)
    oval(382,221,30,17,STEEL)
    for x,y,r in [(371,132,15),(400,96,8),(412,156,10)]:
        dot(x,y,r,S)
    arrow(561,51,181,90,W)
    end('下沉', '石头穿过湖面，靠近湖底，身后留下小气泡。', '石头太重，一直往水底去。')

    scene('absorb', M)
    oval(397,253,204,42,B)
    rect(253,93,284,141,18,Y)
    for i in range(12):
        dot(281+i%6*44,128+i//6*56,13,'#D58A26')
    for x in (312,399,487):arrow(x,255,96,-90,B)
    end('吸收', '黄色海绵放在水洼里，三支蓝箭头从水洼向上指入海绵。', '小孔把水吸进来，海绵就湿透了。')

    scene('float')
    lake(156)
    for x,y,a in [(329,162,74),(453,152,-101),(566,193,109)]:
        oval(x,y+6,87,12,S)
        leaf(x-41 if a>0 else x+41,y,a,1.14,G)
    end('漂浮', '几片绿叶平躺在蓝色水面，旁边泛起浅色涟漪。', '轻轻托在水面上，跟着水漂走。')

    scene('collapse', V)
    lake(236)
    for x in (146,600):
        rect(x,104,50,166,6,STEEL)
    stroke('M100 98H275L339 212M698 98H532L453 198',N,33)
    path('M321 210L410 195 430 229 334 244Z',N)
    arrow(399,55,106,90)
    end('坍塌', '大桥中间断裂，桥面向下折断，石块掉进河水。', '桥面撑不住了，中间一下子塌下去。')

    scene('burst', H)
    oval(215,137,83,108,R)
    stroke('M215 243Q257 269 227 294',N,7)
    arrow(315,154,85)
    burst(559,150,1.14,R)
    for x,y in [(546,71),(647,171),(490,212)]:
        path(f'M{x} {y}l-27 9 7 22 24 9Z',PINK)
    end('爆裂', '完整的红气球忽然炸开，橡胶碎片朝四周飞。', '砰的一声，完整的气球变成碎片。')

    scene('leap')
    rect(499,187,181,105,9,D)
    rect(472,165,232,31,5,T)
    stroke('M92 286Q194 44 285 111',B,9)
    oval(357,141,94,40,Y)
    stroke('M274 139Q200 196 178 123M312 164L260 199M412 152L483 131',Y,26)
    cat(427,101,.97)
    end('跳跃', '小猫后腿蹬开，身体腾空，前爪伸向右边的台面。', '用后脚一蹬，整个身子跃上台面。')

    scene('bounce', H)
    path('M121 104H249V157H405V215H555V275H686V302H121Z',B)
    stroke('M129 30Q196 176 233 95Q301 -47 359 148Q428 23 490 208Q547 80 635 267',N,7)
    for x,y in [(241,84),(353,139),(492,190),(628,251)]:
        dot(x,y,22,R)
    end('弹跳', '红球在台阶上一次次落地又弹起，路径呈连续弧线。', '球碰一下台阶，就往上弹一下。')

    scene('carve', M)
    rect(144,58,128,211,9,D)
    for x in (169,196,223,252):stroke(f'M{x} 97v134',T,7)
    arrow(294,167,106)
    path('M448 279L489 175 455 52 534 97 616 52 589 164 623 279Z',T)
    for x in [500,567]:dot(x,137,11,W)
    for x in (454,593,660):path(f'M{x} 271l-22 18h33Z',D)
    end('雕刻', '一块棕色木头变成一只尖耳朵的木猫，脚边有木屑。', '从木块上削掉多余部分，猫的形状就出来了。')

    scene('ruin', V)
    for x in [234, 531]:cloud(x,88,.94,True)
    for i in range(10):
        rect(143+51*i,211,51,71,2,R if i%2 else W)
    bag(396,250,T,1.23)
    oval(414,273,214,26,B)
    cross(641,200,1.03)
    end('毁掉', '倾盆大雨打湿了野餐垫和提篮，地上积起水。', '雨淋湿了所有东西，好好的野餐泡汤了。')

    scene('harvest', M)
    for j in range(6):grain(183+j*40,279,.99)
    for j in range(4):grain(568,275,.95,j*17-24)
    stroke('M515 214H620',R,21)
    arrow(368,125,87)
    end('收割，收获', '一排成熟的金黄稻穗被割下，扎成一捆。', '从田里割下成熟的庄稼，捆起来带回家。')

    scene('leak', S)
    stroke('M183 169L352 59M438 59L605 169',D,31)
    drop(396,95,28)
    drop(396,178,17)
    for x in (313, 489):rect(x,154,14,144,4,D)
    oval(398,278,65,15,B)
    end('漏水', '房顶留着缺口，水滴落进房间，地板上有一小滩水。', '雨滴穿过屋顶，屋里也湿了。')

    scene('erupt', V)
    path('M128 282L350 111H455L673 282Z',N)
    path('M218 251L350 101H455L570 218 438 157 409 242 364 153Z',R)
    for x in (213,308,402,506,606):
        stroke(f'M401 119Q{x} 2 {x} 56',R,14)
        dot(x,64,14,Y)
    end('喷发', '火山口喷出红色岩浆，火星飞向空中。', '热岩浆冲出火山口，向四面喷开。')

    scene('sow', M)
    rect(109,214,584,71,24,D)
    for i in range(5):
        oval(191+104*i,244,18,11,Y)
    for i in range(3):
        oval(309+38*i,104+i*38,16,10,Y)
    prop(266,43,.83)
    arrow(451,72,120,90)
    end('播种', '手里落下几颗饱满的种子，泥土中已经埋好了一排。', '把种子一粒粒撒进土，等待它们发芽。')

    scene('conduct', V)
    drop(151,164,55)
    arrow(228,159,101)
    for i,col in enumerate((G, B, P)):
        x=369+104*i
        rect(x,65,77,205,33,W)
        rect(x+11,130+i*17,55,127-i*17,22,col)
        rect(x-9,54,95,22,5,N)
    stroke('M348 196H665',T,17)
    end('进行，实施', '一滴大水珠旁排着三根装有水样的试管。', '将水样装进试管，开始进行检测。')


def ball(x, y, r):
    at(x,y,r/50)
    dot(0,0,51,N)
    dot(0,0,45,W)
    for a in range(0,360,72):
        at(0,0,1,a)
        stroke('M0 -16V-42',N,4)
        path('M-15 -43H15L8 -34H-8Z',N)
        close()
    path('M-19 -8L0 -22 19 -8 12 16H-12Z',N)
    close()


def note(x, y, s=1, c=P):
    at(x,y,s)
    oval(0,0,22,16,c)
    stroke('M17 0V-89L49 -66',c,10)
    close()


def goal(x, y, s=1):
    at(x,y,s)
    rect(-165,-170,330,170,4,W)
    rect(-148,-154,296,154,3,G)
    for i in range(8):stroke(f'M{-135+i*38} -151V-2',M,4)
    for j in range(4):stroke(f'M-144 {-132+j*36}H144',M,4)
    close()


def speed(high):
    at(401,231)
    path('M-193 0A193 193 0 0 1 193 0Z',N)
    path('M-165 0A165 165 0 0 1 165 0Z',G)
    path('M0 0L83 -143A165 165 0 0 1 165 0Z',R)
    path('M-120 0A120 120 0 0 1 120 0Z',W)
    for a in range(-75,90,15):
        at(0,0,1,a)
        stroke('M0 -163V-133',W,6)
        close()
    at(0,0,1,61 if high else 30)
    path('M-11 0L0 -147 11 0Z',N)
    close()
    dot(0,0,21,N)
    close()
    stroke('M502 38L476 92',R,15)


def crowd(x, y, s=1):
    at(x,y,s)
    for j in range(2):
        for i in range(7):
            heads(115+i*88+j*23,214+69*j,.87,N if j==0 else B)
    close()


def palm(x,y,s,a):
    at(x,y,s,a)
    rect(-54,-23,104,124,34,SK)
    rect(-46,69,76,68,9,G)
    for i in range(4):
        top=-101-27*(i in (1,2))
        rect(-53+i*27,top,23,-top+9,12,SK)
    stroke('M27 47L83 -27',SK,28)
    close()


def motion():
    scene('lead',M)
    path('M85 293L675 130V293Z',G)
    for i in range(3):
        walker(194+144*i,254-i*39,.73 if i<2 else .83,col=B if i<2 else R)
    flag(572,143,.65)
    arrow(259,72,154,-12)
    end('带领', '红衣向导走在山坡最前方，两位蓝衣队员跟在后面。', '走在最前面，带着大家一起上山。')

    scene('reach',H)
    walker(314,284,1.17,'M-17 -112L-56 -81M16 -111L106 -175')
    rect(457,84,214,22,3,D)
    for i in range(5):
        rect(473+i*36,28,32,56,4,[G,Y,P,B,R][i])
    stroke('M439 59H452',R,7)
    arrow(418,203,95,-90)
    end('伸手够到', '人举高手臂向顶层架子伸去，手指还差一点才碰得到。', '踮起脚，把手伸到最远。')

    scene('fight', A)
    for i,col in enumerate((G,P)):
        side=-1 if not i else 1
        x=400+side*192
        walker(x,282,1.15,f'M{side*21} -112l{side*49} -21M{-side*18} -113L{-side*145} -116',col=col)
        arrow(x-side*95,221,76,180 if not i else 0)
    rect(363,91,74,142,16,N)
    dot(385,115,10,R)
    for y in (144,176,208):
        for x in (384,415):dot(x,y,8,W)
    bolt(392,55,.35,R)
    end('争抢，吵架', '两个人一左一右争抢同一只遥控器，箭头方向相反。', '你拉我拽，谁也不肯松手。')

    scene('save')
    lake(198)
    stroke('M355 194L622 80',D,10)
    for a,c in ((109,R),(81,W),(68,S)):dot(357,175,a,c)
    for a in range(0,360,90):
        at(357,175,1,a)
        rect(-20,-108,40,38,7,W)
        close()
    face(351,150,.93)
    arrow(516,168,110,-25)
    end('救出', '孩子套着红白救生圈，一根绳子正把他往岸边拉。', '把人从危险的水里拉回来。')

    scene('touch', V)
    photo(472,154,1.53)
    at(298,159,1,-24)
    rect(-74,-16,124,105,30,SK)
    stroke('M0 4L86 -26M-43 2L-9 -50',SK,32)
    close()
    shine(394,117,.92)
    end('触摸', '伸出的食指碰到画面，接触处有三道短线。', '手指一碰，就能感觉到表面。')

    scene('attend', H)
    rect(262,57,297,88,8,P)
    for x in (322,411,490):note(x,122,.75,W)
    crowd(41,0)
    end('出席', '有音符的舞台前，两排听众坐得满满的。', '亲自来到现场，坐在观众席里。')

    scene('compete', M)
    for i in range(2):
        at(400,0)
        group('scale('+str(1 if i==0 else -1)+' 1)')
        run(-201,270,1.12,G if i==0 else R)
        close()
        close()
    gold_cup(400,185,.77)
    for x,a in [(295,0),(505,180)]:arrow(x,234,72,a)
    end('竞争', '两名运动员从两边冲向中间唯一的奖杯。', '两个人都想拿到同一个奖。')

    scene('match',M)
    rect(104,73,592,218,13,G)
    rect(114,83,572,198,8,L)
    stroke('M400 85V278 M114 123h88v105h-88 M686 123h-88v105h88',W,8)
    ball(400,170,50)
    for i in range(3):
        dot(236+47*(i%2),117+i*63,19,R)
        dot(565-47*(i%2),117+i*63,19,B)
    end('比赛', '足球场两端各有球门，红蓝两队面对中央的足球。', '两队在同一块球场上较量。')

    scene('rush', H)
    clock(201,155,.93,8,58)
    run(531,278,1.24)
    for i in range(3):stroke(f'M{307+i*33} {142+i*39}h75',N,10)
    end('匆忙，赶紧', '时钟快到九点，跑步的人身后拖着速度线。', '看一眼时间，撒腿就跑。')

    scene('celebrate', V)
    rect(271,151,258,126,19,R)
    rect(271,151,258,52,17,W)
    for x in (313,401,484):
        rect(x-9,93,18,60,2,G)
        path(f'M{x} 31q-39 48 0 52q39 -4 0 -52',Y)
        heart(x,238,.25,W)
    burst(164,160,.79,PINK)
    burst(641,151,.86,G)
    end('庆祝', '生日蛋糕上点着三根蜡烛，两旁绽开彩色礼花。', '点起蜡烛、放礼花，大家一起过生日。')

    c=scene('relax', M)
    c.sofa(397,212,427)
    stroke('M302 185L413 201 478 166 545 202',B,44)
    face(263,163,.94)
    heart(414,89,.53)
    end('放松', '孩子靠在沙发的一头，两条腿随意伸展，脸上带着笑。', '放学往沙发上一靠，全身都松下来。')

    scene('pretend', V)
    face(192,205,1.34)
    dot(255,114,11,W)
    dot(291,91,17,W)
    oval(483,153,161,135,W)
    oval(483,153,143,117,N)
    moon(397,120,.63)
    dot(514,146,71,W)
    face(514,146,.97)
    star(573,84,16)
    end('假装', '孩子看着想象中的自己，戴着宇航头盔飞到月亮旁边。', '人还在原地，想象里已经当上宇航员了。')

    scene('capture')
    walker(254,276,1.08,'M-56 -81L-18 -113M19 -113L115 -117',col=B)
    rect(197,65,114,17,7,N)
    rect(207,43,94,35,12,B)
    dot(254,60,10,Y)
    walker(465,276,1.08,'M-92 -116L-18 -113M19 -113L67 -81',col=G)
    rect(432,109,65,21,8,N)
    shine(369,128,.78)
    end('抓获', '戴警帽的警察伸手抓住了蒙面小偷的手腕。', '警察赶上小偷，一把抓住他的手。')

    scene('defend', M)
    goal(492,277,1.31)
    stroke('M101 148H209 M166 126L205 148 166 170',R,13)
    walker(455,275,1.08,'M-139 -118H140',col=Y)
    ball(266,147,46)
    end('防守', '守门员在球门前张开双臂，挡住飞来的足球。', '守在门前，把球挡在外面。')

    scene('stretch')
    walker(402,274,1.23,'M-169 -110L-19 -110M19 -110H169')
    for x,a in ((185,180),(619,0)):arrow(x,138,102,a)
    end('伸展', '人站在正中，双臂从肩膀向两侧平伸到最远。', '胳膊打开，指尖往两边伸。')

    scene('mount', M)
    oval(419,180,151,58,D)
    for x in [312,350,483,523]:stroke(f'M{x} 204V281',D,23)
    stroke('M534 180L590 85 635 114 M285 162Q221 133 210 233',D,33)
    path('M574 91V41L610 91Z',D)
    dot(592,87,8,W)
    face(417,64,.69)
    stroke('M417 111V153L369 201',B,41)
    arrow(185,172,126,-52)
    end('骑上', '人坐在马背上，旁边的箭头从低处斜向马背。', '从地面上到马背，就可以出发了。')

    scene('strengthen', H)
    for x,s in [(199,.78),(547,1.58)]:
        heart(x,159,s)
    arrow(286,149,101)
    stroke('M474 152H516L536 109 565 205 588 152H623',W,9)
    end('增强', '小红心变成更有力的大心脏，中央有起伏的心跳线。', '锻炼让心脏更有力量。')

    scene('ban', V)
    dot(400,159,142,R)
    dot(400,159,119,W)
    car(398,216,.66,B)
    stroke('M305 63L493 253',R,25)
    end('禁止', '红色圆圈和斜杠盖住一辆汽车。', '看到这块交通标志，汽车就不能驶入。')

    scene('defeat', S)
    rect(218,181,203,112,5,B)
    rect(421,240,171,53,5,G)
    walker(319,167,.75,'M-70 -174L-17 -109M17 -109L70 -174')
    walker(506,224,.83,col=G)
    gold_cup(189,139,.54)
    end('击败', '红衣队员举起双手登上更高的领奖台，绿衣对手站在低一级。', '决赛赢了对手，站得比对手更高。')

    for high in (False,True):
        scene('exceed' if high else 'limit',V)
        speed(high)
        if high:
            cross(670,161,1.29)
            end('超过', '速度表的指针越过了红色界线，进入红区，旁边有叉号。', '越过上限，就是超速。')
        else:
            arrow(656,59,117,173)
            end('限度，上限', '速度表从绿区变为红区，箭头指着两种颜色交界处。', '绿色到这里为止，这就是速度上限。')

    scene('suspend')
    plane(278,164,.79)
    cloud(601,78,.69,True)
    for x in [544,593]:
        rect(x,140,39,129,8,R)
    end('暂停', '飞机前方的雨云下出现两条红色暂停线。', '风暴还没过，航班先停一停。')

    scene('prohibit', H)
    dot(403,161,143,R)
    dot(403,161,120,W)
    phone(403,166,.76,S)
    stroke('M306 68L496 258',R,25)
    end('禁止，不准', '红色禁止标志里画着一部手机。', '课堂有规定，手机不能用。')

    scene('wrestle', V)
    oval(411,269,243,32,B)
    for a,c in [(1,R),(-1,G)]:
        at(400,259)
        group(f'scale({a} 1)')
        at(-94,0,1.08,17)
        walker(0,0,1,'M-17 -100L56 -116M17 -110L118 -135',col=c)
        close()
        close()
        close()
    end('摔跤', '两名男孩在垫子上相对站立，向前倾身，双臂交缠。', '抓住对方，试着把他摔倒。')

    scene('applaud', M)
    palm(324,174,.82,28)
    at(476,174,.82,-28)
    group('scale(-1 1)')
    palm(0,0,1,0)
    close()
    close()
    shine(401,84,.85)
    end('鼓掌', '两只手掌面对面拍到一起，指尖上方有响声线。', '两只手拍出声音，给台上的人喝彩。')


def bubble(x,y,s=1,col=W,flip=False):
    at(x,y,s)
    if flip:group('scale(-1 1)')
    rect(-108,-59,216,118,34,col)
    path('M-57 45L-94 96 11 50Z',col)
    if flip:close()
    close()


def talk(x,y,s=1,col=W,flip=False):
    bubble(x,y,s,col,flip)
    for i in range(-1,2):
        dot(x+i*43*s,y,11*s,N)


def alarm(x,y,s=1):
    at(x,y,s)
    path('M0 -98L-103 83H103Z',R)
    stroke('M0 -22V20',W,19)
    dot(0,54,10,W)
    close()


def key(x,y,s=1,col=Y):
    at(x,y,s)
    stroke('M-23 0H81V28M50 0V18',col,18)
    dot(-53,0,41,col)
    dot(-53,0,19,W)
    close()


def angry(x,y,s=1):
    head(x,y,s,'open','sad')
    at(x,y,s)
    stroke('M-76 -54L-22 -32M76 -54L22 -32',D,12)
    close()


def germ(x,y,s=1):
    at(x,y,s)
    for a in range(0,360,45):
        at(0,0,1,a)
        stroke('M0 0V-56',G,10)
        dot(0,-56,10,G)
        close()
    dot(0,0,45,G)
    dot(10,10,11,L)
    dot(-12,-17,10,L)
    close()


def speaker(x,y,s=1):
    at(x,y,s)
    rect(-95,-32,71,64,8,N)
    path('M-36 -31L43 -85V85L-36 31Z',R)
    for i in range(3):
        at(75+35*i,0,1+i*.23)
        stroke('M0 -41Q34 0 0 41',N,9)
        close()
    close()


def chill(x,y,s):
    at(x,y,s)
    for i in range(0,360,60):
        at(0,0,1,i)
        stroke('M0 0V-62M-18 -49L0 -34 18 -49',W,9)
        close()
    close()


def feelings():
    scene('expect',V)
    face(243,205,1.4)
    dot(314,114,11,W)
    dot(343,93,16,W)
    oval(495,138,144,122,W)
    cloud(494,115,.94,True)
    end('预计，料想', '一个人的想象泡泡里画着乌云和雨点。', '还没下雨，心里已经想到下午会下。')

    c=scene('suggest', H)
    face(291,207,1.43)
    bubble(477,105,1.3)
    c.cup(477,158,s=2.93,drink=D,col=(Y,Y,T))
    shine(195,121,.89)
    end('建议', '一个人提出了休息的主意，对话框中有一杯热饮。', '把想法说出来，提议大家歇一歇。')

    scene('argue',A)
    for x in (235,562):
        angry(x,211,.65)
        bubble(293 if x<400 else 506,81,.91,W,x>400)
    ball(285,80,37)
    note(505,109,.7)
    bolt(394,180,.67,R)
    end('争吵', '两人皱眉，一个想看球赛，一个想看音乐节目，中间闪着红色闪电。', '意见不一样，越说越生气。')

    scene('recognize', M)
    rect(134,31,221,267,13,W)
    rect(161,87,167,180,61,D)
    face(245,143,1.48)
    face(544,162,1.61)
    check(407,166,.94)
    end('认出', '照片中是长发，旁边换成短发，相同的脸之间有绿色对勾。', '发型变了，我还是认出是你。')

    scene('fail', A)
    page(371,160,1.12)
    for y in [74,122,168]:
        cross(433,y,.36)
    dot(518,221,73,R)
    cross(518,221,1.44,W)
    end('不及格', '试卷上好几道题都打了红叉，右下角又有一个醒目的叉。', '错题太多，这次没通过。')

    scene('discuss',M)
    rect(205,243,388,38,11,D)
    page(411,185,.57)
    for x in [216,585]:face(x,178,1.02)
    talk(303,76,.81)
    talk(499,76,.81,W,True)
    end('讨论', '两个人围着一张计划表，各自的对话框里都有三个小点。', '你说说，我说说，一起商量这份计划。')

    scene('forget', H)
    page(204,181,.67,-11)
    stroke('M93 279H329',D,19)
    run(555,269,1.13)
    bag(488,213,G,.88)
    arrow(354,64,106,152)
    end('忘记', '背着包的学生跑走了，作业纸还落在桌上。', '人走了，作业却留在原地。')

    scene('enjoy',V)
    head(403,124,.81,'laugh','smile')
    path('M236 179L401 213 562 179V259L401 293 236 254Z',G)
    stroke('M401 215V289',W)
    for x in (246,552):oval(x,222,20,30,SK)
    for x in (192,610):
        heart(x,108,.71)
    end('享受，喜爱', '微笑的孩子双手捧着打开的书，两边浮着红心。', '捧着书忍不住微笑，读书真快乐。')

    scene('notice', H)
    house(231,258,1.29)
    head(428,199,.64,'wide','o')
    dot(591,110,91,W)
    key(590,106,.85,T)
    cross(590,107,1.27)
    shine(419,105,.84)
    end('注意到', '人到家门口才瞪大眼睛，头顶亮起提示，旁边的钥匙被打了叉。', '突然看见少了什么，这才注意到。')

    scene('prevent',S)
    for x,y in [(193,108),(292,204),(139,233)]:germ(x,y,.78)
    arrow(278,109,84)
    path('M487 18L632 65Q643 213 487 295Q331 213 342 65Z',B)
    check(492,147,1.87,W)
    end('防止，阻止', '细菌向前移动，一面带对勾的蓝盾将它们挡住。', '在细菌传开以前，先把它们挡住。')

    scene('suffer', S)
    for x in (207, 601):chill(x,179,1.15)
    head(404,183,.86,'shut','sad')
    for x in (339,451):bolt(x,73,.5,R)
    end('遭受，受苦', '雪花间的人紧闭双眼，额头上有两道红色疼痛标记。', '寒冷天里头疼，难受得闭上眼。')

    scene('examine', V)
    stroke('M206 58L386 162 321 271',SK,59)
    dot(386,162,54,R)
    dot(386,162,30,SK)
    dot(416,128,108,N)
    dot(416,128,92,ICE)
    stroke('M490 202L582 282',N,32)
    stroke('M351 82L412 123 389 177',SK,36)
    dot(412,123,31,R)
    dot(412,123,18,SK)
    end('检查', '放大镜对准弯曲的膝关节，疼痛处被放大。', '把不舒服的地方看仔细，找出问题。')

    scene('express', M)
    face(256,175,1.5)
    heart(256,264,.43)
    bubble(492,116,1.41)
    heart(492,114,.76)
    arrow(347,241,111,-19)
    end('表达', '一个人心里的红心出现在说话气泡中。', '把心里的感受说出来。')

    scene('remind', V)
    phone(411,163,1.1,S)
    stroke('M374 108Q363 179 433 193',N,20)
    stroke('M369 98L398 122M422 175L451 198',N,26)
    dot(504,90,71,R)
    clock(504,90,.49,4)
    shine(266,135,.89)
    end('提醒', '电话图标旁边弹出了红色的闹钟提示。', '闹钟一响，记得给妈妈打电话。')

    scene('hate', A)
    for i in range(5):heads(201+i*96,268,1.15,N)
    angry(211,94,.54)
    for i in range(4):
        dot(348+i*61,94,9,N)
    cross(623,92,.97)
    end('讨厌', '队伍排得很长，队尾的人皱起眉头，前方有红叉。', '看到长队就皱眉，真讨厌等。')

    scene('nod',M)
    head(341,171,.94,'shut','smile')
    arrow(525,74,149,90,N,True)
    check(620,157,1.3)
    end('点头', '微笑的头旁边是一支上下箭头和绿色的对勾。', '脑袋一点一点，表示同意。')

    scene('predict', S)
    calendar(95,39,.93,[5])
    arrow(363,156,106)
    sun(572,101,.99)
    cloud(583,175,.83,True)
    end('预测', '月历上标出的未来日期，通过箭头连向晴雨天气图。', '时间还没到，先预判那一天的天气。')

    c=scene('prefer',V)
    c.cup(226,261,s=4.1,drink=D)
    c.cup(536,261,s=4.1,drink=G)
    heart(540,76,.69)
    leaf(538,134,65,.68,G)
    end('更喜欢', '咖啡和绿茶摆在一起，爱心只出现在绿茶上方。', '两杯相比，心偏向那杯绿茶。')

    scene('warn', S)
    path('M142 291L248 35H383L473 291Z',STEEL)
    for y in (67,151,244):stroke(f'M311 {y}v39',W,9)
    chill(236,196,.76)
    alarm(564,151,1.21)
    end('警告，提醒', '一条结冰的公路旁出现红色警示三角和感叹号。', '前面有危险，先让别人知道。')

    scene('complain',H)
    angry(231,170,.81)
    bubble(514,100,1.2)
    cross(511,99,1.06)
    oval(516,251,138,40,W)
    toast(513,221,.39)
    end('抱怨', '皱眉的人对着餐盘说话，气泡里是红叉。', '饭菜不合胃口，把不满意说出来。')

    scene('shout',A)
    head(239,160,.88,'open','o')
    for i in range(4):
        x=343+i*39
        y=35+i*12
        stroke(f'M{x} {195-y}q{54+i*6} {y} 0 {2*y}',R,9)
    library(602,245,.76)
    end('大声喊叫', '书架边的人张大嘴巴，红色声波一圈圈向外传。', '嘴巴张得大，声音传得远。')

    scene('kiss',A)
    face(475,161,2.1,STEEL)
    face(287,194,1.54)
    heart(380,185,.43)
    heart(299,69,.48)
    end('亲吻', '孩子紧贴着灰发奶奶的脸，两颊之间有颗小爱心。', '靠近脸颊，轻轻亲一下。')

    scene('confuse', V)
    head(221,171,.83,'wide','o')
    rect(377,42,294,229,18,W)
    stroke('M401 238L523 64 636 225 396 84 573 241',B,12)
    stroke('M427 218L497 153 613 219 571 69 424 105',R,11)
    pin(569,96,.62,G)
    end('使困惑', '地图上的红蓝路线交错缠绕，旁边的人瞪大眼睛张着嘴。', '路线绕来绕去，弄不清往哪儿走了。')

    scene('frighten',H)
    speaker(229,149,1.14)
    pup(545,185,.89,'')
    shine(549,93,.86)
    for x in (389,676):
        stroke(f'M{x} 126l-13 35 13 28 -12 35',R,10)
    end('使害怕', '喇叭发出响声，旁边的小狗身上出现抖动线。', '突然一声巨响，小狗吓得一抖。')

    scene('ache', A)
    walker(401,289,1.33,'M-18 -109L-58 -117 -40 -151M16 -109L58 -117 40 -151')
    for x,y in [(298,95),(506,94),(308,242),(489,239)]:
        bolt(x,y,.48,R)
    end('疼痛', '人双手扶头，头部和身体两侧都出现红色疼痛标记。', '从头到脚，一阵阵隐隐作痛。')


def piano(x, y, s=1):
    at(x,y,s)
    rect(-192,-62,384,124,12,N)
    for j in range(9):
        rect(-178+40*j,-54,35,105,3,W)
        if j in (0,1,3,4,5,7):
            rect(-148+40*j,-54,20,63,2,N)
    close()


def bottle(x,y,s=1):
    at(x,y,s)
    rect(-26,-101,52,101,8,W)
    rect(-12,-132,24,48,6,W)
    rect(-16,-145,32,22,3,G)
    rect(-26,-77,52,46,5,S)
    close()


def maths(x,y,s=1):
    at(x,y,s)
    dot(-84,0,13,Y)
    stroke('M-49 0H-8M-29 -20V20',N,10)
    for i in (-1,1):dot(29+18*i,0,13,Y)
    stroke('M85 -11H116M85 11H116',N,10)
    close()


def school():
    scene('reduce', M)
    for i in range(4):bottle(139+71*i,262,1.21)
    bottle(595,262,1.21)
    arrow(392,120,147,23)
    end('减少', '四个塑料瓶经一支向下的箭头变成了一个。', '原来用四个，现在只用一个。')

    scene('apply',V)
    page(215,158,.96)
    face(217,163,.62)
    arrow(321,161,88)
    library(563,248,1.04)
    end('申请', '一份有头像的申请表正在递向图书馆的书架。', '想去图书馆工作，先把申请递过去。')

    scene('manage', M)
    stroke('M400 98V159M170 186V159H630V186M285 159V186M515 159V186M400 159V186',N,6)
    heads(400,124,1.11,R)
    for i in range(5):heads(170+i*115,282,.94,G)
    end('管理', '一位红色负责人在上方，连线指向下方五名团队成员。', '一个人统筹安排，下面五个人分工协作。')

    scene('address', H)
    page(479,156,1.07)
    house(286,241,1.12)
    pin(476,225,1.03,R)
    end('地址', '房子旁边的白色表格上，有红色的定位图钉。', '写下你住的地方，别人才能找到这所房子。')

    scene('born', M)
    lake(238)
    oval(406,164,132,141,W)
    face(406,104,1.17)
    path('M288 145Q411 226 525 145L498 221Q370 344 288 145',B)
    path('M525 145L410 292Q322 285 308 221Z',S)
    heart(582,88,.67)
    end('出生', '新生儿包在蓝色襁褓里，背景是海浪。', '小宝宝来到世界的那一天。')

    scene('afford', H)
    coin(187,188,.92)
    phone(586,154,1.03,S)
    for i in range(3):coin(514+i*72,230,.58)
    arrow(267,155,166)
    cross(351,149,1.34)
    end('买得起，负担得起', '手里只有一枚金币，手机要三枚，购买的路线上打了叉。', '够钱才买得起，现在还差两枚。')

    scene('solve',V)
    rect(128,57,544,203,16,W)
    maths(299,154,1.23)
    for x in (492,534,576):dot(x,153,17,Y)
    check(540,217,.72)
    end('解出', '一道用圆点表示的加法题已经算出答案，三个点下打了对勾。', '一加二得三，找到答案就解出来了。')

    scene('succeed',S)
    path('M128 284L405 89 673 284Z',G)
    walker(405,111,.49,'M-19 -112L-91 -169M19 -112L91 -169')
    flag(481,159,.74)
    stroke('M188 269L238 240 281 252 355 179',Y,10)
    end('成功', '登山者走过弯曲山路，在山顶红旗旁举起双臂。', '付出努力，终于站到目标位置。')

    c=scene('lend',M)
    face(175,147,1.22)
    face(626,147,1.22,N)
    arrow(286,83,213,0,G)
    arrow(507,223,213,180,N)
    c.pencil((492,153),(296,153),w=27,reg=True)
    end('借出', '两个人中间有一支笔，上方箭头指向借用者，下方箭头指回原主。', '先把笔借给你，用完还给我。')

    scene('chat',V)
    phone(278,158,1.1)
    phone(526,158,1.1)
    talk(363,99,.77,G)
    talk(449,176,.77,Y,True)
    end('聊天', '两部手机上的对话气泡一前一后，各带三个小点。', '你一句我一句，轻松地聊起来。')

    scene('respond',H)
    envelope(248,115,.85)
    arrow(362,92,161)
    envelope(562,206,.85,G)
    arrow(447,227,160,180,G)
    end('回复', '白色信封先向右送出，绿色信封随后沿相反方向返回。', '收到你的消息，我也给你回一条。')

    scene('announce',S)
    speaker(227,175,1.09)
    plane(539,98,.53,-2)
    for i in range(4):heads(409+79*i,284,.89,N)
    end('宣布', '扬声器把消息传给候机的旅客，空中有一架飞机。', '机场一广播，在场的人都听到消息。')

    scene('gather', M)
    for x,y in [(163,101),(146,274),(650,231)]:
        heads(x,y,.86,B)
    for x,y in [(365,150),(431,150),(333,232),(400,232),(466,232)]:
        heads(x,y,.83,G)
    arrow(220,91,85,12)
    arrow(597,186,85,180)
    arrow(204,229,83,-14)
    end('集合', '散在四周的人顺着箭头，来到中间的人群。', '从四面八方走到同一个地方。')

    scene('shift', V)
    rect(252,49,281,232,9,W)
    rect(350,180,84,101,4,B)
    stroke('M391 71V137M361 103H423',R,24)
    moon(592,116,1.11)
    clock(241,215,.7,11)
    end('轮班，班次', '医院门前的钟指向十一点，右上角挂着月亮。', '月亮升起，轮到我上夜班了。')

    scene('scream',A)
    head(257,158,1,'wide','o')
    for i in range(3):
        stroke(f'M{384+42*i} 115l20 35 -25 36 32 33',R,10)
    oval(591,240,63,33,STEEL)
    dot(542,201,26,N)
    dot(532,230,10,D)
    dot(555,222,6,W)
    stroke('M649 244Q718 257 708 211',STEEL,10)
    end('尖叫', '一只老鼠突然出现，瞪大眼睛的人张嘴发出尖锐的声波。', '吓得嘴巴张圆，声音又尖又高。')

    scene('recover', M)
    head(221,158,.85,'shut','sad')
    germ(310,89,.64)
    arrow(368,157,96)
    head(590,156,.84,'laugh','smile')
    star(673,79,37)
    end('康复', '左边是闭眼难受的病人，右边同一个人笑了，病菌也不见了。', '从生病到重新有精神，身体恢复了。')

    scene('quit', V)
    rect(172,148,166,54,5,W)
    rect(161,148,61,54,5,'#DA7C2D')
    rect(331,148,19,54,6,R)
    stroke('M345 120Q319 84 350 46',STEEL,14)
    arrow(379,173,75)
    dot(576,164,111,W)
    cross(576,164,2.11)
    end('戒掉，停止', '左边是一根点燃的香烟，右边被一个大红叉替代。', '从今天起，把吸烟的习惯停下来。')

    scene('sigh', V)
    head(298,155,.91,'shut','o')
    for i in range(3):
        stroke(f'M316 {199+i*14}q99 {i*26-26} 140 {i*31-36}t112 {i*19-24}',STEEL,7)
    rect(377,270,297,25,9,N)
    end('叹气', '一个人闭着眼睛，长长呼出一口气，身旁电脑已经合上。', '轻轻地、长长地把气呼出来。')

    scene('highlight',S)
    rect(191,37,413,243,18,W)
    rect(287,128,197,45,8,Y)
    for j in range(5):
        stroke(f'M231 {66+42*j}h340',N,12)
    at(465,147,.93,-36)
    path('M0 0L25 -17V17Z',D)
    rect(18,-19,170,38,6,Y)
    close()
    end('突出，标出', '文章中间一行被黄色荧光笔划亮，特别醒目。', '把最重要的地方涂亮，眼睛先看到它。')

    scene('compose', V)
    piano(401,222,1.07)
    for i,c in enumerate([B,P,R,G]):
        note(242+93*i,137-(i%2)*31,.82,c)
    end('作曲', '钢琴键盘上方，彩色音符高低相间地排成一列。', '把不同的音连成自己的曲子。')

    scene('skip',H)
    for i in range(3):
        dot(215+i*184,190,78,W)
        egg(215+i*184,190,.55)
    cross(211,190,1.51)
    stroke('M94 163Q174 -44 370 97M330 99L375 101 358 63',G,13)
    end('跳过，略过', '第一份餐点被打叉，弯箭头越过它，直接通向第二份。', '早饭这一餐跳过去，直接等午饭。')

    scene('update',M)
    phone(248,157,1.08)
    phone(557,157,1.08)
    rect(203,141,86,41,8,S)
    rect(203,141,22,41,8,B)
    arrow(362,160,83,0,G)
    check(557,152,1.02)
    end('更新', '手机屏幕上的进度条从刚起步变成绿色完成标志。', '等进度走完，手机就换成了新版本。')

    scene('advertise',H)
    phone(222,161,1.04)
    shoe(226,162,.27)
    speaker(398,160,.77)
    for i in range(3):heads(599,104+92*i,.85,G)
    end('做广告', '手机屏幕上有一只鞋，扬声器朝向一群用户。', '把产品展示出来，让更多人知道。')

    c=scene('revise',V)
    page(372,161,1.08)
    stroke('M310 106H419M337 186H434',R,7)
    stroke('M335 125L367 94 387 125',R,7)
    c.pencil((430,186),(571,62),w=29,reg=True)
    end('修改', '铅笔指向稿纸，原有的行间多了红色修改标记。', '把写过的稿子再看一遍，改掉不妥的地方。')

    scene('practise',S)
    piano(334,209,1.04)
    clock(584,118,.79,6,30)
    stroke('M201 112Q292 -21 438 96M403 97L444 103 428 59',G,12)
    end('练习', '钢琴旁有半点的钟面，琴键上方的弧形箭头表示重复。', '每天拨出半小时，把同一段弹上几遍。')


def draw():
    objects()
    nature()
    motion()
    feelings()
    school()
