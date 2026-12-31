"""Food pictures in the upper part of each card."""
from common import start, end, oval, rect, path, add, group, close

mint, sky, pink, cream = '#AAF1DC', '#A8E5FC', '#FFCBCA', '#FFF2CD'
white, gold, red, leaf, cocoa, crust = '#FFFBEA', '#FFBF24', '#E4384E', '#248952', '#673039', '#C2652F'


def begin(word, top=mint, spread=145):
    start(word, top, '#FFFAED')
    oval(408, 282, spread, 16, '#674073', .15)


def glaze(a, b):
    add(f'<defs><radialGradient id="food" cx="33%" cy="24%" r="79%"><stop offset="0" stop-color="{a}"/><stop offset="1" stop-color="{b}"/></radialGradient></defs>')
    return 'url(#food)'


def place(x, y, angle=0):
    group(f'translate({x} {y}) rotate({angle})')


def sprig(x, y, angle, color=leaf):
    place(x, y, angle)
    path('M0 0Q-46 -48 0 -110Q45 -46 0 0', color)
    path('M0 0V-73', '#91D74F', 5)
    close()


def plate():
    oval(400, 225, 222, 69, '#4A99B9')
    oval(400, 214, 223, 67, white)
    oval(400, 216, 183, 48, '#C1EBEF')


