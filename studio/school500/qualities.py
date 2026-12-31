"""125 pictures for qualities, feelings and adverbs in the school set."""
from common import start, end, oval, rect, path, group, close
from basic500.ideas import (at, dot, stroke, arrow, sun, moon, check, cross, heart, clock, tree,
                            book, house, heads, coin, bolt, calendar, seat, pin,
                            N, R, G, Y, B, L, W, D, P, S, M, H, V, A, F)
from basic500.living import (star, eye, pup, rays, drop, fish, bubble, leaf,
                             water, skin, green, blue, pink, red, orange)
from basic500.places import walker, run, bus, plane, wheel

MIST = '#DAEAF6'
POWDER = '#FCB3BC'
HAZEL = '#633748'
HAIR = '#462D48'
BARK = '#B75F31'
ICE = '#F2FCFF'
MELON = '#FF9460'
FOG = '#6C7895'
DARK = '#143458'


def sky(word, top=S, bottom=F):
    return start(word, top, bottom)


def mark(x, y, s=1, question=True, color=N):
    at(x, y, s)
    if question:
        stroke('M-23 -21C-23 -54 25 -51 25 -20Q25 -8 10 1Q0 6 0 16', color, 12)
    else:
        stroke('M0 -42L0 16', color, 16)
    dot(0, 37, 9, color)
    close()


def cloud(x, y, s=1, col=W, rain=0):
    at(x, y, s)
    for dx, dy, r in [(-70, -14, 37), (-18, -38, 47), (36, -29, 40), (73, -12, 35)]:
        dot(dx, dy, r, col)
    rect(-76, -28, 155, 51, 19, col)
    for i in range(rain):
        for j in range(5):
            stroke(f'M{j*42-78+i%2*10} {41+i*47}l-15 29', blue, 8)
    close()


def floor(x=400, y=281, rx=197, col=N):
    oval(x, y, rx, 13, col, .19)


def person(x, y, s=1, mood='ok', shirt=B, hair=HAIR, trim='short', gaze=0):
    """Portrait centred at the eyes. Hairline to lower chest, y -107..154."""
    at(x, y, s)
    if trim == 'long':
        rect(-95, -69, 190, 193, 67, hair)
    path('M-105 150Q-105 75 0 74Q105 75 105 150Z', shirt)
    rect(-25, 47, 50, 55, 18, MELON)
    for xx in (-84, 84):
        dot(xx, 2, 19, skin)
    rect(-83, -86, 166, 161, 70, skin)
    if trim != 'baby':
        path('M-82 -5C-133 -130 122 -156 85 -8L57 -51Q-3 -25 -25 -45L-7 -65L-44 -49Q-74 -40 -82 -5', hair)
    else:
        stroke('M-18 -75Q3 -59 18 -77Q23 -96 0 -91', hair, 7)
    for sign in (-1, 1):
        at(33*sign, 1)
        if mood in ('happy', 'pleased'):
            stroke('M-14 1Q0 -21 14 1', N, 7)
        elif mood in ('tired', 'shame'):
            stroke('M-15 0Q0 11 15 0', N, 7)
        elif mood in ('fear', 'oh'):
            dot(0, 1, 19, W)
            eye(gaze, 1, 9)
        elif mood == 'blind':
            rect(-30, -15, 60, 37, 13, DARK)
            stroke('M-14 8l13 -14', FOG, 5)
        else:
            eye(gaze, 1, 9)
            if mood in ('anxious', 'sad', 'angry', 'shy', 'strict'):
                slope = -sign * (13 if mood in ('angry', 'strict') else -10)
                stroke(f'M-14 {-18-slope/2}l28 {slope}', N, 6)
        if mood in ('shy', 'happy', 'shame', 'pleased'):
            oval(sign*19, 23, 17, 9, '#F78278')
        close()
    if mood == 'blind':
        stroke('M-67 1H67', DARK, 7)
    if mood == 'happy':
        path('M-34 28Q0 35 34 28Q28 61 0 61Q-28 61 -34 28', N)
        oval(0, 52, 15, 5, red)
    elif mood in ('sad', 'tired', 'angry', 'shame', 'anxious'):
        stroke('M-19 44Q0 25 19 44', N, 6)
    elif mood in ('fear', 'oh'):
        oval(0, 38, 14, 18, N)
    elif mood == 'strict':
        stroke('M-18 39H18', N, 6)
    elif mood == 'shy':
        stroke('M-9 34Q4 42 14 36', N, 5)
    else:
        stroke('M-22 32Q0 53 22 32', N, 6)
    close()


def test_sheet(x, y, s=1, correct=3, angle=0):
    at(x, y, s, angle)
    rect(-92, -115, 184, 230, 9, W)
    rect(-55, -93, 110, 16, 8, N)
    for i in range(3):
        rect(-66, -42+i*54, 72, 11, 5, FOG)
        (check if i < correct else cross)(43, -38+i*54, .45)
    close()


def chat(x, y, s=1, col=W):
    at(x, y, s)
    rect(-105, -58, 210, 116, 39, col)
    path('M-55 48L-68 83 -11 54Z', col)
    close()


def sportsball(x, y, s=1):
    at(x, y, s)
    dot(0, 0, 75, N)
    dot(0, 0, 69, W)
    for i in range(5):
        at(0, 0, 1, i*72)
        stroke('M0 0L0 -66', N, 4)
        path('M-19 -66L-21 -51 0 -40 21 -51 19 -66Q0 -77 -19 -66', N)
        close()
    path('M0 -28L27 -8 16 24H-16L-27 -8Z', N)
    close()


def dog(x, y, s=1, jump=False):
    at(x, y, s)
    stroke('M-72 -61Q-135 -102 -107 -121', BARK, 19)
    if jump:
        stroke('M-60 -70L-112 -25M18 -41L-33 -4M55 -50L128 -90', BARK, 21)
    else:
        for i in (-67, -30, 27, 61):
            stroke(f'M{i} -42V-6h9', BARK, 17)
    rect(-87, -94, 165, 70, 32, MELON)
    pup(70, -110, .54, 'bark' if jump else '')
    close()


def bench(x, y, s=1):
    at(x, y, s)
    for dx in (-74, 58):
        rect(dx, -76, 16, 76, 3, N)
    for k in (-122, -94, -63):
        rect(-101, k, 202, 22, 9, BARK)
    close()


def key(x, y, s=1, angle=0):
    at(x, y, s, angle)
    dot(-46, 0, 44, Y)
    dot(-55, 0, 16, W)
    stroke('M-21 0H82V31M50 0V19', Y, 22)
    close()


def umbrella(x, y, s=1):
    at(x, y, s)
    stroke('M0 -51V98Q-5 146 -41 108', N, 11)
    path('M-132 4Q0 -169 132 4Q82 -17 48 10Q0 -12 -46 10Q-86 -12 -132 4', red)
    path('M-46 10Q-17 -88 0 -83Q26 -78 48 10Q0 -12 -46 10', Y)
    close()


def bowl(x, y, s=1, empty=False):
    at(x, y, s)
    path('M-114 -93Q-97 7 0 5Q97 7 114 -93Z', B)
    oval(0, -93, 114, 36, W)
    if not empty:
        oval(0, -92, 100, 27, Y)
        for dx, dy in [(-57, -96), (2, -84), (39, -97)]:
            dot(dx, dy, 10, R)
        stroke('M-12 -106L4 -100M55 -91H68M-34 -84L-25 -93', G, 6)
    close()


def sound(x, y, s=1, col=red):
    at(x, y, s)
    for j in (1, 2, 3):
        stroke(f'M{21*j} {-27*j}q{23*j} {27*j} 0 {54*j}', col, 10)
    close()


