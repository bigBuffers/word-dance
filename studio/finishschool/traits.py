"""Scenes for adjectives, adverbs and everyday ideas in the final school set."""
from common import end, oval, rect, path, group, close
from basic500.ideas import (
    N, R, G, Y, B, L, W, D, P, S, M, H, V, A, F, scene, at, dot, stroke, arrow,
    check, cross, tree, house, shop, sun, moon, heart, cat, heads, clock,
    calendar, bolt, bank, flag, coin, pin,
)
from basic500.living import star, drop, bird, leaf, flower, toast, egg
from basic500.places import walker, run, car, block, train, plane, boat, bag, crown, gold_cup
from school500.actions import (
    page, phone, envelope, bubble, talk, piano, note, key, sprout,
)
from school500.world import skyline, earth, magnify, plate
from school500.people import (
    bust, face, thought, doctor, plus, medal, rays, SKIN, TAN, PINK, GREY, HAIR,
)
from school500.qualities import (
    person, mark, cloud, open_book, bowl, sportsball, fruit, snow, sleep,
    mountains, test_sheet, dog, thermometer, sound, FOG, DARK, ICE, MELON,
)

SEA = '#13A7CA'
OAK = '#C57538'
NIGHT = '#435397'
NAVY = '#133896'


def ring(x, y, radius, col=R, width=9):
    stroke(f'M{x-radius} {y}a{radius} {radius} 0 1 0 {radius*2} 0a{radius} {radius} 0 1 0 {-radius*2} 0', col, width)


def sparkles(x, y, s=1, col=Y):
    at(x, y, s)
    for dx, dy, r in [(0, 0, 29), (-38, 31, 13), (39, -27, 14)]:
        star(dx, dy, r, col)
    close()


def sea(y=210):
    rect(56, y, 688, 299-y, 11, SEA)
    for i in range(6):
        stroke(f'M{101+i*108} {y+25+i%2*25}h62', S, 7)


def film(x, y, s=1, col=N):
    at(x, y, s)
    rect(-132, -90, 264, 180, 8, N)
    for i in range(8):
        for yy in (-80, 64):
            rect(-118+i*31, yy, 18, 15, 3, W)
    rect(-122, -55, 244, 110, 3, col)
    path('M-26 -41L44 0 -26 41Z', W)
    close()


def banner(x, y, s, nation):
    """National colours in the context of languages, places and food."""
    at(x, y, s)
    rect(-94, -64, 188, 128, 4, N)
    rect(-90, -60, 180, 120, 0, W)
    if nation in ('fr', 'it'):
        rect(-90, -60, 60, 120, 0, NAVY if nation == 'fr' else G)
        rect(30, -60, 60, 120, 0, R)
    elif nation == 'jp':
        dot(0, 0, 36, '#B71442')
    elif nation == 'pl':
        rect(-90, 0, 180, 60, 0, '#D21942')
    elif nation == 'es':
        rect(-90, -60, 180, 120, 0, R)
        rect(-90, -30, 180, 60, 0, Y)
    else:
        for j, c in enumerate([W, NAVY, R] if nation == 'ru' else ['#171723', '#E22B22', Y]):
            rect(-90, -60+j*40, 180, 40, 0, c)
    close()


def signal(x, y, s=1, col=R):
    at(x, y, s)
    path('M-78 45L-64 -52C-48 -130 48 -130 64 -52L78 45Z', col)
    stroke('M-35 -32Q-35 -60 -12 -64', W, 12)
    rect(-98, 42, 196, 40, 11, N)
    stroke('M-115 -50L-146 -68M-80 -96L-99 -124M0 -123V-151M80 -96L99 -124M115 -50L146 -68', col, 14)
    close()


def target(x, y, s=1):
    at(x, y, s)
    for i in range(5):
        dot(0, 0, 95-19*i, (R, W)[i%2])
    close()


def scales(x, y, s=1):
    at(x, y, s)
    stroke('M-50 94H50M0 90V-79M-93 -59H93', N, 13)
    dot(0, -59, 15, OAK)
    for xx in (-85, 85):
        at(xx, 0)
        stroke('M-41 24L0 -55 41 24', N, 7)
        path('M-50 17H50Q42 63 0 63Q-42 63 -50 17Z', Y)
        close()
    close()


def monitor(x, y, s=1, col=W):
    at(x, y, s)
    stroke('M0 62V120M-67 120H67', N, 18)
    rect(-170, -105, 340, 204, 14, N)
    rect(-157, -92, 314, 177, 7, col)
    close()


def table(x, y, s=1):
    at(x, y, s)
    stroke('M-141 0V69M141 0V69', D, 21)
    rect(-182, -8, 364, 30, 8, OAK)
    close()


def plant(x, y, s=1):
    at(x, y, s)
    oval(0, 0, 83, 16, D)
    sprout(0, 2, 1.21)
    close()


def pencil(x, y, s=1, angle=30):
    at(x, y, s, angle)
    rect(-17, -105, 34, 178, 6, Y)
    rect(-17, -105, 34, 24, 6, R)
    rect(-17, -81, 34, 13, 0, FOG)
    path('M-17 70H17L0 114Z', OAK)
    path('M-7 96H7L0 114Z', N)
    close()