def draw():
    for word, is_peach in [('peach', True), ('sweet', False)]:
        begin(word, mint if is_peach else sky)
        path('M400 111Q392 56 413 32', cocoa, 13)
        sprig(402, 77, 67)
        color = glaze('#FFCE84' if is_peach else '#FF7650', '#F74D6F' if is_peach else '#BA1642')
        path('M400 94C255 20 225 243 400 286C575 243 545 20 400 94' if is_peach else
             'M400 94C220 8 278 330 400 269C531 333 570 10 400 94', color)
        oval(333, 135, 14, 25, white, .7)
        if is_peach:
            path('M400 94Q467 127 425 218', '#ED5262', 7)
            end('桃子', '带绿叶的粉红桃子，果皮上有一道弯沟。', '桃尖朝下，果肉粉嘟嘟，午饭后来个桃。')
        else:
            for x in (369, 432):
                path(f'M{x-12} 177q12 -20 24 0', cocoa, 7)
            path('M367 199Q400 261 433 199', cocoa)
            oval(400, 222, 16, 6, '#FF7088')
            for x,y in [(223,123),(562,211),(563,70)]:
                path(f'M{x} {y}l12 28 27 12 -27 12 -12 28 -11 -28 -28 -12 28 -12Z',gold)
            end('甜的', '红苹果笑得眯起眼，露出小舌头，周围闪着金光。', '甜得眯起眼，两个 e 也笑弯了。')

    begin('pineapple', sky)
    for a in (-57, -23, 42, 10):
        sprig(400, 127, a)
    oval(400, 192, 87, 96, glaze('#FFF77C', '#FA8515'))
    for i in range(-2, 3):
        for j in range(-2, 3):
            if i*i+j*j < 7:
                path(f'M{390+29*i} {186+31*j}l10 10 10 -10', crust, 5)
    end('菠萝', '金黄菠萝顶着绿叶，果皮满是尖角花纹。', '菠萝戴着绿皇冠，身上穿着小铠甲。')

    begin('pea', cream, 214)
    path('M152 84Q393 254 648 84C582 321 232 346 152 84', leaf)
    path('M159 91Q400 182 641 91Q426 387 159 91', '#BAE855')
    pea = glaze('#EAFF85', '#49AD29')
    for x in range(-2, 3):
        oval(400+74*x, 188-12*x*x, 36, 36, pea)
    oval(577, 253, 33, 33, pea)
    end('豌豆', '豌豆荚里排着五颗青豆，旁边滚出一颗。', '拨开小船似的豆荚，圆豌豆滚出来。')

    begin('coconut', sky)
    oval(400, 178, 134, 108, glaze('#DC9858', cocoa))
    oval(400, 119, 124, 55, white)
    oval(400, 121, 93, 34, '#6BD6D9')
    path('M439 131L489 34H560', red, 16)
    for x in (307, 341, 385):
        path(f'M{x} 186q4 26 24 50', '#EDB47F', 5)
    end('椰子', '半个椰子露出白果肉，椰子水里插着红吸管。', '两个 o 像两半椰子，插根吸管喝椰汁。')

    begin('pumpkin', '#9DA7F5')
    path('M400 119Q375 67 425 38', leaf, 33)
    orange = glaze('#FFCC29', '#E85512')
    for dx in (-82, 82, -47, 47, 0):
        oval(400+dx, 179, 73, 108-abs(dx)//6, orange)
    path('M308 168L345 110L376 168ZM424 168L455 110L492 168ZM306 193H366V211H394V193H494Q404 320 306 193', cocoa)
    end('南瓜', '万圣节南瓜刻着三角眼和缺牙笑脸。', '在胖南瓜上刻出两只三角眼。')

    begin('cucumber', cream, 225)
    place(365, 144, -20)
    rect(-188, -60, 376, 120, 60, glaze('#9BE949', '#057845'))
    for y in (-30, 0, 30):
        path(f'M-136 {y}h268', leaf, 6)
    close()
    for x in (441, 522, 603):
        oval(x, 222, 60, 60, leaf)
        oval(x, 222, 51, 51, '#DEF99F')
        for a in (0, 120, 240):
            place(x, 222, a)
            oval(0, -23, 9, 16, white)
            close()
    end('黄瓜', '长黄瓜旁边是三片有浅色籽的黄瓜片。', '绿皮浅心，切成圆片夹进三明治。')

    begin('corn', sky)
    place(400, 155, -18)
    rect(-187, -66, 374, 132, 65, crust)
    kernel = glaze('#FFFFA1', '#FF9D0B')
    for y in (-48, -16, 16, 48):
        for x in range(-160, 161, 32):
            if abs(x)+abs(y) < 207:
                rect(x-15, y-15, 30, 30, 9, kernel)
    path('M-204 0Q-70 90 110 66Q-162 162 -204 0', leaf)
    path('M-204 0Q-156 -105 36 -92Q-110 -60 -204 0', '#72C73F')
    close()
    end('玉米', '两片绿叶托着一根金色玉米棒。', '一排排金黄小方块，紧紧抱住玉米棒。')

    begin('wheat', sky, 87)
    for a in (-34, 34, 0):
        place(400, 281, a)
        path('M0 0V-236', crust, 6)
        for i in range(5):
            for side in (-1, 1):
                place(18*side, -95-26*i, side*46)
                path('M0 0V-52', '#E59416', 3)
                oval(0, 0, 12, 25, '#EB941A' if side > 0 else gold)
                close()
        oval(0, -227, 14, 25, gold)
        close()
    end('小麦', '三支金黄麦穗，麦粒两侧伸出细芒。', '麦芒像细胡须，麦穗金黄就能收割。')

    def bread(y, fill):
        place(400, y, -7)
        for scale, c in [(1, crust), (.89, fill)]:
            group(f'scale({scale})')
            path('M-109 -28C-198 -151 197 -151 109 -28V83Q109 102 90 102H-90Q-109 102 -109 83Z', c)
            close()
        for x in (-72, 68):
            oval(x, -45, 6, 5, '#E29C46')
            oval(x, 52, 5, 7, '#E29C46')
        close()

    def egg(x, y):
        oval(x, y, 73, 48, white)
        oval(x, y, 36, 34, gold)
        oval(x-10, y-13, 10, 7, cream)

    for word in ('slice', 'sandwich', 'toast', 'jam'):
        begin(word, pink if word == 'toast' else sky)
        if word == 'sandwich':
            bread(180, cream)
            path('M250 188L481 77L562 201L366 271Z', gold)
            path('M250 188L366 271L562 201', '#EF8522', 10)
            bread(136, '#FFDC89')
            end('三明治', '两片面包夹着一片露出尖角的奶酪。', '两片面包夹奶酪，一口咬到三层。')
        elif word == 'slice':
            bread(164, cream)
            end('一片', '单独一片切好的白面包。', '从整条面包上切下薄薄一片。')
        elif word == 'toast':
            plate()
            bread(154, '#F4A647')
            egg(451, 198)
            end('烤面包片', '金黄吐司上卧着一颗煎蛋。', '面包烤得焦黄，配个鸡蛋当早餐。')
        else:
            bread(170, '#FFC05D')
            path('M345 136Q363 77 446 123Q497 148 452 206Q398 185 367 227Q293 220 345 136', red)
            path('M420 149L626 36', '#44819A', 21)
            oval(422, 145, 52, 36, '#CBEDEF')
            oval(422, 144, 43, 27, '#AF1954')
            end('果酱', '小勺把红果酱抹在吐司上。', '舀一勺红果酱，把吐司涂得亮晶晶。')

    begin('piece', pink)
    plate()
    path('M245 229V125L545 74V178Z', cocoa)
    path('M245 180L545 129V152L245 203Z', '#FC7296')
    path('M245 125L486 43Q550 51 545 74Z', white)
    oval(440, 71, 29, 29, red)
    path('M440 60q-4 -30 24 -37', leaf, 6)
    end('一块', '一块三角形夹心蛋糕，顶上有一颗樱桃。', '切下一块蛋糕，尖尖的一角朝着你。')

    begin('pie', mint, 204)
    path('M196 144L242 254Q400 311 558 254L604 144Z', crust)
    oval(400, 143, 208, 98, gold)
    oval(400, 143, 182, 78, '#B34128')
    for x in range(-2, 3):
        y = 69-6*x*x
        path(f'M{400+x*58-y} {143-y}l{2*y} {2*y}m0 -{2*y}l{-2*y} {2*y}', '#FFCE68', 16)
    oval(577, 206, 57, 58, red)
    sprig(578, 157, 61)
    end('馅饼（派）', '烤成金色的格子派旁边有个红苹果。', '格子酥皮下面藏着香甜苹果馅。')

    begin('spice', cream, 218)
    oval(476, 244, 156, 45, '#BD572A')
    cinnamon = glaze('#FCAD58', '#8D3023')
    for y in (135, 210):
        place(374, y, -21)
        rect(-157, -39, 315, 78, 36, cinnamon)
        oval(128, 0, 30, 39, cocoa)
        path('M115 21C86 -23 161 -45 145 6Q130 35 121 2', '#F99458', 9)
        close()
    end('香料', '两卷肉桂棒和一堆红棕色肉桂粉。', '肉桂卷成小筒，磨成粉给派添香。')

    begin('chocolate', pink, 213)
    rect(190, 52, 420, 225, 26, '#C63250')
    rect(200, 50, 400, 202, 22, cream)
    for x in range(256, 551, 96):
        for y in (102, 196):
            rect(x-40, y-40, 80, 80, 25, cocoa)
            rect(x-33, y-35, 64, 60, 16, '#9F5337')
            path(f'M{x-22} {y}q14 -26 24 0t22 0', cream, 7)
    path('M226 259H574', gold, 8)
    end('巧克力', '礼盒里两排方巧克力，表面淋着奶白花纹。', '打开礼盒，八块巧克力排排坐。')

    def bowl():
        path('M212 143C257 339 543 339 588 143Z', glaze('#61DAEE', '#1767AC'))
        oval(400, 143, 188, 61, white)

    begin('pot', pink)
    rect(231, 260, 338, 28, 12, cocoa)
    rect(163, 132, 474, 34, 15, cocoa)
    rect(242, 106, 316, 154, 44, glaze('#FF945D', red))
    oval(400, 112, 159, 48, white)
    oval(400, 113, 145, 39, sky)
    for x in (340, 402, 464):
        path(f'M{x} 90q-25 -14 0 -34t0 -32', white, 10)
    end('锅', '炉上双耳红锅里的水冒着热气。', '锅口像个扁扁的 o，两边伸出锅耳朵。')

    begin('berry', cream)
    bowl()
    for x in range(272, 531, 36):
        oval(x, 163, 21, 14, '#E79C39')
    for x, y, c in [(315, 116, red), (390, 88, '#5445A8'), (484, 122, red), (393, 146, '#5340A3')]:
        oval(x, y, 41, 40, c)
        oval(x-10, y-17, 12, 8, white, .7)
        oval(x+15, y-3, 8, 9, cocoa)
    end('浆果', '麦片碗里有红色和蓝紫色的小浆果。', '一把彩色小浆果，滚进早餐麦片碗。')

    for meat in ('steak', 'sausage'):
        begin(meat, mint, 220)
        plate()
        if meat == 'steak':
            path('M248 182C168 40 568 19 562 110S347 299 248 182', cocoa)
            path('M248 161Q357 241 563 98L557 136Q352 282 248 183Z', '#F27C75')
            for x in range(296, 478, 55):
                path(f'M{x} 88l42 62', '#BC6036', 13)
            end('牛排', '牛排表面有烤纹，切面露出粉红色。', '外面焦香，里面粉红，牛排五分熟。')
        else:
            for y in (75, 138, 201):
                place(400, y, -9)
                path('M-146 0Q0 50 146 0', cocoa, 56)
                path('M-146 -5Q0 45 146 -5', '#CE522D', 51)
                path('M-138 -17q58 22 119 21', '#FFAB63', 8)
                path('M23 -1l25 33m30 -44l25 33', cocoa, 7)
                close()
            end('香肠', '盘里摆着三根弯弯的煎香肠。', '煎得油亮的香肠，像三张弯弯的笑嘴。')

    begin('fridge', pink, 197)
    rect(253, 24, 204, 264, 21, '#16839E')
    rect(262, 28, 187, 76, 15, '#52CFD5')
    rect(277, 62, 13, 35, 6, white)
    rect(267, 114, 176, 161, 11, '#BCEFF8')
    path('M457 110L579 130V298L457 283Z', '#44C4C9')
    rect(546, 145, 14, 58, 7, white)
    rect(267, 214, 176, 10, 3, white)
    path('M311 214V157L324 133H355L368 157V214Z', white)
    rect(323, 128, 33, 10, 4, '#258CCE')
    rect(311, 164, 57, 36, 0, '#258CCE')
    for x in (303, 357, 410):
        oval(x, 251, 21, 20, red if x == 303 else gold)
    end('冰箱', '蓝色冰箱下门敞开，牛奶放在水果上层。', '把牛奶放回冰箱，关好门留住凉气。')

    begin('mix', pink)
    bowl()
    oval(395, 145, 164, 41, cream)
    egg(341, 133)
    path('M453 151L612 37', crust, 22)
    oval(448, 146, 43, 29, crust)
    path('M284 112C169 181 496 220 541 150', gold, 9)
    path('M514 151L553 119L555 164Z', gold)
    end('搅拌', '木勺伸进盛着鸡蛋和面粉的碗，弯箭头指向搅拌方向。', '跟着箭头转一圈，蛋和面粉搅在一起。')

    begin('jar', mint)
    rect(296, 65, 208, 220, 44, '#77C4D5')
    rect(307, 71, 186, 202, 37, white)
    rect(313, 118, 174, 148, 30, glaze('#FF5559', '#970F49'))
    rect(307, 39, 186, 49, 15, gold)
    for x in range(322, 487, 16):
        path(f'M{x} 51v21', crust, 5)
    rect(330, 103, 14, 118, 7, white)
    oval(405, 191, 46, 43, cream)
    oval(403, 198, 23, 20, red)
    path('M403 181q-3 -21 25 -17q-6 15 -25 17', leaf)
    end('玻璃罐', '透明玻璃罐里装着红果酱，罐口有金色旋盖。', '拧开圆盖子，玻璃罐里装着自制果酱。')

    begin('seed', sky, 231)
    path('M149 248Q235 141 357 218Q400 273 445 218Q554 156 651 248Q392 336 149 248', '#AB5531')
    oval(400, 231, 62, 21, cocoa)
    path('M450 48C467 232 235 158 450 48', glaze('#FFC766', crust))
    path('M363 138Q397 141 432 82', cream, 6)
    path('M400 169V202M375 181L400 206L425 181', leaf, 10)
    end('种子', '一粒棕色种子正落进泥土的小坑里。', '一粒种子落进土里，等着下雨发芽。')
