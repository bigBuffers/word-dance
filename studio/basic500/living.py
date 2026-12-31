"""Living things, natural scenes, faces and food."""
from common import start, end, oval, rect, path, group, close

ink, brown, tan, gold, orange = '#2D2542', '#83422F', '#DB8547', '#FFBD21', '#FA682A'
pink, red, rose, ivory, white = '#FF9A94', '#E7344B', '#BD2454', '#FFF7D8', '#FFFFF7'
teal, green, lime, aqua, blue = '#126E62', '#229E55', '#95D943', '#40CBDE', '#2777BC'
sky, mint, cream, peach, lilac = '#9CE2FC', '#A5F5D4', '#FFDE90', '#FFC3B1', '#B6B5FA'


def begin(word, bg=sky):
    start(word, bg, '#FFF9E8')


def at(x, y, scale=1, angle=0):
    group(f'translate({x} {y}) rotate({angle}) scale({scale})')


def dot(x, y, r, c):
    oval(x, y, r, r, c)


def eye(x, y, r=12):
    dot(x, y, r, ink)
    dot(x-r*.28, y-r*.32, r*.31, white)


def rays(x, y, a=0, c=orange):
    at(x, y, 1, a)
    path('M18 -16L38 -36M23 0H58M18 16L38 36', c, 9)
    close()


def star(x, y, r, c=gold):
    at(x, y, r/30)
    path('M0 -32Q5 -5 30 0Q5 5 0 32Q-5 5 -30 0Q-5 -5 0 -32', c)
    close()


def leaf(x, y, angle, s=1, c=green):
    at(x, y, s, angle)
    path('M0 0Q-52 -45 0 -100Q52 -45 0 0', c)
    path('M0 0V-73', lime if c != lime else teal, 5)
    close()


def water(y=240):
    rect(93, y, 614, 298-y, 28, aqua)
    for x in (139, 490, 574):
        rect(x, y+12, 60, 7, 4, white)


def branch(y=258):
    path(f'M166 {y+24}Q370 {y-6} 636 {y}m-101 0l52 -54', brown, 26)
    leaf(574, y-42, 45)
    leaf(573, y-42, -15, .65, lime)


def bird(x, y, body, wing, size=1, mode=''):
    """Facing right, feet at local y=90."""
    at(x, y, size)
    if mode in ('chicken', 'corn'):
        for a, c in [(-72, teal), (-46, green), (-24, teal)]:
            leaf(-58, 12, a, 1.12, c)
        for i in range(3):
            oval(18+i*22, -91, 15, 24-3*i, red)
        oval(86, -9, 16, 26, red)
    else:
        path('M-38 13L-156 -17L-127 23L-150 36L-36 41', wing)
    if mode == 'corn':
        path('M12 32L90 88H103M-12 35L44 136H59', orange, 10)
    elif mode != 'fly':
        path('M-25 39V90H-9M20 39V90H36', orange, 10)
    oval(0, 4, 94, 63, body)
    dot(51, -43, 56, body)
    path('M93 -57L151 -33L92 -20Z', ink if mode == 'crow' else gold)
    eye(69, -56)
    if mode == 'fly':
        path('M38 8Q25 -107 -81 -117L-68 -78L-99 -90Q-73 18 38 8', wing)
    else:
        path('M22 -9Q-37 -57 -104 4Q-13 73 22 -9', wing)
        path('M-67 4Q-35 20 -11 0', body, 7)
    close()