def daily():
    scene('human', M)
    walker(389, 284, 1.29, 'M-90 -92L-19 -112M19 -112L90 -92', col=B)
    bowl(170, 266, .88)
    drop(194, 89, 28)
    sleep(614, 178, .81)
    end('人，人类', '一个人张开双臂，两边有食物、水滴和床。', '能吃饭、喝水、睡觉，是每个人的基本需要。')

    scene('local', H)
    house(201, 261, 1.12)
    shop(546, 264, .99, G)
    stroke('M259 277H430', D, 7)
    for i in range(3):
        fruit(456+44*i, 220, .48, [G, R, Y][i])
    pin(202, 105, .72)
    end('当地的', '家旁边就有一家卖水果的小店，位置标记在屋顶上方。', '走出家门几步路，就到本地的水果市场。')

    scene('true', S)
    calendar(111, 53, .91, [7, 14])
    arrow(145, 169, 29, 90, N)
    mark(548, 142, 1.44)
    dot(627, 220, 56, W)
    check(627, 220, 1.1)
    end('真实的，确实的', '日历上同一列的两天被标红，问号旁出现绿勾。', '真的晚一周吗？看看日历，核实一下。')

    scene('ever', V)
    person(217, 184, .73, 'oh', G, trim='long')
    thought(473, 143, 1.58)
    at(451, 187, .77)
    for i in range(3):
        rect(-74+i*13, -36-i*31, 148-26*i, 33, 4, R)
        path(f'M{-102+i*12} {-34-i*31}h{204-24*i}l{-41+i*6} -25h{-122+i*12}Z', NAVY)
    stroke('M0 -123V-142', Y, 9)
    close()
    mark(686, 149, 1.3)
    end('曾经', '女孩回想过去，脑海里浮现出北京天坛的三层圆顶和问号。', '从以前到现在，有没有哪一次去过北京？')

    scene('however', H)
    run(198, 276, 1.16)
    arrow(319, 176, 148, 0, B)
    cross(396, 174, 1.31)
    cloud(604, 120, 1.09, FOG, 3)
    end('然而，可是', '路上有人往外跑，前方的箭头被叉号截住，右边下起了雨。', '本想出门，可是下雨打断了计划。')

    scene('recent', M)
    calendar(110, 56, .92, range(14, 28), B)
    film(552, 188, 1.1, P)
    clock(641, 82, .53, 3)
    end('最近的', '日历的最后两行着色，旁边有电影胶片和时钟。', '从今天往前数几周，想想看过的电影。')

    scene('general', V)
    for i in range(5):
        bust(136+i*132, 194, .91, [P, B, R, G, D][i], ['crop', 'bob', 'curl', 'braid', 'elder'][i])
        bubble(150+i*130, 81, .54)
        if i == 3:
            mark(540, 81, .46)
        else:
            check(150+i*130, 81, .56)
    end('普遍的', '五人发表看法，其中四人的气泡里是绿勾。', '听听大家怎么想，多数人都赞成。')

    scene('truth', A)
    rect(128, 54, 229, 224, 6, N)
    rect(144, 69, 197, 193, 4, S)
    stroke('M242 74V260M145 162H334', N, 12)
    stroke('M221 114L284 147 247 197M286 146L299 99M284 147L325 212', W, 10)
    person(592, 206, .58, 'shame', P)
    bubble(470, 94, .94, W, True)
    sportsball(470, 93, .59)
    end('真相，事实', '窗玻璃碎了，孩子低下头，话框里出现一只足球。', '说出玻璃究竟是怎么被球打破的。')

    scene('example', S)
    for i, c in enumerate((R, G, Y)):
        fruit(142+i*74, 169-i%2*44, .8, c)
    path('M76 192H348Q323 272 212 272Q103 272 76 192Z', W)
    arrow(370, 159, 91, 0, N)
    dot(602, 156, 112, W)
    fruit(603, 169, 1.46)
    end('例子', '一筐不同颜色的苹果旁边，箭头指向单独拿出来的红苹果。', '要举个水果的例子？拿出这颗苹果。')

    scene('else', F)
    plate(223, 159, .98)
    egg(225, 161, .79)
    plus(404, 158, .97, G)
    bowl(572, 265, .89)
    mark(583, 86, 1.07)
    end('别的，另外的', '已有一盘煎蛋，加号后面是一碗汤和问号。', '除了盘里的煎蛋，还想要点别的吗？')

    scene('politics', S)
    bank(401, 232, .83)
    open_book(401, 239, .82, N)
    scales(151, 177, .7)
    for dx in (-1, 0, 1):
        heads(658+dx*51, 237-abs(dx)*32, .79, [B, R, G][dx+1])
    end('政治学', '摊开的书本后面有议事厅、天平和人群。', '从书本里了解政府如何运作，公民怎样参与。')

    scene('bit', H)
    bust(171, 133, 1.32, G, 'bob', 'talk')
    talk(365, 91, .78)
    talk(616, 91, .78)
    stroke('M311 230H680', FOG, 24)
    stroke('M311 230H548', G, 24)
    dot(549, 230, 23, N)
    arrow(619, 177, 68, 180)
    end('一点儿，稍微', '说话的人旁边是语速滑杆，短箭头让滑块往回移一点。', '语速只调慢一点点，就听得更清楚了。')

    scene('unit', V)
    open_book(350, 162, 1.71, B)
    for j in range(6):
        rect(534, 39+j*39, 96 if j == 4 else 46, 30, 9, R if j == 4 else N)
    arrow(729, 210, 75, 180)
    end('单元', '课本书边有六个分隔标签，第五个红色标签特别长。', '一本书分成几部分，翻到第五单元。')

    scene('task', M)
    page(204, 161, 1)
    check(261, 88, .83)
    at(509, 165, .96, 21)
    stroke('M0 -125V34', D, 19)
    path('M-44 19H44L83 109H-83Z', Y)
    stroke('M-44 17H44', R, 16)
    for x in (-54, -25, 5, 35):
        stroke(f'M{x} 108l6 -33', OAK, 8)
    close()
    sparkles(688, 201)
    end('任务', '清单的第一项打了勾，旁边放着扫帚。', '对着清单，一件一件完成今天要做的事。')

    scene('senior', S)
    stroke('M402 140V165H168V205M402 165H633V205M402 165V204', N, 8)
    bust(402, 67, .85, N, 'crop', tie=True)
    for i, col in enumerate((P, R, G)):
        bust(168+i*232, 221, .69, col, ('bob', 'curl', 'braid')[i])
    arrow(578, 88, 103, 180)
    end('高级的，资深的', '公司组织图里，箭头指向上层戴领带的经理。', '沿着组织图往上看，找到高级经理。')

    scene('african', S)
    at(349, 34, .93)
    path('M-159 15L-30 -5 3 20 71 14 117 111 177 93 111 154 78 223 24 278 -29 278 -73 129 -161 132 -202 86Z', G)
    path('M127 197L155 171 148 234 120 250Z', G)
    stroke('M-124 67Q-47 18 1 105Q49 139 35 226', W, 7)
    for x, y in [(-123, 66), (1, 103), (35, 228)]:
        pin(x, y, .48)
    close()
    plane(619, 111, .52, 20)
    end('非洲的', '非洲大陆的示意轮廓上，白色旅行路线串起三个红色地点标记。', '沿着这块大陆旅行，途经好几个非洲国家。')

    scene('recently', H)
    calendar(84, 48, .68, [25, 26, 27])
    piano(475, 228, 1)
    note(512, 116, .8)
    note(641, 124, .94, G)
    end('最近，不久前', '日历末尾刚标出三天，琴键上方飘出音符。', '才刚开始学琴，第一节课离现在不远。')

    scene('advantage', M)
    walker(253, 283, .88, 'M-47 -90L-21 -111M20 -111L65 -167', col=G)
    walker(460, 283, 1.25, 'M-62 -112L-25 -105M20 -112L79 -166', col=R)
    dot(579, 63, 34, MELON)
    stroke('M546 62H612M579 32V96M553 44Q580 63 553 82M605 43Q578 63 605 82', N, 5)
    stroke('M104 118H156M129 118V51H178', N, 6)
    arrow(128, 111, 57, -90)
    end('优势', '两个球员都伸手够球，高个子已经碰到篮球。', '手能伸得比别人高，抢球就占了优势。')

    scene('exactly', V)
    bust(151, 181, .94, G, 'bob', 'talk')
    bubble(344, 108, 1.13)
    for i, c in enumerate([P, B, R]):
        rect(262+i*60, 91, 39, 31, 4, c)
    magnify(462, 135, .79)
    rect(429, 111, 62, 49, 4, R)
    mark(653, 158, 1.49)
    end('究竟，到底', '老师话框中的最后一块内容被放大镜圈住，旁边是问号。', '老师到底怎么说的？连一个细节也要问清。')

    scene('french', H)
    bust(202, 148, 1.2, P, 'braid', 'talk')
    bubble(454, 112, 1.44)
    banner(454, 112, 1, 'fr')
    open_book(467, 239, .71, B)
    end('法语', '学生面前摊着书，话框中是法国的蓝白红竖条旗。', '跟着课本念，开口说法语。')

    scene('influence', S)
    for x, s, c in [(245, 1.26, G), (573, .78, R)]:
        walker(x, 288, s, 'M-62 -183L-25 -112M25 -112L65 -183', col=c)
    arrow(355, 161, 111, 17)
    end('影响', '大人举起双手，旁边的小孩也模仿着举起手。', '看大人怎么做，孩子跟着学。')

    scene('familiar', V)
    sound(84, 157, 1, P)
    person(306, 161, .89, 'pleased', G)
    thought(563, 123, 1.24)
    face(553, 105, .97, 'bob')
    mark(714, 119, .93)
    end('熟悉的', '听到声音，脑海里浮现出一张似曾相识的脸。', '这声音好耳熟，好像在哪里听过。')

    scene('russian', NIGHT)
    moon(139, 83, .83)
    rect(276, 41, 410, 174, 7, G)
    banner(483, 128, 1.16, 'ru')
    bust(203, 186, .94, Y, 'bob', 'talk')
    open_book(420, 245, .66, P)
    end('俄语', '窗外升起月亮，夜校的黑板上挂着俄罗斯白蓝红三色旗。', '晚上翻开课本，练习说俄语。')

    scene('instead', S)
    run(196, 254, .97)
    cross(194, 163, 1.6)
    arrow(312, 151, 121)
    house(591, 264, 1.33, G)
    check(590, 112, .75, W)
    end('转而，改为', '外出跑步的计划打了叉，箭头指向一座有勾的房子。', '累了，改成留在家里休息。')

    scene('sight', '#FB9774')
    dot(401, 163, 107, Y)
    sea(189)
    for i in range(4):
        rect(288+i*20, 196+i*25, 224-i*40, 12, 6, H)
    boat(177, 236, .65, True)
    stroke('M573 87q24 -23 48 7q24 -30 49 -7', N, 7)
    end('景象，风景', '夕阳半沉入海，帆船和水鸟映在金色的海天之间。', '眼前这一幅海上落日，就是美丽的景象。')

    scene('difficulty', H)
    person(213, 138, .95, 'anxious', B)
    page(555, 154, .94, 8)
    mark(389, 91, .84)
    for x in (374, 454):
        dot(x, 239, 37, ICE)
        ring(x, 239, 36, N)
    stroke('M407 231H421', N)
    end('困难', '眼镜放在一边，皱眉的人读着纸上的小字。', '摘下眼镜，再看小字就费劲了。')

    scene('japanese', A)
    banner(194, 111, 1.21, 'jp')
    bust(546, 145, 1.26, B, 'curl', 'talk')
    talk(387, 92, .58, W, True)
    open_book(341, 233, .87, G)
    end('日语', '学生翻开书朗读，旁边是白底红圆的日本国旗。', '看到白底上的红日，想起正在学的日语。')

    scene('beauty', '#FEA4AE')
    dot(382, 150, 88, Y)
    path('M71 188Q150 52 348 193Q497 72 731 157V269H71Z', P)
    path('M70 270Q176 181 416 243Q577 181 731 213V289H70Z', N)
    walker(516, 284, .77)
    walker(616, 284, .88, col=G)
    sparkles(252, 103, 1.24, W)
    end('美，美景', '粉色晚霞把群山染成紫色，两个人停在山坡上看落日。', '景色好看得让人停下脚步，细细欣赏。')

    scene('emergency', S)
    signal(399, 179, 1)
    plus(197, 192, .93, W)
    plus(606, 192, .93, W)
    end('紧急情况', '急救标志之间，红色警灯正向四周闪光。', '警灯亮起来，情况紧急，需要马上求助。')

    scene('german', M)
    banner(202, 153, 1.39, 'de')
    bust(456, 129, 1.43, N, 'elder', 'talk', tie=True)
    for i, c in enumerate([A, S, V, H]):
        talk(618+i%2*53, 56+i*65, .51, c)
    end('德国的，德国人', '德国国旗旁的老师说话，身边出现四个不同颜色的对话框。', '老师来自德国，还会说四种语言。')

    scene('post', S)
    stroke('M265 180V279', D, 33)
    rect(125, 67, 310, 166, 55, R)
    rect(143, 98, 149, 113, 38, N)
    envelope(188, 190, .83)
    stroke('M366 146V40H422V69H365', N, 13)
    clock(588, 147, .91, 11)
    end('邮件', '红色信箱里露出信封，时钟指向上午十一点。', '还没到中午，送来的信已经在信箱里了。')

    scene('somewhere', H)
    table(329, 213, 1.1)
    open_book(225, 158, .69)
    bag(575, 259, R, 1.57)
    pencil(412, 237, .48, 74)
    mark(401, 108, 1.28)
    end('某处', '桌子上有书，旁边有书包，一支笔藏在桌下。', '只记得笔落在房间某个地方，具体在哪儿呢？')

    scene('junior', V)
    bank(216, 265, .79)
    for i in range(4):
        rect(388+i*86, 251-i*37, 86, 44+i*37, 3, G if i == 2 else FOG)
    walker(601, 166, .71)
    arrow(442, 103, 85)
    end('大学三年级学生', '大学校舍旁有四级台阶，学生正站在绿色的第三级。', '四年制大学走到第三年，已经是大三学生。')

    scene('classic', NIGHT)
    film(263, 138, 1.17, FOG)
    arrow(418, 150, 87, 0, W)
    film(632, 169, .87, P)
    heart(631, 80, .64)
    clock(169, 228, .56, 8)
    end('经典之作', '从早年的黑白影片到今天的彩色银幕，电影上方有一颗爱心。', '岁月过去，大家依然喜爱的作品成了经典。')

    scene('anywhere', S)
    for i in range(3):
        x = 178+i*211
        if i == 0:
            bag(x, 233, B, 1.69)
        elif i == 1:
            table(x, 183, .55)
        else:
            rect(x-91, 87, 181, 142, 11, OAK)
            for j in range(2):
                rect(x-79, 100+j*60, 157, 51, 6, D)
                dot(x, 126+j*60, 7, Y)
        cross(x, 266, .69)
    key(380, 75, .75, N)
    mark(479, 68, .68)
    end('任何地方', '钥匙旁有问号，书包、桌子和抽屉下面都出现叉号。', '把能找的地方都找遍了，哪里都没有。')

    scene('italian', M)
    banner(183, 157, 1.23, 'it')
    for r, c in [(133, OAK), (119, R), (109, Y)]:
        dot(493, 160, r, c)
    for x, y in [(449, 110), (545, 122), (491, 180), (456, 233), (412, 164)]:
        dot(x, y, 17, R)
        leaf(x+19, y+6, 35, .26, G)
    stroke('M607 226L492 161 628 161', F, 10)
    end('意大利的', '意大利绿白红三色旗旁边，圆披萨上铺着香肠和罗勒。', '看到三色旗和披萨，想到意大利菜。')

    scene('seriously', V)
    person(202, 147, .95, 'strict', P)
    heart(485, 162, 1.18)
    stroke('M390 152H456L475 110 493 192 511 152H581', W, 9)
    mark(641, 151, 1.44, False, R)
    end('认真地，郑重地', '神情严肃的人望着一颗画有心跳线的红心，旁边有感叹号。', '把自己的健康当成一件要紧的事。')

    scene('stupid', A)
    person(210, 144, .97, 'shame', G)
    for xx, c in [(455, R), (587, B)]:
        at(xx, 164)
        path('M-49 -103H39V9Q121 21 107 72Q98 105 58 105H-2Q-49 105 -49 55Z', c)
        stroke('M-40 -70H31', W, 14)
        close()
    cross(535, 56, .92)
    end('愚蠢的，犯傻的', '一个人不好意思地低头，两只袜子一红一蓝。', '糊涂了，把两双袜子各拿了一只。')

    scene('examination', S)
    page(298, 161, 1, -8)
    pencil(425, 178, 1)
    clock(594, 137, .84, 9)
    end('考试', '桌上放着试卷和铅笔，时钟指向九点整。', '九点一到，拿起笔开始答题。')

    scene('whenever', V)
    open_book(200, 202, .92)
    phone(413, 161, 1)
    mark(413, 154, .87)
    for i in range(3):
        clock(554+i%2*93, 71+i*87, .42, 7+i*6)
    end('无论何时', '作业本边的手机屏幕上有问号，旁边三个时钟指着不同时间。', '不管几点，作业遇到困难都可以打电话。')

    scene('occupation', H)
    page(204, 164, 1)
    pencil(312, 163, 1)
    doctor(455, 132, 1.25)
    bust(640, 132, 1.25, N, 'crop', tie=True)
    end('职业', '一张要填写的表格旁，站着医生和西装职员。', '填完姓名，还要写你做什么工作。')

    scene('mainly', NIGHT)
    sun(165, 128, .63)
    open_book(162, 217, .41)
    moon(491, 101, 1.09)
    for i in range(3):
        open_book(354+147*i, 222, .59, [P, G, B][i])
    end('主要地', '太阳下面有一本小书，月亮下有三本大书。', '白天偶尔读，主要的阅读时间在晚上。')

    scene('pioneer', M)
    monitor(189, 112, .76, N)
    stroke('M121 96h48l-15 21 15 19h81', L, 8)
    walker(447, 281, 1.13, 'M-44 -70L-22 -112M22 -113L68 -137')
    flag(523, 249, 1.33)
    stroke('M115 248H184M222 248H299M314 248H344', FOG, 8)
    end('先驱，开拓者', '电脑旁的第一位探索者走过虚线小路，在前方立起红旗。', '第一个走进新领域，为后来的人开路。')

    scene('website', S)
    monitor(397, 147, 1.11)
    rect(232, 55, 329, 32, 5, GREY)
    for i, col in enumerate([R, Y, G]):
        dot(248+i*24, 71, 8, col)
    for i in range(5):
        for j in range(3):
            rect(248+61*i, 100+45*j, 54, 40, 5, [V, M, A, H][(i+j)%4])
    path('M501 157L510 245 534 221 565 259 584 243 550 206 582 195Z', N)
    end('网站', '电脑的浏览器里显示五列彩色课程表，鼠标箭头指向网页。', '打开学校的网站，点开课程表。')

    scene('bored', V)
    person(377, 130, .97, 'tired', B)
    stroke('M246 233L319 163', SKIN, 37)
    dot(319, 163, 27, SKIN)
    table(357, 236, .91)
    clock(608, 120, .78, 3, 14)
    end('无聊的', '一个人托着腮坐在桌前，眼皮垂下，旁边挂着钟。', '什么都不想做，时间好像走得特别慢。')

    scene('saying', H)
    bust(177, 154, 1.18, G, 'elder', 'talk')
    bubble(463, 135, 1.7)
    plant(373, 181, .55)
    arrow(429, 144, 50)
    tree(554, 212, .89)
    end('俗语，格言', '长辈说的话里，一株幼苗渐渐长成一棵大树。', '长辈常说，一分耕耘，一分收获。')

    scene('pity', A)
    person(198, 144, .93, 'sad', P)
    for xx, yy, col in [(494, 114, R), (599, 83, G), (683, 136, B)]:
        stroke(f'M{xx} {yy+39}L583 278', N, 5)
        oval(xx, yy, 42, 53, col)
        dot(xx-12, yy-23, 8, W)
    cross(394, 163, 1.1)
    end('遗憾，可惜', '难过的脸和聚会气球之间隔着一个红叉。', '本来很想和你一起庆祝，可惜你来不了。')

    scene('eve', NIGHT)
    moon(164, 87, .94)
    clock(618, 101, .66, 11, 57)
    for xx, hair, col in [(223, 'elder', B), (391, 'braid', R), (549, 'elder', P)]:
        bust(xx, 158, .85, col, hair)
    table(392, 242, .82)
    bowl(396, 243, .56)
    end('前夕，前夜', '祖孙围桌吃饭，夜空中挂着月亮，时钟快到十二点。', '新的一年还差一点到，一家人共度前夜。')

    scene('socialism', V)
    factory(399, 186, .79)
    open_book(396, 247, .72, R)
    for i in range(3):
        heads(166, 125+i*72, .69, [G, P, N][i])
        heads(634, 125+i*72, .69, [N, G, P][i])
    end('社会主义', '翻开的历史书旁有一座工厂，两侧站着多位劳动者。', '翻到工业化时代，了解社会主义思想的发展。')

    scene('grammar', M)
    rect(87, 55, 416, 213, 8, G)
    for i, col in enumerate([H, A, S]):
        rect(111+i*126, 122, 109, 63, 12, col)
    stroke('M165 195V222H417V195M293 195V222', W, 6)
    bust(625, 136, 1.35, P, 'bob', 'talk')
    stroke('M568 243L440 159', N, 7)
    end('语法', '老师用教鞭指着黑板上按顺序相连的三个彩色词块。', '词语按规则组成句子，主语、谓语各有位置。')


