"""Little city scenes, journeys, sports and jobs for the basic vocabulary set."""
from common import start, end, oval, rect, path, group, close

INK, BLUE, SEA, TEAL = '#293961', '#467ADC', '#56C9E7', '#159D92'
RED, GOLD, LEAF, PINK = '#EC495D', '#FFB928', '#91CF63', '#FA85A6'
OAK, SAND, SKIN, WHITE = '#A85136', '#FFA85A', '#FFBD8A', '#FFFEF1'
SKY, PEACH, LILAC, MILK = '#A8E8FE', '#FFD4B1', '#C6C8FF', '#FFF9E8'


def scene(word, sky=SKY):
    return start(word, sky, MILK)


def at(x, y, size=1, angle=0):
    group(f'translate({x} {y}) rotate({angle}) scale({size})')


def dot(x, y, r, color):
    oval(x, y, r, r, color)


def line(d, col=INK, width=8):
    path(d, col, width)


def ground(col=LEAF, y=265):
    oval(400, y, 342, 30, col)
    oval(399, y+1, 244, 14, INK, .14)


def sun(x=140, y=72):
    dot(x, y, 49, MILK)
    dot(x, y, 42, GOLD)


def tree(x, y=266, color=TEAL, s=1):
    at(x, y, s)
    oval(0, -110, 48, 77, color)
    line('M0 0V-125M0 -78L-23 -105', OAK, 13)
    close()


def block(x, y, w, h, col=BLUE, cols=3, rows=3):
    rect(x, y, w, h, 6, col)
    rect(x-5, y, w+10, 11, 4, INK)
    for i in range(cols):
        for j in range(rows):
            dx, dy = w/cols, (h-11)/rows
            rect(x+(i+.21)*dx, y+11+(j+.2)*dy, dx*.58, dy*.58, 3, WHITE)


def skyline():
    for i, h in enumerate([99,156,214,144,85,170,230,125]):
        block(96+i*76, 255-h, 76, h, [BLUE, TEAL, SEA][i%3], 2, round(h/42))


def water(y=210):
    rect(51, y, 698, 293-y, 25, SEA)
    for x in (130, 319, 548):
        line(f'M{x} {y+14}h65m26 0h18m-90 37h112', WHITE, 5)


def flag(x, y):
    line(f'M{x} {y+64}v-60', INK, 6)
    path(f'M{x} {y}l62 16-62 17Z', RED)


def clock(x, y, angle=180):
    dot(x, y, 43, INK)
    dot(x, y, 36, WHITE)
    line(f'M{x} {y-27}v27', INK, 6)
    at(x, y, 1, angle)
    line('M0 0V-18', INK, 7)
    close()


def awning(y=66):
    for i in range(11):
        rect(180+40*i, y, 40, 74, 16, RED if i%2 == 0 else WHITE)


def palace_gate():
    for y, w in ((125, 210), (63, 135)):
        rect(400-w*.78, y, 1.56*w, 100, 0, RED)
        path(f'M{400-w} {y}q{w*.3} 9 {w*.52} -38h{w*.96}q{w*.22} 47 {w*.52} 38q{-w} 54 {-2*w} 0', GOLD)
    for x in range(279, 545, 60):
        rect(x-17, 161, 35, 64, 17, INK)


def spires():
    rect(243, 147, 314, 109, 0, SAND)
    for x, y in ((240, 134), (560, 134), (400, 83)):
        rect(x-52, y, 104, 258-y, 6, MILK)
        path(f'M{x-70} {y}l70 -68 70 68Z', RED)
        rect(x-13, y+10, 26, 39, 13, BLUE)
    rect(366, 177, 68, 84, 31, OAK)