def birds():
    begin('crow', cream)
    for x in (215, 352, 489):
        path(f'M{x} 297v-62l37 -34 37 34v62', tan)
    rect(161, 260, 478, 26, 8, brown)
    bird(399, 137, '#4F5374', ink, 1.13, 'crow')
    end('乌鸦', '黑翅乌鸦站在尖顶木栅栏上。', '栅栏上的黑衣客，连嘴都是黑的。')

    begin('sparrow')
    path('M229 64V265H609M229 161H339', white, 29)
    rect(178, 258, 444, 36, 12, tan)
    bird(400, 164, '#FFE4A3', brown)
    path('M401 94Q437 37 498 89Z', brown)
    dot(440, 131, 11, brown)
    end('麻雀', '棕帽子、黑脸斑的小麻雀站在窗台上。', '麻雀披着棕斗篷，两颗 r 挤在窗边。')

    begin('peacock', mint)
    for a in range(-80, 81, 16):
        at(400, 261, 1, a)
        oval(0, -138, 40, 105, teal)
        for r, c in [(32, lime), (23, gold), (16, blue), (9, ink)]:
            dot(0, -198, r, c)
        close()
    oval(400, 233, 52, 64, blue)
    rect(379, 151, 42, 86, 21, blue)
    for x in (371, 400, 429):
        path(f'M400 150L{x} 107', blue, 6)
        dot(x, 107, 8, aqua)
    dot(400, 159, 36, blue)
    eye(414, 150, 9)
    path('M427 160l38 9 -38 9', gold)
    end('孔雀', '蓝孔雀开屏，尾羽上缀着层层彩色眼斑。', '扇子一打开，每根尾羽都睁开一只眼。')

    begin('dove', '#7BBCDA')
    rect(150, 246, 500, 53, 6, tan)
    for x in (222, 430, 578):
        rect(x, 246, 8, 53, 0, cream)
    leaf(519, 129, 99)
    leaf(541, 132, 47, .7, lime)
    bird(390, 145, white, '#D1E9FA', 1.1)
    end('白鸽', '白鸽衔着绿叶站在矮墙上。', '看见嘴里衔着绿叶的和平鸽。')

    begin('pigeon', peach)
    rect(136, 262, 518, 34, 9, white)
    bird(409, 154, '#8689AA', '#4E5275', 1.2)
    path('M407 112q31 43 102 26', teal, 20)
    path('M308 152l26 27m5 -46l33 50', lilac, 8)
    end('鸽子', '灰鸽子脖子泛绿，翅膀有两道条纹。', '窗台上，灰鸽转头露出绿围脖。')

    begin('parrot', mint)
    branch()
    path('M379 167L259 302L330 289L398 194', blue)
    oval(398, 161, 81, 95, red)
    dot(425, 90, 69, red)
    dot(447, 85, 41, ivory)
    eye(451, 77, 14)
    path('M487 68Q560 82 513 147Q515 112 477 108', ink)
    leaf(411, 132, -143, 1.31, gold)
    leaf(385, 159, -145, 1.18, blue)
    rays(551, 99)
    end('鹦鹉', '红鹦鹉张着弯嘴叫，翅膀黄蓝相间。', '鹦鹉弯弯嘴，学你说你好。')

    begin('owl', '#464381')
    branch(270)
    dot(209, 83, 49, ivory)
    path('M299 31L369 74H431L501 31L482 151H318', brown)
    oval(400, 163, 104, 112, brown)
    oval(400, 211, 65, 57, tan)
    for x in (350, 450):
        dot(x, 128, 55, ivory)
        dot(x, 128, 39, gold)
        eye(x, 128, 29)
        path(f'M{x+13 if x==350 else x-41} 215l14 11 14 -11', ivory, 6)
    path('M380 167H420L400 196', orange)
    end('猫头鹰', '月亮下，圆眼猫头鹰蹲在树枝上。', '夜里瞪大圆眼睛，像开头的 o。')

    begin('woodpecker')
    rect(514, 20, 99, 277, 24, brown)
    path('M543 58v30m42 51v79m-38 3v36', tan, 10)
    at(392, 144, .93, -23)
    oval(-40, 30, 62, 113, ink)
    oval(-19, 28, 39, 87, white)
    dot(0, -42, 49, ink)
    path('M-32 -73l-26 -51 81 40', red)
    close()
    dot(392, 99, 21, white)
    eye(395, 99)
    path('M417 100L523 126L420 134', ink)
    rays(521, 126, 0, gold)
    end('啄木鸟', '红冠啄木鸟用长嘴敲树干，木屑飞溅。', 'wood 是木头，啄木鸟对着木头敲。')

    begin('feather', '#6CBCE6')
    at(399, 169, .89, 56)
    path('M0 100Q-88 64 -68 -18L-38 -3L-64 -42Q-57 -116 0 -195Q55 -112 60 -74L23 -34L65 -53Q88 42 0 100', white)
    path('M0 170V-131', '#94ACD8', 9)
    close()
    end('羽毛', '斜飘的白羽毛有一道细长的羽轴。', '轻轻一吹，羽毛就斜着飘走。')

    begin('beak', cream)
    dot(288, 158, 129, blue)
    dot(317, 130, 65, white)
    eye(323, 121, 33)
    path('M383 110Q506 76 601 162L388 167', orange)
    path('M384 108Q505 75 601 162L388 144', gold)
    path('M566 160Q532 258 612 244T682 191', rose, 24)
    eye(682, 188, 6)
    end('鸟喙', '特写的金色长鸟喙叼着一条弯虫。', '鸟不用手，尖尖的喙夹住了虫子。')

    begin('cage', peach)
    rect(300, 244, 200, 10, 5, brown)
    bird(382, 183, gold, orange, .7)
    rays(493, 153, -17, blue)
    for dx in (147, 77, 0):
        path(f'M{400-dx} 268V157Q{400-dx} 49 400 49Q{400+dx} 49 {400+dx} 157V268', ink, 8)
    rect(231, 264, 338, 31, 12, blue)
    rect(390, 19, 20, 32, 10, ink)
    end('鸟笼', '圆顶笼子的栏杆里，小黄鸟在唱歌。', '歌声飞出去，小鸟留在弯栏杆里。')

    begin('nest')
    branch(268)
    oval(400, 191, 166, 56, brown)
    for x in (319, 400, 481):
        oval(x, 157, 38, 57, ivory)
        dot(x-9, 139, 6, tan)
    path('M231 176Q400 243 569 176Q535 280 400 272Q265 280 231 176', tan)
    path('M281 214l126 43m-30 -16l132 -27m-79 38l48 -20', brown, 9)
    end('鸟巢', '树枝编成的巢里躺着三枚带斑点的蛋。', '树枝编个小窝，让鸟蛋安心休息。')

    begin('cock', cream)
    dot(253, 141, 92, '#FFF295')
    oval(408, 261, 216, 20, tan, .35)
    bird(415, 154, ivory, tan, 1.12, 'chicken')
    rays(589, 111, -23, red)
    end('公鸡', '朝阳下，高冠长尾的公鸡在打鸣。', '红冠一挺，天刚亮就喔喔叫。')

    begin('flap')
    bird(410, 166, white, blue, 1.14, 'fly')
    path('M261 56q-55 51 -16 92m-19 -115q-64 65 -26 133M362 261q94 19 136 -44', blue, 9)
    end('拍打翅膀', '白鸟举起蓝翅膀，弧线标出挥动轨迹。', '翅膀一上一下拍，身体就离地了。')

    begin('perch', mint)
    path('M144 143H649M197 64V230M590 64V230', brown, 24)
    rect(356, 146, 88, 150, 8, tan)
    bird(400, 87, blue, ink, .62)
    rays(400, 158, 90, orange)
    end('栖停', '小蓝鸟站在高栅栏上，脚下有橙色短线。', '飞累了，双脚一收，落在栏杆上。')

    begin('peck', '#CAF196')
    at(392, 162, .70, 55)
    bird(0, 0, ivory, tan, 1, 'corn')
    close()
    for x, y in [(498, 251), (543, 273), (571, 246), (460, 262)]:
        rect(x, y, 27, 23, 9, gold)
    rays(514, 217, -15)
    end('啄食', '鸡低头对准地上的金黄玉米粒。', '嘴尖朝下，一啄就是一粒。')

    begin('hatch', mint)
    dot(400, 151, 87, gold)
    for x in (365, 435):
        eye(x, 135)
    path('M375 153H425L400 176', orange)
    path('M292 181l51 27 45 -29 50 33 70 -38Q500 293 400 293Q300 293 292 181M333 85Q364 17 463 40L419 68L387 53Z', white)
    rays(513, 106, -26)
    end('孵化', '黄雏鸟从上下两片裂开的蛋壳中探头。', '蛋壳咔嚓一裂，雏鸟孵出来了。')

    begin('hawk')
    for i in range(5):
        path(f'M{110+i*115} 289L380 220L{222+i*115} 289', green if i%2 else lime)
    path('M376 158C315 86 211 31 97 67L166 93L127 103L347 181L285 213L381 220L434 176L660 98L604 87L692 51Q516 44 415 146', brown)
    dot(410, 154, 36, tan)
    path('M435 139q51 6 27 39l-29 -19', gold)
    eye(420, 146, 8)
    end('鹰', '褐色鹰展开带尖羽的长翅在田野上空飞行。', '田里的小鼠要当心，弯嘴的鹰在上空。')

    begin('flock')
    water()
    for i in range(-3, 4):
        x = 400 + i*88
        y = 83 + abs(i)*38
        path(f'M{x-37} {y-24}q23 -4 37 24q14 -28 37 -24', ink, 11)
    end('一群（鸟）', '七只鸟排成一个大人字飞过湖面。', '一只接一只，整个雁群一起飞。')

    begin('swan', peach)
    dot(281, 127, 98, gold)
    water(212)
    path('M456 219C448 132 567 113 512 62Q463 24 450 88', white, 34)
    oval(391, 216, 103, 41, white)
    path('M259 146Q391 152 430 224Q310 239 259 146', '#DCF1FF')
    dot(450, 79, 24, white)
    eye(445, 76, 7)
    path('M431 79l-43 29 47 -7', orange)
    end('天鹅', '白天鹅弯着长脖子游过朝阳映照的湖面。', '天鹅的长颈在水面弯成了 S。')

    begin('bough', mint)
    path('M219 267V64M225 227Q357 151 606 182', brown, 70)
    leaf(530, 156, 28, 1.14)
    leaf(571, 162, 76)
    bird(399, 100, red, rose, .65)
    end('大树枝', '粗树干伸出横向的大枝，上面停着小红鸟。', '从树干伸出的粗手臂，稳稳托住小鸟。')

    begin('poultry', cream)
    bird(295, 152, white, tan, .96, 'chicken')
    bird(519, 159, brown, orange, .71, 'chicken')
    for x in (386, 444, 502):
        oval(x, 257, 28, 38, white)
    end('家禽', '两只毛色不同的鸡站在三枚鸡蛋旁。', '想想农场里养来下蛋的鸡鸭。')

    begin('soar')
    path('M96 294L285 108L378 220L474 138L707 294', blue)
    path('M215 177l70 -69 75 91 -73 -26 -34 21 5 -21', white)
    path('M282 47Q359 39 455 101Q515 21 654 32L477 125L419 143L436 111', ink)
    end('翱翔', '长翼的鹰在雪峰上方平展双翅滑行。', '张开双翅，借风滑过山顶。')


def fish(x, y, s=1, c=blue):
    at(x, y, s)
    path('M-42 0L-89 -37V37Z', c)
    oval(0, 0, 66, 34, c)
    path('M-36 8H17', ivory, 6)
    eye(39, -7, 9)
    close()


def bubbles():
    for x, y, r in [(155, 147, 12), (201, 90, 23), (194, 36, 11), (629, 206, 13)]:
        bubble(x, y, r)


def bubble(x, y, r):
    dot(x, y, r, white)
    dot(x, y, r*.86, aqua)
    dot(x-r*.32, y-r*.34, r*.23, white)


def paws(x, y, s=1):
    at(x, y, s)
    oval(0, 26, 80, 68, tan)
    oval(0, 34, 53, 40, brown)
    for dx, dy in [(-78, -26), (-30, -77), (30, -77), (78, -26)]:
        oval(dx, dy, 28, 34, tan)
        oval(dx, dy, 16, 20, brown)
    close()


def pup(x, y, s, mode):
    at(x, y, s)
    dot(0, 0, 99, tan)
    for side in (-1, 1):
        at(85*side, -36, 1, -side*21)
        oval(0, 0, 35, 67, brown)
        close()
        eye(side*40, -12, 13)
    oval(0, 50, 65, 43, ivory)
    oval(0, 60, 23, 29 if mode == 'bark' else 13, ink)
    oval(0, 30, 22, 16, ink)
    close()


