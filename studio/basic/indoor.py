"""Household objects for the basic card set."""

from common import start, end, oval, rect, path, group, close


NAVY, BLUE, MINT, RED = '#293864', '#4686DE', '#15AC9F', '#F45161'
GOLD, WOOD, WHITE = '#FFC143', '#B75D36', '#FFFFF6'
AIR, PEACH, LILAC = '#B9F1EF', '#FFD6AB', '#C9CCFF'
MILK = '#FFF8E7'


def dot(x, y, r, color):
    oval(x, y, r, r, color)


def key():
    path('M290 160H570L600 186H552V207H522V186H486V220H451V186H290Z', '#DE842A')
    path('M290 146H570L600 174H552V195H522V174H486V208H451V174H290Z', GOLD)
    dot(286, 166, 88, '#DE842A')
    dot(286, 156, 86, GOLD)
    dot(257, 151, 29, MILK)
    path('M367 154H553', MILK, 7)


def draw():
    c = start('bedroom', LILAC, MILK)
    c.picture(430, 79, 132, 84, layer='mid')
    rect(123, 203, 93, 69, 8, WOOD)
    c.lamp(170, 205, 'desk', 94)
    oval(425, 267, 214, 15, NAVY, .12)
    rect(226, 113, 24, 159, 10, WOOD)
    rect(235, 229, 405, 41, 9, WOOD)
    rect(245, 192, 388, 49, 12, WHITE)
    oval(311, 180, 58, 21, WHITE)
    rect(364, 174, 275, 78, 21, c.lin('cover', 0, '#FFAB87', 1, RED))
    rect(364, 174, 41, 78, 13, GOLD)
    end('卧室', '床头亮着暖黄的小灯，床上铺着红被子。', '小床、床头灯，合在一起是温馨的卧室。')

    c = start('bench', AIR, MILK)
    c.bush(176, 226, 82, WHITE)
    c.bush(641, 220, 65, GOLD)
    group('translate(-400 -180) scale(2)')
    c.bench(400, 181, 216, 49)
    close()
    oval(406, 283, 248, 14, NAVY, .12)
    end('长椅', '公园的木长椅两侧开着小花。', '椅面长长，够好几个朋友并排坐。')

    c = start('blanket', LILAC, MILK)
    oval(400, 273, 218, 14, NAVY, .12)
    for y, color in [(163, '#BC3678'), (105, RED), (47, '#FF866F')]:
        rect(192, y, 406, 110, 54, color)
        rect(215, y + 25, 361, 54, 27, '#FFD7AD')
        rect(253, y + 46, 343, 16, 8, color)
    rect(353, 47, 156, 188, 8, RED)
    for y in (76, 104, 201):
        rect(353, y, 156, 13, 0, GOLD)
    for x in range(361, 510, 17):
        path(f'M{x} 231v23', GOLD, 9)
    end('毯子', '叠了几层的红毯子垂下一排金色流苏。', '天冷了，把叠好的毯子展开盖上。')

    c = start('camera', PEACH, MILK)
    rect(261, 54, 59, 32, 10, RED)
    path('M339 89L362 31H471L499 89Z', NAVY)
    rect(202, 76, 396, 208, 35, NAVY)
    rect(202, 76, 396, 74, 25, MINT)
    rect(515, 96, 59, 30, 7, WHITE)
    for r, color in [(104, NAVY), (93, WHITE), (79, BLUE), (62, NAVY)]:
        dot(405, 176, r, color)
    dot(380, 151, 23, AIR)
    dot(425, 201, 10, WHITE)
    c.glint(567, 92, 31)
    end('相机', '相机中央是圆镜头，右上角的闪光灯亮了。', '对准圆镜头，咔嚓，拍张照！')

    start('ceiling', '#97D6ED', MILK)
    path('M39 17H761L620 155H180Z', '#FFE19A')
    path('M38 17L180 155H620L762 17M180 155V290M620 155V290', WHITE, 9)
    oval(400, 75, 42, 14, NAVY)
    path('M400 76V176', NAVY, 16)
    group('translate(400 181) scale(1 .43)')
    for a in (20, 140, 260):
        group(f'rotate({a})')
        rect(0, -35, 225, 70, 28, RED)
        close()
    close()
    oval(400, 183, 51, 32, NAVY)
    oval(400, 196, 36, 17, GOLD)
    for x in (232,568):
        path(f'M{x} 211V74m-22 25 22 -25 22 25', NAVY, 9)
    end('天花板', '三叶吊扇从房间顶部的黄色天花板垂下来。', '顺着吊扇的杆往上看，最上面是天花板。')

    start('closet', AIR, MILK)
    rect(226, 23, 348, 269, 11, WOOD)
    rect(243, 40, 204, 233, 5, NAVY)
    rect(448, 33, 117, 248, 6, '#F29950')
    dot(474, 159, 11, GOLD)
    path('M249 65H440', WHITE, 8)
    path('M335 65C341 39 367 64 346 82V102L277 139H415L346 102', GOLD, 6)
    path('M322 114L345 146L370 114L409 130L437 222L399 230L386 182V251H301V182L290 230L254 222L281 130Z', RED)
    for y in (162, 195, 228):
        dot(345, y, 6, WHITE)
    end('壁橱', '壁橱一边开着，里面的衣架上挂着一件红外套。', '拉开壁橱，挂好外套。')

    c = start('couch', PEACH, MILK)
    group('translate(-200 -108) scale(1.5)')
    c.sofa(400, 198, 310, MINT)
    close()
    oval(402, 281, 245, 14, NAVY, .12)
    end('沙发', '绿沙发两端有圆扶手，中间有两块坐垫。', '靠着软靠背，窝在沙发里看电影。')

    c = start('cupboard', AIR, MILK)
    rect(190, 30, 420, 158, 11, WOOD)
    rect(204, 43, 392, 131, 6, '#644467')
    for x, color in zip((270, 383, 498), (GOLD, RED, MINT)):
        c.cup(x, 174, 2.6, color)
    path('M405 270V243C405 200 351 200 351 241', BLUE, 14)
    path('M258 259H542L507 298H293Z', '#82B4DD')
    rect(232, 254, 336, 15, 7, WHITE)
    end('橱柜', '水槽上方的橱柜里并排放着三个彩色杯子。', '洗好杯子，抬手放进上面的橱柜。')

    c = start('cushion', PEACH, MILK)
    c.sofa(400, 220, 422, BLUE)
    group('rotate(-12 396 136)')
    rect(292, 31, 208, 201, 48, c.lin('pad', 0, '#FFCA53', 1, '#FF723A'))
    path('M395 65L465 132L395 201L326 132Z', MILK)
    dot(395, 132, 23, RED)
    close()
    end('靠垫', '蓝沙发上靠着一个橙色方垫，中央有菱形图案。', '往背后塞个方靠垫，靠着更舒服。')

    c = start('diamond', LILAC, MILK)
    for r, color in [(106, '#ED8D20'), (96, GOLD), (74, MILK)]:
        dot(400, 192, r, color)
    path('M248 89L301 27H499L552 89L400 215Z', BLUE)
    path('M248 89L301 27H499L552 89Z', AIR)
    path('M331 89L401 27L469 89L400 215Z', '#74D1FC')
    path('M301 27L331 89L401 27M469 89L499 27L552 89Z', WHITE)
    path('M248 89H552', WHITE, 6)
    c.glint(275, 66, 38)
    c.glint(544, 143, 22)
    end('钻石', '金戒指上镶着一颗闪亮的浅蓝色钻石。', '钻戒上最闪的那一颗，就是钻石。')

    c = start('diary', '#949FE3', MILK)
    c.book(383, 159, 206, 254, (RED, '#C1396B', NAVY))
    path('M390 221C280 145 371 116 390 158C425 111 487 153 390 221', MILK)
    rect(449, 143, 54, 59, 10, GOLD)
    dot(476, 168, 10, NAVY)
    path('M476 168V184', NAVY, 7)
    c.pencil((515, 268), (604, 68), w=25)
    end('日记本', '红色日记本封面有一颗心，侧边扣着一把小锁。', '睡前写下今天的心事，锁进日记本。')

    c = start('hammer', AIR, MILK)
    group('translate(470 140) rotate(54)')
    rect(-19, -14, 38, 253, 12, GOLD)
    rect(-23, 129, 46, 125, 15, RED)
    path('M-95 -40H15Q96 -39 117 38Q56 -5 13 30H-95Z', NAVY)
    rect(-113, -51, 34, 92, 6, BLUE)
    close()
    end('锤子', '一把红柄锤子，一端平整，另一端弯曲。', '握住红柄，用平的那头敲钉子。')

    c = start('kettle', AIR, MILK)
    path('M326 174C265 -7 555 -7 517 173', NAVY, 26)
    path('M352 215L254 181L208 107H261L335 147Z', RED)
    rect(286, 113, 250, 178, 79, c.lin('pot', 0, '#FF9263', 1, RED))
    rect(345, 104, 136, 20, 10, NAVY)
    dot(412, 91, 17, NAVY)
    path('M326 188Q330 170 347 161', WHITE, 13)
    path('M228 84C250 64 205 57 228 28', WHITE, 12)
    end('烧水壶', '红色水壶有弯提手，壶嘴冒着白汽。', '壶嘴冒白汽，水开啦，该泡茶了。')

    start('key', PEACH, MILK)
    group('rotate(-21 400 160)')
    key()
    close()
    end('钥匙', '金色钥匙一端有圆孔，另一端有高低不同的齿。', '捏住圆头，把带齿的一头插进锁孔。')

    start('ladder', AIR, MILK)
    group('translate(404 157) skewX(-22)')
    for x in (-85, 85):
        rect(x - 13, -140, 26, 280, 9, WOOD)
    for y in range(-109, 117, 51):
        rect(-94, y, 188, 20, 8, '#F39832')
        path(f'M-68 {y+3}H65', GOLD, 5)
    close()
    end('梯子', '木梯两根长杆之间有五根横档。', '踩着横档，一格一格往上爬。')

    c = start('mirror', '#FFCEDA', MILK)
    group('translate(0 7) rotate(-35 400 155)')
    rect(380, 186, 40, 126, 20, RED)
    for r, color in [(110, RED), (99, GOLD), (89, c.lin('glass', 0, AIR, 1, '#7BAFFB'))]:
        dot(400, 111, r, color)
    path('M343 128L421 58M381 153L449 92', WHITE, 14)
    close()
    c.glint(321, 61, 30)
    end('镜子', '一面圆形手镜带着红色手柄，镜面映出两道亮光。', '拿起小圆镜，看看镜子里的自己。')

    start('mobile', PEACH, MILK)
    group('rotate(13 400 160)')
    rect(314, 26, 172, 268, 30, NAVY)
    rect(326, 38, 148, 244, 21, BLUE)
    rect(369, 43, 62, 12, 6, NAVY)
    for i, color in enumerate([MINT, RED, GOLD, WHITE, GOLD, MINT]):
        rect(341 + i % 3 * 42, 83 + i // 3 * 46, 33, 33, 10, color)
    path('M366 268H434', WHITE, 5)
    close()
    end('手机', '手机亮起蓝色屏幕，上面有两排彩色图标。', '轻点屏幕上的图标，就能用手机打电话。')

    start('needle', PEACH, MILK)
    dot(499, 231, 62, MINT)
    for x in (484, 514):
        for y in (216, 246):
            dot(x, y, 8, NAVY)
    path('M543 77Q686 28 641 152', RED, 9)
    group('rotate(-27 400 150)')
    path('M166 150L542 129Q618 130 618 150Q618 174 542 171Z', NAVY)
    rect(526, 141, 72, 18, 9, MILK)
    path('M561 150C475 289 336 -112 220 114', RED, 9)
    close()
    end('缝衣针', '红线穿过细长的针眼，旁边有一颗绿纽扣。', '线穿针眼，针穿布，缝好小纽扣。')

    start('note', AIR, MILK)
    group('rotate(-7 400 160)')
    path('M253 58H547V206L478 275H253Z', '#FFE462')
    path('M478 275V206H547Z', '#FFAE36')
    rect(336, 34, 128, 44, 4, WHITE)
    path('M302 120H482M302 158H444M302 196H397', WOOD, 9)
    close()
    end('便条', '一张写了三行的黄色便条，右下角翘起来。', '留几句话，写在一张小便条上。')

    c = start('notebook', LILAC, MILK)
    rect(170, 50, 460, 226, 20, MINT)
    c.book(400, 154, 214, 200, opened=True)
    for y in range(77, 249, 33):
        rect(381, y, 38, 11, 5, NAVY)
    c.pencil((480, 185), (644, 43), w=28)
    end('笔记本', '铅笔尖落在摊开的双页线圈笔记本上。', '翻开笔记本，今天的生词写右页。')

    c = start('pillow', '#8EAEF2', MILK)
    oval(406, 272, 194, 19, BLUE, .23)
    path('M177 45Q400 85 623 45Q584 158 623 272Q400 244 177 272Q216 158 177 45',
         c.lin('fluff', 0, WHITE, .7, WHITE, 1, '#ADC9FF'))
    path('M188 63L232 92M612 63L568 92M188 252L232 223M612 252L568 223', '#AFCAFF', 9)
    end('枕头', '白色长枕头的四角有浅蓝色褶子。', '让脑袋陷进软软的枕头，晚安。')

    start('pocket', '#A7DEFD', MILK)
    group('translate(482 -104) rotate(90) scale(.62)')
    key()
    close()
    path('M259 142H541V245L400 302L259 245Z', BLUE)
    rect(253, 129, 294, 40, 9, NAVY)
    path('M275 184V235L400 285L525 235V184', GOLD, 6)
    end('口袋', '一把金色钥匙从蓝色衣袋的袋口露出圆头。', '钥匙藏进口袋，只露出圆圆的头。')

    c = start('soap', '#80DED7', MILK)
    for x, y, r in [(270, 98, 45), (346, 54, 28), (548, 93, 55), (626, 199, 24)]:
        oval(x, y, r, r, WHITE, .65)
        dot(x - r // 3, y - r // 3, r // 4, WHITE)
    rect(215, 121, 370, 161, 72, '#D75488')
    rect(215, 91, 370, 154, 72, c.lin('bar', 0, '#FFD2D9', 1, '#FF7D9D'))
    oval(410, 167, 94, 41, '#ED668D')
    path('M250 153Q263 119 311 117', WHITE, 12)
    end('肥皂', '一块圆角粉红肥皂周围浮着透明的泡泡。', '肥皂沾点水，搓出满手小泡泡。')

    c = start('stamp', AIR, MILK)
    rect(180, 72, 434, 211, 14, WHITE)
    path('M192 86L398 218L592 86', '#99B7DA', 6)
    group('rotate(8 552 117)')
    rect(480, 33, 144, 168, 1, RED)
    for x in range(480, 625, 18):
        for y in (33, 201):
            dot(x, y, 5, WHITE)
    for y in range(45, 201, 18):
        for x in (480, 624):
            dot(x, y, 5, WHITE)
    rect(494, 48, 116, 138, 3, '#FFD564')
    c.bird(551, 152, 1.4)
    close()
    end('邮票', '白信封右上角贴着一枚带齿边的小鸟邮票。', '信封右上角，贴好邮票再寄信。')

    c = start('vase', PEACH, MILK)
    for x, y in [(325, 90), (470, 84), (392, 58)]:
        path(f'M{x} {y}L400 164V257', MINT, 8)
        dot(x, y, 42, RED)
        path(f'M{x-33} {y}q32 48 58 -3q8 -36 -31 -19q-18 21 5 20', '#B92455', 8)
    path('M346 138H454C418 200 543 208 472 294H328C257 208 382 200 346 138',
         c.lin('glass', 0, (AIR, .8), 1, '#39B7D5'))
    oval(400, 141, 55, 10, WHITE, .8)
    path('M353 207Q322 232 336 264', WHITE, 13)
    end('花瓶', '三朵红玫瑰插在浅蓝色玻璃花瓶里。', '瓶口窄，瓶肚圆，装上水就能插花。')