def feelings():
    sky('afraid', A)
    dog(216, 268, 1.05, True)
    rays(357, 128, -12, red)
    person(546, 133, 1.05, 'fear', P, D, 'long', -4)
    drop(642, 88, 11)
    end('害怕的', '小狗突然跳起，女孩睁大双眼看着它，额边冒汗。', '一看见迎面扑来的小狗，吓得冒出了汗。')

    sky('proud', H)
    person(225, 137, 1, 'pleased', G, D, 'long')
    person(553, 138, 1, 'happy')
    person(398, 191, .65, 'happy', red)
    path('M373 232L398 257 424 232', B, 7)
    dot(398, 266, 17, Y)
    heart(398, 75, .54)
    end('自豪的', '孩子佩着金牌，笑容满面的父母分站两旁。', '孩子胸前的奖牌，让父母笑得合不拢嘴。')

    sky('weak', V)
    person(293, 150, .93, 'tired', FOG)
    drop(210, 115, 11)
    rect(438, 103, 197, 106, 20, N)
    rect(632, 136, 18, 39, 6, N)
    rect(449, 114, 175, 84, 12, W)
    rect(458, 124, 28, 64, 7, R)
    end('虚弱的', '一个人疲惫地闭着眼，身边的电池仅剩一格红色电量。', '病了好几天，身体像快没电的电池。')

    sky('blind')
    rect(92, 231, 630, 67, 13, FOG)
    for x in range(142, 690, 96):
        path(f'M{x} 236l-22 55h52l22 -55Z', W)
    stroke('M260 184L239 265M265 209L309 265', N, 20)
    person(270, 97, .68, 'blind', B)
    stroke('M208 173L157 262', W, 11)
    dot(157, 262, 7, R)
    dog(499, 263, 1)
    stroke('M334 170L445 196 479 178 510 230', R, 11)
    end('失明的', '戴墨镜的行人一手执白杖，一手牵着导盲犬过斑马线。', '眼睛看不见，白杖和导盲犬带他过街。')

    sky('confident', M)
    person(396, 132, .97, 'ok', P, D, 'long')
    rect(252, 225, 296, 70, 9, N)
    stroke('M502 228L486 181', FOG, 10)
    rect(460, 165, 45, 23, 11, N)
    check(614, 113, 1.47)
    star(204, 99, 31, Y)
    end('有信心的', '女孩微笑着站上讲台，身边出现大大的绿勾。', '走到话筒前，她相信自己能讲好。')

    sky('sudden', H)
    floor(456, 275, 121)
    path('M101 112L186 125 188 62 232 110 279 62 271 153 307 202 235 189 165 236 172 161Z', R)
    mark(222, 149, .72, False, W)
    dog(499, 211, 1.08, True)
    for x in (423, 493, 573):
        stroke(f'M{x} 224l5 25', N, 7)
    end('突然的', '一声巨响在小狗身边炸开，爪子一下腾空。', '没有预兆，砰的一声，小狗跳了起来。')

    for w, yes in [('unfortunately', False), ('luckily', True)]:
        sky(w, '#A0C2E7')
        cloud(259, 78, .7, FOG, 5)
        cloud(555, 78, .7, FOG, 5)
        if yes:
            umbrella(416, 103, .86)
            star(509, 64, 21)
        person(408, 185, .72, 'pleased' if yes else 'sad', G if yes else R)
        if yes:
            end('幸运的是', '两侧都下着大雨，带伞的人在伞下微笑。', '幸好有把伞，大雨也淋不着。')
        else:
            for x in (366, 419, 466):
                stroke(f'M{x} 44l-18 43', B, 9)
            drop(365, 197, 12)
            drop(456, 179, 11)
            oval(410, 297, 151, 10, B)
            end('不巧的是', '大雨迎面落下，没带伞的人脸上都是水。', '偏偏今天忘带伞，偏偏今天下了雨。')

    sky('exciting', M)
    rect(505, 50, 160, 213, 4, W)
    for x in range(517, 664, 24):
        rect(x, 60, 5, 203, 2, G)
    for y in range(64, 263, 27):
        rect(512, y, 153, 5, 2, G)
    stroke('M116 225Q243 57 452 135M136 255Q283 125 437 169', B, 12)
    sportsball(481, 152, 1.1)
    rays(574, 116, -28)
    rays(586, 207, 24)
    end('令人激动的', '足球带着两道弧线飞进球门，网边炸开欢呼的亮线。', '球飞进球网的那一刻，真让人激动。')

    sky('shy', V)
    person(511, 143, .99, 'shy', R, D, 'short', -4)
    rect(356, 30, 143, 261, 12, B)
    dot(471, 169, 11, Y)
    for x in (180, 278):
        heads(x, 237, 1.31, FOG)
    end('害羞的', '陌生人站在门前，红着脸的孩子只从门后露出半张脸。', '生人来了，他害羞地躲在门后。')

    sky('embarrassed', H)
    person(254, 144, .94, 'ok', G, D, 'long')
    person(560, 159, .89, 'shy', P, HAIR, 'short', -4)
    drop(629, 120, 11)
    chat(409, 82, .72)
    mark(411, 80, .72)
    end('尴尬的', '两人见面，问号挂在对话框里，忘了名字的那个人红着脸冒汗。', '刚要打招呼，却叫不出名字。')

    sky('satisfied', M)
    person(295, 135, 1.02, 'pleased', G)
    test_sheet(521, 164, .96, 3, 8)
    star(618, 59, 22, Y)
    end('满意的', '学生看着打满绿勾的试卷，眯眼笑了。', '看见自己的成绩，心里很满意。')

    sky('frightening', V)
    rect(177, 44, 444, 212, 12, DARK)
    path('M314 228V146A85 85 0 0 1 484 146V229L441 203 398 228 358 203Z', ICE)
    for x in (365, 433):
        dot(x, 131, 12, DARK)
    oval(399, 171, 12, 19, DARK)
    for x in (256, 541):
        person(x, 226, .46, 'fear', R)
    end('吓人的', '银幕上升起白色幽灵，两个观众吓得张大嘴。', '电影里的幽灵，把观众吓一跳。')

    sky('happily')
    floor(406, 278, 208)
    tree(591, 267, 1.21)
    sun(194, 91, .91)
    for x, y, col in ((298, 224, R), (430, 258, P)):
        walker(x, y, .89, 'M-65 -155L-19 -112M19 -112L63 -166', col=col)
    sportsball(386, 107, .41)
    end('开心地', '晴朗的公园里，两个孩子举着手跳起来追球。', '看他们跳得那么高，玩得多开心。')

    sky('satisfying', H)
    bowl(274, 244, 1.08, True)
    stroke('M212 140L161 65', N, 13)
    oval(160, 65, 20, 26, N)
    person(526, 136, .98, 'pleased', red, BARK)
    heart(600, 229, .4, F)
    end('令人满足的', '碗里的饭吃得干干净净，旁边的人笑眯了眼。', '热饭吃得一粒不剩，真让人满足。')

    sky('sore', A)
    stroke('M294 64L420 136 393 252 466 261', skin, 61)
    stroke('M273 53L366 106', B, 76)
    stroke('M392 257L474 264', N, 41)
    for x, y, s in ((505, 133, .53), (308, 184, .41)):
        bolt(x, y, s, red)
    rays(461, 166, 51, R)
    end('酸痛的', '一条腿弯着膝盖，小腿两旁有红色闪电形的疼痛符号。', '昨天跑了长路，今天腿一动就酸痛。')

    sky('sadly', V)
    rect(182, 34, 253, 234, 6, N)
    rect(192, 44, 233, 214, 0, S)
    cloud(308, 116, .76, FOG, 2)
    stroke('M310 40V255M192 160H424', W, 10)
    person(548, 148, .97, 'sad', P, D, 'long', -4)
    drop(514, 177, 11)
    end('伤心地', '女孩眼角挂着泪，难过地望向窗外的雨。', '窗外在下雨，她也在流泪。')

    sky('thankful', A)
    person(280, 153, .89, 'pleased', R)
    person(525, 154, .89, 'ok', G, D)
    stroke('M352 261L408 241 455 262', skin, 22)
    heart(401, 128, .53)
    end('感激的', '两个人握着手，微笑间升起一颗红心。', '受人帮助，握住对方的手表达感谢。')

    sky('angrily', A)
    rect(127, 31, 157, 253, 4, D)
    rect(140, 45, 131, 239, 2, BARK)
    dot(246, 166, 11, Y)
    rays(290, 140, 4, red)
    rays(276, 237, 4, red)
    person(527, 135, 1.02, 'angry', R)
    stroke('M629 42v23m10 9h24m-48 0h-24m38 11v23', R, 9)
    end('生气地', '一个人眉头紧皱，身旁的门砰地关上。', '气得眉毛倒竖，关门也格外响。')

    sky('forgetful', V)
    person(397, 171, .86, 'oh', B, FOG)
    for x in (370, 425):
        dot(x, 168, 21, N)
        dot(x, 168, 16, W)
        eye(x, 168, 9)
    stroke('M389 168H404', N, 6)
    key(400, 60, .68, 4)
    for x in (208, 587):
        mark(x, 131, 1.09)
    end('健忘的', '老人到处找钥匙，钥匙却搁在自己头顶。', '东西刚放下，转眼就忘记放哪儿了。')

    sky('energetic', H)
    run(415, 271, 1.16)
    for i in range(3):
        stroke(f'M{150+i*29} {140+38*i}h109', orange, 12)
    bolt(608, 154, .99, orange)
    end('精力充沛的', '孩子迈开大步奔跑，旁边还有一大束橙色闪电。', '像充满电一样，跑了一整天。')

    sky('anxious', V)
    clock(249, 137, .85, 8, 58)
    person(520, 149, .94, 'anxious', P, D, 'long')
    drop(602, 119, 13)
    stroke('M442 246L481 269 504 236 522 265 542 232 591 263', skin, 18)
    end('焦虑的', '离九点只差两分钟，女孩皱眉冒汗，双手紧张地绞在一起。', '面试时间快到了，心里七上八下。')

    sky('confused', M)
    person(398, 201, .61, 'oh', B)
    mark(396, 73, .95, True, red)
    bus(195, 211, .72)
    bus(601, 211, .72, G)
    arrow(322, 100, 73, 180)
    arrow(469, 100, 73)
    end('困惑的', '两辆公交车停在左右两边，中间的人头上顶着问号。', '两边都有车，该坐哪一辆呢？')

    sky('ashamed', V)
    person(247, 141, 1, 'ok', B)
    person(557, 141, 1, 'ok', G, BARK, 'long')
    person(400, 201, .68, 'shame', red)
    chat(396, 77, .74)
    cross(397, 76, .88)
    end('羞愧的', '父母站在两边，孩子红着脸闭上眼，说过的话被打了红叉。', '撒了谎，羞愧得不敢看爸妈。')

    sky('adorable', A)
    person(399, 155, .93, 'happy', B, BARK, 'baby')
    path('M303 117Q397 -51 494 117Z', Y)
    rect(298, 99, 199, 26, 13, Y)
    dot(399, 47, 21, W)
    for x in (223, 583):
        heart(x, 131, .51)
    end('可爱的', '宝宝戴着一顶黄色小帽，笑脸旁浮着两颗心。', '戴上小黄帽，可爱得叫人心都化了。')