def animals():
    begin('crab', cream)
    oval(400, 276, 200, 19, tan, .3)
    for side in (-1, 1):
        group(f'translate(400 176) scale({side} 1)')
        for j in (0, 27, 54):
            path(f'M79 {j-13}l69 {j/2-7} 28 39', orange, 15)
        path('M77 -19l77 -57M51 -25V-82', red, 17)
        path('M162 -50C84 -66 124 -151 162 -142L155 -99L212 -138Q245 -58 162 -50', red)
        dot(51, -82, 23, white)
        eye(52, -82)
        close()
    oval(400, 184, 118, 77, red)
    path('M371 192q29 36 58 0', ink, 8)
    path('M610 197h95l-29 -27m29 27l-29 27', brown, 11)
    end('螃蟹', '沙滩上，红螃蟹举起大钳子，箭头横指。', '大钳子朝上，两排腿横着走。')

    begin('snail')
    leaf(186, 209, 89, 3.75)
    path('M265 193Q519 231 525 139', gold, 46)
    path('M512 144l-23 -83m43 78l42 -62', orange, 9)
    for x, y in [(489, 61), (574, 77)]:
        eye(x, y, 16)
    dot(373, 124, 102, brown)
    path('M331 208C205 86 442 -45 442 119C442 223 308 193 344 113Q370 68 390 117', tan, 22)
    end('蜗牛', '背着螺旋壳的蜗牛伸出两根长触角。', '螺旋小屋背在身上，慢慢爬过叶子。')

    begin('ant', cream)
    path('M228 271H610', tan, 10)
    for x in (334, 395, 450):
        path(f'M{x} 178l-51 46 -9 41m60 -87l33 31 15 55', ink, 11)
    oval(297, 166, 73, 51, ink)
    dot(400, 173, 41, ink)
    dot(486, 147, 57, ink)
    path('M465 110l-34 -52 -38 -8M498 111l7 -65 30 -16', ink, 9)
    dot(509, 133, 11, white)
    path('M535 142l51 -25 37 45 -16 41 -62 -20Z', tan)
    dot(582, 156, 12, ivory)
    end('蚂蚁', '六条腿、三节身体的黑蚂蚁搬着面包屑。', '小小的蚂蚁也能搬动大碎屑。')

    begin('worm', mint)
    oval(386, 246, 268, 50, aqua)
    for width, c in [(57, rose), (42, pink)]:
        path('M168 201C306 296 294 63 410 182S586 222 610 89', c, width)
    dot(611, 88, 44, pink)
    eye(626, 77)
    for x, y in [(238, 218), (270, 196), (369, 159), (492, 246)]:
        path(f'M{x} {y-16}v32', red, 8)
    end('蠕虫', '一条分节的粉色蠕虫扭过小水洼。', '没有腿，靠一节节身子弯着往前挪。')

    for insect in ('bug', 'beetle'):
        ladybird = insect == 'bug'
        begin(insect, cream if ladybird else mint)
        if ladybird:
            leaf(196, 211, 75, 3.78)
        at(406, 164, .81 if ladybird else .89, 46 if ladybird else -22)
        for y in (-37, 12, 58):
            path(f'M-126 {y+19}l31 -30h190l31 30', ink, 10)
        path('M-68 -119L0 -65L68 -119', ink, 9)
        dot(0, -59, 51, ink)
        oval(0, 19, 94, 98, red if ladybird else green)
        path('M0 -75V113', ink, 7)
        for x in (-45, 45):
            if ladybird:
                for y in (-14, 46):
                    dot(x, y, 18, ink)
            else:
                oval(x, 12, 24, 67, lime)
                oval(x-6, -15, 10, 29, white)
        close()
        if ladybird:
            end('小虫', '一只圆圆的红黑斑点小虫停在绿叶上。', '在绿叶上找藏着的小虫。')
        else:
            star(556, 94, 47)
            star(237, 187, 25)
            end('甲虫', '绿色甲虫厚实的鞘翅泛着亮光。', '两片闪亮硬壳，合起来就像盔甲。')

    begin('mosquito', lilac)
    rect(174, 216, 452, 79, 40, '#F5B17E')
    for x in (335, 411, 487):
        dot(x, 253, 21, pink)
        dot(x, 253, 10, red)
    path('M408 123L493 228M389 109l-89 64 -57 -16M404 124l52 -32 99 65M380 108l-46 85M386 116l-12 46 -61 37M417 113l60 -56 62 30M367 111l-51 30 -54 -16', ink, 7)
    for a in (-67, -25):
        at(380, 113, .95, a)
        oval(0, -45, 24, 53, white)
        close()
    path('M376 111L258 55', ink, 24)
    for i in range(3):
        path(f'M{302+22*i} {59+11*i}l-9 19', ivory, 6)
    dot(410, 122, 31, ink)
    dot(422, 114, 8, white)
    end('蚊子', '细腿蚊子伸出长口器，皮肤上有三个红包。', '嗡嗡飞来一只，留下三个痒包。')

    for w in ('shell', 'fossil'):
        rock = w == 'fossil'
        begin(w, mint if rock else cream)
        if rock:
            path('M176 212L235 47L445 21L607 78L634 235L527 295L247 280Z', '#928495')
        at(400, 240, .8 if rock else .89, 0 if rock else 9)
        for a in range(-54, 55, 18):
            at(0, 0, 1, a)
            oval(0, -103, 45, 117, brown if rock else orange)
            oval(0, -108, 33, 100, tan if rock else peach)
            close()
        rect(-67, -3, 134, 36, 9, brown if rock else orange)
        close()
        if rock:
            path('M221 82l53 30 -35 53 17 28M602 196l-38 -19 -10 43', ink, 8)
            end('化石', '开裂的石块中嵌着扇贝的印痕。', '贝壳早已不在，石头记住了它的形状。')
        else:
            dot(634, 233, 33, white)
            end('贝壳', '扇形的橙色贝壳旁有一颗白珠。', '一条条壳纹，从底部向外散开。')

    begin('shark')
    bubbles()
    path('M268 167L134 62L172 179L130 272L266 220Q456 315 655 172Q607 109 443 108Q410 40 338 23L350 116Z', '#476899')
    path('M274 208Q447 233 655 172Q505 304 274 208', white)
    path('M553 199l19 18 9 -25 19 12 7 -18', ink)
    eye(565, 152)
    path('M473 160l-6 33m-18 -32l-6 33m-18 -32l-6 33', ink, 6)
    end('鲨鱼', '灰蓝色鲨鱼露着三角背鳍和尖牙。', '水面一把三角刀，水下一排尖牙。')

    begin('dolphin')
    water(249)
    path('M234 236Q196 203 128 219L210 266L180 296Q256 308 262 249Q394 68 553 166Q663 239 655 189L602 154Q585 61 453 64Q429 26 344 31L366 78Q275 107 234 236', blue)
    path('M279 227Q398 67 569 177Q521 171 489 167Q469 224 414 230L427 158Q346 158 279 227', white)
    eye(555, 128)
    rays(213, 212, -128, aqua)
    end('海豚', '蓝色海豚弓起背跃出水面，嘴细长。', '长嘴在前，尾鳍在后，跳出一道弧。')

    begin('turtle', '#8CD9E5')
    bubbles()
    for x in (301, 448):
        for sign in (-1, 1):
            at(x, 162, .96, 28*sign)
            oval(0, sign*78, 35, 72, green)
            close()
    oval(545, 162, 75, 50, lime)
    eye(579, 144)
    oval(376, 162, 153, 108, teal)
    for x, y in [(376, 162), (276, 162), (476, 162), (329, 103), (423, 103), (329, 221), (423, 221)]:
        oval(x, y, 43, 30, lime if x == 376 else green)
    end('海龟', '有花纹的椭圆龟壳旁伸出四只鳍状的脚。', '四把小船桨，推着一面大盾牌。')

    begin('shrimp', mint)
    path('M498 101Q404 17 282 115Q206 200 339 246', red, 93)
    for x, y, a in [(347, 241, -61), (288, 194, -26), (292, 132, 34), (352, 85, 78), (428, 84, 103)]:
        at(x, y, 1, a)
        oval(0, 0, 40, 51, orange)
        path('M-21 -31q-16 29 0 58', peach, 8)
        close()
    path('M346 242L448 211L424 253L458 283Q383 313 346 242', red)
    path('M481 88Q675 27 653 166M479 124Q620 108 601 199', red, 7)
    oval(489, 111, 79, 59, orange)
    eye(528, 103, 16)
    end('虾', '橙红色的虾弯曲成团，头上有两根长须。', '长须在头，扇尾卷向肚子。')

    begin('sardine', cream)
    oval(400, 176, 289, 116, blue)
    oval(400, 168, 274, 109, ivory)
    for i in range(3):
        fish(439, 101+66*i, .93, '#668EA5')
        for j in range(4):
            dot(404+16*j, 85+66*i, 4, ink)
    end('沙丁鱼', '三条带银纹的小鱼紧挨着排在盘子里。', '细长的小鱼，像罐头里的沙丁鱼一样挤。')

    for w in ('coral', 'reef'):
        begin(w, '#70DCCD')
        bubbles()
        reef = w == 'reef'
        if reef:
            path('M81 295L135 225L240 197L331 156L472 166L567 216L674 248L721 295', '#4F527F')
        for i, color in enumerate([orange, red, rose]):
            at(261+i*145, [244, 184, 248][i] if reef else 284, .58 if reef else [1, 1.35, .74][i])
            path('M0 0V-145M0 -42Q-60 -42 -60 -99M0 -83Q58 -83 58 -140M-57 -79L-81 -79M35 -91L35 -119', color, 22)
            close()
        if reef:
            for x, y in [(224, 239), (361, 214), (492, 251)]:
                dot(x, y, 17, lilac)
            end('礁', '水下隆起的暗色礁体上生长着彩色珊瑚。', '珊瑚一层层堆积，海底隆起一片礁。')
        else:
            fish(576, 90, .81, gold)
            end('珊瑚', '橙红色珊瑚像鹿角一样分叉，小鱼游过。', '海里长的彩色鹿角，就是珊瑚。')

    begin('ripple', '#81CCF4')
    for i in range(5):
        oval(400, 197, 312-i*61, 102-i*20, white)
        oval(400, 197, 298-i*61, 95-i*20, aqua)
    path('M332 131L291 66M468 127L532 61M408 109L437 39', blue, 11)
    oval(400, 177, 47, 31, ink)
    end('涟漪', '小石子落水，四周泛开一圈圈水纹。', '石子只落一次，水纹却一圈圈荡开。')

    begin('paw')
    oval(400, 273, 175, 33, blue)
    paws(400, 167, 1.24)
    end('爪子', '小狗张开脚掌，露出一大四小的肉垫。', '四颗小豆围着一块大肉垫。')

    begin('wag', mint)
    pup(288, 162, .84, '')
    oval(445, 189, 129, 102, tan)
    for x in (394, 486):
        rect(x, 246, 46, 56, 18, brown)
    path('M530 162Q638 149 583 68', brown, 46)
    path('M512 105q10 -58 60 -75M637 59q51 51 16 121', blue, 10)
    end('摇摆（尾巴）', '小狗卷着尾巴，尾巴两边画着弧线。', '主人一回家，尾巴就左右摇。')

    begin('bark', cream)
    pup(374, 156, 1.23, 'bark')
    rays(552, 198, 0, red)
    rays(210, 198, 180, red)
    end('狗叫', '小狗张开圆嘴，红色声线向两边传开。', '嘴巴一张，汪汪声传到门口。')

    begin('puppy', peach)
    pup(400, 127, 1, '')
    path('M245 267Q233 201 378 202L404 170L458 209L551 193V271Z', blue)
    path('M249 266H551M324 214l24 19m6 -32l26 20', white, 16)
    paws(206, 235, .54)
    paws(600, 235, .54)
    end('幼犬', '两只前爪夹住蓝鞋，幼犬咬着鞋舌。', '淘气的小狗，两个 p 像两只垂耳。')

    begin('wolf', '#4E5D9E')
    dot(499, 130, 104, ivory)
    path('M224 293L274 162L246 47L335 116L452 72L449 123L350 176L433 149L372 211L411 292', ink)
    path('M326 136l23 -8', gold, 7)
    rays(487, 89, -18, brown)
    end('狼', '月亮前，尖耳朵的狼仰起长嘴嚎叫。', '月亮升高，林中响起一声长嚎。')

    begin('goat', mint)
    for side in (-1, 1):
        group(f'translate(400 153) scale({side} 1)')
        path('M43 -52Q69 -143 143 -119Q96 -97 77 -34', brown)
        oval(109, -21, 75, 37, white)
        oval(109, -21, 53, 18, pink)
        close()
    path('M357 224L400 303L443 224', tan)
    oval(400, 159, 98, 110, ivory)
    for x in (352, 448):
        rect(x-16, 147, 32, 14, 7, ink)
    oval(400, 215, 35, 19, brown)
    end('山羊', '白山羊长着弯角和尖尖的山羊胡。', '头顶两弯角，下巴一撮胡。')

    begin('lamb', '#A7E980')
    for x, y, s in [(497, 138, 1), (232, 203, .56)]:
        at(x, y, s)
        path('M-69 21V134M73 21V134', ink, 19)
        oval(0, 0, 125, 87, white)
        for a in range(0, 360, 30):
            at(0, 0, 1, a)
            dot(0, -77, 34, white)
            close()
        oval(112, 4, 60, 66, ink)
        dot(137, -8, 11, white)
        close()
    rays(230, 101, -90)
    end('小羊', '小羊跟在大羊后面，橙色短线指着小羊。', '跟着妈妈的小毛团，词尾的 b 悄悄不出声。')

    begin('squirrel', mint)
    rect(538, 24, 88, 274, 21, brown)
    path('M383 242C155 228 173 34 272 83Q317 108 270 142', tan, 79)
    path('M342 233Q195 175 246 114', cream, 12)
    oval(417, 204, 91, 84, orange)
    path('M408 81L436 24L462 83', brown)
    dot(460, 130, 70, orange)
    oval(470, 206, 39, 48, ivory)
    path('M427 192L493 184', tan, 17)
    eye(485, 114)
    dot(514, 162, 32, brown)
    oval(515, 146, 35, 14, tan)
    end('松鼠', '叼着坚果的松鼠身后竖着卷曲的大尾巴。', '带着一条蓬松大尾巴，叼颗坚果上树。')