def buildings():
    c = scene('cottage')
    sun()
    water()
    oval(362, 217, 256, 44, LEAF)
    c.house(361, 221, 223, 122, floors=1)
    c.bush(510, 224, 57, WHITE)
    tree(584, 221)
    end('乡间小屋', '一间红顶小屋坐落在湖边的花丛旁。', '周末到乡下，在湖边小屋住两天。')

    scene('cabin', PEACH)
    water()
    for x in [158, 214, 617]:
        path(f'M{x} 57l-58 153h116Z', TEAL)
    for y in range(105, 244, 24):
        rect(253, y, 294, 25, 11, OAK)
        dot(270, y+12, 10, SAND)
        dot(530, y+12, 10, SAND)
    path('M217 111L380 24H420L582 111Z', INK)
    rect(309, 148, 73, 99, 5, SAND)
    rect(415, 145, 67, 61, 4, GOLD)
    line('M449 145v61M415 176h67', OAK)
    end('小木屋', '湖边的木屋由一根根圆木叠成，窗里亮着灯。', '看看墙角露出的圆木头，认出小木屋。')

    c = scene('apartment', LILAC)
    ground()
    block(220, 23, 360, 246, BLUE, 3, 4)
    rect(349, 95, 102, 54, 4, GOLD)
    c.cat('peek', (401, 145), s=.55)
    line('M584 120h91m-70 -20-22 20 22 20', RED, 12)
    end('公寓', '一栋楼里有许多套房，箭头指着小猫住的那一套。', '整栋楼里的一套，就是小猫的公寓。')

    scene('castle')
    sun(664)
    oval(400, 250, 321, 47, LEAF)
    spires()
    end('城堡', '山坡上的城堡有三座红色尖顶塔楼。', '穿过拱门，爬上城堡的尖塔。')

    scene('palace')
    water(216)
    palace_gate()
    line('M199 225h403M240 241h320', WHITE, 12)
    tree(116, 219, TEAL, .79)
    end('宫殿', '湖畔的宫殿有两层金色飞檐和红墙。', '想起颐和园湖边金瓦红墙的宫殿。')

    scene('motel', PEACH)
    block(140, 92, 520, 133, TEAL, 5, 1)
    for x in range(153, 654, 104):
        rect(x, 135, 37, 91, 2, OAK)
        dot(x+26, 180, 4, GOLD)
    road()
    car(442, 272, .72)
    car(242, 255, .53, BLUE)
    end('汽车旅馆', '公路边一排客房门前停着两辆车。', '车停在房门口，下车就能住进汽车旅馆。')

    scene('mall', LILAC)
    block(100, 76, 600, 184, TEAL, 6, 2)
    rect(316, 37, 168, 226, 12, BLUE)
    bag(400, 144, GOLD)
    rect(344, 168, 112, 97, 5, SEA)
    line('M400 168v95', WHITE)
    bag(614, 285, RED)
    bag(534, 283, SAND, .72)
    end('购物中心', '大楼两层排满了橱窗，门口有大购物袋标志。', '好多店开在一起，逛完购物中心提满袋子。')

    scene('market', PEACH)
    rect(208, 75, 384, 182, 4, OAK)
    awning(40)
    for i, col in enumerate([RED, GOLD, LEAF]):
        for j in range(5):
            x = 232+i*126+j%3*40+(j//3)*20
            y = 196-j//3*38
            line(f'M{x} {y}l10 -26', TEAL, 7)
            dot(x, y, 21, col)
            dot(x-6, y-7, 5, WHITE)
    rect(189, 208, 422, 65, 6, SAND)
    line('M330 208v65M470 208v65', OAK)
    end('市场', '条纹棚下的水果摊上摆着三堆新鲜水果。', '周六去市场，挨个摊位挑水果。')

    c = scene('workshop', PEACH)
    c.table(420, 167, 312, 106, 'desk')
    c.chair(182, 211)
    rect(262, 132, 302, 35, 4, SAND)
    line('M315 53l172 70', OAK, 20)
    line('M297 95l35 -67', INK, 38)
    c.stool(626, 215)
    end('作坊', '木工作坊里放着锤子、木料和做好的椅凳。', '锤子叮当响，小作坊里做椅子。')

    c = scene('store')
    ground()
    rect(201, 90, 397, 176, 7, GOLD)
    rect(232, 142, 168, 99, 4, SEA)
    c.door(506, 267, 101, 149, opened=True)
    awning()
    bag(316, 231, RED, .75)
    c.plant(632, 272)
    end('商店', '条纹遮阳棚下的小店开着门，橱窗里摆着购物袋。', '推门进去买东西，家门口的小商店开门啦。')

    c = scene('cafe', PEACH)
    c.table(400, 185, 249, 100, 'round')
    c.chair(200, 223, 'right')
    c.chair(600, 223)
    c.cup(400, 183, 3, RED, steam_h=58, drink=OAK)
    end('咖啡馆', '咖啡馆的小圆桌上放着一杯热咖啡，两旁各有一把椅子。', '放学后约朋友，坐在咖啡馆里聊聊天。')

    c = scene('canteen')
    rect(141, 39, 522, 132, 16, TEAL)
    c.table(391, 166, 548, 94, 'desk')
    for x in (208, 392, 570):
        c.bowl(x, 168, 118, food=WHITE)
        c.stool(x, 221, 109, 63, RED)
    end('食堂', '食堂长桌上摆着三碗饭，桌前排着小红凳。', '午饭时间，和同学排排坐，在食堂吃饭。')

    scene('station', PEACH)
    line('M105 261h590M137 260V85H655V260', INK, 12)
    path('M91 91L212 42H584L705 91Z', TEAL)
    clock(400, 77)
    train(185, 140)
    end('火车站', '火车停在站台旁，站台顶上的大钟指向六点。', '六点钟，到火车站的钟下等我。')

    scene('stadium')
    oval(400, 163, 323, 138, INK)
    for j in range(4):
        for i in range(20):
            x = 149+i*26
            dot(x, 51+j*19+(x-400)**2/980, 9, [GOLD, RED, WHITE, SEA][(i+j)%4])
    oval(400, 206, 264, 84, LEAF)
    line('M400 129v151M255 195h-87M545 195h87', WHITE)
    oval(400, 203, 53, 26, WHITE)
    oval(400, 203, 47, 21, LEAF)
    end('体育场', '椭圆形体育场里，彩色看台环抱着绿色球场。', '球场四周坐满了球迷，整个体育场都沸腾了。')

    scene('airport')
    block(145, 160, 461, 96, BLUE, 8, 1)
    rect(140, 95, 66, 164, 3, WHITE)
    path('M111 68H235L209 132H136Z', INK)
    line('M130 87h87', SEA, 18)
    plane(481, 106, .73)
    bus(313, 282, .59)
    end('机场', '机场的塔台旁有一架飞机，巴士停在航站楼前。', '坐巴士来坐飞机，先到机场。')

    scene('garage', PEACH)
    rect(157, 81, 486, 192, 5, OAK)
    rect(193, 100, 414, 173, 3, INK)
    path('M123 89L400 19L677 89Z', RED)
    for y in [93, 113]:
        rect(190, y, 420, 19, 2, WHITE)
    car(403, 271, 1.14, GOLD)
    end('车库', '黄色汽车停在卷帘门升起的车库里。', '车也有自己的小房间，开门停车进车库。')

    c = scene('mansion')
    oval(400, 245, 345, 55, LEAF)
    c.house(400, 233, 538, 141)
    c.house(400, 245, 227, 165, roof=BLUE)
    c.steps(350, 450, 245, 3, 12)
    for x in (165, 612):
        c.bush(x, 255, 61, WHITE)
    end('豪宅', '山坡上一座大宅有宽大的两翼和花丛环绕的台阶。', '房间多，花园大，沿着台阶走进豪宅。')

    scene('barn', PEACH)
    ground()
    path('M201 274V111L262 43L400 20L537 43L598 111V274Z', RED)
    rect(275, 116, 250, 157, 2, OAK)
    line('M275 117l250 151M275 268l250 -151M400 116v152', MILK, 12)
    rect(361, 55, 78, 39, 2, INK)
    for x, y in ((500, 225), (592, 225), (553, 173)):
        rect(x, y, 91, 52, 8, GOLD)
        line(f'M{x+24} {y}v52m43 0v-52', OAK, 6)
    end('谷仓', '红谷仓的交叉木门外堆着三捆干草。', '把田里的干草捆起来，搬进谷仓。')

    scene('theater', LILAC)
    rect(113, 25, 574, 242, 19, INK)
    rect(152, 49, 496, 161, 5, WHITE)
    path('M373 77L458 128L373 180Z', RED)
    for i in range(6):
        rect(142+i*87, 219, 77, 70, 21, RED)
    end('电影院', '一排红座椅朝着有播放符号的大银幕。', '坐在红椅子上等新电影开场。')

    scene('museum')
    columns()
    for a in [0, 60, 120]:
        at(400, 147, 1, a)
        oval(0, 0, 71, 28, BLUE)
        oval(0, 0, 62, 21, WHITE)
        close()
    dot(400, 147, 15, RED)
    end('博物馆', '科学博物馆的白柱之间展示着原子模型。', '走进科学博物馆，看大大的原子模型。')

    scene('university')
    ground()
    block(115, 106, 570, 151, RED, 8)
    block(318, 38, 164, 222, OAK)
    clock(399, 92, 110)
    path('M243 196L400 138L557 196L400 251Z', INK)
    line('M400 194h105v70', GOLD)
    dot(505, 266, 12, GOLD)
    end('大学', '红砖钟楼前有一顶带金色流苏的学士帽。', '大学毕业那天，戴上方方的学士帽。')

    c = scene('kindergarten', PEACH)
    c.house(290, 257, 264, 131, GOLD, RED, BLUE, 1)
    line('M468 262V122h68v140M469 173h63M469 212h63', TEAL, 12)
    line('M526 122C609 123 584 263 697 263', RED, 28)
    c.ball(377, 263, 35, 'basket')
    end('幼儿园', '彩色小楼前有红滑梯和一只小皮球。', '小朋友上幼儿园，排队玩滑梯。')

    c = scene('campus')
    ground()
    path('M384 171H416L481 290H319Z', SAND)
    for x in (189, 610):
        block(x-87, 90, 174, 144, RED, 3)
    c.house(400, 183, 152, 108, roof=BLUE, floors=1)
    c.book(400, 121, 48, 43, opened=True)
    for x in [290, 510]:
        tree(x, 272, TEAL, .68)
    end('校园', '校园小路穿过两排教学楼，通向有书本标志的图书馆。', '教学楼、绿地和图书馆都在校园里。')

    scene('gym', LILAC)
    line('M199 269V70M600 269V70M157 270H241M559 270H642', BLUE, 17)
    line('M107 97H693', INK, 19)
    for x in [126, 160, 640, 674]:
        rect(x-14, 30, 28, 133, 12, RED)
    line('M289 269v-64h222v64', INK, 18)
    line('M250 198h298', TEAL, 34)
    end('健身房', '健身房的杠铃架前摆着一张训练凳。', '每周去健身房，练练举杠铃。')

    scene('circus', PEACH)
    flag(400, 17)
    path('M400 62Q336 146 151 151V274H649V151Q464 146 400 62', RED)
    for x in (180, 316, 452, 588):
        path(f'M400 62L{x} 150v124h46V150Z', WHITE)
    path('M330 275Q389 253 400 166Q413 253 470 275Z', INK)
    line('M151 155H649', GOLD, 16)
    end('马戏团', '红白条纹的大帐篷顶上有一面小红旗。', '小旗飘，帐篷搭好，马戏团要开演啦！')


def columns():
    rect(206, 91, 388, 147, 0, WHITE)
    for x in (205, 259, 506, 560):
        rect(x, 91, 35, 154, 4, SAND)
    path('M141 94L400 17L659 94Z', RED)
    line('M173 241H627M139 262H661', INK, 16)


def bag(x, y, color=RED, s=1):
    at(x, y, s)
    line('M-24 -60v-11a24 24 0 0 1 48 0v11')
    rect(-42, -68, 84, 68, 7, color)
    close()


def road(y=230):
    rect(52, y, 696, 296-y, 16, INK)
    for x in range(97, 715, 108):
        rect(x, y+38, 58, 7, 2, WHITE)


def train(x, y, s=1):
    at(x, y, s)
    rect(0, 0, 430, 113, 35, WHITE)
    for i in range(7):
        rect(18+i*58, 15, 48, 43, 8, BLUE)
    rect(0, 69, 430, 21, 6, RED)
    line('M-49 115H475', INK, 11)
    close()


def railing():
    for x in range(180, 621, 40):
        line(f'M{x} 181v87', INK, 9)
    line('M162 180H638M162 269H638', INK, 15)


def zebra():
    rect(72, 110, 656, 163, 8, INK)
    for y in range(118, 260, 26):
        rect(338, y, 124, 16, 2, WHITE)


def track():
    for y in range(105, 290, 34):
        w = y-44
        line(f'M{400-w} {y}h{w*2}', OAK, 15)
    line('M365 86L228 289M435 86L572 289', INK, 16)


def streets():
    scene('urban')
    skyline()
    road()
    bus(224, 272, .71)
    end('城市的', '高楼密集，楼下的马路上开过一辆巴士。', '高楼挨着高楼，这就是城市里的景象。')

    c = scene('district', PEACH)
    water(198)
    for x in (170, 391, 612):
        c.house(x, 196, 162, 103, floors=1)
        c.bush(x+89, 195, 36)
    end('区', '河岸上成片的住宅之间点缀着绿树。', '沿河这一片住着许多人，是住宅区。')

    c = scene('center')
    skyline()
    oval(400, 227, 250, 69, LEAF)
    for x in (304, 496):
        tree(x, 247, TEAL, .68)
    c.bench(400, 259, 125, 32)
    line('M400 44v94m-28 -28 28 28 28 -28', RED, 19)
    end('中心', '箭头指向高楼环绕的中央公园。', '从四周往中间找，公园就在市中心。')

    c = scene('roof')
    rect(200, 202, 400, 81, 0, GOLD)
    path('M117 226L280 120H520L683 226Z', RED)
    line('M120 227H680', OAK, 15)
    c.cat(at=(395, 132), s=.82, shadow=False)
    end('屋顶', '小猫坐在红色的斜屋顶上。', '抬头看，猫坐在房子最上面的屋顶。')

    c = scene('balcony', PEACH)
    sun(682)
    rect(235, 27, 324, 236, 2, SEA)
    line('M399 27v204', WHITE, 14)
    c.table(392, 153, 206, 100, 'round')
    c.cup(365, 148, 1.8, RED)
    c.bowl(453, 149, 72, food=GOLD)
    c.plant(562, 244)
    railing()
    end('阳台', '晨光照着栏杆内的小桌，桌上摆着杯子和早餐。', '推开落地窗，在伸出屋外的阳台吃早饭。')

    scene('chimney')
    path('M94 279L264 167H525L707 279Z', RED)
    rect(382, 104, 95, 135, 4, OAK)
    rect(365, 94, 130, 32, 6, SAND)
    for x,y,r in [(425,70,17), (465,51,23), (524,46,30)]:
        dot(x, y, r, WHITE)
    end('烟囱', '屋顶上竖着一根砖烟囱，白烟从顶端冒出来。', '追着炊烟往下看，找到烟囱。')

    scene('staircase', LILAC)
    for i in range(6):
        rect(165+i*78, 238-i*34, 78, 49+i*34, 3, BLUE)
        line(f'M{197+i*78} {232-i*34}v-41')
    line('M159 208L624 25', OAK, 15)
    end('楼梯', '一段蓝色楼梯逐级升高，旁边装着斜扶手。', '脚下一级接一级，沿着楼梯往上走。')

    scene('elevator')
    rect(235, 35, 285, 250, 9, INK)
    for x in [254, 390]:
        rect(x, 100, 111, 185, 3, SEA)
    line('M379 85V48m-18 18 18 -18 18 18', GOLD)
    dot(569, 169, 29, RED)
    path('M554 176l15 -20 15 20', WHITE)
    end('电梯', '双扇门电梯上方亮着向上的箭头。', '按亮按钮，等电梯把我们送上楼。')

    scene('escalator', PEACH)
    line('M137 246H233L560 109H665', BLUE, 68)
    line('M137 224H233L560 87H665', INK, 19)
    line('M137 157H233L560 20H665', TEAL, 13)
    for x in (160, 625):
        dot(x, 239 if x==160 else 104, 10, WHITE)
    line('M305 242l157 -65m-36 -9 36 9 -16 34', RED, 13)
    end('自动扶梯', '蓝色扶梯斜着升向上层，扶手在两头转平。', '站在台阶上扶稳，扶梯自己往上走。')

    c = scene('corridor', PEACH)
    path('M101 28H699L479 98H321Z', WHITE)
    path('M100 289L322 199H478L700 289Z', SAND)
    for x,w,h,y in [(160,94,200,266),(287,41,106,211),(495,41,106,211),(622,94,200,266)]:
        c.door(x,y,w,h,col=TEAL)
    line('M400 274V183m-20 18 20 -18 20 18', WHITE)
    end('走廊', '长长的走廊向前延伸，两侧各有两扇教室门。', '从教室出来，沿走廊走到下一间。')

    c = scene('entrance')
    c.house(400, 219, 266, 128, floors=1)
    for x in (210, 590):
        rect(x-36, 92, 72, 184, 6, RED)
        rect(x-46, 71, 92, 26, 5, INK)
    line('M99 274V133M156 274V133M100 167H169M644 274V133M700 274V133M633 167H700')
    line('M400 292V232m-29 22 29 -22 29 22', TEAL, 12)
    end('入口', '箭头穿过两根红门柱之间，指向里面的教学楼。', '从这里走进去，两根门柱之间就是入口。')

    scene('cellar', PEACH)
    rect(189, 76, 425, 205, 12, INK)
    line('M93 65h614', OAK, 20)
    for i in range(5):
        rect(212+i*22, 82+i*39, 42, 189-i*39, 2, SAND)
    for x,y in [(424,220),(532,220),(478,131)]:
        for r,col in [(50,OAK),(42,SAND),(9,OAK)]:
            dot(x,y,r,col)
    end('地窖', '沿台阶走到地面下，地窖里堆着木酒桶。', '往地下走，凉凉的地窖用来存酒。')

    scene('tunnel')
    path('M101 269L320 29L409 80L497 37L724 269Z', TEAL)
    rect(294, 93, 216, 174, 77, INK)
    rect(294, 175, 216, 94, 0, INK)
    line('M356 234L272 294M444 234L528 294',INK,16)
    rect(331, 122, 141, 114, 27, WHITE)
    rect(344, 136, 116, 48, 11, BLUE)
    for x in (357,444):
        dot(x,209,13,GOLD)
    end('隧道', '亮着灯的火车正从山下黑色的洞口驶出。', '穿进山肚子，从隧道另一头出来。')

    scene('highway')
    sun()
    path('M369 52H431L705 294H95Z', INK)
    line('M400 71v16m0 24v32m0 38v90', WHITE, 9)
    car(497, 253, .62)
    car(350, 151, .24, GOLD)
    end('公路', '两辆汽车行驶在伸向远方的宽阔公路上。', '沿着长长的公路，开车去远方。')

    scene('road')
    zebra()
    car(179, 201, .62)
    car(614, 242, .62, TEAL)
    line('M400 65H213l19 -21M213 65l19 21M400 65h187l-19 -21M587 65l-19 21', RED, 13)
    end('马路', '马路上有车和斑马线，上方的箭头指向左右两边。', '过马路之前，先向两边看。')

    scene('pavement', PEACH)
    road(179)
    for x in range(71, 705, 81):
        rect(x, 101, 77, 75, 3, SAND)
    car(572, 281, .69, BLUE)
    walker(271, 152, .63)
    end('人行道', '行人沿着方砖铺成的人行道走，旁边车道上开着汽车。', '人走砖铺的人行道，车走旁边的车道。')

    scene('lane')
    oval(400, 219, 330, 77, LEAF)
    path('M355 146Q565 166 406 223Q355 245 513 290H319Q243 225 375 201Q467 175 336 146Z', MILK)
    for x in (182, 578):
        tree(x,240)
    end('乡间小路', '树木之间有一条弯弯的乡间小路。', '顺着窄窄的小路，绕过田边的树。')

    scene('intersection')
    rect(82, 103, 636, 109, 6, INK)
    rect(333, 21, 134, 274, 6, INK)
    line('M400 260V180Q400 156 378 156H212l36 -31M212 156l36 31', GOLD, 18)
    end('十字路口', '两条道路交叉，黄色箭头在交叉处向左拐。', '两条路交成十字，到路口左转。')

    scene('parking')
    block(187, 27, 425, 140, TEAL, 5)
    rect(79, 168, 642, 116, 8, INK)
    for x in (97,296,500,702):
        line(f'M{x} 174v94', WHITE)
    for x in (197,601):
        car(x,263,.6,GOLD)
    end('停车位', '办公楼后有三格停车位，中间一格空着。', '白线围出一个空位，正好停车。')

    scene('cross')
    zebra()
    walker(405, 218, .92)
    dot(574, 67, 46, INK)
    dot(574, 67, 30, LEAF)
    end('横过', '绿灯亮了，行人走在横过马路的斑马线上。', '从马路这边走到那边，就横过了马路。')

    scene('construction')
    water(238)
    line('M209 242V184H85M586 242V184H701', BLUE, 30)
    line('M276 243V35M160 43H578L274 23', GOLD, 15)
    line('M458 49V111L373 147M458 111L545 147')
    rect(358,145,202,35,4,BLUE)
    end('建设', '桥身还没有接通，吊车正吊起一段桥梁。', '吊起一段，再接一段，大桥正在建设中。')

    c = scene('railway')
    c.house(184, 168, 154, 92, floors=1)
    tree(595, 204)
    track()
    end('铁路', '两根铁轨铺在一排枕木上，从校舍旁向远处延伸。', '两条铁轨一路并排，火车沿铁路跑。')

    scene('subway')
    skyline()
    rect(61, 130, 681, 166, 16, OAK)
    rect(81, 148, 635, 129, 50, INK)
    train(180, 154)
    end('地铁', '城市楼群下的地下隧道里开着一辆列车。', '地面上是高楼，地下跑的是地铁。')

    scene('skyscraper')
    block(179, 164, 442, 103, TEAL, 9, 2)
    block(317, 45, 166, 236, BLUE, 3, 6)
    line('M401 46V20')
    rect(323,61,154,32,5,GOLD)
    line('M515 209V78m-17 18 17 -18 17 18', RED, 12)
    end('摩天大楼', '中央高楼远高于两旁的楼，金色顶层接近天际。', '一路升到最高层，摩天大楼快碰到天了。')

    scene('avenue', PEACH)
    path('M346 65H454L665 277H135Z', INK)
    for i in range(3):
        for x in (294-i*90, 506+i*90):
            tree(x, 115+i*81, [GOLD, SAND, RED][i], .46+.34*i)
    end('林荫大道', '宽阔的大道两侧整齐地排列着金红色的树。', '两排树一路伸向远方，中间是大道。')


def wheel(x, y, r):
    dot(x,y,r,INK)
    dot(x,y,r*.52,WHITE)
    dot(x,y,r*.24,BLUE)


def wheels():
    for x in (-87,87):
        wheel(x,-31,31)


def car(x, y, s=1, col=RED):
    at(x,y,s)
    path('M-117 -62L-70 -140H44L100 -62Z',col)
    path('M-91 -77L-64 -129H34L74 -77Z', SKY)
    line('M-17 -130v58',col,11)
    rect(-142,-80,284,53,19,col)
    dot(122,-58,11,MILK)
    wheels()
    close()


def bus(x, y, s=1, col=GOLD):
    at(x,y,s)
    rect(-154,-155,308,131,24,col)
    for i in range(4):
        rect(-139+i*72,-137,64,61,9,INK)
    line('M-143 -62H142',WHITE)
    wheels()
    close()


def plane(x, y, s=1, a=-10):
    at(x,y,s,a)
    path('M-210 11L-247 -79H-211L-161 -24H118Q229 -23 239 18Q239 39 104 39H-141Z', WHITE)
    path('M-210 11L-247 -79H-211L-161 -24Z M113 -24Q164 -26 202 -8H119Z', BLUE)
    line('M-180 13H208',RED,9)
    path('M-36 10L-120 91H-61L46 10Z',BLUE)
    for i in range(8):
        dot(-126+i*29,-6,7,INK)
    close()


def face(x, y, s=1, hair=OAK):
    at(x,y,s)
    dot(0,0,55,hair)
    oval(0,7,49,46,SKIN)
    path('M-52 3Q-7 0 1 -28Q21 -5 52 -2Q41 -56 0 -53Q-41 -52 -52 3Z',hair)
    for i in (1,-1):
        dot(i*18,10,5,INK)
        oval(i*32,20,7,4,PINK)
    line('M-9 26q9 10 18 0',INK,4)
    close()


def walker(x,y,s=1, arms='M-53 -77L-19 -112M19 -112L51 -72', legs='M-43 0L-6 -56H7L41 0', col=RED):
    at(x,y,s)
    line(legs,WHITE,27)
    line(legs,INK,21)
    line(arms,SKIN,20)
    rect(-27,-127,54,81,18,col)
    face(0,-154,.68)
    close()


def boat(x,y,s=1,sail=False):
    at(x,y,s)
    line('M0 0V-144')
    if sail:
        path('M-114 -29L-10 -150V-29Z', WHITE)
        path('M11 -119L92 -29H11Z', GOLD)
    else:
        rect(-80,-69,101,55,4,WHITE)
        rect(-64,-59,69,30,6,BLUE)
        path('M2 -144L60 -129L2 -114Z',RED)
    path('M-152 -20H152L101 38H-98Z',INK)
    line('M-115 1H115',RED,10)
    close()


def light():
    line('M657 55V267',INK,16)
    rect(604,25,106,168,29,INK)
    dot(657,71,35,RED)
    dot(657,149,30,TEAL)


def pedal():
    line('M479 52l-51 156',INK,37)
    rect(362,174,141,79,14,INK)
    for x in range(379,498,25):
        line(f'M{x} 191v42',SEA,9)


def transport():
    scene('harbor', LILAC)
    water()
    path('M100 216L129 56H177L203 216Z',WHITE)
    rect(114,112,77,40,2,RED)
    rect(112,42,84,30,6,INK)
    line('M94 238H337',OAK,23)
    boat(450,201,.84)
    boat(613,249,.59)
    end('港口','两艘渔船回到灯塔旁的港口。','看见灯塔，船就快回到避风的港口了。')

    scene('dock', PEACH)
    sun(599,130)
    water(185)
    for x in (112,276):
        line(f'M{x} 136v120',OAK,29)
    line('M66 174H343',SAND,34)
    line('M279 134Q320 191 401 193',OAK)
    boat(511,210)
    end('码头','夕阳下，渔船系在伸入水中的木码头旁。','船靠着木平台，人在码头上船。')

    scene('bay')
    water(108)
    for x in (201,599):
        oval(x,145,149,91,TEAL)
    oval(400,202,232,88,SEA)
    boat(400,211,.74)
    end('海湾','两块陆地环抱一片蓝色水面，渔船泊在其中。','海水拐进陆地，两边抱住一片海湾。')

    scene('cab')
    road()
    car(380,268,1.54,GOLD)
    rect(301,24,113,43,10,INK)
    for i in range(4):
        rect(313+i*24,34,17,21,1,WHITE)
    bag(667,259,TEAL)
    end('出租车','有顶灯的黄色出租车停在行李旁。','认准车顶的小灯，打辆出租车去机场。')

    scene('lorry')
    road()
    for i in range(7):
        dot(161+45*i,118,43,TEAL if i%2 else LEAF)
    rect(111,119,379,110,8,SAND)
    rect(501,74,147,155,17,RED)
    rect(523,90,111,67,8,SKY)
    for x in [200,390,580]:
        wheel(x,226,42)
    end('卡车','红车头后面的长货斗装满了绿叶菜。','车头后面带个大货斗，卡车装货多。')

    scene('van', PEACH)
    block(152,51,216,218,TEAL,3,4)
    bus(466,264,1.19,WHITE)
    rect(286,85,267,122,13,WHITE)
    rect(381,109,76,69,4,SAND)
    line('M419 109v69',OAK)
    end('厢式货车','一辆画着纸箱图案的白色厢式货车停在楼外。','货物藏进封闭的大车厢，送货车来了。')

    scene('ambulance')
    rect(415,50,74,61,26,RED)
    bus(400,275,1.25,WHITE)
    rect(224,93,258,101,14,WHITE)
    line('M346 107v76M308 145h76',RED,28)
    line('M371 59l-32 -19M538 59l32 -19',GOLD,13)
    end('救护车','白车侧面有红色十字，车顶的警灯正在闪。','十字标记加上闪亮的警灯，救护车来了。')

    scene('yacht')
    sun(623)
    water()
    boat(397,230,1.35,True)
    end('游艇','一艘张着金白双色帆的小游艇在海上航行。','扬起帆，乘小游艇出海玩。')

    scene('vessel', PEACH)
    water(246)
    rect(179,98,116,101,7,WHITE)
    rect(198,54,41,51,5,INK)
    line('M192 118h90',BLUE,17)
    for x in (310,423,536):
        rect(x,97,109,99,3,TEAL)
        rect(x,150,109,44,3,GOLD)
    path('M80 189H718L640 265H160Z',INK)
    for i in range(9):
        dot(158+i*57,214,9,WHITE)
    end('船舶','一艘带烟囱的大船载着成排货箱驶入港口。','这么多货箱都装得下，好大一艘船！')

    scene('aeroplane')
    road()
    plane(418,138,1.09,-8)
    line('M114 194h91M73 214h86',BLUE,7)
    end('飞机','客机机头抬起，离开笔直的跑道。','展开机翼，飞机从跑道上飞起来。')

    scene('jet', LILAC)
    road()
    plane(383,134,.97,4)
    for x in (325,486):
        wheel(x,205,17)
    oval(297,169,60,28,INK)
    oval(255,169,16,24,SEA)
    line('M93 159h123M124 185h98',RED)
    end('喷气式飞机','喷气式飞机的发动机后拖着气流，起落轮已放下。','向后喷气，推着飞机向前飞。')

    scene('shuttle')
    block(565,39,129,187,TEAL,3,4)
    plane(200,98,.56)
    bus(391,283,.93)
    line('M337 76h176l-20 -18M513 76l-20 18M513 106H337l20 -18M337 106l20 18',RED,9)
    end('班车','飞机和旅馆之间画着双向箭头，下面停着一辆巴士。','机场到旅馆，班车定时来回跑。')

    scene('pilot')
    plane(561,156,.74)
    uniform(285, BLUE)
    rect(197,52,176,50,20,INK)
    line('M209 101h151',GOLD)
    wings(284,74)
    end('飞行员','飞机旁的飞行员戴着有金色双翼的制服帽。','帽子上有双翼，他负责驾驶飞机。')

    scene('vehicle')
    for x in range(160,670,48):
        line(f'M{x} 98v154')
    line('M135 118H665M135 207H665',INK,13)
    car(387,279,1.24,GOLD)
    line('M238 55L550 290',RED,22)
    end('车辆','大门前的车辆上画着一条禁止停车的红斜线。','小汽车也是车辆，别停在大门前。')

    scene('transport')
    train(113,54,.88)
    bus(494,273)
    bag(254,263,RED)
    end('交通运输','列车和巴士旁摆着一个红色提包。','上学可以乘巴士，也可以坐列车，都是公共交通。')

    scene('tire', PEACH)
    wheel(388,156,136)
    dot(388,156,93,MILK)
    for a in range(0,180,30):
        at(388,156,1,a)
        line('M0 -92V92',BLUE,5)
        close()
    dot(388,156,20,INK)
    line('M649 95L517 119l29 -31M517 119l35 18',RED,13)
    end('轮胎','箭头指向车轮最外面一圈厚厚的深色橡胶。','车轮外面这圈能充气的橡胶就是轮胎。')

    scene('passenger', LILAC)
    rect(242,42,311,251,54,BLUE)
    rect(312,165,171,123,37,GOLD)
    face(399,113,1.39)
    line('M509 128L316 276',INK,28)
    rect(314,246,44,39,6,RED)
    end('乘客','座位上的乘客把安全带斜系在胸前。','坐车的乘客，上车先系好安全带。')

    c = scene('vacation')
    sun(625)
    water(161)
    oval(380,247,296,48,GOLD)
    c.umbrella(313,133,127,hand=(313,250))
    c.ball(512,235,52,'plain',PINK)
    end('假期','海边的沙滩上有遮阳伞和彩球。','放暑假，撑起大伞去海边玩。')

    scene('depart')
    clock(164,76,270)
    train(238,153)
    line('M311 79H628l-32 -27M628 79l-32 27',TEAL,17)
    line('M102 195h112M143 228h69',RED)
    end('出发','钟指九点，火车沿着箭头方向驶离站台。','九点一到，列车开动，出发啦！')

    scene('drive')
    rect(149,42,502,233,80,BLUE)
    rect(168,59,464,146,65,WHITE)
    face(314,131,1.04)
    face(510,146,.76)
    dot(315,194,59,INK)
    dot(315,194,42,WHITE)
    for x in (260,370):
        dot(x,190,19,SKIN)
    line('M150 224h501',RED,49)
    end('开车','爸爸握着方向盘开车，孩子坐在一旁。','双手握好方向盘，开车送孩子上学。')

    scene('brake',PEACH)
    road()
    light()
    car(378,266,1.2)
    line('M84 205h93M112 165h97M136 225l44 9',RED,11)
    end('刹车','红灯亮着，汽车在信号灯前刹住了。','红灯亮，踩刹车，车停下。')

    scene('submarine')
    water(59)
    rect(334,96,105,79,19,GOLD)
    line('M383 119V31h47',INK,19)
    path('M244 198L116 136V246Z',RED)
    rect(194,130,459,144,72,GOLD)
    for x in (323,434,545):
        wheel(x,201,38)
    for x,y in [(594,96),(644,64),(668,116)]:
        dot(x,y,12,WHITE)
    end('潜水艇','黄色潜水艇沉在水下，潜望镜伸出水面。','船身潜进水里，只让潜望镜探出头。')

    scene('trailer', PEACH)
    bus(579,280,.89)
    boat(286,175,.88)
    line('M141 222H461',OAK,17)
    wheel(284,244,34)
    end('拖车','装着小船的拖车挂在汽车后面。','船上了岸，挂个带轮子的拖车拖着走。')

    scene('pedal')
    light()
    pedal()
    path('M141 141L203 59L311 139Q421 107 428 183L268 211Z',RED)
    line('M269 209L417 184',WHITE,13)
    end('踏板','红灯前，一只红鞋正踩向带条纹的刹车踏板。','脚底下踩得动的这块板，就是踏板。')

    scene('jeep',PEACH)
    sun(643)
    oval(386,253,330,51,GOLD)
    rect(196,61,322,133,9,TEAL)
    for x in (214,365):
        rect(x,81,132,73,4,SKY)
    rect(160,154,464,83,17,TEAL)
    for x in [247,535]:
        wheel(x,233,57)
    dot(598,181,16,WHITE)
    end('吉普车','方车身、大轮胎的绿色吉普车开在沙地上。','轮胎又大又厚，坐吉普车去沙漠探险。')



def uniform(x, col=INK, hair=INK):
    rect(x-103,174,206,115,36,col)
    path(f'M{x-51} 170h102l-51 87Z',WHITE)
    for y in [257,276]:
        dot(x,y,6,GOLD)
    face(x,122,1.23,hair)


def wings(x,y):
    line(f'M{x-35} {y}l35 7 35 -7',GOLD,8)
    dot(x,y,10,GOLD)


RAISED = 'M-72 -177L-52 -131L-18 -108M18 -108L52 -131L72 -177'
RUN_ARMS = 'M-64 -79L-50 -112L-18 -109M18 -109L51 -84L71 -118'
RUN_LEGS = 'M-72 -28L-40 -14L-7 -56H7L51 -49L45 0'


def run(x,y,s=1,col=RED):
    walker(x,y,s,RUN_ARMS,RUN_LEGS,col)


def racket(x,y,s,angle):
    at(x,y,s,angle)
    line('M-63 71L0 145L63 71M0 145V291',BLUE,18)
    line('M0 204V291',INK,28)
    oval(0,0,105,120,INK)
    oval(0,0,91,106,WHITE)
    for i in range(-3,4):
        h = (1-(i/4)**2)**.5
        line(f'M{i*22} {-102*h}v{204*h}M{-89*h} {i*26}h{178*h}', TEAL, 4)
    close()


def court():
    rect(88, 119, 624, 163, 8, TEAL)
    line('M99 200H700M400 120V282',WHITE,6)


def gold_cup(x,y,s=1):
    at(x,y,s)
    line('M-53 -157Q-133 -164 -120 -109Q-111 -72 -54 -69M53 -157Q133 -164 120 -109Q111 -72 54 -69',SAND,16)
    line('M0 -82V-18',GOLD,24)
    path('M-86 -187H86Q86 -49 0 -49Q-86 -49 -86 -187Z', GOLD)
    line('M-57 -165Q-56 -104 -32 -91',WHITE)
    line('M-92 -186H92',SAND,15)
    rect(-62,-32,124,32,6,INK)
    close()


def fish(x, y, s=1):
    at(x,y,s)
    path('M-35 0L-85 -26V26Z',RED)
    oval(0,0,52,31,GOLD)
    dot(30,-5,6,INK)
    close()


def sports():
    scene('pool')
    water(96)
    for y in (154,243):
        line(f'M220 {y}h471',WHITE,13)
        for x in range(256,690,50):
            line(f'M{x} {y}h16',RED,13)
    for x in (106,173):
        line(f'M{x} 174V71q0 -39 36 -33',INK,10)
    line('M106 87h67M106 122h67')
    end('游泳池','泳池边有下水梯，水面上拉着两条红白浮标线。','扶梯下水，沿着泳道游一个来回。')

    scene('climb')
    ground()
    tree(372,270,TEAL,1.32)
    line('M367 197L462 113M377 229L297 187',OAK,21)
    walker(302,222,.83,'M-19 -110L-47 -162M19 -110L79 -120','M-27 0L0 -56L54 -53L67 -25',GOLD)
    end('爬','孩子双手抓住树枝，一条腿已经抬起来了。','手抓牢，脚蹬稳，往树上爬。')

    scene('jog', PEACH)
    sun(239)
    ground()
    tree(542)
    run(361,260,.94)
    end('慢跑','晨光里，一个人在公园的树旁迈着小步跑。','早上绕公园跑，步子小，节奏慢。')

    scene('dive')
    water(249)
    line('M99 237V102H295',BLUE,19)
    at(352,70,1,123)
    walker(0,0,1,'M-17 -114L-26 -218M17 -114L25 -218','M-16 0L-6 -61H6L16 0')
    close()
    end('跳水','孩子离开跳板，双臂伸直，头朝水面跃去。','手臂先伸直，一头扎进水里。')

    scene('swimming')
    water(134)
    line('M339 179L270 88L371 51M433 180L606 151',SKIN,34)
    line('M222 177L391 171',RED,69)
    face(422,128,1.13)
    line('M367 137h109',BLUE,9)
    for x in (400,444):
        dot(x,137,18,INK)
        dot(x,137,12,SEA)
    for x in (100,312,524):
        path(f'M{x} 175q54 -33 106 0t106 0v49h-212Z',SEA)
        line(f'M{x} 175q54 -33 106 0t106 0',WHITE,9)
    end('游泳','泳者戴着泳镜，一条手臂高高抬起，另一条伸向水面。','手臂交替划水，游过一道道水波。')

    scene('skiing')
    path('M59 273L205 49L414 242L554 45L751 274Z',WHITE)
    at(410,236,.97,13)
    walker(0,0,1.03,RUN_ARMS,'M-36 0L-4 -30L-17 -60L37 -27L12 0')
    line('M-139 0H99q29 0 37 -23',BLUE,15)
    line('M-68 -84L-110 17M74 -119L40 20',INK,6)
    close()
    end('滑雪','雪山前，滑雪者撑着雪杖，脚下的长板向坡下滑。','脚踩长板，手撑雪杖，顺着雪坡滑。')

    c = scene('soccer')
    ground()
    rect(218,60,363,171,3,TEAL)
    line('M210 239V56H589V239',WHITE,19)
    c.ball(400,175,110)
    end('足球运动','绿茵场上，球门前有一个黑白足球。','看着球门，踢好脚下的黑白足球。')

    scene('tennis')
    court()
    racket(503,121,.68,57)
    dot(263,95,39,GOLD)
    line('M262 59Q298 93 262 130',WHITE,6)
    end('网球运动','网球场上，球拍正对着一颗黄色小球。','隔着球网，你一拍，我一拍。')

    scene('hockey')
    ground(WHITE)
    for x,a in [(168,1),(632,-1)]:
        group(f'translate({x} 49) scale({a} 1)')
        line('M0 0L63 183H163',BLUE if a==1 else RED,28)
        line('M118 171v24M140 171v24',INK,9)
        close()
    oval(400,242,45,20,INK)
    end('冰球','冰面上，两支弯头球杆争抢一块黑色圆饼。','弯杆一拨，扁扁的冰球贴着冰面跑。')

    c = scene('golf')
    ground()
    flag(594,65)
    line('M594 100V248',INK,6)
    oval(594,250,41,11,INK)
    line('M163 36L256 224',INK,16)
    line('M253 213l57 19',BLUE,32)
    c.ball(367,228,33,'plain')
    end('高尔夫球','球杆贴近草地上的白球，远处的小旗标出球洞。','挥杆，把小白球送进旗杆下的洞。')

    scene('boxing', PEACH)
    for x,sign in [(360,1),(440,-1)]:
        group(f'translate({x} 150) scale({sign} 1) rotate(23)')
        rect(-112,51,111,95,16,INK)
        rect(-124,-82,140,165,50,RED)
        oval(-113,30,31,47,RED)
        line('M-92 -43q18 -21 48 -15',WHITE,11)
        line('M-93 110h72',WHITE,14)
        close()
    line('M400 59V28M375 64l-18 -24M425 64l18 -24',GOLD,13)
    end('拳击','两只戴着红色拳套的拳头碰在一起。','双手套上厚拳套，举拳练拳击。')

    scene('gymnastics', LILAC)
    line('M153 257H649',OAK,29)
    line('M213 261V292M587 261V292',INK,14)
    walker(400,241,1.07,'M-110 -116H110','M-145 -71L0 -58V0',PINK)
    end('体操','体操选手在平衡木上单脚站立，双臂平展，另一条腿高高抬起。','展臂，抬腿，在平衡木上练体操。')

    scene('fishing')
    water()
    line('M161 242Q243 19 517 52',OAK,16)
    line('M517 52v152q0 28 -22 10',INK,5)
    dot(517,165,12,RED)
    fish(432,243,1.14)
    end('钓鱼','弯弯的鱼竿垂下细线，鱼正靠近水里的钩子。','钩子沉下水，静静等鱼儿上钩。')

    scene('skateboard', PEACH)
    for x in (270,528):
        wheel(x,239,37)
    line('M166 149Q179 204 266 204H534Q621 204 634 149',TEAL,32)
    for x in (258,428):
        path(f'M{x} 77h70v52l70 28v27h-140Z',RED)
        line(f'M{x} 178h137',WHITE)
    end('滑板','两只红鞋踩着一块两端翘起、下面带轮的长板。','脚踩板，轮子转，滑着去上学。')

    scene('bowling', LILAC)
    for x,y in [(415,42),(576,42),(496,68)]:
        at(x,y)
        path('M-31 191C-73 117 -6 112 -24 31C-34 -10 34 -10 24 31C6 112 73 117 31 191Z',WHITE)
        line('M-19 53h38M-20 75h40',RED,13)
        close()
    dot(293,189,98,BLUE)
    for x,y in [(310,142),(346,170),(298,183)]:
        dot(x,y,11,INK)
    end('保龄球','带三个指孔的蓝球前面竖着红白相间的球瓶。','手指扣进球孔，滚出去，撞倒球瓶！')

    scene('surfing')
    path('M68 278Q134 33 329 111Q222 113 316 201Q447 298 741 190V283Z',SEA)
    line('M292 109Q211 157 350 232',WHITE,15)
    oval(454,231,153,18,GOLD)
    walker(447,212,.98,'M-94 -126L-14 -107H14L94 -86')
    end('冲浪','浪花卷起，冲浪者张开双臂站在黄色冲浪板上。','脚踩冲浪板，跟着海浪往前冲。')

    scene('marathon',PEACH)
    road()
    for x,y,s,col in [(145,249,.51,BLUE),(250,263,.69,TEAL),(398,281,1,RED)]:
        run(x,y,s,col)
    flag(607,42)
    line('M607 90V260',INK)
    end('马拉松','几名选手跑在长长的公路上，前面有一面路标旗。','跑过一段又一段公路，马拉松是长跑。')

    c = scene('team')
    ground()
    for x in (267,400,533):
        walker(x,253,.96,RAISED,col=BLUE)
    c.ball(400,252,47)
    end('队','三个穿同色球衣的队员一起举手，前面有个足球。','穿同样的球衣，一起踢球，我们是一队。')

    scene('winner', LILAC)
    rect(165,217,470,71,6,BLUE)
    rect(317,170,166,118,5,GOLD)
    walker(399,171,.76,RAISED)
    dot(400,225,54,INK)
    gold_cup(400,272,.45)
    end('获胜者','举起双手的获胜者站在最高的金色领奖台上。','比赛结束，获胜者登上最高一级。')

    c = scene('kick')
    line('M163 75L321 220',BLUE,67)
    path('M235 195L310 126L344 164Q407 125 434 200L312 269Z',RED)
    line('M312 265L434 196',WHITE,14)
    line('M384 118l67 24M357 156l69 11',GOLD,9)
    c.ball(529,119,77,shadow=False)
    end('踢','红鞋向上摆，足球从脚尖飞了出去。','用脚一碰，球就被踢飞了。')

    c = scene('throw')
    walker(236,264,1.13,'M-19 -111L-67 -77M19 -111L81 -159')
    line('M354 87Q437 27 548 65',WHITE,13)
    c.ball(604,95,53,'basket',shadow=False)
    end('扔','孩子伸出一只手臂，球沿弧线飞向远处。','手臂往前一挥，把球扔出去。')

    scene('net')
    water(248)
    fish(392,183,1.5)
    for i in range(9):
        line(f'M{199+50*i} 62L{306+24*i} 247',INK,6)
    for j in range(6):
        line(f'M{199+21*j} {62+37*j}h{400-42*j}',TEAL,7)
    line('M199 62H600',OAK,18)
    end('渔网','横竖交错的网线兜住了一条鱼。','拉起一张网，鱼儿从水里上来了。')

    c = scene('racket', PEACH)
    racket(492,134,.81,67)
    c.glint(565,75,23)
    end('球拍','一支新球拍有椭圆形网面和长长的握柄。','握住长柄，用网面击球。')

    scene('runner')
    rect(117,219,574,74,8,RED)
    for x in (205,592):
        line(f'M{x} 262V105',INK,11)
    run(403,266,1.22,BLUE)
    line('M205 122L381 164M424 164L592 122',GOLD,21)
    end('赛跑选手','蓝衣选手冲过终点，黄色终点带从中间断开。','冲过终点线，认准跑在前面的选手。')

    c = scene('trophy', LILAC)
    gold_cup(400,288,1.35)
    for x in (163,651):
        c.glint(x,97,33)
    end('奖杯','金色奖杯两侧有弯把手，旁边闪着光。','赢下决赛，把金灿灿的奖杯高高举起。')


def helmet(x, y, color):
    path(f'M{x-78} {y}q0 -84 78 -84q78 0 78 84Z',color)
    line(f'M{x} {y-79}v66',WHITE,14)
    line(f'M{x-90} {y}h180',color,21)


def crown(x, y, s=1):
    at(x,y,s)
    path('M-67 0L-89 -65L-34 -33L0 -84L34 -33L89 -65L67 0Z',GOLD)
    dot(0,-31,13,RED)
    line('M-66 -2h132',SAND,9)
    close()


def wrench(x,y,s=1):
    at(x,y,s,32)
    line('M0 1V173',BLUE,33)
    dot(0,164,30,BLUE)
    dot(0,164,14,WHITE)
    path('M-19 -59V-3H19V-59C96 -20 48 41 0 41S-96 -20 -19 -59',BLUE)
    close()


def canvas(x, y):
    line(f'M{x-96} {y+213}l96 -242 96 242',OAK,14)
    rect(x-99,y,198,159,4,WHITE)
    line(f'M{x-109} {y+160}h218',SAND,15)


def brush(x,y):
    line(f'M{x-65} {y+119}l60 -109',OAK,16)
    path(f'M{x-11} {y+9}q-27 -27 32 -55q13 55 -32 55',TEAL)


def hair(x):
    rect(x-91,69,182,208,73,OAK)


def statue(x,y,col):
    rect(x-100,y+134,200,50,4,SAND)
    line(f'M{x-110} {y+139}h220',OAK,11)
    path(f'M{x-104} {y+134}q0 -72 78 -78v-30h52v30q78 6 78 78Z',col)
    oval(x,y+7,55,66,col)
    path(f'M{x-55} {y+5}q32 -27 53 -31q23 24 56 28q-11 -57 -57 -58q-46 1 -52 61',INK)
    line(f'M{x-27} {y+12}h13m29 0h13m-41 29h24',INK,6)


def jobs():
    c = scene('fireman')
    for x in (160,272):
        line(f'M{x} 50v237',OAK,17)
    for y in range(66,282,51):
        line(f'M160 {y}h112',SAND,14)
    c.cat('peek',(215,69),s=.59)
    uniform(439,RED)
    helmet(439,110,RED)
    line('M344 244h64M469 244h66',GOLD,18)
    end('消防员','戴红色头盔的消防员身边有一架梯子，梯顶露出小猫的脑袋。','戴好头盔，架起长梯，消防员来救猫。')

    c = scene('architect',PEACH)
    uniform(253,TEAL)
    helmet(253,106,GOLD)
    rect(368,64,294,212,6,BLUE)
    line('M406 229V158L516 93L625 158V229ZM490 229v-56h51v56',WHITE,6)
    c.pencil((575,205),(693,88),w=24)
    end('建筑师','建筑师戴着安全帽，身旁的蓝图上画着一栋房子。','新楼还没盖，建筑师已经把它画在图上了。')

    scene('mechanic', LILAC)
    car(237,265,1.12)
    uniform(551,TEAL)
    rect(480,52,145,47,17,BLUE)
    line('M456 94H612',BLUE,16)
    wrench(441,94,.88)
    end('修理工','戴蓝帽的汽车修理工旁边有扳手和汽车。','带上扳手，修理工来修车。')

    scene('waiter',PEACH)
    uniform(292)
    path('M249 178L337 214V178L249 214Z',RED)
    line('M373 226L439 190',INK,35)
    at(525,158,1,8)
    rect(-92,-112,184,224,9,TEAL)
    rect(-78,-98,156,196,6,WHITE)
    for i in range(3):
        dot(-46,-66+i*64,18,[RED,GOLD,TEAL][i])
        line(f'M-9 {-66+i*64}h65',INK)
    close()
    dot(446,193,21,SKIN)
    end('男服务员','戴红色领结的男服务员递来一本图文菜单。','刚坐下，男服务员就把菜单递过来了。')

    c = scene('waitress',LILAC)
    hair(265)
    uniform(265,TEAL,OAK)
    line('M336 226L429 213',TEAL,35)
    dot(432,210,19,SKIN)
    line('M396 195H679',INK,19)
    for x in (476,597):
        c.cup(x,184,3,kind='glass',drink=SEA)
    end('女服务员','女服务员用托盘端来两杯水。','认准托盘上的两杯水，女服务员来送水了。')

    scene('king',LILAC)
    at(277,79,.75)
    spires()
    close()
    uniform(269,BLUE)
    crown(269,104)
    path('M202 120Q206 218 269 238Q333 218 336 120Q317 164 269 165Q221 164 202 120',OAK)
    end('国王','戴金冠、留胡子的国王身后有一座城堡。','看见金冠和城堡，想起住在里面的国王。')

    scene('queen', PEACH)
    hair(380)
    uniform(380,RED,OAK)
    crown(380,108)
    line('M459 222L525 184L548 108',RED,36)
    oval(552,94,23,34,SKIN)
    line('M593 94l41 -13M592 120l31 18',GOLD,12)
    at(0,28)
    railing()
    close()
    end('女王','戴王冠的女王站在阳台栏杆后向外挥手。','抬头看，女王在阳台上挥手。')

    c = scene('princess',LILAC)
    hair(400)
    path('M219 284L349 139H451L581 284Z',PINK)
    path('M322 284L400 160L478 284Z',WHITE)
    face(400,118,1.16)
    crown(400,80,.7)
    for x in (237,553):
        c.glint(x,122,30)
    end('公主','一位戴着小王冠的公主穿着粉红色蓬蓬裙。','穿粉裙，戴小王冠，变成故事里的公主。')

    scene('painter')
    water(180)
    canvas(534,72)
    rect(448,154,172,65,4,SEA)
    dot(533,124,26,GOLD)
    uniform(256,BLUE)
    oval(246,68,91,30,RED)
    brush(424,121)
    end('画家','戴红帽子的画家在湖边架起画架，画布上有湖水和太阳。','带上画笔和画架，画家去湖边写生。')

    scene('artist',PEACH)
    rect(119,29,566,257,3,WHITE)
    tree(524,258,TEAL,1.14)
    walker(307,275,1.23,'M-18 -110L-60 -67M18 -110L81 -85',col=BLUE)
    brush(470,63)
    end('画家','画家举着画笔，在白墙上画了一棵绿树。','画布也可以是一面墙，画家把树画上去。')

    c = scene('rescue')
    tree(552,258,TEAL,1.25)
    line('M553 196L437 144',OAK,23)
    c.cat(at=(430,150),s=.83,shadow=False)
    walker(277,278,1.11,'M-19 -101L-56 -49M19 -101L112 -132')
    at(278,98,.57)
    helmet(0,0,RED)
    close()
    end('救援','消防员向树枝上的小猫伸出手。','伸手把遇险的小猫救下来。')

    scene('push',PEACH)
    car(491,272,1.18,TEAL)
    walker(212,271,1.11,'M-15 -110L98 -76M15 -106L104 -63')
    line('M362 56h239l-26 -23M601 56l-26 23',RED,14)
    end('推','一个人从后面伸手推车，箭头朝前。','手往前用力，让车离自己越来越远。')

    c = scene('pull')
    group('translate(800 0) scale(-1 1)')
    c.door(280,281,172,250,opened=True)
    close()
    walker(269,268,1.03,'M-15 -108L-50 -79M17 -108L107 -90')
    dot(379,175,13,SKIN)
    line('M440 66H302l26 -24M302 66l26 24',RED,15)
    end('拉','一个人握住门把手拉开门，箭头指向自己。','往自己这边用力，把门拉开。')

    c = scene('serve',PEACH)
    clock(202,84,-30)
    uniform(576,TEAL)
    line('M293 217h240',INK,22)
    line('M548 252l-101 -14',TEAL,30)
    c.cup(475,207,2,RED)
    c.bowl(369,207,108,food=GOLD)
    end('供应餐食','时钟指向十一点，服务员托着一碗早餐和一个杯子。','到十一点，餐厅还供应早饭。')

    scene('fix')
    for x in (236,534):
        dot(x,197,85,INK)
        dot(x,197,69,WHITE)
    line('M237 195L299 86H485L535 194M299 86L393 195H237M393 195L485 86L461 44H431M298 86L280 51',TEAL,15)
    line('M249 47h73',INK,17)
    wrench(656,106,1.01)
    end('修理','自行车后轮旁有一把蓝色扳手。','拿起扳手，让坏掉的自行车重新跑起来。')

    scene('destination',PEACH)
    path('M492 24H513Q518 171 636 274H560Q508 161 450 274H373Q487 157 492 24',INK)
    line('M431 190H576M466 129H541',OAK,14)
    bag(236,270,TEAL,1.6)
    path('M232 167Q127 28 232 28Q337 28 232 167',RED)
    dot(232,78,23,WHITE)
    end('目的地','旅行包上方有定位标记，旁边是巴黎的埃菲尔铁塔。','想去巴黎，就把巴黎设为旅行的目的地。')

    scene('hike')
    path('M65 270L243 39L389 178L517 37L733 270Z',TEAL)
    path('M443 118L517 37L585 117L531 96L498 119Z',WHITE)
    rect(297,133,69,101,18,GOLD)
    walker(372,269,1.18,'M-16 -112L-67 -69M16 -110L69 -96')
    line('M460 133L437 282',OAK,12)
    end('徒步旅行','徒步者背着黄色背包，拄着登山杖走在山间。','背包上肩，拿起手杖，一步一步走进山里。')

    scene('whistle',LILAC)
    dot(240,176,54,INK)
    dot(240,176,35,WHITE)
    rect(321,87,270,87,16,RED)
    dot(362,165,113,RED)
    dot(362,165,64,OAK)
    rect(436,86,56,35,2,INK)
    line('M625 119l77 -2M619 74l57 -32M620 161l65 31',GOLD,16)
    end('哨子','红哨子的吹口旁画着三道金色声波。','裁判把哨子一吹，比赛结束！')

    scene('cheer', PEACH)
    for x,col in [(220,TEAL),(574,BLUE),(400,RED)]:
        walker(x,282,1.08,RAISED,col=col)
        line(f'M{x} 49V24m-46 38 -12 -20m100 20 12 -20',GOLD,12)
    end('欢呼','三位球迷同时举起双臂，头顶画着欢呼的声浪。','球队一进场，大家举起双手欢呼！')

    scene('monument')
    ground()
    path('M320 234L352 65L400 21L448 65L480 234Z',WHITE)
    path('M400 21L448 65L480 234H400Z',BLUE)
    line('M306 234H495M264 254H540',INK,19)
    for x in (188,244,566,622):
        walker(x,273,.48,col=TEAL)
    end('纪念碑','广场上的高大石碑有宽阔的底座，游客聚在两旁。','仰头看这座石碑，记住值得纪念的事。')

    scene('statue',PEACH)
    ground()
    statue(400,97,TEAL)
    end('雕像','广场中央的石座上立着一尊青铜色半身像。','把人的模样雕出来，立在广场上。')

    scene('mosque')
    ground()
    for x in (178,622):
        rect(x-20,82,40,174,4,WHITE)
        path(f'M{x-31} 82l31 -65 31 65Z',TEAL)
        line(f'M{x-29} 123h58',GOLD,10)
    path('M269 168a131 131 0 0 1 262 0Z',TEAL)
    rect(238,167,324,100,3,WHITE)
    for x in (316,400,484):
        rect(x-28,179,56,88,26,BLUE)
    end('清真寺','大圆顶的清真寺两侧各有一座细高的尖塔。','抬头看圆顶和高塔，想起旅途中参观的清真寺。')

    scene('fort',PEACH)
    oval(400,248,329,48,LEAF)
    rect(206,118,388,132,0,OAK)
    for x in (180,490):
        rect(x,84,136,166,5,SAND)
        for j in range(3):
            rect(x+52*j,49,32,49,2,SAND)
        rect(x+53,128,28,61,14,INK)
    rect(360,170,80,82,29,INK)
    flag(397,58)
    end('堡垒','山顶堡垒的厚墙两头有方形塔楼，墙头有城垛。','厚石墙，方塔楼，守住山顶的堡垒。')

    c = scene('magician', LILAC)
    uniform(229)
    line('M278 255L467 75',INK,22)
    line('M427 113L467 75',WHITE,22)
    for x in (526,574):
        oval(x,90,19,66,WHITE)
        oval(x,89,10,49,PINK)
    oval(550,147,68,58,WHITE)
    for x in (522,578):
        dot(x,141,6,INK)
    dot(550,152,9,PINK)
    rect(461,179,178,104,12,INK)
    line('M458 199h185',RED,24)
    line('M421 170h258',INK,21)
    c.glint(463,72,22)
    end('魔术师','魔术师一挥魔杖，黑礼帽里冒出一只白兔。','礼帽里藏着什么？魔术师变出一只兔子！')

    scene('clown',PEACH)
    for x in (282,518):
        for y in (133,191):
            dot(x,y,52,RED)
    face(400,148,1.92,BLUE)
    dot(400,178,26,RED)
    path('M330 99L413 21L466 99Z',GOLD)
    dot(414,34,18,TEAL)
    path('M312 233L488 289V233L312 289Z',BLUE)
    dot(400,264,22,GOLD)
    end('小丑','小丑有红色卷发和圆圆的红鼻子，戴着一顶尖帽子。','一戴上大红鼻子，小丑就把大家逗笑了。')


def draw():
    buildings()
    streets()
    transport()
    sports()
    jobs()