def open_book(x, y, s=1, col=G):
    at(x, y, s)
    path('M-123 -60H123V70H-123Z', col)
    for i in (-1, 1):
        group(f'scale({i} 1)')
        path('M0 -48Q38 -83 110 -75V51Q53 40 0 64Z', W)
        for j in range(3):
            stroke(f'M21 {-30+26*j}q31 -12 66 -9', FOG, 6)
        close()
    close()


def table(x, y, s=1):
    at(x, y, s)
    stroke('M-136 1V85M136 1V85', D, 17)
    rect(-167, -10, 334, 28, 8, BARK)
    close()


def pizza(x, y, s=1):
    at(x, y, s)
    path('M0 74L-72 -56Q0 -99 72 -56Z', Y)
    stroke('M-72 -56Q0 -99 72 -56', BARK, 16)
    for dx, dy in ((-27, -36), (24, -37), (0, 8)):
        dot(dx, dy, 13, red)
    close()


def notes(x, y, s=1, col=B):
    at(x, y, s)
    stroke('M-31 40V-30L30 -48V20', col, 12)
    for dx, dy in ((-45, 40), (16, 21)):
        oval(dx, dy, 21, 14, col)
    close()


def conduct():
    sky('positive', M)
    path('M320 283L521 72 694 283Z', G)
    path('M476 119L521 72 569 130 523 105Z', W)
    person(213, 152, .89, 'happy', B)
    arrow(333, 226, 181, -49)
    sun(635, 89, .83)
    end('积极的', '面对陡坡，笑脸旁的箭头向着山顶攀升。', '难关就在眼前，笑着想办法往上走。')

    sky('negative', V)
    person(261, 144, .98, 'sad', P)
    test_sheet(529, 165, .88, 0, -9)
    arrow(371, 74, 129, 72)
    end('消极的', '考生低垂眉毛，心里已经把试卷打满红叉，箭头朝下。', '还没考试，就觉得自己会考砸。')

    sky('successful', H)
    rect(187, 40, 426, 212, 7, N)
    for x in (182, 539):
        rect(x, 33, 80, 229, 12, red)
        stroke(f'M{x+10} 153h60', Y, 13)
    walker(391, 233, .86, 'M-74 -100L-19 -112M19 -112L67 -159')
    star(300, 81, 22)
    star(492, 140, 26)
    for i in range(8):
        heads(205+57*i, 294, .64, P if i % 2 else B)
    end('成功的', '演员在明亮的舞台上谢幕，幕前座无虚席。', '台下坐得满满的，演出取得了成功。')

    sky('independent', S)
    house(204, 264, 1.23)
    tree(88, 261, .75)
    arrow(348, 146, 118)
    house(601, 252, .86, G)
    walker(492, 271, .87)
    key(531, 197, .27, -26)
    end('独立的', '一个人拿着钥匙，从大房子搬向自己的小屋。', '有了自己的钥匙，生活靠自己打理。')

    sky('responsible', H)
    rect(148, 33, 250, 132, 6, D)
    rect(155, 40, 236, 118, 2, G)
    walker(493, 266, 1.11, 'M-74 -164L-19 -112M19 -112L56 -74')
    stroke('M607 44L515 236', D, 13)
    path('M496 207L553 234 542 288H433Z', Y)
    star(372, 245, 29, G)
    end('负责的', '黑板前，一个同学举手认领扫帚，地板已经扫得发亮。', '教室谁来扫？我举手，我负责。')

    sky('united', M)
    for i in range(4):
        x = 212 + i*124
        walker(x, 265, 1.02, 'M-61 -109L-20 -112M19 -112L61 -109', col=R)
    heart(394, 63, .54)
    end('团结的', '四个同学穿着统一的队服，手拉着手站在一起。', '一个班，一颗心，大家把手连起来。')

    sky('honest', M)
    rect(132, 49, 225, 223, 9, D)
    rect(146, 63, 197, 195, 3, S)
    stroke('M149 73L232 148 209 181 266 255M337 91L232 148 339 217M145 222L209 181', W, 10)
    sportsball(290, 256, .55)
    walker(511, 275, 1.12, 'M-79 -120L-19 -112M19 -112L56 -183')
    check(639, 90, 1.12)
    end('诚实的', '足球打碎玻璃后，孩子举手承认，旁边有一个绿勾。', '窗户是我打破的，敢说实话。')

    sky('strict', V)
    person(278, 143, .99, 'strict', N, HAIR, 'long')
    test_sheet(546, 150, 1, 2)
    stroke('M353 273L574 224', BARK, 10)
    end('严格的', '老师神情严肃，用教鞭指出试卷上唯一的错题。', '哪怕只有一个错误，老师也会指出来。')

    sky('handsome', S)
    person(400, 136, 1.06, 'ok', N)
    path('M347 224L400 292 453 224 426 214 400 245 375 214Z', W)
    path('M389 233H411L420 264 400 292 380 264Z', R)
    for x, y in ((195, 93), (565, 170), (597, 73)):
        star(x, y, 32, Y)
    end('英俊的', '年轻人发型整齐，西装领口系着红领带，笑脸旁闪着星光。', '抬头一笑，英俊又精神。')

    sky('generous', H)
    person(220, 146, .86, 'happy', G)
    person(583, 170, .73, 'ok', B, D)
    clock(404, 124, .74, 3)
    arrow(327, 236, 152)
    heart(492, 74, .42)
    end('慷慨的', '微笑的大人把时钟送向孩子，旁边有颗红心。', '肯把宝贵的时间分给别人，也是一种慷慨。')

    sky('polite', M)
    walker(549, 272, 1.16, col=G)
    stroke('M276 182L250 270M274 186L298 270', N, 18)
    at(269, 203, .72, 39)
    person(0, -123, .79, 'pleased', R)
    close()
    stroke('M298 156L366 198', skin, 16)
    heart(421, 91, .43)
    end('有礼貌的', '学生见到老师，微笑着弯腰行礼。', '见到老师，躬身问好。')

    sky('rude', A)
    person(333, 146, .97, 'oh', Y)
    for x, y in [(332, 182), (364, 177), (396, 185), (415, 156)]:
        dot(x, y, 9, BARK)
    sound(442, 159, .71, red)
    cross(583, 138, 1.31)
    end('不礼貌的', '嘴里含着食物就开口说话，面包屑飞了出来，右边打着红叉。', '满嘴食物还说话，多不礼貌。')

    sky('dishonest', V)
    test_sheet(239, 158, .96, 2, -7)
    test_sheet(547, 158, .96, 2, 7)
    arrow(364, 146, 64)
    cross(399, 231, .8)
    end('不诚实的', '左边的作业被原样抄到右边，连错误都一模一样，旁边有红叉。', '连错题都照搬，这是不诚实的行为。')

    sky('naughty', H)
    person(252, 134, 1, 'shy', R, BARK, 'short', 5)
    path('M300 126Q304 119 318 128', HAIR, 8)
    rect(431, 132, 223, 162, 9, D)
    rect(446, 154, 193, 117, 5, HAIR)
    path('M457 226H497L541 246V262H457Z', pink)
    stroke('M458 262H541', W, 7)
    rect(541, 150, 99, 125, 5, BARK)
    dot(560, 215, 6, Y)
    end('淘气的', '男孩偷偷看向半开的柜门，里面露出姐姐的一只粉色鞋子。', '偷偷藏起一只鞋，看看姐姐找不找得到。')

    sky('politely', A)
    person(303, 150, .94, 'pleased', P)
    chat(530, 98, 1.09)
    heart(529, 101, .57)
    stroke('M328 206L304 259 276 207', skin, 17)
    end('有礼貌地', '男孩合起双手轻轻微笑，说话的气泡里有一颗心。', '微笑着，客客气气地说声谢谢。')

    sky('quietly', H)
    for i in range(6):
        book(126, 69+i*33, 143, [B, G, R][i%3])
    person(456, 139, 1.06, 'ok', G, D)
    open_book(455, 245, .88)
    sound(593, 135, .31, FOG)
    stroke('M588 174L641 99', red, 9)
    end('安静地', '一摞书旁，孩子捧着打开的书默读，身边有静音符号。', '图书馆里，安安静静地翻书。')

    for w in ('noisy', 'silent'):
        loud = w == 'noisy'
        sky(w, A if loud else M)
        for x in (213, 399, 587):
            person(x, 154, .72, 'oh' if loud else 'ok', B, D)
            if loud:
                sound(x+64, 168, .56)
            else:
                open_book(x, 233, .65)
        rect(89, 267, 624, 23, 6, D)
        if loud:
            for x in (149, 329, 499):
                rays(x, 73, -15, R)
            end('吵闹的', '三个学生同时张嘴讲话，教室里到处是红色声波。', '人人都在说，教室嗡嗡响。')
        else:
            stroke('M384 28L422 73', red, 7)
            sound(388, 50, .38, N)
            end('寂静的', '一排学生低头看书，头顶声波符号被划掉。', '大家都闭了嘴，教室鸦雀无声。')

    sky('beautifully', V)
    person(349, 136, 1.04, 'happy', P, HAIR, 'long')
    stroke('M253 267L298 194', N, 18)
    dot(299, 186, 21, FOG)
    for i, col in enumerate((R, P, B)):
        notes(490+i*64, 185-i*52, .55, col)
    star(202, 100, 22)
    end('优美地', '女孩对着话筒歌唱，轻盈的彩色音符一路向上飘。', '声音又轻又美，音符也跟着跳起来。')

    sky('easily', M)
    clock(194, 160, .74, 12, 2)
    rect(333, 85, 157, 158, 18, Y)
    for dx, dy in ((0, -43), (0, 43), (-43, 0), (43, 0)):
        dot(411+dx, 162+dy, 15, W)
    dot(411, 162, 18, N)
    check(570, 135, 1.19)
    star(574, 219, 22, G)
    end('轻松地', '时钟只过了两分钟，旁边的图形谜题已打上绿勾。', '分针才挪两小格，谜题就解开了。')

    sky('loyal', S)
    walker(278, 262, 1.15, col=G)
    dog(470, 262, 1.03)
    stroke('M341 178Q357 223 418 178', R, 8)
    heart(432, 75, .51)
    end('忠诚的', '小狗紧贴主人身边，他们之间有一颗心。', '主人走到哪里，它就跟到哪里。')

    sky('selfish', H)
    person(199, 150, .92, 'sad', B)
    person(619, 150, .92, 'happy', R)
    oval(359, 249, 102, 37, W)
    pizza(492, 177, .77)
    arrow(368, 158, 60)
    end('自私的', '桌上只剩空盘，一人拿走最后一片披萨，另一人失望地看着。', '只想着自己，最后一片也没留给别人。')

    sky('greedy', A)
    person(409, 127, .95, 'happy', G)
    for i in range(5):
        x = 180 + 100*i
        rect(x, 219, 90, 73, 7, BARK)
        rect(x, 217, 90, 23, 6, W)
        dot(x+44, 209, 14, red)
    arrow(108, 165, 119)
    arrow(708, 165, 119, 180)
    end('贪心的', '孩子把左右两边的蛋糕都往自己面前收，整整五块。', '一块还不够，恨不得全都归自己。')

    sky('outgoing', M)
    for i, x in enumerate((208, 398, 588)):
        person(x, 170, .79, 'happy' if i == 1 else 'ok', [G, R, B][i])
    for i in (-1, 1):
        chat(394+i*110, 67, .57)
        for j in range(3):
            dot(372+i*110+j*22, 67, 6, P)
    end('外向的', '中间的姑娘开怀大笑，主动和左右两边的人聊起天。', '刚见面就和大家聊得来。')

    sky('merry', M)
    for x in (212, 588):
        path(f'M{x} 42l-91 201h182Z', G)
        rect(x-12, 243, 24, 41, 3, D)
        star(x, 51, 27)
        for dx, dy in ((0, 112), (-32, 164), (44, 199)):
            dot(x+dx, dy, 11, red)
    person(400, 175, .77, 'happy', red)
    path('M332 118Q366 7 513 85L481 107 455 117Z', red)
    rect(327, 100, 145, 26, 13, W)
    dot(512, 83, 19, W)
    end('欢乐的', '孩子戴着红色圣诞帽，在挂满彩球的圣诞树中间大笑。', '戴上圣诞帽，祝大家节日快乐！')