def flower(x, y, s=1, c=red):
    at(x, y, s)
    for a in range(0, 360, 60):
        at(0, 0, 1, a)
        oval(0, -37, 27, 45, c)
        close()
    dot(0, 0, 22, gold)
    close()


def sapling(x, y, s):
    at(x, y, s)
    path('M0 0V-129', teal, 11)
    leaf(0, -63, 56)
    leaf(0, -118, -64, .95, lime)
    close()


def tree(x, y, s=1, fruit=False):
    at(x, y, s)
    rect(-19, -176, 38, 176, 9, brown)
    for dx in (-58, 56, 0):
        dot(dx, -173 if dx else -196, 76, green if dx else lime)
    if fruit:
        for dx, dy in [(-82, -155), (72, -181), (0, -215), (5, -146)]:
            dot(dx, dy, 19, red)
    close()


def stars():
    for x, y, r in [(157, 110, 18), (232, 65, 32), (581, 161, 15), (650, 56, 24),
                    (391, 57, 12), (472, 124, 37), (318, 171, 27), (149, 217, 13)]:
        star(x, y, r, ivory)


def nature():
    begin('seedling', cream)
    oval(400, 262, 167, 33, brown)
    sapling(400, 262, 1.32)
    dot(324, 255, 10, tan)
    end('幼苗', '松软的土里探出一株嫩苗。', '才冒出两片叶子，还是小苗。')

    begin('vine', mint)
    for i in range(4):
        for j in range(3):
            rect(197+136*j+43*(i%2), 44+i*62, 130, 55, 7, '#EDAD83')
    path('M386 292Q535 220 393 176T371 46', teal, 13)
    for x, y, a in [(371, 72, 77), (326, 102, -69), (390, 177, 54), (433, 257, -64)]:
        leaf(x, y, a, 1.16)
    end('藤蔓', '绿色藤蔓弯弯曲曲爬上砖墙。', '藤蔓一路拐弯，叶子一直爬到墙头。')

    begin('tulip')
    path('M400 82V286', green, 15)
    leaf(400, 273, -48, 1.47)
    leaf(400, 274, 47, 1.30, lime)
    path('M310 39L366 85L400 24L439 82L491 39Q503 170 400 170Q297 170 310 39', red)
    path('M350 107Q350 129 387 143', pink, 12)
    end('郁金香', '红色郁金香像高脚杯，旁边伸出两片绿叶。', '春天开花，绿茎托起红酒杯。')

    begin('lily', lilac)
    path('M400 111V240', green, 11)
    leaf(400, 211, 65, 1.4)
    path('M337 190H463Q433 212 487 286H313Q364 214 337 190', blue)
    flower(400, 108, 1.12, white)
    path('M398 110l-33 -41m33 41l26 -54m-24 54v-49', orange, 5)
    end('百合花', '蓝花瓶里的白百合伸出橙色花蕊。', '六瓣白花朝外开，细长花蕊探出来。')

    begin('blossom', mint)
    path('M135 274Q368 133 629 65M357 153L313 60M454 118L570 219', brown, 22)
    for x, y, s in [(290, 98, .7), (477, 127, 1), (592, 71, .53), (562, 218, .65), (316, 203, .82)]:
        flower(x, y, s, '#FF829F')
    end('开花（盛开）', '棕色枝条上开满了粉色的樱花。', '一朵接一朵，整根枝条都变粉了。')

    begin('stem', cream)
    path('M400 77V271', teal, 22)
    flower(400, 87, .76)
    leaf(400, 217, -52)
    path('M574 193H442l35 -28m-35 28l35 28', red, 12)
    path('M375 282l49 -24', cream, 15)
    end('花茎', '红箭头指向花朵和斜切口之间的绿茎。', '从花头往下，直直撑住花的是茎。')

    begin('thorn', mint)
    path('M244 283L510 88', teal, 24)
    path('M352 204L284 124L392 174M412 157L524 203L449 132', teal)
    flower(529, 83, .8, rose)
    rays(286, 119, -122, red)
    end('刺', '玫瑰枝上的三角尖刺旁亮起红线。', '摘花小心，茎上斜伸出尖刺。')

    begin('grow')
    dot(697, 66, 48, gold)
    rect(126, 261, 547, 31, 16, brown)
    for i in range(3):
        sapling(209+i*187, 263, .44+i*.44)
    path('M527 184Q577 181 584 145L650 147', teal, 9)
    for x, y in [(524, 189), (647, 154), (593, 116)]:
        dot(x, y, 29, red)
        path(f'M{x-13} {y-25}l13 7 13 -7', green, 7)
    end('生长', '番茄苗从左到右越长越高，最后结出红果。', '从小芽到结果，个头一路往上长。')

    begin('ripe', '#BEEDA0')
    for i, c in enumerate(['#D3E86B', '#FFB864', '#FF7563']):
        at(195+201*i, 176, .65+i*.18)
        leaf(0, -53, 53)
        path('M0 -71C-107 -116 -141 38 0 107C141 38 107 -116 0 -71', c)
        path('M0 -71Q45 -22 18 44', rose if i==2 else tan, 7)
        close()
    star(713, 113, 31)
    end('成熟的', '桃子从青变红，最大的红桃旁闪着光。', '青桃慢慢红透，熟了就能吃。')

    begin('die', cream)
    path('M398 258Q355 19 469 77Q524 97 517 166', brown, 16)
    leaf(379, 138, -128, 1.2, tan)
    flower(518, 185, .65, brown)
    path('M298 229H470L449 298H324', orange)
    path('M335 232l44 21 -25 37', brown, 7)
    end('枯死', '盆里的花变褐色，花头倒垂。', '忘了浇水，花垂下头枯死了。')

    begin('pine')
    rect(380, 201, 40, 96, 8, brown)
    for i, c in enumerate([teal, green, lime]):
        path(f'M400 {137-60*i}l{147-i*28} 120h{-294+i*56}Z', c)
    end('松树', '三层三角形绿色松枝向上收尖。', '一层压一层，越往上越尖。')

    begin('trunk', '#BBE889')
    path('M198 294Q334 224 301 48H499Q475 243 602 294', brown)
    for x in (342, 399, 458):
        path(f'M{x} 65q-24 93 1 181', tan, 13)
    oval(400, 55, 218, 36, green)
    path('M148 184H262l-35 -28m35 28l-35 28', red, 14)
    end('树干', '红箭头指着粗壮的褐色树干，树皮有纵纹。', '双臂要环抱住的那根粗柱子就是树干。')

    begin('shade', cream)
    dot(171, 79, 55, gold)
    oval(481, 266, 211, 31, teal)
    tree(347, 270, .9)
    rays(563, 225, -90)
    end('树荫', '太阳在左，树的右下方投出一大片暗影。', '躲到树下那片阴凉处歇歇脚。')

    begin('stump', mint)
    path('M268 105H532Q524 248 590 283H210Q271 233 268 105', brown)
    for i in range(5):
        oval(400, 105, 142-i*29, 71-14*i, tan if i==0 else ivory if i%2 else cream)
    path('M303 187l-14 66m83 -52v37m128 -49l11 75', tan, 13)
    end('树桩', '矮树桩顶端露出一圈圈年轮。', '大树锯掉了，留下能当凳子的树桩。')

    begin('willow')
    water(236)
    tree(324, 252, .83)
    for x in range(222, 507, 40):
        path(f'M327 97Q{x+75} 11 {x} {179+(x%3)*36}', teal if x%3 else green, 13)
    end('柳树', '池边的树垂下许多又细又长的绿色枝条。', '细枝像长发，一直垂到水边。')

    begin('orchard', cream)
    for i in range(3):
        tree(183+i*217, 280, .83, True)
    end('果园', '成排的苹果树都结满了红苹果。', '一棵是果树，排成行就成了果园。')

    begin('dew', mint)
    for i in range(6):
        leaf(234+i*58, 271, -25+i*12, 1.83+i%2*.52)
    for x, y, r in [(224, 147, 27), (379, 105, 46), (549, 159, 31)]:
        bubble(x, y, r)
    end('露水', '草叶上挂着三颗亮晶晶的小水珠。', '清早的草尖戴着一颗颗水珠。')

    begin('breeze')
    water(220)
    path('M121 131H486C683 131 575 11 506 79M244 167H559Q666 164 623 198M182 93H358Q458 88 400 44', white, 17)
    leaf(403, 181, 102, .88)
    end('微风', '海面上几缕白色风线轻轻卷走一片叶。', '微风只够卷起一片叶子。')

    begin('reed')
    water(249)
    for x, y in [(294, 120), (403, 68), (494, 85)]:
        path(f'M{x} 282V{y}', green, 10)
        rect(x-19, y-43, 38, 96, 18, brown)
        leaf(x, 281, -31, 1.53)
        leaf(x, 281, 29, 1.3, lime)
    end('芦苇', '水边的高细绿秆顶着褐色穗子。', '水边站成排，细秆托着长穗。')

    begin('grove', mint)
    water(208)
    for x in (205, 301, 508, 595, 386):
        tree(x, 248-x%59, .58+(x%3)*.07)
    path('M413 252H582L642 297H455', red)
    path('M469 256l47 38m12 -38l49 38', white, 9)
    end('小树林', '湖边几棵树聚成一小片，旁边铺着野餐垫。', '几棵树挨在一起，刚好在林边野餐。')

    begin('starry', '#232456')
    stars()
    path('M74 293Q221 170 357 282Q482 186 726 293', teal)
    end('繁星满天的', '深色夜空中，大小星星在山坡上方闪亮。', '给 star 添上 ry，整个天空都布满星。')

    begin('comet', '#45427C')
    stars()
    path('M235 175L702 31L560 121L632 109L270 262', aqua)
    path('M242 202L633 69L252 238', white)
    dot(241, 215, 72, gold)
    dot(241, 215, 53, ivory)
    end('彗星', '圆亮的彗星身后拖着一道长长的蓝白尾巴。', '星星拖着扫帚尾巴划过夜空。')

    begin('flame', lilac)
    rect(335, 185, 130, 111, 12, ivory)
    path('M400 204V131', brown, 9)
    path('M400 172Q273 126 458 21C378 117 515 148 400 172', orange)
    path('M400 165Q355 124 411 96Q448 166 400 165', gold)
    end('火焰', '烛芯上方，一团黄心橙边的火苗向右歪。', '看蜡烛尖上随风摆动的那团火。')

    begin('spark', '#514571')
    path('M188 268l226 -32m-221 -7l216 54', brown, 34)
    path('M307 246Q202 211 263 109L292 173L334 86Q426 219 307 246', orange)
    path('M389 140Q448 45 521 99', gold, 6)
    star(568, 123, 52)
    leaf(533, 289, 45)
    end('火星', '篝火旁，一颗亮黄火星飞向草叶。', '从火堆里迸出的一点光。')

    begin('mist', '#97B9CA')
    dot(502, 102, 68, cream)
    path('M100 242L273 56L380 174L456 111L680 241', '#85ADA8')
    water(223)
    for i in range(4):
        oval(373+(-1)**i*48, 142+i*35, 292, 23, white, .73)
    end('薄雾', '湖面和远山之间飘着几层半透明白雾。', '湖上像蒙了轻纱，还看得见山。')

    begin('eclipse', '#645B93')
    for a in range(0, 360, 30):
        at(400, 161, 1, a)
        path('M0 -115V-136', gold, 10)
        close()
    dot(400, 161, 109, gold)
    dot(417, 155, 98, ink)
    end('日食', '黑色圆盘遮住太阳，边上露出一弯金光。', '太阳像被月亮吃掉了大半。')