def factory(x, y, s=1):
    at(x, y, s)
    rect(-125, -174, 40, 129, 3, N)
    rect(-125, -174, 40, 26, 3, R)
    path('M-145 0V-92L-48 -139V-92L51 -139V-92L145 -139V0Z', FOG)
    for xx in range(-120, 130, 68):
        rect(xx, -75, 47, 51, 4, S)
    close()


def lock(x,y,s=1,col=B):
    at(x,y,s)
    stroke('M-43 0V-37A43 43 0 0 1 43 -37V0',N,15)
    rect(-66,-20,132,95,15,col)
    dot(0,15,14,W)
    stroke('M0 18V47',W,12)
    close()


def palm(x,y,s=1):
    at(x,y,s)
    stroke('M0 0Q31 -94 -9 -154',D,19)
    for angle in (-119,-69,-24,37,84,125):
        leaf(-7,-148,angle,.87,G if angle<0 else L)
    close()


def arm(x,y,s=1):
    at(x,y,s)
    rect(-132,-36,252,72,35,SKIN)
    for i in range(4):
        rect(91,-37+19*i,58-9*abs(2-i),17,8,SKIN)
    stroke('M64 -16L103 -63',SKIN,22)
    rect(-167,-45,92,90,9,B)
    close()


def atom(x,y,s=1):
    at(x,y,s)
    for a in (0,60,120):
        at(0,0,1,a)
        stroke('M-102 0A102 39 0 1 0 102 0A102 39 0 1 0 -102 0',N,6)
        dot(81,-23,12,G)
        close()
    dot(0,0,23,R)
    close()