def fruit(x, y, s=1, col=red):
    at(x, y, s)
    stroke('M0 -28Q-4 -45 9 -60', D, 9)
    leaf(3, -43, 65, .41)
    path('M0 -34C-72 -69 -63 60 -13 45Q0 40 13 45C63 60 72 -69 0 -34', col)
    stroke('M-30 -17Q-37 -9 -34 0', W, 8)
    close()


def lion(x, y, s=1, mane=False):
    at(x, y, s)
    if mane:
        for i in range(12):
            at(0, 0, 1, i*30)
            dot(0, -89, 38, BARK)
            close()
        dot(0, 0, 101, BARK)
    for i in (-1, 1):
        dot(i*67, -59, 28, Y)
        dot(i*67, -59, 15, MELON)
    dot(0, 0, 81, Y)
    for i in (-1, 1):
        eye(i*33, -8, 10)
        oval(i*16, 30, 26, 17, F)
        for j in (26, 35):
            stroke(f'M{i*38} {j}L{i*73} {j+(j-30)*2}', D, 3)
    path('M-19 12H19L0 30Z', D)
    close()


def snow(x, y, s=1):
    at(x, y, s)
    for i in range(6):
        at(0, 0, 1, i*60)
        stroke('M0 0V-45M-12 -38L0 -22 12 -38', W, 6)
        close()
    close()


def globe(x, y, s=1):
    at(x, y, s)
    dot(0, 0, 102, B)
    path('M-88 -33L-49 -77 -23 -65 -36 -39 -3 -11 -8 8 -46 -8 -61 16Z', L)
    path('M-36 8L17 31 5 61 -32 87 -17 40 -44 31Z', L)
    path('M22 -73L51 -75 87 -22 76 13 18 6 27 -21 2 -38Z', L)
    close()


def mountains(x, y, s=1):
    at(x, y, s)
    path('M-180 0L-36 -180 93 0Z', FOG)
    path('M-90 -113L-36 -180 13 -112 -19 -126 -32 -115 -57 -134Z', W)
    path('M-43 0L72 -140 189 0Z', B)
    path('M39 -100L72 -140 111 -93 82 -100 66 -87Z', W)
    close()


def thermometer(x, y, s=1, level=.1):
    at(x, y, s)
    rect(-26, -106, 52, 188, 26, N)
    dot(0, 75, 44, N)
    rect(-16, -96, 32, 186, 16, W)
    dot(0, 75, 34, W)
    col = B if level < .5 else R
    rect(-8, 52-144*level, 16, 144*level+23, 7, col)
    dot(0, 75, 25, col)
    for i in range(5):
        stroke(f'M31 {-77+27*i}h{19 if i%2==0 else 9}', N, 6)
    close()