skin = '#FFBF7F'


def face(word, bg=sky, eyes='open', mouth='smile'):
    begin(word, bg)
    head(400, 161, 1, eyes, mouth)


def head(x, y, s, eyes, mouth):
    at(x, y, s)
    dot(0, 0, 131, '#DF7642')
    dot(0, -5, 128, skin)
    path('M-106 -72Q-49 -157 21 -119L-5 -89Q-62 -118 -106 -72', brown)
    for x in (-49, 49):
        if eyes == 'open':
            eye(x, -9, 14)
        elif eyes == 'wide':
            dot(x, -12, 37, white)
            eye(x, -12, 17)
        elif eyes == 'laugh':
            path(f'M{x-23} -3q23 -43 46 0', ink, 10)
        elif eyes == 'shut':
            path(f'M{x-23} -17q23 28 46 0', ink, 10)
    if mouth == 'smile':
        path('M-42 36Q0 79 42 36', ink, 10)
    elif mouth == 'sad':
        path('M-39 65Q0 27 39 65', ink, 10)
    elif mouth == 'laugh':
        path('M-69 24Q0 44 69 24Q52 99 0 99Q-52 99 -69 24', ink)
        oval(0, 76, 31, 15, red)
    elif mouth == 'o':
        oval(0, 53, 24, 32, ink)
    close()