def context():
    scene('unforgettable', V)
    person(183,169,.78,'pleased',G)
    thought(484,140,1.59)
    rect(365,161,223,36,8,SEA)
    palm(415,159,.48)
    sun(527,127,.55)
    heart(650,218,.56)
    end('难忘的','闭上眼睛，脑海里依然有阳光、椰树和大海。','旅行早已结束，那片海一直留在记忆里。')

    scene('proverb',H)
    bust(155,143,1.21,G,'elder','talk')
    bubble(484,132,1.75)
    for i in range(3):
        target(361+122*i,133,.52)
        dot(335+i*135,107+i*13,9,N)
    end('谚语','长辈讲起一个道理，三个靶子上的落点一次比一次靠近中心。','熟能生巧，练得越多，打得越准。')

    scene('bund',NIGHT)
    for i in range(4):
        block(117+i*102,131-i*18,91,90+i*18,[Y,P,B,R][i],2,3)
    stroke('M607 219V32',N,12)
    for y,r in ((92,23),(165,38)):
        dot(607,y,r,PINK)
        stroke(f'M{607-r} {y}h{2*r}',W,6)
    sea(212)
    rect(70,270,660,29,3,OAK)
    walker(173,274,.64,col=Y)
    walker(253,274,.56)
    end('外滩','两个人沿江边步道散步，对岸高楼旁耸立着东方明珠塔。','在上海沿着黄浦江散步，隔江看东方明珠。')

    scene('underlined',S)
    rect(148,34,467,252,12,W)
    for i in range(3):
        for j,w in enumerate([89,146,103]):
            rect([184,305,482][j],72+i*71,w,23,9,N)
    stroke('M301 180H457',R,10)
    pencil(555,174,.86,58)
    end('加下划线的','纸上三行词块中，正中一个词块下画着红线。','沿着红线往上看，读出这个词。')

    scene('thus',B)
    path('M81 257L146 81H239L342 257Z',FOG)
    stroke('M201 99L203 134M207 166L216 245',W,8)
    snow(146,174,.98)
    snow(245,93,.65)
    arrow(331,156,90)
    plane(584,89,.57)
    clock(568,210,.73,4,22)
    end('因此','左边的道路结冰，箭头指向右边的飞机和时钟。','路上结了冰，因此要多等一阵。')

    scene('current',M)
    for i,c in enumerate([FOG,R,FOG]):
        house(161+i*239,261,1.23 if i==1 else .82,c)
    pin(400,117,.79)
    clock(643,73,.45,2)
    end('现在的，当前的','三栋房子中间的红屋顶上有位置标记，旁边有时钟。','以前搬过家，现在住的是哪一栋？')

    scene('particular',V)
    phone(191,162,1)
    mark(190,156,.98)
    for i in range(3):
        bubble(377+i*138,156,.61,Y if i==1 else W)
        if i==1:
            mark(515,154,.52,False)
        else:
            for j in (-1,0,1):
                dot(377+138*i+j*24,156,7,GREY)
    arrow(515,42,59,90)
    end('特别的，特定的','手机旁有三个话框，其中一个被箭头特别指出。','专门打来这个电话，是为了哪一件事？')

    scene('civil',S)
    scales(239,150,1.15)
    path('M540 26L689 76Q674 228 540 299Q409 228 391 76Z',G)
    for i in (-1,0,1):
        heads(540+i*65,206-23*abs(i),1,W)
    end('公民的','法律天平旁是一面绿色盾牌，盾牌中有三个人。','法律像盾牌，保护公民的权利。')

    scene('nuclear',M)
    atom(202,151,1.19)
    arrow(365,151,79)
    stroke('M584 82V262M516 144H652M542 101H626M531 265H635M530 264L584 82 639 264',N)
    bolt(589,155,.96)
    end('核能的，原子核的','原子示意图旁有箭头，指向带闪电标志的输电塔。','从原子核中释放能量，用来发电。')

    scene('potential',H)
    walker(209,282,.98)
    sportsball(307,246,.62)
    thought(514,140,1.52)
    gold_cup(503,188,.73)
    star(619,81,24)
    end('潜力','年轻球员脚边是足球，脑海里浮现未来的金奖杯。','现在还在练球，将来有可能成为冠军。')

    scene('previous',V)
    lock(227,163,1.28,FOG)
    mark(228,193,.72,True,W)
    arrow(453,160,118,180)
    lock(574,159,1.21,G)
    end('以前的，先前的','箭头从新锁指回旧锁，旧锁上有问号。','要想起上一次用过的密码。')

    scene('mostly',A)
    for j in range(2):
        for i in range(5):
            hair='elder' if (i,j)==(3,0) else ['crop','bob','braid','curl','bob'][i]
            bust(138+129*i+12*j,68+j*133,.78,[G,P,R,N,B][i],hair)
    end('大多，主要是','两排观众中有许多年轻面孔，只有一位是白发长者。','看看观众席，坐在这里的大多是年轻人。')

    scene('domestic',H)
    house(404,243,1.23)
    bust(174,131,1.16,G,'bob')
    bust(623,131,1.16,B,'braid')
    bowl(171,276,.66,True)
    stroke('M655 110L689 254',D,12)
    path('M667 232H707L733 283H650Z',Y)
    end('家庭的，家务的','同一屋檐下的两个人，一个身前有碗，另一个身边有扫帚。','家里的活儿，洗碗和扫地一起分担。')

    scene('corporate', S)
    block(125,58,182,209,N,3,4)
    bag(294,275,OAK,1.1)
    arrow(363,160,92)
    shop(599,271,.84,G)
    toast(550,207,.32)
    end('公司的，企业的','办公楼旁放着公文包，箭头从办公楼指向面包店。','离开公司的办公室，去开自己的面包店。')

    scene('mental',M)
    run(194,271,1.14,G)
    arrow(313,159,94)
    person(572,150,.95,'pleased',B)
    heart(572,77,.45,PINK)
    end('心理的','跑步的人旁边是一张放松的笑脸，额头上有颗心。','跑完步，心情也舒畅起来。')

    scene('used',S)
    bust(149,138,1.17,G,'elder')
    bust(648,138,1.17,B,'curl')
    car(400,287,1.09)
    key(373,81,.86,N)
    arrow(460,81,76)
    end('二手的，用过的','一辆车停在两个人中间，钥匙从原车主交给新车主。','别人已经开过的车，再买来就是二手车。')

    scene('rare',S)
    sea(185)
    for i in range(3):
        oval(178+i*220,203+28*(i%2),92,29,H)
    palm(167,199,.63)
    palm(630,200,.77)
    bird(400,163,PINK,P,.74)
    sparkles(492,80,.72)
    end('稀有的，珍稀的','海上只有几座小岛，一只色彩鲜艳的鸟站在中间的岛上。','只在少数小岛才能见到，实在难得。')

    scene('essential',H)
    drop(390,175,56)
    for i in (-1,1):
        arrow(388+i*89,171,59,90-90*i,G)
    plant(180,263,1.22)
    walker(623,276,1.17,col=B)
    end('必不可少的','一大滴水两边的箭头分别指向植物和人。','草木和人都离不开水。')

    scene('guilty',V)
    at(233,159,.77,-28)
    rect(-48,-78,96,156,10,D)
    rect(-61,-56,122,18,7,Y)
    rect(-61,36,122,18,7,Y)
    rect(44,-13,179,26,7,OAK)
    close()
    rect(163,234,219,36,11,D)
    bust(579,120,1.39,N,'crop','worried')
    for i in range(4):
        rect(468+74*i,43,15,236,7,FOG)
    end('有罪的','法槌落向木座，旁边的人神情不安，面前有铁栏。','庭审结束，作出了有罪的裁决。')

    scene('illegal',S)
    rect(195,91,406,183,7,R)
    rect(244,143,308,131,4,N)
    signal(399,86,.44)
    car(397,280,.98,B)
    ring(398,174,118,R,16)
    stroke('M313 91L478 256',R,17)
    end('违法的','消防站门口停了一辆车，车上覆盖红色禁止标记。','法律不允许在这里停车。')

    scene('dramatic',H)
    house(179,268,1.23)
    stroke('M328 256H701M330 256V61',FOG)
    stroke('M334 228L416 213 494 217 550 194 637 78',R,13)
    arrow(581,153,132,-53)
    coin(532,90,.59)
    end('急剧的，大幅的','房子旁的价格曲线起初平缓，末端突然陡升。','前面只涨一点，最后一下子涨了一大截。')

    scene('joint',S)
    stroke('M261 70L426 159 344 263',SKIN,66)
    stroke('M243 65L336 117',B,89)
    stroke('M349 263H441',N,48)
    dot(425,159,33,R)
    ring(426,159,53,R)
    rays(493,125,1.13)
    arrow(659,188,131,180)
    end('关节','弯曲的腿上，大腿和小腿相接处有红圈和疼痛线。','跑完步，腿弯曲时膝关节在疼。')

    scene('consistent',M)
    for i in range(3):
        target(177+222*i,149,.98)
        dot(178+222*i,151+(i-1)*7,12,N)
        check(175+222*i,270,.58)
    end('稳定的，一贯的','连续三次射击，三个落点都在靶心附近。','每次都能保持同样的好水平。')

    scene('numerous',H)
    for j in range(3):
        for i in range(8):
            heads(182+64*i+17*(j%2),114+81*j,.72,[P,G,B,R][(i+j)%4])
    for x in (103,706):
        stroke(f'M{x} 65V239',D,12)
        path(f'M{x-19} 207h38l20 61h-78Z',Y)
    end('众多的','两把扫帚之间站着一排又一排参加大扫除的学生。','人多得要排好几行，数都数不过来。')

    scene('practical', S)
    house(227,255,1.29)
    key(232,185,.61,Y)
    test_sheet(543,155,1.07)
    end('实用的','待出租的房子和钥匙旁边有一张逐项打勾的看房清单。','照着建议一项项检查，找房时用得上。')


    scene('frequently',V)
    calendar(72,59,.89,[0,3,6,8,11,12,15,17,20,21,24,26])
    house(577,227,1.21)
    key(580,269,.91,N)
    stroke('M689 214Q752 103 643 70',R)
    arrow(679,81,40,197)
    end('频繁地，经常','日历上好多天标了红，回家取钥匙的箭头绕着房子转。','又忘带钥匙了，这个月已经好几回。')

    scene('fundamental',S)
    rect(147,235,504,57,7,N)
    for i in range(6):
        rect(159+i*81,247,76,33,4,B)
    for xx,col in [(255,P),(546,G)]:
        bust(xx,101,1.17,col)
    arrow(330,175,137,0,G,True)
    heart(398,90,.66)
    arrow(736,263,65,180)
    end('根本的，基础的','两个朋友之间有一颗心和双向箭头，脚下有一排基石。','相互尊重就像地基，让友谊站得稳。')

    scene('severe',NIGHT)
    cloud(224,113,1.04,W,3)
    bolt(245,192,.72)
    plane(548,155,.72)
    cross(569,161,1.91)
    end('恶劣的，严重的','阴暗的天空电闪雷鸣，大雨倾盆，飞机上出现红叉。','风雨大到飞机都不能起飞。')

    scene('meanwhile',M)
    bowl(199,249,1.19)
    stroke('M198 143L254 52',D,11)
    clock(397,83,.48,6)
    plate(587,163,.79)
    stroke('M454 95V232M441 95V134H468V95M721 112V235',N,7)
    oval(721,113,17,33,N)
    end('与此同时','同一时钟下，左边在搅汤，右边已经摆起餐具。','这边忙着做饭，那边同时在摆餐桌。')

    scene('constant',NIGHT)
    moon(646,76,.83)
    car(186,227,.86)
    for i in range(3):
        sound(287+i*59,166,.51,R)
    person(567,175,.74,'anxious',P)
    end('持续不断的','夜里车声一阵接一阵，皱眉的人睁着眼睛。','路上的声音一直没停，怎么也睡不着。')

    scene('capable',H)
    bust(210,112,1.47,N,'bob',tie=True)
    for i in range(3):
        mark(386,73+i*87,.53)
        arrow(436,73+i*87,79,0,B)
        check(579,73+i*87,.84)
    end('有能力的，能干的','经理面前三个问号逐一变成了绿色对勾。','遇到的问题，她都能很快解决。')

    scene('crucial',NIGHT)
    sleep(247,182,1.07)
    key(449,118,.79)
    heart(601,168,.99)
    open_book(612,237,.62)
    end('至关重要的','床与心形、书本之间，有一把金钥匙。','睡个好觉，是保持健康和记住知识的关键。')

    scene('inner',H)
    rect(133,40,535,241,10,FOG)
    rect(245,86,310,160,6,M)
    for i in range(9):
        for y in (52,255):
            rect(151+i*55,y,38,17,3,ICE)
    tree(382,229,.86)
    arrow(634,167,126,180)
    end('内部的，里面的','一圈灰色楼房围着绿色小院，箭头指向院里的树。','穿过楼房，到里面的小院坐坐。')

    scene('sensitive',A)
    arm(340,202,1.51)
    for i in range(7):
        dot(335+i*23,179+i%3*21,7,R)
    rect(553,51,140,76,33,B)
    for x,y,r in [(570,119,33),(619,72,25),(684,101,18)]:
        dot(x,y,r,W)
    rays(465,111,.91)
    end('敏感的','手臂靠近肥皂泡沫的地方，冒出一片小红点。','皮肤一受刺激，就容易发红。')

    scene('entirely',M)
    bust(172,157,1.14,B,'bob','talk')
    bust(626,157,1.14,G)
    talk(338,89,.82)
    check(497,94,1.12)
    rect(258,214,277,46,17,W)
    rect(265,221,263,32,14,G)
    end('完全地','一个人说话，另一个人打勾，中间的绿色进度条已经填满。','从头到尾每一点，我都赞成。')

    scene('extraordinary',V)
    sea(196)
    boat(197,194,.85)
    stroke('M274 198Q357 138 477 224',D)
    face(515,145,.96,'bob')
    ring(516,238,52,W,22)
    face(647,182,.77,'crop','worried')
    stroke('M558 224L641 231',SKIN,17)
    star(509,76,42)
    end('非凡的','救援者带着救生圈和绳子，在水中伸手拉住另一个人。','面对危险仍然挺身而出，需要非凡的勇气。')

    scene('odd',H)
    phone(253,164,1)
    cross(252,151,.82)
    person(555,152,.92,'oh',P)
    mark(398,103,1.22)
    end('奇怪的','手机上没有回电，一个人惊讶地张开嘴，身边浮出问号。','明明平时都会回电话，昨天怎么没有？')

    scene('complicated',V)
    rect(104,43,413,235,9,W)
    for i in range(7):
        for j in range(4):
            rect(113+i*57,50+j*56,52,52,4,[S,A,H,M][(i+j)%4])
    stroke('M139 76H366V188H195V131H480V244H254V189',N,7)
    heads(141,87,.62,R)
    flag(458,253,.45)
    mark(636,156,1.71)
    end('复杂的','棋盘格子颜色繁多，路线来回折返，旁边是大问号。','走几格，又要拐弯，规则一层套一层。')

    scene('somewhat',S)
    person(240,143,.93,'anxious',G,trim='long')
    drop(316,133,13)
    bag(606,251,OAK,1.22)
    stroke('M418 137H681',W,28)
    stroke('M418 137H465',MELON,28)
    arrow(464,55,52,90)
    end('有些，稍微','面试者脸旁只有一小滴汗，刻度条上着色的部分很短。','心里有点紧张，程度还不太高。')

    scene('mutual',H)
    stroke('M162 194L397 84 637 194',G,13)
    bust(159,172,1.05,B)
    bust(641,172,1.05,P,'braid')
    bust(399,101,1.22,G,'bob')
    arrow(402,293,46,-90)
    end('共同的，双方的','左右两人的连线都通向中间穿绿衣服的朋友。','我认识她，你也认识她。')

    scene('diverse',M)
    earth(399,120,.95)
    for i in range(6):
        bust(118+i*111,203,.79,[G,P,R,B,Y,N][i],['bob','curl','braid','crop','curl','bob'][i],
             'smile',[SKIN,TAN,'#8F5034',TAN,SKIN,'#B26542'][i])
    end('多样的，多元的','地球前站着一排肤色、发型和衣着各异的学生。','来自世界各地，每个人都有不同的背景。')

    scene('relevant',S)
    for x in (160,363,570):
        page(x,170,.92)
    for x in (160,363):
        bag(x,115,N,.56)
        check(x,237,.82)
    cat(570,94,.66)
    cross(570,237,.76)
    end('有关的，相关的','两张带公文包图标的材料打了勾，一张猫咪图片被排除。','去面试时，只带和求职有关的材料。')

    scene('ideal',M)
    sun(149,92,.88)
    house(363,267,1.13)
    tree(205,272,.96)
    tree(652,274,1.23)
    run(522,268,.78)
    heart(459,71,.6)
    end('理想的','阳光下的小镇有绿树和房屋，孩子在屋旁奔跑。','安静又有地方玩，正是希望孩子长大的环境。')

    scene('intellectual',V)
    open_book(220,182,1.12)
    person(568,165,.79,'ok',G)
    dot(567,79,42,Y)
    stroke('M547 76L559 92 573 72 583 95',W,6)
    rect(547,110,40,19,6,N)
    rays(636,83,.93,Y)
    end('智力的，脑力的','摊开的厚书旁，读者头顶亮起一盏灯。','读难懂的书，得认真动脑思考。')

    scene('apart',S)
    for x in (162,633):
        tree(x+61,247,.89)
        house(x-28,244,.87)
        house(x+34,267,.73,B)
    arrow(282,161,238,0,R,True)
    for j in range(5):
        rect(285+47*j,201,40,11,5,N)
    end('相距，相隔','两个村庄之间有双向箭头，下面的距离分成五段。','从这个村到那个村，中间隔着五英里。')

    scene('external',M)
    arm(392,237,1.42)
    at(519,103,1,54)
    path('M-35 -84H35L23 54H-23Z',B)
    rect(-16,54,32,26,4,N)
    plus(0,-31,.5,W)
    close()
    path('M360 184Q383 171 406 181L441 165Q458 197 410 204Q370 204 360 184',W)
    arrow(207,100,114,32)
    end('外部的，外用的','一支药膏挤在手臂外面的皮肤上。','只涂在身体外面那层皮肤上。')

    scene('comprehensive',H)
    rect(116,32,567,250,15,W)
    for i, c in enumerate((M,V,A,H,S,F)):
        rect(134+i%3*181,45+i//3*116,167,106,9,c)
    toast(216,98,.38)
    egg(400,97,.58)
    fruit(578,108,.68)
    bowl(215,247,.58)
    fish_meal(400,214,.67)
    cup(577,217,.52)
    end('全面的，齐全的','早餐菜单上有面包、煎蛋、水果、汤、鱼和饮料。','从吃的到喝的，菜单上样样都有。')

    scene('barely',NIGHT)
    person(396,151,.98,'tired',P)
    for xx in (364,428):
        oval(xx,154,17,4,N)
    for xx in (220,565):
        arrow(xx,190,40,-90,W)
    moon(654,91,.79)
    end('几乎不，勉强','深夜里，疲惫的人两眼只睁开了一条细缝。','累得眼皮快合上了，只能勉强睁开。')

    scene('organic',M)
    rect(165,178,423,93,12,OAK)
    for i in range(3):
        at(235+123*i,173,.97,[-15,7,27][i])
        for a in (-43,0,43):
            leaf(0,-33,a,.77,G)
        path('M-39 -42H39Q36 34 0 76Q-36 33 -39 -42Z',MELON)
        stroke('M-22 -23H2M0 14H19',OAK,5)
        close()
    rect(159,198,441,68,8,D)
    dot(608,184,74,W)
    leaf(577,224,33,1.02,G)
    end('有机的','菜筐里装着连叶的胡萝卜，旁边有绿色叶片标签。','在农贸市场挑菜，留意标明有机种植的标签。')

    scene('modest',V)
    gold_cup(209,271,.95)
    person(508,139,.94,'shy',G)
    stroke('M592 255L489 226',SKIN,26)
    dot(489,222,20,SKIN)
    end('谦虚的','金奖杯放在一旁，获奖者把手放在胸前，腼腆地微笑。','赢得了奖杯，也没有到处夸耀。')


def cup(x,y,s=1,col=W):
    at(x,y,s)
    stroke('M53 -37C130 -63 115 37 57 26',col,18)
    rect(-68,-55,136,117,22,col)
    oval(0,-48,68,20,col)
    oval(0,-48,53,13,D)
    stroke('M-22 -82q-20 -15 -3 -36M20 -82q-21 -13 0 -36',FOG,8)
    close()


def fish_meal(x,y,s=1):
    at(x,y,s)
    path('M-44 0L-101 -44V44Z',G)
    oval(0,0,74,44,B)
    dot(42,-9,8,N)
    close()


def candle(x,y,s=1):
    at(x,y,s)
    rect(-12,-81,24,81,5,W)
    stroke('M-27 0H27',Y,12)
    path('M0 -82Q-30 -95 4 -138Q29 -93 0 -82',Y)
    close()


def helmet(x,y,s=1):
    at(x,y,s)
    path('M-68 0Q-68 -83 0 -83Q68 -83 68 0Z','#397162')
    rect(-77,-22,154,26,8,N)
    close()


def scarf(x,y,s=1,col=R):
    at(x,y,s)
    path('M-80 -48Q0 -26 80 -48V-11L32 -2L60 79L13 90L-12 2L-80 -12Z',col)
    stroke('M-69 -29Q-3 -9 66 -29',H,7)
    close()


def route():
    scene('downtown',S)
    skyline(403,201,.84)
    pin(433,110,.71)
    rect(83,201,638,93,6,N)
    train(230,209,.69)
    end('在市中心','高楼密集的城市中央有位置标记，地下驶过列车。','坐地铁去高楼最集中的市中心。')

    scene('merely', H)
    bust(178,166,1.05,G,'curl','talk')
    bubble(289,81,.83)
    fruit(287,85,.55)
    bust(624,166,1.05,P,'bob','smile')
    bubble(509,81,.83,W,True)
    fruit(508,85,.55,G)
    stroke('M294 199Q406 298 523 199',N)
    heart(402,227,.49)
    end('仅仅，只不过','两人说的都是苹果，一个想到红的，一个想到绿的。','说的颜色不同而已，只是一场小误会。')

    scene('romantic',NIGHT)
    moon(614,89,.87)
    sea(161)
    dot(402,200,90,'#F4B264')
    table(403,240,.74)
    candle(403,234,.86)
    for x in (193,615):
        bust(x,163,1.1,N,'crop' if x<300 else 'bob')
    heart(401,67,.58)
    end('浪漫的','两个人在月光下的海边相对而坐，桌上点着蜡烛。','海风、月光和烛光，两个人共享的晚餐。')

    scene('temporary',S)
    calendar(121,48,1,range(7,14),G)
    sun(615,99,.96)
    bag(616,270,OAK,1.34)
    arrow(183,248,231,0,R,True)
    end('临时的，暂时的','夏日太阳和公文包旁，日历只有一小段日期标了颜色。','只在暑假短暂做一阵的工作。')

    scene('civilian',V)
    bust(215,151,1.21,G)
    helmet(215,123,.94)
    arrow(336,158,109)
    bust(579,145,1.24,B,'crop','laugh')
    end('平民的','一边穿军装戴头盔，另一边换上蓝色便服。','卸下头盔，回到普通人的日常生活。')

    scene('subsequent',M)
    stroke('M125 202H696',N,8)
    for i in range(4):
        x=148+i*166
        dot(x,202,13,N)
        calendar(x-60,80,.32,[18],R if not i else B)
        if i:
            check(x,254,.74)
        else:
            mark(x,255,.65)
    arrow(288,49,375)
    end('随后的，后来的','时间轴上最早的问号后面，连续几个日期都打了勾。','先做决定，后来发生的事证明选对了。')

    scene('widespread',B)
    for i in range(4):
        cloud(151+i*166,78,.64,W,2)
        house(155+i*166,268,.96,[P,R,G,Y][i])
    sea(217)
    end('大范围的，广泛的','从左到右都在下雨，多处房屋同时浸在洪水里。','从村头到村尾，到处都进了水。')

    scene('concrete',S)
    for x in (202,599):
        rect(x-38,223,76,66,6,FOG)
    rect(106,199,591,53,8,GREY)
    at(287,112,.91,-25)
    path('M-121 -66H82L98 58H-87Z',Y)
    stroke('M-121 -66H96',N,12)
    close()
    path('M320 43Q402 41 428 140Q437 195 517 199H309Q408 182 378 115Q373 77 328 78Z',FOG)
    for i in range(8):
        dot(133+74*i,217+i%2*19,5,N)
    end('混凝土','黄色料斗倾斜，灰色混合料从开口流下，铺到桥面。','浇下去能流动，硬化后撑起桥面。')

    scene('elsewhere', H)
    for x,c in ((203,FOG),(600,G)):
        shop(x,260,.92,c)
        cup(x-51,210,.48,ICE)
    cross(202,74,.93)
    arrow(373,170,71)
    check(597,75,1.05)
    end('在别处，到别处','两家咖啡馆之间有箭头，第一家打叉，另一家打勾。','这家不合心意，我们换个地方吃。')

    scene('superior',V)
    for x in (236,571):
        phone(x,164,1.09,N)
    for i in range(4):
        for j in range(4):
            rect(177+30*i,70+41*j,30,41,0, [S,M,G,G][j] if j!=1 or i else Y)
    rect(509,70,124,165,8,S)
    sun(540,103,.34)
    mountains(568,204,.32)
    rect(510,202,122,32,3,G)
    sparkles(681,82,.73)
    end('更好的，更出色的','左侧手机拍出的山景模糊成块，右侧画面清晰。','同样拍山景，新相机还看得清细节。')

    scene('ethical',S)
    doctor(219,113,1.55)
    scales(535,166,1.24)
    heart(428,154,.43)
    lock(641,151,.39)
    end('道德的，伦理的','医生面前的天平上，一端是心形，另一端是锁。','关心患者，也要保护隐私，医生得慎重权衡。')

    scene('reliable',M)
    car(402,282,1.26,G)
    check(401,63,.87)
    sun(156,92,.99)
    check(156,92,.65,N)
    cloud(640,82,.75,W,2)
    check(648,71,.77)
    end('可靠的','旧车上方有太阳和雨云，晴雨两边都画着绿勾。','晴天雨天都能顺利开走，用着放心。')

    scene('moreover', H)
    coin(206,150,.82)
    arrow(273,82,135,90,G)
    plus(396,162,.87,N)
    test_sheet(561,165,.98)
    end('而且，此外','硬币旁的箭头向下，加号后面是逐项打勾的清单。','花费少，再加上做起来也容易。')

    scene('random',V)
    dot(372,161,134,N)
    dot(372,161,122,W)
    for i in range(10):
        at(372,161,1,i*36)
        dot(0,-89,25,[G,Y,B,P,R][i%5])
        close()
    arrow(374,161,78,18)
    mark(601,154,1.39)
    end('随机的','转盘上排着十个彩色圆点，红色指针旁有个问号。','转一下，事先不知道指针会选中哪一个。')

    scene('virtual',S)
    monitor(396,144,1.21)
    for i in range(4):
        x,y=304+i%2*184,88+i//2*102
        rect(x-88,y-48,175,95,7,[H,V,M,A][i])
        bust(x,y-17,.56,[B,G,P,N][i],['bob','crop','curl','braid'][i],'talk' if i==0 else 'smile')
    end('线上的，虚拟的','同一个电脑屏幕分成四格，四个人正在视频会议。','人在不同地方，在屏幕上一起开会。')

    scene('intelligent',H)
    open_book(271,217,1)
    person(534,171,.78,'happy',P,trim='long')
    bubble(293,85,.94,W,True)
    mark(291,85,.77)
    sparkles(669,94,.96)
    end('聪明的','书本旁的学生眼睛弯弯，话框里冒出问号，身旁闪着星光。','读完书，还能提出有意思的问题。')

    scene('literally', S)
    bust(150,157,1.11,G,'crop','laugh')
    bubble(338,117,1.17)
    cat(338,112,.97)
    bust(632,161,1.12,B,'curl','shock')
    thought(527,94,.87)
    cat(521,91,.71)
    end('按字面地，当真','一个人笑着开玩笑说起猫，另一个人惊讶地想象出真猫。','玩笑里提到什么，就当真有什么。')

    scene('genuine',H)
    bag(305,273,OAK,2.19)
    stroke('M232 143V253H378V143',F,4)
    magnify(518,128,1.03)
    dot(518,128,77,OAK)
    for i in range(3):
        stroke(f'M465 {95+i*31}q24 -15 48 0t54 0',D,6)
    check(672,90,1)
    end('真正的，货真价实的','放大镜下能看见棕色皮包的纹理，旁边有验证勾。','核对材质，确认这只包用的是真皮。')

    scene('delicate',S)
    path('M270 89L343 49Q400 118 457 49L530 89 598 211 523 235 489 166V262H311V166L277 235 202 211Z',P)
    for i in range(4):
        stroke(f'M348 {116+i*31}l22 14 29 -14 29 14 24 -14',V,7)
    path('M157 216Q229 191 316 216T478 216T642 216L586 296H209Z',B)
    snow(132,132,.98)
    drop(677,164,25)
    end('精细的，易损的','一件有细致编织纹路的毛衣浸在冷水盆里。','织纹细，洗的时候动作要轻。')

    scene('mild',S)
    thermometer(204,159,1,.51)
    tree(516,264,1.25)
    sun(673,88,.87)
    snow(357,102,.52)
    oval(463,276,149,14,W)
    end('温和的','冬日阳光下，温度计液柱居中，树旁只有一点雪。','冬天也没那么冷，雪花只飘了几片。')

    scene('conscious',V)
    face(234,144,1.67,'crop','shock')
    rays(328,91,.99)
    rect(416,110,267,127,16,W)
    rect(611,123,62,61,6,S)
    plus(516,171,.88)
    signal(543,83,.43)
    for x in (473,631):
        dot(x,249,31,N)
        dot(x,249,15,GREY)
    end('神志清醒的','救护车赶到时，病人睁着眼睛，听到警笛有反应。','听得见也能回应，人是清醒的。')

    scene('decent',NIGHT)
    sleep(382,182,1.13)
    for xx,yy in [(148,80),(573,119),(667,69)]:
        star(xx,yy,18,W)
    check(626,209,1.12)
    end('像样的，令人满意的','星光下有人安稳地睡在床上，旁边打了勾。','睡得安稳、休息够了，就是个好觉。')

    scene('precisely', S)
    clock(226,154,1.09,9)
    train(390,167,.74)
    arrow(447,96,231)
    end('精确地，恰好','时钟的分针指正上方，时针指正左方，列车向右出发。','不早不晚，正好九点整。')

    scene('dynamic',H)
    walker(400,280,1.24,'M-78 -168L-26 -112M21 -112L88 -187',col=R)
    for x in (116,225,589,690):
        walker(x,282,.72,'M-56 -171L-25 -111M25 -111L56 -171',col=G)
    bolt(569,74,.47)
    end('充满活力的','带头的人高举手臂，队员们也精神十足地举手。','她一带头，整队人都来了劲。')

    scene('realistic',M)
    walker(197,281,.91,'M-39 -84L-22 -112M19 -112L88 -112')
    target(363,179,.81)
    check(358,69,.82)
    target(633,97,.68)
    cross(633,210,.72)
    end('切合实际的','近处能伸手碰到的目标打了勾，远高处的目标打了叉。','先选一个努力一下能达到的目标。')


    scene('outstanding',V)
    atom(170,145,.89)
    bust(400,118,1.48,G,'bob','laugh')
    medal(405,238,.61)
    sparkles(591,118,1.36)
    end('突出的，杰出的','原子模型旁，一位研究者胸前挂着奖牌，周围星光闪耀。','科学成果格外出色，赢得了奖章。')

    scene('artificial', S)
    path('M135 79H316L288 269H160Z',W)
    path('M156 126H294L275 254H175Z',Y)
    stroke('M234 144L281 48H326',G,14)
    for i,c in enumerate((R,P,B)):
        x=453+i*92
        rect(x-27,74,54,169,24,W)
        rect(x-20,122,40,113,20,c)
        rect(x-41,60,82,19,8,N)
    cross(546,159,3.11)
    end('人工的，人造的','饮料旁的三支彩色试管被红色叉号划掉。','试管里人工调出的色素，没有加进这杯饮料。')

    scene('abstract',M)
    stroke('M165 269V95Q255 -21 345 95V269M133 269H354M223 69V269M283 69V269',FOG,10)
    rect(215,144,69,112,4,M)
    stroke('M214 142H285V255',FOG,9)
    bird(472,123,B,G,.74,'fly')
    mark(670,131,1.22)
    end('抽象的','笼门打开，鸟飞向天空，旁边是一个问号。','能看见鸟飞出去，却摸不到自由本身。')

    scene('faint',V)
    bowl(204,226,.98)
    sound(316,149,.41,FOG)
    person(546,145,.92,'oh',B,gaze=-4)
    end('微弱的，隐约的','厨房的碗旁只有几道小声波，有人侧眼细听。','声音小得要仔细听才能听见。')

    scene('nevertheless', H)
    page(191,157,.92)
    mark(209,170,1.13,True,R)
    arrow(302,156,77)
    for i in range(5):
        heads(437+62*i,203,.87,[G,G,G,G,FOG][i])
        (check if i<4 else cross)(437+62*i,79,.55)
    end('不过，尽管如此','考卷上有大问号，右边五个学生有四个得了绿勾。','题目很难，大家却大多通过了。')

    scene('optimistic',S)
    clock(184,162,.89,5)
    person(407,152,.88,'happy',G)
    thought(597,99,.96)
    check(589,91,.94)
    end('乐观的','面对时钟仍然微笑的人，想象着任务完成时的绿勾。','时间还在走，我相信能按时做完。')

    scene('fascinating',H)
    path('M89 57L204 33 311 61 431 32V257L311 282 204 251 89 282Z',Y)
    stroke('M119 205Q130 63 237 113T399 94',OAK,11)
    cross(380,111,.64)
    person(597,162,.87,'oh',B,gaze=-6)
    sparkles(458,127,.68,W)
    end('引人入胜的','古地图上弯曲的路线通向一处标记，参观者看得睁大了眼睛。','地图里好像藏着故事，越看越想探个究竟。')

    scene('neutral',V)
    for x,c in ((135,R),(667,B)):
        heads(x,237,1.48,c)
    arrow(179,154,96,0,R)
    arrow(625,154,96,180,B)
    dot(401,155,93,W)
    rect(348,101,106,106,0,R)
    plus(401,154,.92,W)
    end('中立的','红蓝双方相对而立，中间的白色圆圈里有瑞士国旗。','处在双方之间，没有加入任何一方。')

    scene('ambitious', H)
    bust(152,143,1.27,N,'crop',tie=True)
    scales(280,219,.61)
    for i in range(4):
        rect(380+68*i,235-i*38,68,54+i*38,3,B)
    arrow(326,171,209,-34)
    flag(618,119,.6)
    end('有抱负的，有雄心的','年轻律师身边有天平，向上的箭头指向台阶顶端的小旗。','刚迈出第一步，就看准了更高的目标。')

    scene('influential',M)
    bust(166,112,1.46,N,'bob')
    scarf(168,229,.8)
    arrow(293,161,80)
    for i in range(3):
        x=450+116*i
        bust(x,156,.88,[G,P,B][i],['crop','curl','bob'][i])
        scarf(x,224,.54)
    end('有影响力的','设计师戴了条红围巾，旁边三个人也戴上同款。','她带头设计的新款，大家纷纷跟着穿。')

    scene('royal',S)
    bank(400,280,.88)
    crown(402,106,.94)
    for x in (192,610):
        rect(x-44,139,88,149,7,W)
        path(f'M{x-56} 145l56 -85 56 85Z',R)
        rect(x-15,164,30,62,13,B)
    end('王室的，皇家的','宫殿两侧有红顶高塔，正上方是一顶金王冠。','看到王冠，想起王室居住的宫殿。')

    scene('surrounding', M)
    block(327,79,146,174,N,3,4)
    for x in (187,615):
        house(x,137,.65)
        house(x,268,.77,G)
        tree(x-89,218,.61)
    for x in (311,512):
        arrow(x,159,59,180 if x<400 else 0)
    end('周围的，附近的','高楼位于中央，四周分布着村舍和树木。','以酒店为中心，往周围看看。')

    scene('regardless', H)
    for i in range(3):
        x=190+209*i
        bust(x,208-i*17,.69+i*.18,[P,N,G][i],['braid','bob','elder'][i],tie=i==1)
        check(x,74,.81)
    stroke('M121 114H681',N,6)
    end('不论，不管','小孩、职员和老人上方显示完全一样的绿勾。','无论年龄或职位，大家按同一个规定来。')

    scene('disabled',S)
    rect(566,53,130,174,6,N)
    path('M71 285L569 164H712V286Z',FOG)
    ring(307,163,61,N,13)
    stroke('M273 92L291 152H370L411 185H443',B,22)
    face(285,58,.69,'crop')
    stroke('M304 104L343 130',SKIN,17)
    arrow(407,127,113,-16,G)
    end('有残障的','一位坐轮椅的访客沿着缓坡前往大楼入口。','入口设计成缓坡，方便有需要的访客通行。')

    scene('instant',V)
    person(179,148,.97,'oh',G)
    bolt(360,145,.91)
    key(545,173,1.08,N)
    mark(674,101,.88)
    end('瞬间，片刻','闪电般的亮光一闪，惊讶的人想到一把钥匙。','那念头一闪而过，我还以为钥匙丢了。')

    scene('logical',M)
    for i in range(3):
        for j in range(i+1):
            coin(105+i*82,204-j*63,.51)
    arrow(334,165,91)
    car(595,242,.94,B)
    check(581,63,.87)
    end('合乎逻辑的，合理的','硬币一列比一列多，攒够钱后箭头才指向汽车。','先存够钱，再买车，顺序很合理。')

    scene('valid', S)
    rect(146,34,184,254,13,N)
    earth(238,140,.66)
    stroke('M190 238H285',Y,9)
    dot(339,223,52,W)
    check(339,223,.96)
    plane(563,142,.66,-16)
    end('有效的','印有地球图案的护照上有绿色对勾，旁边是飞机。','护照还在有效期内，出国能用。')

    scene('suitable',V)
    film(237,161,1.18,P)
    cross(447,152,.98)
    bust(597,160,1.02,R,'braid','worried')
    end('合适的，适宜的','电影画面和年幼的孩子之间隔着红叉。','这部片子不适合小孩子看。')

    scene('gradually',S)
    for i in range(4):
        thermometer(161+150*i,154,.87,.15+i*.22)
    arrow(147,280,493,0,G)
    end('逐渐地','从左到右，四支温度计的液柱一点点升高。','春天到了，气温一天比一天高。')

    scene('cruel',V)
    sun(139,85,.87)
    moon(666,94,.88)
    dog(350,270,1.06)
    drop(449,165,11)
    arrow(246,70,281,0,FOG)
    end('残忍的，残酷的','太阳换成了月亮，只有一只流着泪的小狗独自在等。','把小狗孤零零地留上一整天，它多难过。')

    scene('awkward',A)
    person(209,179,.72,'shy',B)
    drop(268,160,14)
    talk(360,84,.89)
    for x,hair in ((474,'crop'),(624,'bob')):
        bust(x,171,.98,G,hair,'worried')
    end('尴尬的','说完笑话的人脸红冒汗，对面的两个人没有笑。','本来等大家笑，结果一片安静。')

    scene('worthy',M)
    rect(247,155,310,124,13,G)
    stroke('M326 172H486',N,12)
    heart(404,228,.55,W)
    coin(399,89,.72)
    check(615,137,1.21)
    end('值得支持的','一枚硬币正落进爱心捐款箱，旁边是绿色对勾。','这件事值得做，我愿意出一份力。')

    scene('fancy',NIGHT)
    table(394,205,1.13)
    for x in (252,544):
        oval(x,190,79,17,W)
        path(f'M{x-66} 181a66 62 0 0 1 132 0Z',Y)
        dot(x,113,10,Y)
    candle(399,209,1)
    sparkles(142,105,.93,W)
    sparkles(668,94,.91,W)
    end('高档的，精致的','餐桌中央点着蜡烛，两侧金色餐盖闪着亮光。','连上菜的餐具都这么讲究，真是高档餐厅。')

    scene('mature', S)
    bust(227,152,1.21,G,'braid','smile')
    face(542,183,.97,'baby','sad')
    drop(565,199,11)
    stroke('M292 257Q319 202 482 193',SKIN,26)
    heart(404,104,.75)
    end('成熟的，懂事的','女孩神情平静，主动伸手安慰正在哭泣的小朋友。','虽然年纪小，已经懂得照顾别人的感受。')

    scene('furthermore',H)
    block(130,81,151,176,B,3,4)
    coin(133,210,.72)
    arrow(277,63,71,90,G)
    plus(388,152,.87,N)
    train(471,131,.57)
    stroke('M467 102V65H712V102',N,10)
    end('而且，此外','公寓旁有降价箭头，加号后面是附近的车站和列车。','公寓价格低，还有一项好处，离车站近。')


def final_group():
    scene('cautious', S)
    rect(280,38,408,256,7,FOG)
    for j in range(6):
        rect(300+j*65,143,41,77,4,W)
    car(583,131,.69)
    walker(193,250,.95)
    arrow(199,58,108)
    arrow(190,58,109,180)
    end('谨慎的，小心的','行人停在斑马线前，左右两支箭头提醒留意来车。','过马路前先停一下，左右都要仔细看。')

    scene('rigid',H)
    path('M242 103L306 52H545L556 104V257L498 285H242Z',N)
    path('M243 103L306 52H551L492 103Z',S)
    rect(242,103,253,182,5,B)
    rect(227,98,278,29,6,N)
    stroke('M274 244V158H305',S,11)
    arrow(93,186,118)
    arrow(708,186,120,180)
    end('坚硬的，不易变形的','箭头从两边指向塑料盒，盒子的四角依旧方正。','用力往里压，硬盒子也不容易变形。')

    scene('magnificent',V)
    rect(116,29,568,266,5,N)
    rect(132,44,536,233,2,S)
    mountains(393,271,1.21)
    sun(580,120,.74)
    for x in (161,641):
        path(f'M{x-45} 31h90q3 107 -54 145l48 116h-84Z',P)
    end('壮丽的，宏伟的','窗帘拉开，巍峨的雪山几乎占满整扇窗户。','山峰高耸，一眼望去格外壮观。')

    scene('enthusiastic',H)
    person(395,152,.89,'happy',R,trim='long')
    open_book(400,248,.73,G)
    for i,nation in enumerate(['fr','jp','it']):
        x,y=[(172,78),(162,218),(627,153)][i]
        banner(x,y,.81,nation)
    heart(528,79,.57)
    end('热情的，热衷的','学生面前翻着书，身旁有几面不同国家的旗子和爱心。','一学新语言，她就高兴得笑开了花。')

    scene('vivid',S)
    bust(179,165,1.08,G,'crop','smile')
    thought(480,143,1.55)
    block(384,92,129,119,B,3,3)
    flag(427,93,.35)
    bag(539,222,R,.86)
    star(631,86,34)
    end('生动的，清晰的','记忆中的蓝校舍、校旗和红书包都清清楚楚。','开学第一天，连书包是什么颜色都记得。')

    scene('hence', B)
    snow(175,108,1.18)
    path('M68 212L252 143 312 207 94 274Z',S)
    arrow(287,124,95)
    clock(543,96,.63,8,55)
    for i in range(3):
        car(413+i*129,261,.43,[G,R,Y][i])
    end('因此，所以','结冰的路面旁，箭头指向排长队的车和时钟。','路面结了冰，所以车都堵在了路上。')

    scene('communist',H)
    rect(85,36,462,244,3,D)
    rect(100,50,431,215,2,F)
    factory(303,231,.78)
    flag(221,134,.48)
    for i in range(3):
        heads(398+i*42,242,.56,N)
    walker(651,274,1.07,col=P)
    end('共产主义的','参观者看着博物馆展板，画面里有红旗、工厂与工人。','通过旧展品，了解那个国家过去的社会生活。')

    scene('noble',M)
    walker(236,275,1.21,'M-52 -74L-23 -112M23 -111L100 -80',col=G)
    walker(426,268,.84,'M-96 -107L-21 -115M20 -108L66 -86',col=P)
    heart(345,80,.58)
    coin(614,168,.78)
    cross(615,168,1.79)
    end('高尚的','大人伸手帮助孩子，头顶有爱心，旁边的硬币被划掉。','真心帮助别人，不图钱也不求回报。')

    scene('damp',S)
    oval(400,265,280,32,G)
    for i in range(11):
        x=154+i*48
        leaf(x,274,(-1)**i*17,1.47 if i%2 else .86,G if i%2 else L)
    for x,y in [(211,190),(328,137),(433,178),(540,198),(624,153)]:
        drop(x,y,17)
    cloud(437,72,.61)
    end('潮湿的','雨云散去，草叶上还挂着一颗颗小水滴。','雨停了，摸摸草地，还是湿湿的。')

    scene('luxury',S)
    sea(199)
    palm(161,262,.87)
    block(278,98,249,177,N,5,4)
    for i in range(5):
        star(301+i*51,61,23)
    path('M346 275V230A56 56 0 0 1 458 230V275Z',Y)
    boat(625,239,.58,True)
    end('豪华的，奢华的','海边酒店有金色大门，楼顶上方排列着五颗星。','从房间就能赏海景，住得很奢华。')

    scene('socialist',V)
    bust(199,115,1.42,B,'elder','talk')
    bubble(492,130,1.71)
    factory(487,201,.71)
    for i in range(3):
        heads(439+i*52,211,.61,[G,R,N][i])
    end('社会主义者','男子谈到自己的信念，话框里是工厂和一起劳动的人们。','支持社会主义的人，称为社会主义者。')

    scene('passive',H)
    for i,x in enumerate((176,400,624)):
        bust(x,167,1.04,[G,FOG,B][i],['bob','crop','curl'][i],'smile' if i==1 else 'talk')
    talk(264,71,.73)
    talk(535,71,.73,W,True)
    arrow(401,47,46,90)
    end('被动的，不主动的','两侧同学都在说话，中间的同学没有主动开口。','讨论时只等别人先说，自己很少参与。')

    scene('polish', S)
    banner(189,150,1.28,'pl')
    plate(522,166,1.03)
    for i in range(3):
        at(522,161,1,i*120)
        path('M-62 -41Q0 -106 62 -41Q0 7 -62 -41Z',H)
        stroke('M-62 -41Q-51 -60 -38 -56Q-23 -77 -9 -69Q6 -81 23 -66Q42 -68 62 -41',OAK,6)
        close()
    end('波兰的','波兰白红双色旗旁是一盘带褶边的半月形饺子。','冬天吃着波兰饺子，想起白红两色的国旗。')

    scene('amateur',M)
    bust(203,139,1.29,G)
    rect(232,144,145,106,12,N)
    rect(272,124,61,29,7,N)
    dot(303,194,44,B)
    dot(303,194,28,DARK)
    dot(297,184,10,W)
    bird(578,148,R,Y,.78)
    stroke('M447 232H691',D,12)
    end('业余的','穿便服的摄影爱好者带着相机，身旁的树枝上停着小鸟。','工作之余背着相机拍鸟，享受自己的爱好。')

    scene('primitive',H)
    stroke('M251 264L459 121',D,37)
    path('M366 89L453 54 524 78 579 144 561 193 442 206 383 141Z',FOG)
    path('M371 90L456 119 522 79 493 137 558 191 444 202Z',GREY)
    stroke('M374 95L424 180M399 84L449 200M424 75L476 195',OAK,12)
    end('原始的','一块棱角分明的石头，用绳子牢牢绑在粗木柄上。','早期人类用石头和树枝做成简单的工具。')

    scene('thorough',V)
    doctor(166,120,1.33)
    walker(402,274,1.18,col=B)
    test_sheet(629,153,.95)
    for yy in (74,164,251):
        arrow(526,yy,61,180,G)
    end('彻底的，全面的','医生逐一检查头部、躯干和腿，旁边的清单全部打勾。','从头查到脚，一项也没漏掉。')

    scene('respective',S)
    for i,x in enumerate((181,400,619)):
        c=[P,G,R][i]
        block(x-65,36,130,95,c,2,2)
        arrow(x,199,49,-90,c)
        heads(x,291,.8,c)
    end('各自的，分别的','三个人沿各自的箭头，走向颜色相应的办公楼。','散会后，你回你的办公室，我回我的。')

    scene('afterward', A)
    film(229,155,1.07,B)
    arrow(397,158,96)
    path('M531 130H677L607 293Z',OAK)
    for x,y,c in [(570,120,M),(639,120,PINK),(602,80,W)]:
        dot(x,y,51,c)
    end('后来，之后','电影胶片在左边，顺着箭头往后看是冰淇淋。','先看完电影，之后再去吃冰淇淋。')

    scene('subjective',V)
    film(397,149,.93,B)
    person(159,175,.69,'happy',G)
    person(643,175,.69,'sad',P)
    heart(167,61,.46)
    cross(643,61,.73)
    end('主观的','同一部电影，左边的人笑得开心，右边的人却不喜欢。','同看一部片，评价却取决于各自的喜好。')

    scene('humble',M)
    bust(259,119,1.43,G,'crop','smile')
    medal(260,225,.64)
    bust(550,119,1.43,B,'curl','smile')
    stroke('M325 228L391 254 479 223',SKIN,27)
    heart(403,114,.55)
    end('谦逊的','戴着奖章的人笑着伸出手，与旁边的朋友平等握手。','取得成绩后，待人仍然亲切随和。')

    scene('exceptional',H)
    for i,x in enumerate((217,399,581)):
        yy=[234,168,254][i]
        rect(x-86,yy,172,294-yy,5,[GREY,Y,OAK][i])
        bust(x,yy-98,.85,[P,G,B][i],['curl','bob','crop'][i])
    crown(399,42,.29)
    star(396,228,41,W)
    end('出类拔萃的','三名学生中，女孩站在最高一级的金色领奖台上。','她总是名列第一，成绩特别出色。')

    scene('straightforward', S)
    for i in range(3):
        x=181+i*224
        rect(x-81,65,162,173,9,W)
        if i==0:
            path(f'M{x-54} 103h108v107h-108Z',B)
            stroke(f'M{x-54} 210l108 -107',W,5)
        elif i==1:
            path(f'M{x-54} 210l108 -107v107Z',B)
        else:
            check(x,153,1.27)
        if i<2:
            arrow(x+93,155,39)
    end('简单明了的','图示从正方形沿对角线折到三角形，最后打勾。','一眼就懂，照着步骤做就行。')

    scene('awesome',NIGHT)
    for i,c in enumerate([Y,R,W]):
        path(f'M{230+i*170} 27l-97 176h174Z',c)
        note(207+i*171,168,.84,N)
    for x in range(125,720,108):
        walker(x,282,.56,'M-74 -172L-26 -111M25 -111L71 -176',col=P)
    end('棒极了的','舞台灯光里跃动着音符，台下观众全都举手欢呼。','演出好得让人忍不住大声叫好。')

    scene('fortunately',S)
    car(207,236,.79)
    group('translate(788 0) scale(-1 1)')
    car(344,236,.8,B)
    close()
    bolt(326,114,.71)
    bust(657,138,1.07,G,'crop','smile')
    check(656,263,.81)
    end('幸运的是','两辆车碰到一起，旁边的人安然无恙，身旁打了勾。','出了事故，幸好人都没事。')

    scene('polar',B)
    sea(223)
    path('M107 246L251 205H621L679 250 592 286H216Z',ICE)
    oval(386,183,145,62,W)
    for x in [282,324,419,454]:
        rect(x,191,32,73,16,W)
    dot(512,122,65,W)
    for x in (477,542):
        dot(x,74,21,W)
        dot(x,74,10,S)
    for x in (488,536):
        dot(x,118,7,N)
    oval(512,148,39,25,ICE)
    oval(512,138,17,11,N)
    snow(179,96,.98)
    snow(660,104,.7)
    end('极地的','雪花飘落，一只白色的北极熊站在浮冰上。','想到极地的冰雪，再想站在海冰上的白熊。')

    scene('superb',H)
    bust(195,116,1.39,G,'bob','laugh',tie=True)
    plate(503,162,.99)
    fish_meal(503,158,.92)
    sparkles(664,91,1.21)
    end('极好的，一流的','笑容灿烂的服务员端来一盘鱼，旁边闪着金光。','菜做得好极了，服务也让人满意。')

    scene('worthwhile',V)
    clock(172,98,.58,5)
    open_book(213,220,.83,G)
    arrow(338,169,91)
    earth(564,171,1.15)
    talk(499,74,.65)
    talk(668,137,.66,W,True)
    end('值得的','花在书本上的时间，换来在地球各地交谈的机会。','多学一门语言，就能和更多人交流。')

    scene('graceful',A)
    stroke('M373 183L407 278M417 182Q516 168 576 96',SKIN,18)
    stroke('M398 125Q295 179 233 96M410 122Q507 79 476 34',SKIN,16)
    path('M370 111H427L431 158 511 198Q392 232 290 191L372 158Z',P)
    dot(390,50,20,HAIR)
    face(395,80,.68,'bob','laugh')
    stroke('M253 177C101 247 636 283 602 181',W,10)
    arrow(572,164,46,38,P)
    end('优雅的','舞者舒展双臂，单足踮起，身旁留下一道柔和的弧线。','手臂展开，轻盈地转过舞台。')

    scene('overseas',S)
    sea(218)
    house(158,230,1.05)
    block(547,64,138,166,N,3,4)
    bag(627,259,OAK,.93)
    boat(385,233,.58,True)
    arrow(282,93,212)
    end('在海外，在国外','家和办公楼分在海的两边，中间有一条帆船。','离开家，去大海另一边的国家工作。')

    scene('contradictory',H)
    for i,x in enumerate([238,563]):
        bust(x,184,.95,[B,G][i],['crop','bob'][i],'talk')
        bubble(x,86,1,W,bool(i))
        arrow(x-58+116*i,85,118,i*180)
    cross(401,188,.83)
    end('相互矛盾的','两位目击者的话框里，一支箭头向右，另一支却向左。','一个说车往左开，一个说往右，两个说法冲突。')

    scene('autonomous',M)
    path('M120 88L305 32 520 47 684 121 596 267 265 294 99 213Z',B)
    path('M204 134L379 61 554 125 510 251 273 264Z',Y)
    bank(376,223,.48)
    arrow(686,65,180,146)
    end('自治的','一张示意地图内有块黄色区域，区内画着当地议事厅。','在国家之内，这个地区依法管理自己的事务。')

    scene('premier',S)
    bank(401,149,.53)
    bust(402,162,1.13,N,'elder','talk',tie=True)
    for x in (190,610):
        bust(x,167,1.02,G,'bob' if x==190 else 'crop',tie=True)
        bag(x+74,283,OAK,.69)
    table(397,242,.87)
    end('总理','政府大楼前，总理坐在中间，与带公文包的商界人士会面。','由政府首脑出面，会见商界代表。')

    scene('splendid', '#F7AA83')
    dot(329,118,86,Y)
    mountains(274,231,1.12)
    mountains(527,244,1.21)
    stroke('M114 251H690M114 285H690',N,12)
    for x in range(130,690,77):
        stroke(f'M{x} 255V286',N)
    sparkles(642,72,.84,W)
    end('壮丽的，极美的','从酒店阳台望去，金色的太阳在连绵雪峰后升起。','群峰映着金光，眼前的景色美极了。')

    scene('frank',V)
    bust(184,147,1.19,G,'crop','talk')
    bubble(388,115,1.16)
    cross(387,114,1.05)
    page(598,160,.97,6)
    end('坦率的，直言的','面对一份计划，说话的人直接亮出表示不赞成的红叉。','心里觉得行不通，就直截了当地告诉对方。')

    scene('abnormal',M)
    for i in range(5):
        x=143+i*125
        rect(x-33,61,66,198,29,W)
        rect(x-48,52,96,20,6,FOG)
        h=155 if i==3 else 66
        rect(x-24,250-h,48,h,22,R)
    ring(517,120,68,N,7)
    mark(578,65,.77,False,R)
    end('异常的','一排试管中有一支的红色液柱明显高于其他，被圈了出来。','同样的检查，偏偏这一项和正常值相差很大。')

    scene('botanical', M)
    rect(93,226,616,55,23,G)
    for i in range(3):
        x=168+95*i
        stroke(f'M{x} 234V{121+i*30}',G)
        leaf(x,221,-42,.55,G)
        flower(x,111+i*28,.62,[R,P,MELON][i])
    palm(602,242,.85)
    walker(476,265,.82)
    end('植物的，植物学的','一名游客漫步在不同花卉、绿叶和棕榈树之间。','在植物园里，慢慢认识各种花草树木。')

    scene('fluent',S)
    bust(164,126,1.37,P,'bob','talk')
    bubble(474,126,1.77)
    banner(382,127,.81,'fr')
    banner(567,127,.81,'es')
    stroke('M321 202Q371 178 424 202T531 202T640 202',B)
    end('流利的','说话者的话框中有法国和西班牙国旗，一条流畅的曲线贯穿下方。','两种语言都能一口气说下去，丝毫不卡顿。')

    scene('harmonious',A)
    for x,col,hair in [(226,G,'crop'),(574,P,'bob')]:
        bust(x,136,1.23,col,hair,'laugh')
    heart(399,108,.85)
    stroke('M293 246Q397 160 511 246',SKIN,26)
    note(333,195,.46,N)
    note(458,192,.48,N)
    end('和谐的，和睦的','两人相视而笑，手拉着手，中间飘着音符和爱心。','两个人相处起来，像合唱一样合拍。')

    scene('labour', H)
    sun(159,92,.92)
    for i in range(3):
        for j in range(3-i):
            rect(468+i*43+j*87,244-i*49,81,43,4,OAK)
    walker(324,284,1.22,'M-21 -107L-90 -96M21 -108L90 -96',col=G)
    rect(217,144,216,56,5,OAK)
    for x in (220,429):
        dot(x,172,14,SKIN)
    drop(411,71,14)
    end('体力劳动','阳光下，工人流着汗抱起一块重砖，旁边堆着砖块。','靠双手搬砖，出力又出汗。')

    scene('sincerely',M)
    envelope(242,161,1.22)
    heart(434,85,.63)
    bust(599,148,1.13,P,'bob')
    rect(548,101,102,24,6,W)
    plus(597,102,.25)
    end('真诚地，衷心地','爱心从信封飞向头上缠着绷带的人。','把心意装进信里，衷心盼你早日康复。')


def draw():
    daily()
    context()
    route()
    final_group()