def nature():
    sky('fresh', M)
    floor(400, 263, 212, G)
    for x, y, col in ((315, 185, red), (405, 157, green), (500, 196, orange)):
        fruit(x, y, 1.47, col)
        drop(x+33, y+18, 10)
    for x, y in ((207, 94), (600, 151)):
        star(x, y, 31, W)
    end('新鲜的', '刚摘的水果还连着绿叶，果皮上挂着水珠。', '叶子鲜绿，果皮水灵，像刚从树上摘下。')

    sky('wild')
    tree(188, 262, 1.29)
    tree(636, 235, 1.02)
    water(251)
    for i in (-1, 1):
        x = 396+45*i
        stroke(f'M{x} 146l{46*i} -61v-51M{x+45*i} 87l{43*i} -36M{x+21*i} 123v-49', D, 12)
        oval(396+69*i, 154, 33, 18, BARK)
    oval(396, 181, 71, 85, BARK)
    for i in (-1, 1):
        eye(396+i*33, 177, 10)
    oval(396, 226, 36, 29, F)
    oval(396, 210, 18, 12, N)
    end('野生的', '湖畔没有围栏，一头长着分叉鹿角的鹿从树林里探出头。', '在自然里自由长大，林间野鹿自己觅食。')

    for male in (False, True):
        sky('male' if male else 'female', H)
        lion(248, 160, 1 if male else .69, True)
        lion(564, 160, .58 if male else 1.13, False)
        if male:
            arrow(436, 116, 62, 166, N)
            end('雄性的', '一对狮子中，箭头指着鬃毛浓密的雄狮。', '一大圈蓬松的鬃毛，雄狮的标志。')
        else:
            arrow(368, 120, 66, 15, N)
            end('雌性的', '一对狮子中，箭头指着右边没有浓密鬃毛的母狮。', '母狮脸旁没有大圈鬃毛。')

    sky('ancient', H)
    rect(180, 267, 442, 23, 3, FOG)
    for i in range(5):
        x = 229+i*78
        rect(x, 121, 39, 146, 5, '#C68651')
        rect(x-6, 119, 51, 17, 4, D)
        rect(x-6, 251, 51, 16, 4, D)
    path('M161 121L397 25 648 121Z', D)
    path('M249 103L397 45 542 103Z', '#DB9C63')
    stroke('M401 32L376 66 412 75 386 111M546 156L571 190 544 206', N, 6)
    leaf(204, 264, -26, .65)
    leaf(208, 269, -64, .85)
    end('古老的', '石柱支起的庙宇已出现裂纹，石阶旁长出青草。', '石阶磨旧，古庙见过多少年的风雨。')

    sky('golden', H)
    sun(439, 106, 1.28)
    path('M97 168Q370 243 703 132V281H97Z', '#ED9426')
    path('M97 176Q370 125 703 266V294H97Z', Y)
    for x in [172, 275, 351, 526, 618]:
        stroke(f'M{x} 268v-69m-18 20l18 18 19 -20', F, 10)
        oval(x, 195, 8, 17, F)
    end('金色的', '暖阳照着起伏的麦田，麦穗一片金黄。', '阳光洒在田野里，像铺上一层金子。')

    sky('perfect')
    sun(299, 98, 1.09)
    tree(555, 248, 1.27)
    path('M93 267Q325 196 703 237V294H93Z', L)
    path('M207 278L277 215H505L570 278Z', R)
    rect(341, 193, 107, 61, 9, BARK)
    stroke('M353 208Q390 113 434 208', D, 11)
    fruit(416, 181, .44)
    check(667, 115, 1.23)
    end('极好的，完美的', '晴空、树荫、野餐篮和红色餐布旁打着绿勾。', '天晴有树荫，这天气正好野餐。')

    sky('terrible', V)
    cloud(381, 103, .99, N, 3)
    bolt(370, 201, .79)
    house(593, 275, .89)
    for i in range(4):
        stroke(f'M125 {102+44*i}q71 16 104 -16', B, 9)
    end('糟糕的', '屋外乌云压低，狂风刮起，闪电夹着大雨。', '又是风又是雨，这天气简直糟透了。')

    sky('freezing', S)
    thermometer(232, 155, 1.12, .03)
    person(462, 142, .97, 'tired', B)
    rect(370, 210, 184, 47, 23, red)
    rect(487, 230, 41, 66, 8, red)
    stroke('M438 175l10 -10 11 11 11 -10 11 11', W, 6)
    for x, y in ((631, 95), (343, 91), (622, 227)):
        snow(x, y, .89)
    end('极冷的', '温度计降到最底下，戴着围巾的人在雪中冻得牙齿打战。', '冷得打哆嗦，像要结冰一样。')

    sky('changeable', V)
    sun(173, 130, 1.07)
    cloud(396, 135, .77, N, 2)
    sun(625, 130, 1.07)
    arrow(251, 132, 48)
    arrow(497, 132, 48)
    stroke('M650 233Q439 358 155 238M165 265L152 238 181 234', G, 9)
    end('变化无常的', '阳光变成下雨，转眼又放晴，弯箭头还绕回来。', '一会儿晴，一会儿雨，天气变来变去。')

    sky('alive', M)
    heart(386, 153, 1.81)
    stroke('M96 162H312L342 123 377 221 411 95 447 174 467 157H701', N, 13)
    end('活着的', '红心中间穿过一条仍在跳动的心电波形。', '还有心跳，他还活着。')

    sky('dangerous', H)
    for j in range(3):
        stroke(f'M132 {183+j*45}q58 -54 117 0t117 0t117 0t117 0t86 0', B, 21)
    path('M400 32L517 228H283Z', R)
    path('M400 65L488 213H311Z', Y)
    mark(400, 158, .94, False)
    end('危险的', '翻滚的蓝色波浪中竖着醒目的三角警告牌。', '急流边有警告，下水有危险。')

    sky('homeless', S)
    house(239, 211, 1.17)
    cross(238, 103, .81)
    water(175)
    for j in range(2):
        stroke(f'M113 {216+j*42}q42 -32 78 0t78 0t78 0', W, 9)
    path('M404 304Q506 167 692 216V304Z', G)
    for i in (0, 1, 2):
        heads(514+i*61, 226, .67 if i == 1 else 1, N)
    end('无家可归的', '洪水淹没房子，一家人只能站到旁边的高地上。', '家被水淹了，暂时没有地方住。')

    sky('stuck', H)
    for x in (220, 552):
        dot(x, 186, 91, N)
        dot(x, 186, 76, W)
    stroke('M221 185L349 89 411 185H221M411 185L486 81 552 185M349 89H489', G, 14)
    stroke('M312 85H380M488 81L474 51H534', N, 14)
    path('M89 218Q173 161 307 225T667 196L706 284H123Z', BARK)
    for x in (127, 213, 315, 522, 601):
        dot(x, 233, 8, D)
    cross(407, 243, .87, W)
    end('卡住的，陷住的', '自行车轮下半截陷进一片棕色烂泥，泥上有个叉号。', '轮子陷进去，想往前却动不了。')

    sky('abroad', S)
    globe(338, 169, 1.13)
    plane(542, 93, .53)
    stroke('M431 220Q552 226 650 137', W, 8)
    open_book(597, 241, .68, N)
    end('在国外，到国外', '飞机绕过地球，飞向远方一本打开的书。', '飞到另一个国家，打开书本去留学。')

    sky('solar', N, V)
    for i in (2, 1):
        oval(380, 162, 142*i, 67*i, W)
        oval(380, 162, 142*i-5, 67*i-5, N)
    sun(380, 162, .96)
    globe(606, 84, .39)
    dot(257, 192, 18, R)
    star(142, 66, 13, W)
    end('太阳的', '太阳位于中心，地球和另一颗行星沿着轨道绕它运行。', '看太阳系的中心，太阳就在那儿。')

    sky('lunar', N, V)
    for x in (198, 401, 604):
        dot(x, 160, 83, F)
        if x == 401:
            dot(x, 161, 79, '#CC633D')
        else:
            oval(x+(-32 if x == 198 else 32), 160, 48, 67, FOG)
        star(x-65, 53, 16, W)
        star(x+44, 269, 12, W)
    end('月亮的', '月亮先被阴影遮住一部分，随后整轮变红，最后又显露出来。', '看月食的变化，主角一直是月亮。')

    sky('rural', S)
    mountains(407, 161, .78)
    path('M86 166Q449 116 712 177V296H86Z', L)
    for x in range(145, 701, 83):
        stroke(f'M{x} 276l-51 -84', G, 9)
    house(305, 221, .98, BARK)
    house(508, 196, .72, D)
    tree(601, 207, .83)
    end('乡村的', '小屋散落在一垄垄农田中，后面是安静的山丘。', '田地和村舍在一起，这里是乡村。')

    sky('arctic', V)
    water(241)
    path('M159 205H581L688 253 612 282H245L111 239Z', S)
    oval(397, 173, 136, 65, W)
    for x in (304, 347, 452, 493):
        rect(x, 163, 32, 87, 16, W)
    for x in (472, 554):
        dot(x, 96, 19, W)
    dot(510, 139, 57, W)
    oval(550, 152, 46, 24, W)
    eye(527, 127, 7)
    oval(581, 143, 16, 10, N)
    snow(208, 95, 1.08)
    snow(620, 64, .63)
    end('北极地区', '北极熊站在海冰上，雪花飘在它身边。', '北极熊的家，是冰天雪地的北极。')

    sky('tropical', S)
    sun(568, 102, .96)
    water(234)
    oval(399, 244, 193, 44, H)
    stroke('M382 239Q407 184 350 100', BARK, 23)
    for j, angle in enumerate((-113, -65, -35, 39, 79, 121)):
        leaf(357, 119, angle, .94, G if j % 2 else green)
    for x in (333, 366):
        dot(x, 131, 16, D)
    end('热带的', '小岛上椰树撑起绿叶，海面上有强烈的阳光。', '阳光、椰树和海岛，组成了热带风景。')

    sky('marine', B, S)
    for x, y, col in ((238, 124, Y), (397, 217, R), (541, 121, G)):
        fish(x, y, 1.19, col)
        bubble(x+93, y-53, 17)
        bubble(x+109, y-85, 10)
    for x in (156, 582):
        for a in (-36, 14, 53):
            leaf(x, 284, a, .72, green)
    end('海洋的', '蓝色水下有几条彩色鱼，周围漂着气泡和海草。', '潜入海里，鱼群和海草都属于海洋。')

    sky('northern', M)
    globe(341, 164, 1.31)
    stroke('M204 164H478', W, 7)
    arrow(543, 182, 126, -90)
    arrow(371, 153, 79, -90, R)
    end('北部的', '地球被赤道分成两半，两支箭头都指向上方的北半球。', '地图上北朝上，往上走到北部。')

    sky('shallow')
    rect(103, 165, 598, 100, 19, B)
    path('M103 148L662 288H704V301H103Z', H)
    walker(352, 212, .91, col=R)
    stroke('M214 176H533', W, 10)
    stroke('M310 190H320M395 190H402', S, 12)
    arrow(467, 182, 45, 90, R, True)
    end('浅的', '岸边水很浅，小朋友站在水里，水面只到脚踝。', '看得见脚下的沙，水才刚没过脚。')

    sky('endangered', M)
    for dx in (-70, 70):
        dot(360+dx, 83, 38, N)
    oval(360, 164, 112, 99, W)
    for i in (-1, 1):
        oval(360+i*44, 148, 28, 34, N)
        dot(360+i*39, 143, 9, W)
    oval(360, 183, 19, 12, N)
    stroke('M344 218Q360 203 376 218', N, 6)
    path('M581 71L661 232H496Z', red)
    mark(580, 175, .85, False, W)
    end('濒危的', '一只熊猫旁边出现红色三角警告标志。', '警报拉响，数量太少的动物需要保护。')

    sky('fertile', M)
    sun(594, 81, .82)
    rect(116, 216, 563, 80, 16, D)
    for i in range(6):
        x = 179 + i*85
        y = 107 + [2, -26, -40, 6, -22, 34][i]
        stroke(f'M{x} 216V{y}', G, 9)
        leaf(x, y+67, -48, .6)
        leaf(x, y+41, 48, .62, L)
        for j in range(4):
            oval(x, y+13*j, 10, 9, Y)
        stroke(f'M{x} 218l-13 42M{x} 218l9 38', H, 5)
    end('肥沃的', '深厚的泥土里根须发达，地上一排稻穗长得茂盛。', '土壤养分足，庄稼就长得又密又壮。')