def drop(x, y, r=21):
    at(x, y, r/21)
    path('M0 -43Q-45 16 0 25Q45 16 0 -43', blue)
    dot(-6, 7, 6, white)
    close()


def pain():
    path('M505 165L615 85L593 156L677 139L529 248L558 182Z', red)


def faces():
    begin('tooth')
    path('M401 64C280 -31 241 100 289 170C323 222 303 288 351 288C383 288 356 183 399 183C445 183 416 288 455 288C493 288 481 220 511 170C556 100 522 -31 401 64Z', white)
    path('M315 106q1 -48 47 -32', '#AFD5F0', 14)
    star(565, 80, 48)
    end('牙齿', '一颗洁白的牙齿伸出两条牙根。', '两条牙根撑起一颗牙，两个 o 并排。')

    face('toothache', cream, 'shut', 'sad')
    pain()
    dot(479, 198, 33, red)
    oval(490, 230, 43, 55, '#F2A05D')
    end('牙疼', '闭着眼的人捂着泛红的腮帮，旁边闪着红色闪电。', 'tooth 加上 ache，疼得捂住腮帮。')

    face('cough', mint, 'shut', 'o')
    rect(395, 204, 94, 76, 31, tan)
    for x in (409, 431, 452):
        rect(x, 208, 5, 27, 2, brown)
    rays(530, 212, 12, red)
    end('咳嗽', '闭眼张嘴，用拳头捂着嘴咳嗽。', '嗓子一痒，咳咳两声。')

    face('sneeze', lilac, 'laugh', 'o')
    flower(165, 144, 1, pink)
    path('M451 206l158 -52 -13 54 61 54 -174 -17', white)
    for x in (644, 679, 711):
        dot(x, 132+x%3*27, 10, aqua)
    end('打喷嚏', '花旁的人紧闭双眼，喷出一股带飞沫的气流。', '闻到花粉鼻子痒，阿嚏一声喷出来。')

    face('beard', cream)
    path('M272 152Q388 234 529 152Q518 268 400 307Q291 267 272 152', '#6E788D')
    path('M341 211l19 39m42 -28v56m59 -72l-18 40', '#CDD5E3', 12)
    path('M366 193q34 23 68 0', ink, 7)
    end('胡子', '下巴到两颊长满了灰白的长胡子。', '下巴戴着灰围巾，一根根都是胡子。')

    face('forehead', mint)
    rect(394, 66, 164, 54, 15, white)
    drop(345, 100, 16)
    rays(381, 84, -108, red)
    end('额头', '白手帕擦过眼睛上方，额前挂着一滴汗。', '眼睛往上、头发往下，中间就是额头。')

    face('eyebrow', cream, 'open', 'o')
    path('M319 115h59M416 85q35 -34 68 3', ink, 16)
    rays(508, 79, -13, red)
    end('眉毛', '一边眉毛平平，另一边高高扬起。', '听到价格，眼睛上方的眉毛抬起来了。')

    face('chin', lilac)
    rect(333, 262, 145, 39, 19, tan)
    path('M442 278l37 -40', tan, 31)
    path('M208 217l135 48 -40 15m40 -15l-19 -32', red, 12)
    end('下巴', '一只手托着脸，箭头指向嘴下方的下巴。', '想事情时，用手托住下巴。')

    face('tongue', mint, 'shut', 'laugh')
    rect(367, 217, 66, 72, 30, red)
    path('M400 223v34', rose, 7)
    rays(451, 268, -15, red)
    end('舌头', '嘴里伸出一条红舌头，舌尖边有红色短线。', '热汤太烫，快把舌头伸出来。')

    face('lip', cream, 'open', '')
    path('M322 214Q378 180 400 198Q430 179 478 214Q399 293 322 214', red)
    path('M330 213Q400 227 470 213', rose, 7)
    rect(398, 202, 33, 23, 6, white)
    end('嘴唇', '一颗白牙轻咬着红色下唇。', '牙齿轻轻碰到的柔软红边就是嘴唇。')

    face('dizzy', peach, '', 'o')
    for x in (349, 451):
        at(x, 146)
        path('M35 30C-20 83 -77 -14 -20 -35C14 -50 48 -24 28 7Q5 33 -7 0', ink, 10)
        close()
    star(226, 116, 49)
    star(566, 202, 41)
    end('头晕的', '双眼画成旋涡，头边冒出金星。', '起身太快，眼前的星星都打起转。')

    face('shiver', '#85DBFC', 'shut', '')
    path('M338 214l23 -14 18 17 20 -17 20 17 22 -17 20 14', ink, 10)
    for x in (213, 573):
        path(f'M{x} 61l35 43 -42 40 38 47 -38 54', blue, 15)
    rect(273, 252, 254, 45, 19, blue)
    end('发抖', '戴围巾的人牙齿打战，脸旁两道蓝色折线。', '一出门，冷得浑身直打哆嗦。')

    face('wink', mint, '')
    eye(351, 151, 18)
    path('M474 125l-45 27 50 8', ink, 10)
    star(548, 127, 38)
    end('眨一只眼', '一眼睁着，一眼俏皮地眯成尖角。', '隔着桌子，只眨一只眼打招呼。')

    face('blush', peach, 'shut')
    for x in (325, 475):
        oval(x, 189, 41, 25, '#FD6260')
    for x in (182, 578):
        path(f'M{x} 146v-79l43 -9v66', rose, 10)
        dot(x-11, 146, 16, rose)
        dot(x+32, 124, 16, rose)
    end('脸红', '音符围着笑脸，两边脸颊红通通的。', '大家一唱生日歌，两颊就像抹上胭脂。')

    face('plump', mint)
    for x in (317, 483):
        dot(x, 194, 56, skin)
        oval(x, 193, 34, 19, pink)
    for x in (350, 450):
        eye(x, 147, 14)
    path('M393 59q68 -43 53 9q-10 20 -24 4', brown, 9)
    end('圆嘟嘟的', '额前有一绺卷发，宝宝的脸蛋鼓鼓的。', '两边的圆脸蛋像两个小馒头。')

    face('yawn', cream, 'shut', '')
    oval(400, 218, 45, 57, ink)
    oval(400, 254, 24, 12, red)
    for i in range(4):
        rect(416+23*i, 218+8*i, 22, 82-i*8, 10, tan)
    end('打哈欠', '闭眼张大嘴巴，手指遮住半边嘴。', '嘴巴越张越大，哈欠挡也挡不住。')

    face('sleepy', lilac, '', '')
    for x in (350, 450):
        dot(x, 146, 20, ink)
        rect(x-31, 118, 62, 29, 7, skin)
        path(f'M{x-30} 145h60', brown, 8)
    path('M379 214h42M573 114h50l-50 53h50M640 49h64l-64 56h64', ink, 10)
    end('困倦的', '半睁的眼睛快合上了，旁边飘着睡意符号。', '午饭吃饱，眼皮一寸寸往下掉。')

    face('awake', '#534F91', 'wide', '')
    dot(190, 104, 52, ivory)
    dot(211, 84, 44, '#7772A8')
    path('M371 219h58M713 59l-86 48 64 31 -102 42', ink, 14)
    end('醒着的', '弯月旁的人睁大眼睛，右侧传来刺耳的响声。', '半夜还听着噪声，两眼睁得圆圆的。')

    begin('asleep', lilac)
    rect(169, 39, 462, 227, 65, white)
    head(400, 144, .81, 'shut', 'smile')
    rect(147, 215, 506, 81, 33, blue)
    for x in (235, 388, 541):
        star(x, 253, 29)
    end('睡着的', '宝宝枕着白枕头，闭眼盖着星星被子。', '眼睛合上，被子盖好，睡着了。')

    face('sweat', cream, 'shut', 'o')
    rect(272, 87, 256, 36, 13, red)
    for x, y, r in [(278, 180, 26), (498, 195, 34), (545, 144, 17), (318, 240, 14)]:
        drop(x, y, r)
    end('汗水', '戴红运动头带的人脸侧流下大颗汗珠。', '长跑后顺着脸颊往下淌。')

    face('tear', mint, 'open', 'sad')
    drop(350, 207, 20)
    rect(485, 183, 175, 111, 8, white)
    path('M493 191l79 57 79 -57', blue, 8)
    end('眼泪', '白信封旁，左眼下方滑落一滴泪。', '读完一封信，眼角滑下一滴泪。')

    begin('laughter', cream)
    for x, y, s in [(182, 152, .69), (609, 147, .68), (399, 173, .92)]:
        head(x, y, s, 'laugh', 'laugh')
    end('笑声', '三张笑脸眯起眼，张大嘴一起笑。', '笑话一讲完，三个人的笑声连成一片。')

    face('shock', peach, 'wide', 'o')
    pain()
    path('M239 60L118 156L199 154L177 252L304 145L222 167', red)
    end('震惊', '两道闪电夹着瞪大眼张大嘴的脸。', '这消息像闪电一样把人惊呆了。')

    face('surprised', mint, 'wide', 'smile')
    for x, y in [(220, 161), (563, 109)]:
        rect(x, y-80, 26, 84, 13, rose)
        dot(x+13, y+29, 14, rose)
    end('惊讶的', '睁大的双眼配上微笑，旁边跳出两个感叹号。', '没想到在这里遇到你，眼睛都睁圆了。')

    face('fear', '#464277', 'wide', 'sad')
    for x in (190, 600):
        dot(x, 100, 61, ink)
        for dx in (-23, 23):
            dot(x+dx, 100, 10, ivory)
    drop(304, 181)
    end('恐惧', '黑暗里出现几双亮眼睛，中间的人冒出冷汗。', '黑暗里仿佛有眼睛盯着你，心里直发毛。')

    face('weep', lilac, 'shut', 'sad')
    for x in (351, 449):
        path(f'M{x} 162q-21 35 0 69', blue, 14)
        drop(x, 274, 17)
    end('哭泣', '闭上的双眼下，两行泪水往下流。', '两行泪像两个 e，一直哭个不停。')


def bowl(base, food):
    path('M191 149Q227 296 400 296Q573 296 609 149', base)
    oval(400, 149, 210, 80, white)
    oval(400, 149, 193, 66, food)


def citrus(x, y, s, c):
    at(x, y, s)
    dot(0, 0, 110, c)
    dot(0, 0, 95, ivory)
    for a in range(0, 360, 45):
        at(0, 0, 1, a)
        path('M0 -13L-30 -80Q0 -93 30 -80Z', c)
        close()
    close()


def toast(x, y, s=1):
    at(x, y, s)
    for i, c in [(0, brown), (14, '#FFDA85')]:
        rect(-129+i, -76+i, 258-i*2, 196-i*2, 29, c)
        rect(-152+i, -114+i, 304-i*2, 119-i*2, 53, c)
    close()


def egg(x, y, s=1):
    at(x, y, s)
    oval(0, 0, 112, 77, ivory)
    dot(11, -7, 54, gold)
    dot(-4, -24, 12, white)
    close()


def food():
    begin('cauliflower', mint)
    for a in (-67, 64, -41, 41):
        leaf(400, 257, a, 1.94, green)
    for x, y in [(285, 147), (346, 107), (457, 99), (508, 148), (403, 190)]:
        dot(x, y, 73, '#F6DDA9')
        dot(x, y-4, 71, white)
        dot(x-23, y-26, 17, ivory)
    end('花椰菜', '一颗白花椰菜躺在绿叶上，花球挤在一起。', '扒开绿叶，里面藏着一朵白云。')

    begin('radish', mint)
    for a in (-53, -18, 28):
        leaf(346, 117, a, .97)
    dot(344, 183, 96, rose)
    path('M321 272l27 32 8 -34', pink)
    for x in (467, 533, 599):
        dot(x, 217, 67, rose)
        dot(x, 217, 59, white)
    end('萝卜', '小红萝卜切成薄片，外红内白。', '沙拉里的小白圆片镶着一圈红边。')

    begin('eggplant', cream)
    path('M489 38Q410 110 284 128C142 174 263 355 423 264Q564 182 531 61', '#642489')
    path('M306 163q-48 13 -35 53', lilac, 21)
    path('M416 75L478 45L555 18L573 44L527 67L536 151L492 106L436 134L459 84', green)
    end('茄子', '弯弯的紫茄子戴着尖角绿蒂。', '绿帽子下面，紫色的肚子又圆又长。')

    begin('walnut', peach)
    oval(400, 162, 143, 132, brown)
    for x in (339, 461):
        oval(x, 162, 54, 108, tan)
        path(f'M{x} 74q-56 42 0 74t-3 92', cream, 16)
    path('M400 49V272', ivory, 6)
    end('核桃', '核桃中间有缝，两边的果仁布满弯曲褶皱。', '核桃像小脑袋，左半右半满是褶。')

    begin('chestnut')
    for x, y, s in [(291, 135, .84), (474, 158, 1.13)]:
        at(x, y, s)
        path('M0 -111C-13 -63 -140 -69 -104 46Q-89 105 0 102Q89 105 104 46C140 -69 13 -63 0 -111', brown)
        oval(0, 70, 83, 30, tan)
        path('M-51 -27l103 43m-82 7l57 -63', gold, 11)
        close()
    end('栗子', '烤栗子上尖下圆，褐壳裂开十字口。', '烤开十字小口，露出金黄栗肉。')

    begin('lime', cream)
    fish(394, 238, 1.78)
    citrus(419, 95, .71, green)
    drop(399, 188, 12)
    drop(443, 179, 9)
    end('青柠', '青柠切面朝外，果汁滴向鱼身。', '青绿色的酸果子，挤几滴给鱼提味。')

    begin('raisin', sky)
    bowl(blue, '#E4B57E')
    for i in range(7):
        oval(264+i*45, 157-i%3*15, 15, 12, ivory)
    for x, y in [(300, 129), (362, 176), (473, 149), (417, 111), (352, 66), (535, 127), (434, 44)]:
        oval(x, y, 26, 19, ink)
        path(f'M{x-10} {y-4}q9 9 16 -4', '#A7658A', 5)
    end('葡萄干', '深紫色的皱葡萄干正落进麦片粥里。', '葡萄晒干，缩成粥里的紫色小皱豆。')

    begin('melon', peach)
    dot(335, 154, 129, green)
    for r in (87, 36):
        oval(335, 154, r, 124, lime)
        oval(335, 154, r-11, 121, green)
    for y, c in [(153, teal), (142, ivory), (133, orange)]:
        path(f'M371 {y}h281q-45 267 -281 0', c)
    for x in (472, 512, 552):
        oval(x, 163, 7, 12, ivory)
    end('甜瓜', '条纹绿瓜前切开一瓣橙肉甜瓜。', '抱回一个大绿球，切开露出甜瓜瓤。')

    begin('jelly', mint)
    toast(400, 155)
    path('M318 107C309 3 522 119 483 163C453 198 533 243 397 232Q275 213 318 107', red)
    path('M343 136q-3 -51 69 -36', pink, 11)
    end('果酱', '吐司上抹着亮红的草莓果酱。', '抹在吐司上的一层红色甜果酱。')

    begin('pickle', cream)
    for i in range(3):
        x, y = 268+i*129, 113+39*i
        dot(x, y, 96, teal)
        dot(x, y, 82, lime)
        for a in (0, 120, 240):
            at(x, y, 1, a)
            oval(0, -37, 14, 29, ivory)
            close()
    end('腌黄瓜', '三片深绿皮、浅绿心的腌黄瓜。', '三明治里夹的那片酸脆绿圆片。')

    begin('pastry')
    for i in range(-3, 4):
        at(400+i*64, 130+i*i*12, 1-.13*abs(i), 21*i)
        rect(-67, -91, 134, 182, 41, brown)
        rect(-60, -90, 120, 161, 36, tan)
        path('M-40 -38Q0 -77 40 -38', cream, 18)
        close()
    end('酥皮点心', '金棕色牛角酥向两头弯曲，外皮一层叠一层。', '面包店里，弯弯的牛角酥一碰就掉酥皮。')

    for w in ('spaghetti', 'spicy', 'beef'):
        begin(w, {'spaghetti': mint, 'spicy': cream, 'beef': sky}[w])
        bowl({'spaghetti': orange, 'spicy': rose, 'beef': teal}[w], red if w=='spicy' else tan)
        for i in range(6):
            path(f'M{245+i%2*26} {111+i*14}q82 -34 154 0t136 -3', gold, 10)
        if w == 'spaghetti':
            for x in (337, 398, 459):
                dot(x, 133, 50, red)
            leaf(398, 134, -32)
            leaf(398, 134, 48, .95, lime)
            end('意大利细面', '长条意面上浇了红番茄酱，点缀两片绿叶。', '番茄酱下面，细长的面能绕着叉子转。')
        elif w == 'beef':
            for x, y in [(291, 113), (414, 87), (491, 145), (361, 153)]:
                rect(x-39, y-31, 78, 62, 13, brown)
                path(f'M{x-25} {y-9}l38 23 13 -20', peach, 7)
            end('牛肉', '一碗面条上铺了四块带浅色纹理的牛肉。', '吃碗牛肉面，先找面上那几块牛肉。')
        else:
            path('M287 92Q495 149 517 47Q572 51 524 137Q401 228 287 92', rose)
            path('M508 58l40 -18 39 24', green, 21)
            rays(595, 124)
            end('辣的', '一只大弯辣椒卧在红汤面上。', '这么大的辣椒，难怪汤面辣得烫嘴。')

    begin('dumpling', peach)
    path('M198 234Q399 -174 602 234Q412 331 198 234', ivory)
    path('M221 206Q386 -124 580 203', '#E6AD7A', 19)
    for i in range(-3, 4):
        path(f'M{400+i*46} {66+10*i*i}l-21 54', '#E6AD7A', 12)
    end('饺子', '一只鼓鼓的半月形饺子，边沿捏着褶。', '对折成月牙，捏紧一圈褶。')

    begin('cracker', mint)
    rect(272, 32, 256, 256, 31, tan)
    rect(284, 38, 232, 231, 23, gold)
    for x in range(315, 513, 57):
        for y in range(68, 260, 56):
            dot(x, y, 8, brown)
    path('M394 161L606 55L529 225', ivory)
    dot(493, 153, 16, gold)
    end('薄脆饼干', '有一排排小孔的方饼干搭着一角奶酪。', '薄薄一片满是小孔，咬一口咔嚓脆。')

    begin('lemonade')
    path('M276 76H502L475 295H305Z', white)
    path('M295 124H482L459 281H317Z', gold)
    path('M367 185L430 37H498', red, 14)
    citrus(506, 126, .71, '#F3CC22')
    for x, y in [(314, 148), (379, 202)]:
        rect(x, y, 50, 49, 9, ivory)
    end('柠檬水', '冰块浮在黄色柠檬水中，杯口卡着柠檬片。', 'lemon 加冰加水，夏天喝一大杯。')

    begin('bacon', mint)
    egg(311, 117, 1.13)
    for i in range(2):
        d = f'M218 {181+65*i}q103 57 207 0t184 -5'
        path(d, rose, 58)
        path(d, pink, 23)
        path(d, ivory, 8)
    end('培根', '煎蛋前面摆着两条波浪形的红白培根。', '一条红一条白，煎过以后弯成波浪。')

    begin('pudding', lilac)
    oval(400, 242, 219, 53, white)
    path('M305 79H495L549 234Q400 298 251 234', brown)
    oval(400, 79, 96, 44, ink)
    path('M326 91v46m43 -34v60', ink, 27)
    dot(416, 51, 31, red)
    end('布丁', '倒扣的巧克力布丁上淋着酱，顶着一颗红樱桃。', '小碗一倒扣，布丁在盘里颤悠悠。')

    begin('ham', mint)
    toast(355, 165)
    path('M292 89L574 131L491 274L253 207', gold)
    for x, y in [(355, 168), (497, 148)]:
        dot(x, y, 106, rose)
        dot(x, y, 97, pink)
        oval(x-14, y+6, 55, 26, peach)
    end('火腿', '吐司和奶酪上叠着两大片粉色圆火腿。', '三明治中间有一层粉红的火腿片。')

    begin('fry', cream)
    path('M481 154L683 68', ink, 47)
    oval(348, 169, 182, 127, '#43445A')
    egg(305, 136, .83)
    egg(418, 203, .71)
    rays(144, 132, 180)
    end('煎', '长柄平底锅同时煎着两个鸡蛋。', '热锅里鸡蛋滋滋响，蛋清渐渐变白。')

    begin('cereal', mint)
    bowl(red, '#E9E3D7')
    for i in range(13):
        x, y = 254+i%7*46+22*(i//7), 126+(i//7)*47
        dot(x, y, 23, tan)
        dot(x, y, 18, gold)
        dot(x, y, 9, white)
    end('早餐麦片', '红碗的牛奶里漂着一圈圈金黄谷物麦片。', '早晨把谷物小圆圈倒进牛奶。')

    begin('peanut', mint)
    toast(481, 143, .85)
    oval(481, 137, 81, 57, tan)
    for x, y, a in [(278, 153, 36), (390, 212, 77)]:
        at(x, y, 1, a)
        for dy in (-42, 42):
            dot(0, dy, 57, brown)
            dot(0, dy, 51, cream)
            oval(0, dy, 26, 38, tan)
        close()
    end('花生', '两荚花生露出花生仁，旁边的吐司涂着花生酱。', '把小腰葫芦剥开，里面两粒花生仁。')

    begin('flavour', mint)
    path('M318 126H482L400 304', tan)
    path('M350 178l74 39m-32 40l62 -78', cream, 9)
    dot(400, 109, 93, pink)
    path('M467 94Q592 28 592 143Q598 203 467 94', red)
    leaf(560, 94, 27, .74)
    leaf(560, 94, 70, .81)
    for x in (515, 542, 569):
        dot(x, 106, 5, gold)
    end('口味', '粉色冰淇淋球旁放着一颗草莓。', '冰淇淋是什么味？旁边的草莓给提示。')

    begin('crisp')
    path('M400 122Q386 62 425 29', brown, 14)
    leaf(405, 84, -62, .90)
    path('M400 94C199 3 276 334 400 276C471 304 504 257 517 214Q466 204 477 167Q433 152 471 81Q436 73 400 94', red)
    path('M474 81Q433 152 477 167Q466 204 517 214Q429 213 452 167Q415 115 474 81', ivory)
    rays(515, 136, -20)
    end('脆的', '红苹果缺了一大口，缺口边跳出橙色短线。', '一口咬下去，清脆的咔嚓声。')


def draw():
    birds()
    animals()
    nature()
    faces()
    food()