def coat(x, y, s=1, col=B):
    at(x, y, s)
    for side in (-1, 1):
        group(f'scale({side} 1)')
        stroke('M59 -60L122 45', col, 53)
        stroke('M116 41L124 56', N, 51)
        close()
    rect(-77, -93, 154, 202, 31, col)
    for j in range(4):
        stroke(f'M-65 {-32+j*38}h130', N, 6)
    rect(-54, -119, 108, 51, 21, N)
    stroke('M0 -101V98', W, 8)
    close()


def gown(x, y, col):
    at(x, y)
    path('M-69 -93L-30 -124Q0 -62 30 -124L69 -93 39 -18 119 119H-119L-39 -18Z', col)
    close()


def phone(x, y, s=1):
    at(x, y, s)
    rect(-78, -135, 156, 270, 22, N)
    rect(-68, -112, 136, 215, 12, W)
    for i in range(6):
        rect(-54+i%2*63, -91+i//2*61, 44, 45, 11, (R, B, P, Y, G, orange)[i])
    dot(0, 119, 7, W)
    close()


def things():
    from basic500.objects import bow, trousers, shirt
    sky('thick', S)
    snow(176, 90, 1.15)
    snow(649, 203, 1.2)
    coat(397, 161, 1.1, red)
    arrow(573, 106, 65, 180)
    end('厚的', '雪花旁，一件棉服有鼓起的衣袖和一层层厚实的填充。', '穿上厚外套，把寒风挡在外面。')

    sky('smooth', A)
    person(359, 145, 1, 'pleased', B, D, 'baby')
    stroke('M435 175Q463 124 518 103', W, 11)
    for x, y, r in ((419, 169, 18), (506, 99, 25), (557, 70, 16)):
        star(x, y, r, W)
    end('光滑的', '婴儿的脸颊上闪着亮光，一道柔和的弧线轻轻掠过。', '小脸摸起来滑溜溜的，没有一点粗糙。')

    sky('rough')
    path('M82 243L162 207 239 263 329 219 410 252 515 182 602 248 716 216V292H82Z', FOG)
    at(397, 190, 1, -11)
    bus(0, 0, .82)
    close()
    for i in (-1, 1):
        arrow(399+i*195, 135, 82, i*90)
    end('坑洼不平的', '道路高低起伏，公交车一端颠起，另一端落下。', '路面不平，坐车就像在弹跳。')

    sky('quick', H)
    clock(485, 156, 1.11, 12, 5)
    path('M485 156V73A83 83 0 0 1 526 84Z', Y)
    for i in range(3):
        stroke(f'M{135+42*i} {119+39*i}H328', R, 11)
    end('短暂的，快速的', '时钟旁的速度线向后拖，钟上只亮了五分钟的一小块。', '只歇一小会儿，转眼就结束。')

    sky('powerful', M)
    for i in range(3):
        x = 171+i*96
        rect(x, 114, 90, 104, 7, BARK)
        stroke(f'M{x+9} 123l72 86M{x+81} 123l-72 86', D, 10)
    rect(136, 209, 458, 45, 13, N)
    path('M468 98H552L617 167V244H468Z', R)
    path('M487 114H541L584 168H487Z', ICE)
    for x in (219, 334, 547):
        wheel(x, 250, 43)
    bolt(522, 211, .32)
    arrow(596, 98, 88)
    end('强劲的', '卡车满载三个大木箱，驾驶室上画着闪电，箭头指向前。', '载满重货还能大步向前，发动机真有劲。')

    sky('pretty', A)
    gown(391, 161, red)
    bow(391, 144, W, .45)
    for x, y in ((292, 79), (525, 109), (246, 194)):
        star(x, y, 26, W)
    end('漂亮的', '红色连衣裙系着白色蝴蝶结，裙边亮起星光。', '系个蝴蝶结，裙子真漂亮。')

    sky('modern', S)
    phone(399, 158, .97)
    notes(181, 181, 1.11, P)
    chat(581, 169, .76)
    for x in (547, 580, 613):
        dot(x, 168, 10, B)
    end('现代的', '带有彩色应用图标的智能手机，左边是音符，右边是聊天气泡。', '现代手机还能听歌、发消息。')

    sky('automatic', M)
    rect(257, 41, 375, 238, 12, N)
    rect(338, 78, 213, 201, 6, W)
    for x in (183, 532):
        rect(x, 79, 176, 200, 6, B)
        rect(x+11, 91, 154, 174, 4, S)
    walker(445, 278, .89, col=G)
    arrow(312, 176, 95, 180)
    arrow(572, 176, 95)
    dot(444, 58, 10, L)
    end('自动的', '行人靠近，感应灯亮起，玻璃门向两侧滑开。', '手没碰门，门自己就开了。')

    sky('indoor', V)
    cloud(192, 91, .71, FOG, 4)
    path('M290 134L485 30 680 134V289H290Z', W)
    stroke('M257 143L483 29 707 144', D, 18)
    person(410, 178, .54, 'happy', B)
    person(555, 178, .54, 'happy', R)
    table(484, 238, .67)
    sportsball(485, 210, .32)
    end('室内的', '屋外下雨，两个孩子在屋顶下玩桌面游戏。', '外头下雨，就把游戏搬进屋。')

    sky('delicious', H)
    bowl(302, 261, 1.23)
    for x in (249, 305, 357):
        stroke(f'M{x} 108q21 -16 0 -36t0 -36', W, 10)
    person(555, 139, .95, 'happy', G)
    heart(635, 104, .44)
    end('美味的', '冒着热气的汤上漂着蔬菜，旁边的人笑着张开嘴。', '闻到汤的香气，已经想再来一口。')

    sky('useful', M)
    path('M141 83L255 42 357 83 469 44V239L357 279 255 242 141 279Z', W)
    stroke('M254 51V234M357 90V268', MIST)
    stroke('M167 220L232 142 324 190 405 131', G, 13)
    pin(416, 153, .68)
    walker(583, 274, 1.01)
    check(674, 100, .92)
    end('有用的', '游客旁的地图画出到达目的地的路线，右侧是绿勾。', '地图能帮游客找到路，派上用场。')

    sky('lost', H)
    for x in (154, 324, 635):
        house(x, 284, .81, BARK)
    walker(458, 285, .85, col=P)
    mark(451, 66, .93, True, red)
    arrow(377, 88, 149, 180, N)
    arrow(534, 88, 119, 0, N)
    end('迷路的', '老房子之间的人站在两支相反的路标下，头顶问号。', '左右都是老房子，找不到回去的路。')

    sky('real', V)
    for i, x in enumerate((250, 545)):
        at(x, 120)
        path('M-106 -15L-66 -67H66L106 -15 0 84Z', B if not i else FOG)
        path('M-106 -15H106M-66 -67L0 84 66 -67M-47 -15L0 -67 47 -15', ICE, 6)
        close()
        (check if not i else cross)(x, 249, 1.13)
    star(348, 62, 26, W)
    end('真的', '两颗形状相同的钻石，发亮的一颗打绿勾，仿品打红叉。', '看看哪一颗才是真钻石。')

    for w in ('forward', 'backward'):
        back = w == 'backward'
        sky(w, V if back else M)
        path('M312 251L351 183H396L408 222Q522 234 518 270H311Z', R)
        rect(312, 266, 208, 24, 6, N)
        rect(345, 81, 73, 123, 10, B)
        arrow(304 if back else 489, 140, 156, 180 if back else 0)
        if back:
            rect(87, 266, 181, 25, 8, P)
            stroke('M246 279Q309 292 290 254', P, 21)
            end('向后', '鞋尖朝右，箭头却指向左边，鞋跟后是一块卷边地毯。', '脚尖还朝前，脚却后退了一步。')
        else:
            stroke('M175 276H258', G, 12)
            end('向前', '鞋尖和红箭头都朝右，左边留下原来的站位线。', '跟着鞋尖的方向，向前一步。')

    c = sky('bitter', V)
    c.cup(262, 239, 4.1, drink='#5B321A')
    person(565, 143, .95, 'tired', P)
    for x, y in ((406, 132), (452, 84)):
        rect(x, y, 39, 39, 5, W)
    arrow(396, 102, 53, 177)
    end('苦的', '一杯深色咖啡旁的人紧闭双眼，正要往杯里加方糖。', '咖啡苦得皱眉，赶紧加块糖。')

    sky('rubber', S)
    oval(431, 269, 258, 29, B)
    for x, col in ((240, G), (416, Y)):
        path(f'M{x} 71h106v118q99 -6 109 71h-211Z', col)
        rect(x-5, 49, 120, 31, 9, N)
        stroke(f'M{x+15} 261h195', N, 13)
        stroke(f'M{x+27} 113v62', W, 9)
    for x in (160, 609, 684):
        drop(x, 155, 19)
    end('橡胶', '两只带亮面反光的高筒雨靴踩在水洼里，水珠溅在一旁。', '橡胶雨靴不透水，踩水也不湿脚。')

    sky('tight', H)
    at(395, 174, .93)
    trousers(B)
    close()
    arrow(174, 81, 102)
    arrow(616, 81, 102, 180)
    end('紧的', '牛仔裤腰部的两支箭头从左右向中间挤。', '裤腰往里勒，腰太紧了。')

    sky('neat', M)
    table(402, 222, 1)
    for i, col in enumerate((R, G, B)):
        book(268, 184-32*i, 135, col)
    rect(462, 141, 73, 71, 9, P)
    for i in range(3):
        stroke(f'M{477+i*21} 140V54', [G, R, N][i], 11)
    star(216, 90, 39, W)
    end('整洁的', '书桌上几本书上下对齐，三支笔整齐地插在笔筒里。', '书归书，笔归笔，桌面井井有条。')

    sky('plain', V)
    gown(392, 160, W)
    end('朴素的', '一件白色连衣裙，裙面空白，既没有花纹也没有装饰。', '白裙子没有多余的装饰，朴素大方。')

    sky('elegant', H)
    gown(401, 161, DARK)
    for j in range(-4, 5):
        dot(401+13*j, 109-j**2*2, 6, W)
    stroke('M359 143H443', Y, 7)
    for x, y in ((248, 80), (571, 151)):
        star(x, y, 27, W)
    end('优雅的', '黑色礼服配着弯弯的珍珠项链和一条细金腰带。', '黑裙加珍珠，出席晚宴从容又优雅。')

    sky('formal', M)
    path('M240 282V93L340 31 402 73 465 31 560 93V282Z', N)
    path('M340 31L402 70 465 31 402 255Z', W)
    path('M369 69H432L412 99 425 162 402 222 381 162 391 99Z', R)
    stroke('M294 68L342 142 307 159 377 251M506 68L458 142 493 159 423 251', B, 7)
    end('正式的', '翻领西服里是一件白衬衣，中间打着红领带。', '面试前，换好西装打上领带。')

    sky('casual', H)
    at(264, 145, .77)
    shirt(R)
    close()
    at(538, 166, .97)
    trousers(B)
    close()
    end('休闲的，随意的', '一件红色短袖和一条蓝色牛仔裤搭在一起。', '周五不用西装，穿件短袖配牛仔裤。')

    sky('antique', H)
    rect(304, 83, 192, 198, 22, D)
    dot(400, 108, 91, D)
    stroke('M400 172V243', Y, 12)
    dot(400, 241, 28, Y)
    clock(400, 110, .65, 10, 10)
    stroke('M291 284H509', D, 19)
    end('古董的', '老式木钟上半部是指针表盘，下方悬着金色钟摆。', '老木壳、长钟摆，想起古董店的老钟。')

    sky('massive', S)
    path('M341 107L153 285H678L420 107Z', FOG)
    path('M228 223L294 83 476 24 579 96 624 207 559 253H287Z', N)
    path('M228 223L294 83 476 24 394 130 383 219Z', FOG)
    walker(184, 284, .51, col=R)
    end('巨大的', '巨石挡住整条山路，人在石头旁显得很小。', '一块石头就封住整条路，真是巨大。')


def blocks(x, y, s=1):
    at(x, y, s)
    for j in range(3):
        for k in range(3-j):
            rect(-81+j*27+k*56, 28-j*56, 51, 51, 7, [G, P, R][j])
    close()


def sleep(x, y, s=1):
    at(x, y, s)
    rect(-146, 8, 290, 52, 11, N)
    for side in (-1, 1):
        rect(133*side-9, -51 if side < 0 else -11, 19, 145 if side < 0 else 105, 6, N)
    rect(-116, -1, 88, 16, 8, W)
    dot(-73, -32, 32, skin)
    stroke('M-89 -36q10 10 20 0', N, 5)
    rect(-34, -27, 163, 52, 14, B)
    moon(13, -97, .55)
    close()


def homework(x, y, done):
    rect(x-98, y-120, 196, 240, 9, W)
    for i in range(5 if done else 3):
        stroke(f'M{x-61} {y-85+i*42}H{x+53-i%2*29}', N, 11)
    if done:
        check(x+49, y+63, 1.2)
    else:
        stroke(f'M{x-52} {y+39}h51', R, 9)
        stroke(f'M{x+13} {y+43}l86 -79', Y, 18)


def relations():
    sky('different', M)
    sportsball(197, 159, 1.13)
    blocks(598, 163, 1.11)
    stroke('M354 128H443M354 185H443M444 93L352 220', N, 15)
    end('不同的', '一边是圆足球，另一边是彩色方积木，中间有个不等号。', '哥哥爱踢球，我爱搭积木，喜欢的游戏不同。')

    sky('only', S)
    for i in range(5):
        person(152+i*124, 161, .58, 'ok', P if i == 2 else B,
               BARK if i == 2 else N, 'long' if i == 2 else 'short')
    arrow(400, 26, 59, 90)
    stroke('M355 274H447', R, 10)
    end('唯一的', '五名社员排成一行，箭头指向中间唯一的女孩。', '从左数到右，女孩只有一个。')

    sky('still', V)
    for i in range(3):
        x = 176+i*222
        clock(x, 80, .51, 8+i)
        cloud(x, 209, .65, FOG, 2)
        if i < 2:
            arrow(x+77, 80, 65)
    end('仍然', '时钟从八点走到十点，每个时刻的云都在下雨。', '两个小时过去，雨还没停。')

    for w, done in (('yet', False), ('already', True)):
        sky(w, M if done else H)
        homework(293, 156, done)
        if done:
            dot(555, 155, 89, G)
            check(555, 155, 1.55, W)
            end('已经', '作业纸写到最后一行，右边出现大绿勾。', '最后一行也写好了，作业已经完成。')
        else:
            clock(548, 157, .79, 9, 5)
            end('还，尚', '铅笔停在没写完的一行，旁边的时钟继续走。', '作业下面还有空着的地方，还没写完。')

    sky('least', V)
    for i, n in enumerate((4, 1, 6)):
        x = 111+198*i
        for j in range(n):
            book(x, 247-j*33, 163, (G, R, B)[i])
    arrow(393, 85, 134, 90)
    end('最少', '三摞作业本高低不同，箭头指向只有一本的那摞。', '四本、一本、六本，最少的就是一本。')

    sky('enough', H)
    for x in (191, 326, 461, 596):
        person(x, 118, .56, 'pleased', G)
        fruit(x, 238, .78)
    check(658, 74, .85)
    end('足够的', '四个孩子面前各一个苹果，没有人空手。', '四个人，四个苹果，正好够分。')

    sky('perhaps', S)
    sun(216, 147, 1.2)
    mark(391, 155, 1.95, True, red)
    cloud(579, 137, .91, FOG, 2)
    end('也许', '太阳和雨云之间有一个大问号。', '明天晴天？也许会下雨，还不确定。')

    sky('especially', M)
    fruit(211, 179, 1.04)
    fruit(601, 176, 1.05, green)
    at(398, 173, 1, 22)
    oval(0, 0, 64, 95, Y)
    oval(-22, 8, 31, 71, MELON)
    leaf(-4, -89, 65, .71)
    close()
    for x, y in ((290, 100), (496, 212), (523, 81)):
        star(x, y, 27, W)
    end('尤其，特别', '在几个水果中，中央的金黄芒果更大，周围还闪着星光。', '水果我都喜欢，尤其爱中间的芒果。')

    sky('either', V)
    table(404, 178, .89)
    for x in (171, 639):
        seat(x, 258, 1.04)
        check(x, 85, 1.03)
    end('两者中的任一个', '桌子左右各有一把空椅子，上方各有一个绿勾。', '左边可以，右边也可以，两边任选一边。')

    sky('regular', M)
    calendar(133, 45, .94, [i for i in range(28) if i%7 in (1, 3)], G)
    run(587, 271, 1.14)
    end('定期的', '日历每一周都标出相同的两天，旁边的人正在跑步。', '每周固定两天锻炼，时间很有规律。')

    sky('extra', H)
    bowl(368, 282, 1.42)
    for i in range(4):
        stroke(f'M268 {141+i*10}q29 -21 61 0t63 0t65 0', BARK, 5)
    at(468, 68, .77, 25)
    rect(-66, -37, 122, 79, 17, red)
    rect(-15, 33, 31, 28, 4, red)
    close()
    for i in range(3):
        dot(445-8*i, 120+i*18, 10, red)
    stroke('M590 72V132M560 102H620', G, 15)
    end('额外的', '一碗意面上又挤了几滴红酱，旁边还有绿色加号。', '已经有酱了，再多加一点。')

    sky('limited', A)
    path('M310 55H490L413 157 490 272H310L387 157Z', W)
    stroke('M307 46H493M307 273H493', N, 19)
    path('M368 124H434L398 158Z M327 262L354 226 397 207 448 229 474 262Z', Y)
    stroke('M400 152V209', Y, 6)
    mark(577, 157, 1.35, False, red)
    end('有限的', '沙漏上方只剩一点沙，旁边出现红色感叹号。', '时间像沙漏里的沙，只剩这么一点。')

    sky('altogether', V)
    for i in range(2):
        x = 107+151*i
        rect(x, 51, 120, 71, 12, [B, G][i])
        star(x+59, 87, 24, W)
        for j in range(2+i):
            coin(x+13+j*46, 183, .31, 'token')
    stroke('M219 146V204M201 175H237M417 135H466M417 164H466', N, 9)
    for i in range(5):
        coin(536+62*(i%3), 125+i//3*67, .43, 'token')
    end('合计，总共', '两张票下分别有两个和三个金色圆片，等号后合为五个。', '每个圆片算十美元，合在一起共五十美元。')

    sky('physical', M)
    run(241, 284, 1.12)
    arrow(346, 146, 68)
    sleep(565, 177, .89)
    end('身体的', '左边的人迈步跑起来，箭头指向右边安睡的人。', '让身体动起来，晚上更容易睡得好。')

    sky('national', S)
    for i in range(3):
        x = 285+i*130
        walker(x, 279, 1.04, col=B)
        star(x, 181, 12, W)
    stroke('M163 278V40', N, 11)
    path('M168 44Q210 22 247 51V126Q210 97 168 119Z', B)
    star(214, 78, 24, W)
    globe(641, 113, .58)
    end('国家的', '队员胸前和国旗上有同样的星形标志，旁边画着地球。', '穿上统一的队服，国家队代表国家参赛。')

    sky('important', V)
    sleep(301, 182, 1.05)
    heart(554, 162, .99)
    mark(556, 165, .76, False, W)
    end('重要的', '睡床旁有一颗红心，心里是醒目的感叹号。', '睡眠关系健康，值得特别留意。')

    sky('necessary', M)
    sleep(214, 175, .77)
    cross(214, 163, 1.24)
    arrow(352, 156, 80)
    person(571, 145, .95, 'tired', FOG)
    end('必不可少的', '睡床被打了红叉，右边是一个没精打采的人。', '少了睡眠就没精神，睡觉是必需的。')

    sky('rather', S)
    thermometer(266, 160, .97, .21)
    for i in range(5):
        rect(366+i*57, 219-i*27, 46, 62+i*27, 6, B if i < 4 else W)
    snow(427, 103, .94)
    end('相当，颇', '低温计旁有五档寒冷程度，四档已亮起蓝色。', '冷到了第四档，今天相当冷。')

    sky('aside', M)
    phone(169, 157, .71)
    open_book(492, 177, 1.55)
    arrow(314, 133, 62, 180)
    end('在一旁', '大书摊开在正中，箭头把手机推到左边。', '把手机放在一边，专心读书。')

    sky('maximum', H)
    rect(140, 27, 387, 273, 15, N)
    rect(156, 48, 355, 237, 6, W)
    for i in range(8):
        heads(207+84*(i%4), 146+122*(i//4), .98)
    heads(629, 194, 1.12, FOG)
    cross(628, 147, 1.52)
    end('最多，最大限度', '电梯内两排共八个人，第九个人面前出现红叉。', '八个人已经满员，再多一个就不行。')

    sky('minimum', M)
    heads(234, 171, 1.35, FOG)
    cross(235, 242, .97)
    stroke('M392 57V266', W, 9)
    for x in (510, 611):
        heads(x, 171, 1.35)
    check(560, 243, 1.1)
    end('最少，最低限度', '只有一人时打叉，两人一起时才亮起绿勾。', '一个不够，两个人才可以开始游戏。')

    sky('identical', S)
    for x in (221, 575):
        person(x, 127, .91, 'ok', R)
        coat(x, 244, .54, R)
    stroke('M365 136H433M365 174H433', N, 14)
    end('完全相同的', '两个人五官发型一样，夹克的颜色和纹路也相同，中间是等号。', '双胞胎穿一样的夹克，简直分不出来。')

    sky('missing', H)
    for i in range(8):
        for j in range(4):
            x = 158+i*61
            y = 41+j*61
            rect(x, y, 61, 61, 0, W if (i+j)%2 else Y)
            if j in (0, 3):
                if i == 5 and j == 0:
                    mark(x+31, y+31, .51, True, red)
                else:
                    dot(x+31, y+31, 22, N if j == 0 else R)
    end('缺失的', '棋盘上下边各排着一排棋子，上排的一处空位被红色问号标记。', '其余棋子都就位了，唯独这格少了一颗。')

    sky('distant', V)
    cloud(213, 80, .72, FOG)
    bolt(197, 132, .4)
    mountains(271, 226, .71)
    for i in range(4):
        stroke(f'M{376+i*38} 168h16', N, 5)
    sound(516, 164, .48, FOG)
    house(628, 257, .89)
    tree(699, 267, .58)
    end('遥远的', '雷云在山那边，小屋远在另一端，中间只有细小的声波。', '隔着山，只听见远处传来轻轻的雷声。')


def draw():
    feelings()
    conduct()
    nature()
    things()
    relations()
