"""Everyday tools, electronics, books, clothing and household items."""
from common import start, end, oval, rect, path, group, close


INK, STEEL, SKY, SEA = '#273760', '#778FB9', '#ABECFA', '#407BD8'
GOLD, RED, JADE, WOOD = '#FFB82F', '#EF4661', '#10A492', '#AC593A'
PEACH, MINT, LILAC = '#FFDAAF', '#B9F2D8', '#C5CDFF'
PAPER, CREAM = '#FFFFFC', '#FFF7E3'


def begin(word, sky=SKY):
    return start(word, sky, CREAM)


def dot(x, y, r, color):
    oval(x, y, r, r, color)


def rings(x, y, *layers):
    for r, color in layers:
        dot(x, y, r, color)


def place(x, y, size=1, angle=0):
    group(f'translate({x} {y}) rotate({angle}) scale({size})')


def shine(x, y, color=RED):
    path(f'M{x} {y}l25 -23m-17 48h35m-68 -33v-32', color, 9)


def shade(x=400, width=188, y=282):
    oval(x, y, width, 15, INK, .13)


def drops(points):
    for x, y in points:
        path(f'M{x} {y}q-26 40 0 40q26 0 0 -40', SEA)
        dot(x-4, y+28, 4, PAPER)


def tools():
    c = begin('screw', PEACH)
    shade()
    place(400, 160, 1, -18)
    path('M-173 -32H148L218 0 148 32H-173Z', STEEL)
    path('M-166 -36H149L207 0H-166Z', SKY)
    for x in range(-135, 145, 35):
        path(f'M{x} 34l23 -70', INK, 11)
    rect(-215, -73, 54, 146, 14, INK)
    rect(-215, -12, 30, 24, 3, PEACH)
    close()
    end('螺丝', '长螺丝带着斜纹和尖头。', '顺着螺纹转，尖头钻进木板。')

    begin('drill', MINT)
    rect(582, 27, 61, 257, 6, WOOD)
    path('M391 107H582', INK, 19)
    for x in range(451, 561, 23):
        path(f'M{x} 97l11 19', STEEL, 8)
    rect(368, 68, 89, 76, 18, INK)
    rect(259, 120, 78, 144, 19, INK)
    rect(229, 234, 146, 51, 13, SEA)
    rect(188, 47, 211, 121, 34, GOLD)
    path('M221 86h52m-52 25h52', INK, 10)
    shine(557, 65)
    end('电钻', '黄色电钻的钻头抵住墙面。', '按下开关，钻头旋转打孔。')

    begin('nail', PEACH)
    rect(173, 232, 454, 51, 8, WOOD)
    path('M400 148V232M370 148H430', INK, 19)
    place(400, 82, 1, -10)
    rect(-232, -13, 239, 36, 14, WOOD)
    rect(-34, -40, 77, 83, 9, STEEL)
    rect(-49, 22, 107, 28, 8, INK)
    close()
    shine(463, 130)
    end('钉子', '锤头对着木板上竖直的钉子。', '敲一下平头，钉子往下扎。')

    begin('saw')
    rect(150, 208, 506, 62, 8, WOOD)
    path('M346 184V265', INK, 9)
    place(399, 153, 1, -16)
    path('M-202 -33L120 -70V45H-202Z', STEEL)
    path('M-202 40'+'l14 27 14 -27'*11+'Z', INK)
    rect(98, -66, 137, 122, 26, RED)
    rect(143, -40, 66, 70, 16, CREAM)
    close()
    end('锯子', '红柄手锯的尖齿切进木板。', '一排锯齿来回拉，木板锯成两半。')

    c = begin('blade', PEACH)
    shade()
    path('M112 97H468V214Q195 232 112 97', STEEL)
    path('M112 97Q233 200 468 178V214Q195 232 112 97', PAPER)
    rect(458, 88, 212, 87, 24, INK)
    for x in (509, 615):
        dot(x, 132, 12, GOLD)
    c.glint(330, 196, 49)
    end('刀刃', '刀身的下缘闪着一道白光。', '留意亮白的刀刃，切菜靠这条边。')

    begin('wrench', MINT)
    shade()
    place(400, 157, 1, -14)
    rect(-180, -33, 319, 66, 28, STEEL)
    rings(-183, 0, (55, STEEL), (25, CREAM))
    path('M89 0Q103 -103 215 -71L148 -23V27L219 70Q105 102 89 0', STEEL)
    path('M-108 -4H59', SKY, 12)
    close()
    end('扳手', '银蓝扳手一头是圆环，另一头张着口。', '开口卡住螺栓，握住长柄转一转。')

    begin('bolt', LILAC)
    rect(325, 91, 150, 190, 14, STEEL)
    for y in range(121, 275, 26):
        path(f'M325 {y}l150 -18', INK, 9)
    path('M255 51L305 24H495L545 51V103H255Z', INK)
    path('M255 51L305 24H495L545 51L493 70H307Z', SKY)
    path('M275 171L320 160H480L525 171V224L480 236H320L275 224Z', GOLD)
    rect(320, 171, 160, 65, 2, '#E88924')
    end('螺栓', '六角头螺栓上拧着金色螺母。', '螺母沿着螺栓的粗杆旋紧。')

    begin('clamp')
    rect(298, 113, 338, 48, 4, GOLD)
    rect(300, 161, 365, 49, 3, WOOD)
    path('M379 82H203V262H379', SEA, 50)
    path('M380 264V210M345 217H415M341 53H419', INK, 20)
    rect(344, 80, 71, 34, 4, INK)
    end('夹钳', '蓝色夹钳上下夹住木板和桌面。', '像大写的 C，上下两头夹紧木板。')

    c = begin('hinge', MINT)
    for x in (141, 414):
        rect(x, 29, 245, 254, 5, WOOD)
        rect(270 if x < 400 else 399, 66, 131, 187, 7, GOLD)
        for y in (109, 207):
            dot(321 if x < 400 else 479, y, 17, INK)
    for y in (44, 120, 196):
        rect(373, y, 54, 73, 8, STEEL)
    c.sound(548, 96, -20, col=PAPER, size=1.8)
    end('铰链', '两块金属片共用一根转轴，连着门和门框。', '门开门关，都绕着铰链转。')

    c = begin('hose')
    c.bush(574, 251, 73, RED)
    path('M136 278C345 278 68 93 332 102', JADE, 40)
    rect(303, 71, 80, 61, 13, GOLD)
    for y in (42, 96, 143):
        path(f'M384 101Q505 {y} 563 {y+82}', SEA, 8)
    drops([(591, 131), (506, 168)])
    end('软管', '绿色软管喷出几股水浇花。', '弯弯的花园水管，一头喷水。')

    c = begin('magnet', PEACH)
    rect(197, 23, 406, 273, 18, STEEL)
    rect(216, 33, 371, 253, 16, SKY)
    rect(239, 104, 21, 121, 10, INK)
    c.paper(424, 170, 198, 178, 6, 4, skew=.02)
    rings(410, 92, (45, RED), (29, GOLD))
    c.glint(396, 71, 16)
    end('磁铁', '红色圆磁铁把便条吸在冰箱门上。', '有了小磁铁，纸条贴住不掉。')

    begin('hook')
    rect(202, 27, 396, 264, 10, WOOD)
    path('M395 70V112Q394 167 454 145L502 109', GOLD, 24)
    dot(395, 71, 33, GOLD)
    dot(395, 71, 10, INK)
    path('M395 183Q422 61 455 183', INK, 12)
    path('M294 280L319 194L391 161L425 203L455 161L526 194L551 280Z', SEA)
    path('M425 206V278', PAPER, 7)
    end('挂钩', '门后的金色弯钩勾住外套的挂环。', '向上翘的弯钩，挂上衣服就松手。')

    begin('spade', MINT)
    oval(387, 260, 219, 32, WOOD)
    place(416, 142, .98, 24)
    rect(-12, -82, 24, 155, 7, WOOD)
    path('M0 -58L-48 -108H48Z', JADE, 19)
    path('M-70 33H70Q74 100 0 149Q-74 100 -70 33', STEEL)
    path('M0 34V110', SKY, 12)
    close()
    oval(308, 274, 89, 20, WOOD)
    end('铁锹', '三角把手的铁锹插在一堆泥土里。', '铁锹有宽宽的尖铲头，能铲起土。')

    begin('hoe')
    oval(398, 266, 247, 29, WOOD)
    for x in (267, 332, 576):
        path(f'M{x} 248l-26 -51m26 51 18 -63', JADE, 16)
    path('M202 56L475 170', WOOD, 26)
    path('M465 166L423 251H529L484 166Z', STEEL)
    path('M418 251H532', INK, 14)
    end('锄头', '长木柄末端的锄刃落在杂草旁。', '锄刃朝下，钩掉地里的杂草。')

    begin('pulley', PEACH)
    path('M316 203V112A83 83 0 0 1 482 112V246', WOOD, 12)
    rings(399, 112, (78, SEA), (55, SKY), (22, INK))
    rect(232, 182, 168, 106, 6, GOLD)
    rect(297, 182, 38, 106, 0, WOOD)
    path('M575 102V233m-28 -30 28 30 28 -30M140 244V118m-30 30 30 -30 30 30', RED, 14)
    end('滑轮', '绳子绕过蓝色轮子，一头吊起纸箱。', '向下拉绳子，滑轮另一头的箱子往上走。')

    begin('pipe', MINT)
    oval(407, 257, 251, 38, SEA)
    path('M161 32V126H644', STEEL, 64)
    path('M161 30V115H632', SKY, 13)
    path('M361 155l19 -43 29 32 18 -48', INK, 11)
    path('M379 140Q292 168 308 252M384 142L465 263', SEA, 15)
    drops([(376, 189), (495, 175)])
    end('水管', '弯管裂开，水从裂缝喷到地上。', '水顺着硬管转弯，水管裂了就漏。')

    c = begin('rake', MINT)
    c.leaves([(x, 250-(x%29), x%110) for x in range(251, 572, 37)], s=1.9)
    path('M563 40L365 199', WOOD, 23)
    path('M237 191H488', INK, 21)
    for x in range(245, 489, 40):
        path(f'M{x} 193l-22 66', STEEL, 12)
    end('耙子', '长柄耙子的一排齿伸向落叶。', '给地面梳个头，耙子拢起落叶。')

    c = begin('unlock')
    rect(166, 24, 279, 270, 9, WOOD)
    rings(338, 152, (91, GOLD), (64, PEACH), (30, INK))
    rect(316, 140, 44, 64, 8, INK)
    path('M348 158H536M404 161V187M449 161V194', STEEL, 29)
    rings(570, 158, (70, STEEL), (33, CREAM))
    path('M514 76Q581 10 661 99m-41 0h41v-43', RED, 13)
    end('开锁', '钥匙伸进门锁，红箭头指向旋转方向。', '转动钥匙，咔嗒一下开了锁。')

    c = begin('shut', LILAC)
    c.door(332, 279, 188, 244)
    path('M616 153H461m45 -46 -45 46 45 46', RED, 24)
    path('M189 94l-50 -34M184 161H109M184 218l-47 38', INK, 10)
    end('关上', '红箭头指向合上门框的木门。', '门砰地合上，门缝消失了。')

    begin('wrap', PEACH)
    path('M88 164L326 45H488L710 164L491 274H311Z', SEA)
    rect(275, 62, 250, 197, 9, GOLD)
    path('M96 164L374 110V230ZM704 164L443 110V230Z', SKY)
    path('M250 82l72 53h-40m40 0v-40M561 83l-72 52h40m-40 0v-40', INK, 10)
    end('包裹', '蓝色包装纸的两角正向礼盒中央折。', '把纸从四面折回来，礼物包好了。')

    begin('lid')
    rect(264, 141, 272, 150, 31, JADE)
    oval(400, 145, 132, 27, INK)
    rect(291, 188, 214, 60, 13, CREAM)
    rect(256, 44, 288, 53, 12, RED)
    oval(400, 45, 143, 24, '#FF9980')
    path('M598 67V160m-26 -27 26 27 26 -27', INK, 12)
    end('盖子', '红盖子悬在敞开的罐口上方。', '往下一扣，盖子封住罐口。')

    begin('tape', MINT)
    rect(411, 102, 224, 164, 8, WOOD)
    rings(287, 155, (114, GOLD), (71, PAPER), (51, WOOD))
    path('M287 42Q535 36 535 103V196H478V103Q478 79 288 88', GOLD)
    path('M270 63Q495 48 501 91', CREAM, 9)
    end('胶带', '一卷黄胶带拉出长条，贴在纸箱上。', '从卷上拉出一条，粘住箱口。')

    begin('tube', LILAC)
    rect(183, 239, 449, 43, 20, SEA)
    for x in range(421, 598, 20):
        rect(x, 185, 17, 56, 5, PAPER)
    path('M150 27L416 88L383 159L104 128Z', JADE)
    path('M265 83L405 122L452 128', PAPER, 33)
    path('M453 128Q532 120 475 173H579', JADE, 19)
    end('软管', '绿色牙膏管挤出一条牙膏落在刷毛上。', '捏一下软管，牙膏从小口出来。')

    begin('pail')
    oval(398, 269, 256, 31, GOLD)
    path('M256 92H544L507 273H293Z', RED)
    oval(400, 93, 146, 37, WOOD)
    oval(400, 81, 134, 42, GOLD)
    path('M267 118Q389 345 534 118', PAPER, 13)
    for x in (354, 399, 433):
        dot(x, 65+x%21, 5, WOOD)
    end('桶', '有白色提手的红桶里装满了沙子。', '提起弯弯的把手，拎走一桶沙。')

    c = begin('wire')
    path('M71 108Q400 305 729 108', INK, 13)
    c.bird(391, 206, 3.5, RED)
    for x in (89, 711):
        path(f'M{x} 62V277', WOOD, 26)
    end('电线', '小鸟停在两根木杆间下垂的电线上。', '沿着鸟爪下的细线看，两端连着电杆。')


def screen(x=400, y=143, w=406, h=209, fill=SKY, stand=False):
    if stand:
        rect(x-28, y, 56, 136, 5, STEEL)
        rect(x-90, y+127, 180, 17, 8, INK)
    rect(x-w/2, y-h/2, w, h, 21, INK)
    rect(x-w/2+15, y-h/2+15, w-30, h-30, 10, fill)


def rows(x, y, w, n=3, gap=32, color=STEEL):
    for i in range(n):
        rect(x, y+i*gap, w if i<n-1 else w*.7, 10, 5, color)


def photo(x=400, y=153, s=1):
    place(x, y, s)
    rect(-110, -80, 220, 160, 7, PAPER)
    rect(-99, -69, 198, 138, 2, SKY)
    dot(49, -34, 23, GOLD)
    path('M-99 69V29L-39 -36L19 38L61 4L99 44V69Z', JADE)
    close()


def printer():
    rect(220, 95, 360, 145, 22, INK)
    rect(252, 71, 296, 33, 12, STEEL)
    rect(270, 166, 260, 34, 7, STEEL)
    dot(546, 131, 12, GOLD)


def play(x, y):
    dot(x, y, 56, RED)
    path(f'M{x-15} {y-30}v60l48 -30Z', PAPER)


def waves(x, y):
    for i in (0, 30, 60):
        path(f'M{x+i} {y-38-i/2}q{30+i/2} {38+i/2} 0 {76+i}', RED, 11)


def devices():
    begin('bulb', '#929DE1')
    dot(400, 123, 96, SKY)
    rect(345, 163, 110, 78, 11, SKY)
    path('M382 221L366 127L391 151M415 218L436 121L415 143', INK, 10)
    for y in (214, 239, 264):
        rect(332, y, 136, 20, 8, INK)
    path('M379 74l40 40m0 -40 -40 40', RED, 11)
    end('灯泡', '灯泡里的灯丝断了，旁边画着红叉。', '圆玻璃罩，螺旋底，灯泡坏了不发光。')

    begin('plug', PEACH)
    rect(155, 43, 178, 230, 19, PAPER)
    for y in (122, 185):
        rect(215, y, 55, 22, 7, INK)
        rect(385, y, 111, 22, 6, STEEL)
    path('M536 157Q645 142 673 264', INK, 27)
    rect(460, 83, 112, 157, 26, JADE)
    path('M371 54h69l-20 -21m20 21 -20 21', RED, 10)
    end('插头', '两脚插头已从白色插座拔出。', '握住这颗带两只脚的插头拔出来。')

    begin('cable')
    screen(208, 121, 240, 141)
    rect(67, 187, 279, 19, 7, INK)
    screen(590, 117, 270, 170, PAPER, True)
    path('M327 191C349 380 617 252 458 160', RED, 19)
    rect(423, 144, 57, 30, 6, RED)
    end('连接线', '红线一端接笔记本电脑，一端接显示器。', '两个屏幕之间，弯下来的就是连接线。')

    begin('network', LILAC)
    for x in (161, 639):
        screen(x, 142, 211, 147, PAPER, True)
    path('M262 140H538', INK, 12)
    rings(400, 140, (70, RED), (55, PAPER))
    path('M375 115l50 50m0 -50 -50 50', RED, 17)
    end('网络', '两台电脑之间的连线上有个红叉。', '电脑连成网，红叉表示网络断了。')

    begin('browser', MINT)
    screen(400, 160, 473, 267, PAPER)
    rect(178, 40, 444, 67, 9, SEA)
    rect(257, 52, 340, 42, 21, PAPER)
    rings(284, 70, (15, INK), (9, PAPER))
    path('M295 79l9 9', INK, 6)
    rect(222, 126, 107, 101, 20, JADE)
    rect(237, 142, 77, 40, 5, SKY)
    for x in (246, 305):
        dot(x, 203, 10, GOLD)
        path(f'M{x} 224l{x-275} 28', INK, 9)
    rows(362, 140, 187)
    end('浏览器', '浏览器的搜索栏下显示列车和时刻表。', '打开带搜索栏的窗口，查火车时刻。')

    begin('upload')
    for x, y, r in [(320, 100, 49), (395, 84, 65), (474, 90, 59)]:
        dot(x, y, r, PAPER)
    rect(311, 95, 177, 54, 16, PAPER)
    photo(400, 232, .76)
    path('M400 192V73m-36 36 36 -36 36 36', RED, 18)
    end('上传', '照片上方的箭头直指云朵。', '照片沿箭头往上走，传到云端。')

    begin('delete', LILAC)
    screen(400, 147, 499, 230, SKY, True)
    rect(220, 77, 113, 138, 9, PAPER)
    rows(235, 106, 79)
    path('M361 148h73l-24 -24m24 24 -24 24', INK, 11)
    path('M475 103H590L577 218H488Z', RED)
    path('M473 86H590M515 69H546', RED, 15)
    path('M514 135v55m34 -55v55', PAPER, 8)
    end('删除', '电脑屏幕上文件旁的箭头指向垃圾桶。', '旧文件拖进垃圾桶，删掉了。')

    begin('print', MINT)
    rect(294, 22, 212, 111, 3, PAPER)
    printer()
    path('M290 180H510L559 284H241Z', PAPER)
    rows(310, 201, 179, gap=23)
    end('打印', '带蓝色字行的白纸从打印机里滑出。', '纸上出现字，打印出来了。')

    begin('printer', PEACH)
    printer()
    path('M402 33V75m-20 -18 20 18 20 -18', RED, 10)
    shine(596, 103)
    rect(246, 236, 308, 30, 12, STEEL)
    end('打印机', '打印机进纸槽空了，指示灯亮起。', '上下两道槽，打印机缺纸等着加。')

    begin('video')
    screen(400, 156, 438, 266, INK)
    photo(400, 143, 1.28)
    play(400, 140)
    path('M214 254H586', PAPER, 9)
    dot(331, 254, 13, GOLD)
    end('视频', '风景画面中央有播放键，下方有进度条。', '按下三角键，视频就动起来。')

    begin('stereo', PEACH)
    rect(164, 63, 472, 202, 17, INK)
    for x in (268, 532):
        rings(x, 164, (88, STEEL), (66, SKY), (37, INK))
    for y in (112, 148, 184):
        dot(400, y, 10, GOLD)
    waves(656, 145)
    end('立体声音响', '一台音响左右各有一个圆喇叭。', '左右两边一起响，听出立体声。')

    begin('trumpet', LILAC)
    path('M193 114H444Q551 186 440 217H301Q218 191 283 151H514', GOLD, 25)
    path('M459 138Q554 136 607 47V258Q553 173 459 165Z', GOLD)
    oval(606, 151, 30, 109, WOOD)
    for x in (315, 367, 419):
        path(f'M{x} 73V193m-13 -120h26', WOOD, 15)
    rect(162, 89, 31, 51, 7, WOOD)
    waves(658, 152)
    end('小号', '金色小号上有三个按键，末端是喇叭口。', '按键在上，声音从大喇叭口传出。')

    begin('drum', MINT)
    oval(400, 245, 159, 42, WOOD)
    rect(241, 127, 318, 120, 6, RED)
    path('M250 157l50 100 50 -90 50 104 50 -104 50 90 50 -100', GOLD, 12)
    oval(400, 127, 159, 44, GOLD)
    oval(400, 125, 145, 34, PAPER)
    path('M205 33L355 124M573 29L449 117', WOOD, 17)
    for x in (355, 449):
        dot(x, 120, 19, INK)
    end('鼓', '两根鼓棒敲在红鼓的白鼓面上。', '一左一右，咚咚敲鼓。')

    begin('volume', PEACH)
    screen(stand=True)
    path('M254 117H284L323 83V198L284 165H254Z', INK)
    path('M372 141H543', PAPER, 22)
    path('M372 141H430', JADE, 22)
    dot(430, 141, 20, JADE)
    path('M513 94H429l20 -21m-20 21 20 21', RED, 10)
    end('音量', '电视的音量滑块向左移动。', '小喇叭旁的绿条变短，音量变小。')

    begin('message', LILAC)
    screen(333, 161, 166, 270)
    rect(355, 64, 229, 124, 27, JADE)
    path('M434 176L385 223V176', JADE)
    for x in (411, 472, 533):
        dot(x, 126, 13, PAPER)
    end('留言', '手机上浮着绿色消息气泡。', '电话没接到，气泡里留了言。')

    begin('desktop', PEACH)
    screen(w=471, stand=True, fill=SEA)
    for y in (72, 125, 178):
        rect(208, y, 39, 36, 3, GOLD)
    rect(385, 84, 87, 112, 6, PAPER)
    rows(401, 110, 54, gap=24)
    shine(497, 101, GOLD)
    end('电脑桌面', '蓝色电脑桌面中央多出一份文档。', '保存成功，文件出现在电脑桌面上。')

    c = begin('disc')
    rect(183, 178, 441, 107, 12, INK)
    rect(216, 212, 250, 32, 10, STEEL)
    rings(343, 130, (109, SEA), (103, SKY), (43, LILAC), (22, PAPER))
    path('M281 64L312 96M379 168L416 203', PAPER, 19)
    place(545, 231, .69)
    play(0, 0)
    close()
    c.glint(417, 64, 27)
    end('光盘', '中间有孔的亮圆光盘对着播放器的槽。', '把圆盘放进播放器，按下播放键。')

    begin('disk', MINT)
    rect(182, 40, 435, 244, 22, INK)
    rings(320, 161, (106, STEEL), (82, SKY), (41, SEA), (19, INK))
    path('M510 185L363 134L493 211Z', GOLD)
    dot(510, 193, 28, STEEL)
    rect(455, 77, 136, 35, 7, PAPER)
    rect(460, 82, 114, 25, 4, RED)
    end('硬盘', '硬盘里有盘片和读写臂，红色容量条快满了。', '电脑文件存进硬盘，红条快到头了。')

    begin('icon', LILAC)
    screen(400, 160, 276, 267, SKY)
    rect(319, 76, 161, 161, 32, SEA)
    rect(341, 119, 115, 83, 12, PAPER)
    rect(372, 104, 55, 35, 5, PAPER)
    rings(399, 158, (34, INK), (18, SKY))
    path('M448 189L582 233L528 244L510 289Z', RED)
    end('图标', '红色指针指着蓝底的相机小图。', '点这个小图标，就能打开相机。')

    begin('tablet', PEACH)
    place(400, 160, 1, -6)
    screen(0, 0, 340, 248, PAPER)
    photo(-71, -5, .66)
    rows(25, -49, 103, 4)
    dot(159, 0, 6, STEEL)
    close()
    end('平板电脑', '横放的薄平板上显示新闻图片和文字。', '捧着一块大屏幕读新闻。')

    begin('scan')
    screen(400, 160, 222, 275, PAPER)
    for x, y in ((323, 83), (415, 83), (323, 174)):
        rect(x, y, 62, 62, 1, INK)
        rect(x+10, y+10, 42, 42, 0, PAPER)
        rect(x+19, y+19, 24, 24, 0, INK)
    path('M407 183h19v45h43v-29h-15v-17h18', INK, 13)
    path('M237 156H563', RED, 12)
    end('扫描', '一道红线横穿手机上的二维码图案。', '红线扫过去，手机读出二维码。')

    begin('microphone', MINT)
    rect(324, 22, 152, 169, 72, INK)
    for x in (338, 421):
        rows(x, 69, 41, 3, 28, SKY)
    path('M286 112C286 260 514 260 514 112M400 229V278M321 279H479', STEEL, 19)
    waves(542, 120)
    end('麦克风', '有网孔的麦克风立在弧形支架上。', '靠近有网孔的圆头说话，麦克风收音。')

    begin('loudspeaker', LILAC)
    rect(266, 139, 64, 145, 17, INK)
    rect(178, 84, 165, 109, 24, SEA)
    path('M314 87L541 29V248L314 189Z', RED)
    oval(544, 138, 46, 111, INK)
    oval(534, 139, 23, 55, PAPER)
    waves(617, 135)
    end('扩音器', '手持扩音器的大开口旁有三道声波。', '小口说，大口放，把声音传到远处。')

    begin('password', MINT)
    path('M350 124V91A50 50 0 0 1 450 91V124', INK, 22)
    rect(311, 105, 178, 118, 19, GOLD)
    rect(187, 159, 426, 91, 24, PAPER)
    for x in range(250, 579, 60):
        dot(x, 204, 15, INK)
    end('密码', '小锁前的输入框中有六个实心圆点。', '密码要保密，输入后只看到圆点。')

    c = begin('spill', PEACH)
    rect(269, 134, 423, 144, 16, INK)
    for x in range(292, 680, 49):
        for y in (151, 192, 233):
            rect(x, y, 33, 28, 5, PAPER)
    oval(323, 183, 110, 49, WOOD)
    place(146, 185, 4, 73)
    c.cup(0, 0, 1, RED, drink=WOOD)
    close()
    path('M274 152L320 179', WOOD, 46)
    dot(477, 218, 14, WOOD)
    end('洒出', '红杯翻倒，咖啡流到键盘上。', '杯子一歪，咖啡洒了一大片。')


def book():
    rect(171, 55, 458, 218, 12, INK)
    for x in (182, 404):
        rect(x, 40, 214, 219, 10, PAPER)
    path('M400 53V259', STEEL, 8)


def tick(x, y, s=1):
    place(x, y, s)
    path('M-53 1L-12 37L62 -41', JADE, 24)
    close()


def heart(x, y, s=1, color=RED):
    place(x, y, s)
    path('M0 60C-134 -24 -30 -84 0 -33C30 -84 134 -24 0 60', RED)
    close()


def books():
    c = begin('stationery', LILAC)
    c.book(307, 149, 196, 229, JADE, -7)
    for i, col in enumerate([GOLD, RED, SEA]):
        c.pencil((434+i*42, 263), (474+i*42, 47), col, w=33, reg=True)
    rect(287, 228, 104, 56, 11, RED)
    rect(305, 228, 50, 56, 2, PAPER)
    end('文具', '本子旁摆着三支彩笔和一块橡皮。', '开学装书包，笔、本子和橡皮都是文具。')

    begin('stapler', PEACH)
    shade()
    rect(206, 222, 395, 51, 16, INK)
    place(249, 213, 1, -20)
    rect(-26, -46, 360, 75, 11, STEEL)
    rect(-39, -87, 378, 75, 26, RED)
    close()
    rings(250, 213, (43, RED), (21, INK))
    rect(474, 206, 82, 15, 6, STEEL)
    end('订书机', '红色订书机张开，金属槽朝向底座。', '把纸放进开口，向下一按就订好。')

    begin('clip', MINT)
    for x, y, col in [(195, 102, STEEL), (220, 79, SEA), (245, 57, PAPER)]:
        rect(x, y, 335, 188, 6, col)
    rows(355, 105, 168)
    path('M269 144V53C269 12 329 12 329 53V174C329 205 286 205 286 174V75', RED, 14)
    end('回形针', '红色回形针夹着一叠文件。', '一根金属丝弯两圈，把纸夹在一起。')

    begin('frame', MINT)
    rect(182, 26, 436, 268, 14, WOOD)
    rect(199, 41, 402, 237, 8, GOLD)
    rect(215, 48, 370, 224, 6, WOOD)
    photo(400, 160, 1.32)
    end('相框', '风景照片四周围着一圈金边木框。', '把照片嵌在木框正中央。')

    begin('blank', LILAC)
    book()
    rows(207, 77, 148, 5)
    shine(639, 120)
    end('空白的', '书的左页写了五行字，右页空白。', '左边写满，右边一个字也不写。')

    c = begin('booklet')
    place(400, 156, 1, -9)
    for d in (16, 8, 0):
        rect(-138+d, -96+d, 272, 188, 7, JADE if not d else PAPER)
    c.house(18, 68, 154, 99)
    # The house is printed on the cover. Its ground shadow is in absolute coordinates.
    c.layers['shadow'].clear()
    for y in (-46, 46):
        rect(-144, y, 25, 9, 4, INK)
    close()
    end('小册子', '薄薄的绿色小册子，封面画着一座房子。', '几张纸轻轻一订，装进口袋带着逛。')

    c = begin('poster', LILAC)
    c.bed(295, 216, 299)
    rect(459, 27, 192, 234, 6, PAPER)
    rect(471, 39, 168, 210, 2, INK)
    dot(555, 142, 54, GOLD)
    place(555, 142, 1, -23)
    oval(0, 0, 89, 13, RED)
    close()
    for x in (472, 637):
        dot(x, 40, 8, RED)
    end('海报', '床旁墙上钉着一张星球海报。', '一张大画贴上墙，房间多了张海报。')

    begin('album', PEACH)
    rect(163, 31, 474, 247, 12, WOOD)
    for x, color in ((290, SKY), (514, LILAC)):
        rect(x-90, 64, 178, 184, 4, PAPER)
        rect(x-81, 73, 160, 145, 3, color)
        for y in (91, 149, 207):
            rect(379, y, 42, 14, 7, GOLD)
    heart(291, 145, .87)
    for x in (493, 541):
        rings(x, 143, (45, GOLD), (33, LILAC))
    end('相册', '棕色相册打开，心形和婚戒照片并排放着。', '翻开相册，一页一页收藏回忆。')

    c = begin('comic', MINT)
    c.sofa(400, 203, 510, JADE)
    c.book(400, 154, 211, 231, SEA)
    rect(319, 51, 163, 204, 6, PAPER)
    for y in (61, 158):
        rect(328, y, 145, 87, 4, SKY)
        c.bird(378 if y==61 else 424, y+79, 1.45, RED, face='right')
        oval(436 if y==61 else 362, y+22, 28, 15, PAPER)
    end('漫画书', '沙发上的漫画书中，小鸟从上一格走到下一格。', '一格一格看图，连起来就是故事。')

    c = begin('textbook', PEACH)
    book()
    rows(206, 71, 152, 4)
    rows(432, 196, 146, 2)
    path('M451 151L510 69L570 151Z', SEA, 10)
    c.pencil((340, 268), (640, 268), RED, 31, reg=True)
    end('课本', '展开的数学课本上有三角形，旁边是一支铅笔。', '上课翻开课本，照着图形做练习。')

    begin('page', MINT)
    book()
    for x in (209, 433):
        rows(x, 81, 149, 5)
    path('M404 56L551 20V225L404 258Z', GOLD)
    path('M584 33Q482 3 416 86m33 -5 -33 5 5 -34', RED, 10)
    end('书页', '书中一张金黄色的纸向左翻起。', '捏住纸角翻过去，翻了一页。')

    begin('chapter', LILAC)
    for x, col in [(285, SEA), (398, JADE), (511, RED)]:
        rect(x-58, 46, 125, 46, 9, col)
        rect(x-65, 81, 132, 184, 5, PAPER)
        rows(x-42, 153, 91, 3)
        for i in range(1+(x-285)//113):
            dot(x-32+32*i, 111, 10, col)
    shine(605, 69)
    end('章', '蓝、绿、红书签分出三章，第三章有三个红点。', '书签分开几大段，每一段是一章。')

    c = begin('fairy', '#969FED')
    c.book(400, 239, 230, 91, RED, opened=True)
    rect(283, 98, 235, 101, 7, LILAC)
    for x, y in ((283, 98), (400, 69), (518, 98)):
        rect(x-33, y, 66, 107, 4, PAPER)
        path(f'M{x-42} {y}l42 -52 42 52Z', RED)
        rect(x-12, y+19, 24, 39, 12, SEA)
    c.glint(566, 58, 27)
    end('童话的', '一本打开的书上升起尖顶城堡。', '读童话故事，书里变出魔法城堡。')

    c = begin('poem', PEACH)
    rect(226, 27, 348, 266, 14, PAPER)
    c.leaves([(393, 62, 47)], s=2)
    for y in (97, 194):
        rows(286, y, 216, 3, 25, INK)
    end('诗', '叶子下有两节诗，每节最后一行都短一些。', '一句一行，一节一节，把诗背下来。')

    c = begin('reading', '#9AA8E9')
    c.bed(402, 205, 426)
    c.lamp(132, 212, 'desk', 78)
    c.book(414, 143, 176, 170, RED, opened=True)
    path('M482 57V143L505 124L527 143V57Z', RED)
    end('阅读', '床头灯亮着，打开的书里夹着红书签。', '睡前打开书，读到这里夹书签。')

    c = begin('writing', MINT)
    c.paper(376, 156, 403, 247, lines=5, skew=.1)
    path('M349 213q16 -23 28 -1t30 -2t37 6', SEA, 8)
    c.pencil((444, 216), (625, 52), GOLD, 43, reg=True)
    end('写作', '铅笔尖停在稿纸最后一行的末尾。', '笔尖接着上一行，每天多写几句。')

    c = begin('drawing', LILAC)
    rect(175, 29, 442, 247, 7, PAPER)
    path('M284 144V231H473V144', JADE, 12)
    path('M253 156L380 60L508 156', RED, 14)
    path('M352 231V157H404V231', SEA, 10)
    dot(232, 89, 33, GOLD)
    c.pencil((505, 156), (661, 46), RED, 32, reg=True)
    end('图画', '彩笔画出红屋顶、绿墙和蓝门。', '用彩笔把家画在纸上，这幅画就是作品。')

    c = begin('illustration')
    book()
    c.tree(274, 189, 112, 51)
    c.bird(512, 187, 2.3, RED)
    for x in (216, 433):
        rows(x, 204, 144, 2, 24)
    end('插图', '童书两页的文字上方分别画着树和小鸟。', '看到文字旁边的小彩画，就想到插图。')

    c = begin('postcard', PEACH)
    rect(156, 42, 488, 232, 10, PAPER)
    photo(282, 158, 1.13)
    path('M412 69V246', STEEL, 5)
    rect(541, 63, 74, 76, 3, RED)
    c.bird(579, 126, 1.1, GOLD)
    rows(447, 171, 151, 3, 27)
    end('明信片', '卡片左边是风景，右边有邮票和地址栏。', '写地址贴邮票，一张风景卡寄给奶奶。')

    c = begin('signature', MINT)
    rect(202, 33, 377, 259, 8, PAPER)
    rows(243, 66, 282)
    path('M281 254H533', STEEL, 5)
    path('M308 230C488 100 348 195 351 219S466 177 423 223Q430 243 496 224', INK, 9)
    c.pencil((496, 224), (635, 73), SEA, 31, reg=True)
    end('签名', '表格底部横线上有一笔连写的签名。', '最后一栏，亲手签上自己的名字。')

    begin('correct')
    rect(204, 49, 385, 218, 12, PAPER)
    path('M237 160h168M237 122h109M237 198h127', STEEL, 12)
    tick(482, 149, 1.31)
    end('正确的', '答案旁老师画了一个大绿勾。', '打个勾，说明答对了。')

    begin('mistake', LILAC)
    rect(266, 30, 270, 252, 9, PAPER)
    rows(299, 77, 115, 3, 73)
    for y in (81, 154):
        tick(461, y, .5)
    path('M435 200l54 54m0 -54 -54 54', RED, 15)
    end('错误', '前两道题绿勾，最后一题红叉。', '找到红叉，看看最后一题错在哪。')

    begin('erase', PEACH)
    rect(156, 32, 488, 256, 12, WOOD)
    rect(170, 46, 460, 226, 5, '#286A70')
    rows(211, 88, 303, 4, 39, PAPER)
    path('M479 54H606L452 258H316Z', '#286A70')
    place(429, 190, 1, -54)
    rect(-86, -49, 172, 98, 16, INK)
    rect(-86, -49, 172, 77, 16, GOLD)
    close()
    end('擦掉', '板擦从黑板上的粉笔字中间擦出空白。', '板擦一过，白字消失。')

    begin('puzzle')
    path('M182 63H339V125C455 52 455 251 339 189V253H182Z', SEA)
    path('M616 63H459V125C575 52 575 251 459 189V253H616Z', GOLD)
    path('M465 159H407l19 -19m-19 19 19 19', INK, 10)
    end('拼图', '蓝色拼图块的凸起正对黄色块的凹口。', '凸起对准凹口，两块拼在一起。')

    begin('enlarge', LILAC)
    photo(166, 165, .62)
    path('M255 165h54l-23 -25m23 25 -23 25', RED, 13)
    photo(515, 160, 1.63)
    end('放大', '同一张照片，左边小，右边大。', '风景没变，照片放大了一倍多。')


def shirt(color):
    path('M-45 -111Q0 -54 45 -111L125 -78L176 41L114 66L89 4V120H-89V4L-114 66L-176 41L-125 -78Z', color)


def trousers(color):
    path('M-97 -123H97L117 120H25L0 -30L-25 120H-117Z', color)
    rect(-99, -122, 198, 31, 3, INK)
    path('M-95 -63Q-50 -63 -51 -92M95 -63Q50 -63 51 -92', PAPER, 7)
    dot(0, -106, 8, GOLD)


def shoe(x, y, s=1):
    place(x, y, s)
    path('M-187 54V-81Q-180 -110 -140 -88Q-92 -46 -39 -90L54 -27Q200 -13 190 54Z', RED)
    rect(-191, 39, 384, 42, 14, INK)
    for i in (0, 32, 64):
        path(f'M{-38+i} {-78+i*.68}l-32 43', PAPER, 12)
    close()


def bow(x, y, col, s=1):
    place(x, y, s)
    path('M0 0C-184 -148 -173 78 0 0C174 80 180 -147 0 0L-81 65M0 0L77 64', col, 21)
    dot(0, 0, 21, col)
    close()


def clothing():
    begin('wet', LILAC)
    oval(404, 243, 252, 43, SEA)
    shoe(400, 172)
    drops([(202, 51), (362, 27), (459, 54), (550, 74), (592, 112)])
    path('M204 226H320M406 253H584', SKY, 9)
    end('湿的', '雨滴落下，红鞋浸在积水中。', '踩进水洼，鞋子湿透了。')

    begin('wool', LILAC)
    place(358, 153)
    shirt(RED)
    for y in (-46, 10, 66):
        path(f'M-73 {y}'+'l23 19 23 -19'*3, PEACH, 9)
    close()
    dot(574, 218, 66, GOLD)
    for y in (176, 199, 222):
        path(f'M523 {y}q65 14 101 47', WOOD, 7)
    path('M588 258Q629 303 712 268', GOLD, 9)
    end('羊毛', '花纹毛衣旁有一团散开线头的毛线。', '羊毛纺成线，织出暖毛衣。')

    begin('fabric', PEACH)
    path('M142 239Q273 204 232 74L512 70Q564 245 701 230Q580 302 426 257T142 239', JADE)
    path('M310 111Q331 207 280 246M448 104Q440 233 536 262', SKY, 14)
    rect(233, 38, 293, 93, 41, SEA)
    rings(519, 84, (46, INK), (30, SKY), (16, INK))
    end('布料', '一卷布铺展开，柔软地垂下。', '布料摊开，量好就能裁衣。')

    begin('apron')
    path('M343 118V80C343 10 457 10 457 80V118M306 165L180 230M495 165L620 231', WOOD, 17)
    path('M326 90H474Q468 152 532 178L545 280H255L268 178Q332 152 326 90', GOLD)
    rect(332, 180, 136, 73, 19, RED)
    heart(400, 209, .38, PAPER)
    end('围裙', '黄围裙上有挂脖带、腰带和红口袋。', '挂在脖子上，腰后一系，做饭不怕溅油。')

    begin('badge', MINT)
    path('M321 28L400 129L479 28', SEA, 25)
    rect(262, 104, 276, 167, 13, PAPER)
    rect(365, 91, 70, 33, 10, INK)
    dot(327, 171, 30, GOLD)
    path('M280 245Q326 154 375 245Z', JADE)
    rows(389, 154, 119)
    end('证章', '蓝色挂绳下面是一张带头像的访客证。', '进楼前把证章挂在胸前。')

    begin('collar', LILAC)
    path('M162 277V212L306 143H494L638 212V277', SEA)
    path('M289 156L253 49L365 82L400 279ZM511 156L547 49L435 82L400 279Z', INK)
    path('M92 104H234M126 61H193M125 149H251', PAPER, 13)
    end('衣领', '两片深色衣领高高竖起，挡住吹来的风。', '脖子旁竖起来挡风的，就是衣领。')

    begin('cloak', PEACH)
    path('M330 107Q339 21 400 24Q462 21 470 107L596 261Q400 317 204 261Z', '#211F37')
    oval(400, 77, 43, 37, INK)
    path('M400 129L342 284H453Z', RED)
    dot(400, 124, 18, GOLD)
    end('斗篷', '黑色连帽斗篷用金扣扣着，露出红色里衬。', '肩上披一大片，走起路来下摆飘。')

    begin('flannel')
    place(400, 160)
    shirt(RED)
    for x in (-66, 0, 66):
        path(f'M{x} -80V117', WOOD, 15)
    for y in (-62, -12, 38, 88):
        path(f'M-89 {y}H89', WOOD, 14)
        dot(0, y, 7, PAPER)
    path('M-74 -94L-37 -116L0 -78L37 -116L74 -94L39 -51L0 -78L-39 -51Z', INK)
    close()
    end('法兰绒', '红色格纹衬衫配着深色翻领。', '冷天穿上绒绒的格子衫。')

    c = begin('gown', PEACH)
    path('M322 58L359 24L400 81L441 24L478 58L450 119Q477 216 581 260Q400 325 219 260Q323 218 350 119Z', SEA)
    path('M350 121H450', GOLD, 15)
    path('M374 145L331 266M426 145L469 266', SKY, 12)
    c.glint(502, 223, 31)
    c.glint(309, 241, 18)
    end('长礼服', '蓝色长礼服有收紧的腰线和展开的裙摆。', '去舞会，长裙摆像扇子一样展开。')

    begin('knit', MINT)
    path('M196 39L515 231M576 37L261 227', INK, 13)
    for x in (196, 576):
        dot(x, 38, 15, WOOD)
    rect(261, 109, 254, 175, 8, RED)
    for x in range(272, 515, 36):
        path(f'M{x} 130v-25q9 -22 17 0v25', RED, 12)
        for y in (128, 173, 218):
            path(f'M{x} {y}l13 19 13 -19', PEACH, 7)
    dot(624, 223, 61, GOLD)
    path('M513 109Q676 84 645 196', GOLD, 11)
    for y in (185, 209, 233):
        path(f'M582 {y}q37 6 80 24', WOOD, 6)
    end('编织', '两根针交叉，围巾上一排排线圈相连。', '两根针挑起线圈，一行行织出围巾。')

    begin('lace', PEACH)
    shoe(388, 170)
    path('M324 115Q262 147 242 256Q218 298 112 251M334 110Q403 169 440 254T665 237', INK, 12)
    shine(210, 118, INK)
    end('鞋带', '红鞋的两根鞋带散落到两旁。', '走前低头看，鞋带松了。')

    begin('mitten')
    shade(400, 136)
    place(400, 162, .88, 9)
    path('M-62 86L-78 -51C-83 -182 79 -182 78 -52V-5Q139 -68 139 -9Q136 21 62 86Z', RED)
    rect(-77, 66, 154, 59, 11, PAPER)
    heart(0, -27, .63, PAPER)
    close()
    end('连指手套', '一只红手套，只有拇指单独分开。', '拇指住单间，其他四指住一起。')

    c = begin('nylon', MINT)
    c.bag(400, 277, 3.15, SEA)
    drops([(244, 85), (311, 28), (526, 92), (563, 166)])
    path('M496 130q56 20 88 -43', PAPER, 10)
    end('尼龙', '水珠从蓝色背包的面料上弹开。', '水珠滚下来，想起防水尼龙背包。')

    begin('pants', PEACH)
    place(400, 160)
    trousers(SEA)
    close()
    end('长裤', '一条蓝色长裤有腰头、纽扣和两条裤腿。', '一左一右两条裤腿，所以常用复数。')

    begin('pyjamas', LILAC)
    place(293, 153, .86)
    shirt(JADE)
    dot(-33, -22, 27, GOLD)
    dot(-21, -33, 24, JADE)
    for y in (-21, 27, 75):
        dot(5, y, 8, PAPER)
    close()
    place(565, 156, .96)
    trousers(JADE)
    close()
    end('睡衣裤', '有月牙图案的睡衣配同色长裤。', '月亮出来了，换上成套睡衣裤。')

    begin('ribbon', MINT)
    rect(249, 117, 302, 166, 10, GOLD)
    rect(228, 92, 344, 57, 9, PEACH)
    rect(366, 94, 68, 189, 3, RED)
    bow(400, 94, RED)
    end('丝带', '金色礼盒上系着红色蝴蝶结。', '用一条红丝带给盒子打个结。')

    begin('robe', LILAC)
    place(400, 158)
    shirt(PAPER)
    path('M-57 -101L17 2M54 -101L-64 117', JADE, 21)
    path('M-92 28H92M9 29L62 92M9 29L-9 95', SEA, 18)
    close()
    end('浴袍', '白色浴袍的衣襟交叠，腰间系着带子。', '洗澡后裹上浴袍，系紧腰带。')

    begin('sew', PEACH)
    rect(150, 62, 425, 202, 18, SEA)
    rings(327, 160, (96, RED), (76, PEACH))
    for x in (299, 355):
        for y in (135, 185):
            dot(x, y, 14, INK)
    path('M298 185L355 135Q481 240 636 64M299 135L355 185', PAPER, 10)
    path('M395 189L640 61', INK, 10)
    end('缝', '针线从圆纽扣的小孔中穿过。', '针线来回穿，把纽扣缝回衣服。')

    c = begin('slipper', MINT)
    c.bed(401, 125, 424)
    for x in (326, 466):
        place(x, 225, .75, 14)
        rect(-74, -87, 148, 179, 67, INK)
        rect(-62, -79, 124, 151, 58, GOLD)
        rect(-72, -84, 144, 94, 33, RED)
        heart(0, -32, .5, PAPER)
        close()
    end('拖鞋', '床边并排放着一双露脚跟的红拖鞋。', '起床把脚往里一套，拖着就能走。')

    begin('sole', PEACH)
    place(383, 156, 1, -9)
    path('M-191 0C-191 -115 -84 -47 36 -92C216 -170 259 72 121 88C-43 108 -35 36 -126 65Q-191 74 -191 0', INK)
    for x in range(-161, 54, 38):
        path(f'M{x} -33l19 30 -19 39', STEEL, 12)
    rings(117, 0, (44, RED), (32, CREAM))
    close()
    shine(553, 86)
    end('鞋底', '翻过来的鞋底有防滑纹和一个破洞。', '鞋底贴着地，走多了磨出洞。')

    begin('vest', MINT)
    path('M278 31H354Q400 164 446 31H522Q483 148 530 149V278H270V149Q317 148 278 31', SEA)
    path('M350 40L400 120L450 40M295 256H505', SKY, 13)
    end('背心', '蓝背心有大大的袖口和尖领。', '保暖护住前胸后背，两条胳膊露出来。')

    begin('zipper')
    for x in (190, 417):
        rect(x, 27, 193, 260, 12, SEA)
    for y in range(37, 272, 26):
        rect(364, y, 43, 12, 2, INK)
        rect(394, y+13, 43, 12, 2, INK)
    rect(353, 118, 94, 60, 9, GOLD)
    rect(380, 151, 40, 95, 12, GOLD)
    rect(393, 190, 14, 44, 7, INK)
    shine(471, 134)
    end('拉链', '夹克两边的齿交错，金色拉头卡在一半。', '拉头往上拉，两排小齿咬起来。')

    begin('purse', LILAC)
    rect(191, 121, 286, 150, 51, RED)
    path('M194 161Q332 -18 473 161', INK, 19)
    for x in (306, 355):
        dot(x, 62, 24, GOLD)
    for x, y in [(552, 212), (625, 169), (578, 97)]:
        rings(x, y, (43, WOOD), (38, GOLD), (23, PEACH))
    end('零钱包', '红色搭扣小钱包旁边有三枚硬币。', '掰开两颗圆扣，掏出几枚硬币。')

    c = begin('jewelry')
    rect(234, 23, 332, 252, 17, WOOD)
    rect(251, 42, 298, 153, 9, INK)
    for x in range(284, 526, 30):
        dot(x, 148-(x-404)**2/200, 13, CREAM)
    rings(406, 182, (47, GOLD), (32, INK))
    path('M359 123L378 101H433L449 123L404 167Z', SKY)
    rect(226, 201, 348, 80, 8, WOOD)
    rect(373, 204, 54, 42, 7, GOLD)
    c.glint(442, 111, 19)
    end('首饰', '打开的木盒里摆着珍珠项链和钻戒。', '戒指和项链，都是戴在身上的首饰。')

    begin('tie', MINT)
    shoe(413, 192)
    bow(371, 118, INK, .89)
    end('系', '红鞋的鞋带在鞋面上系成蝴蝶结。', '绕个圈，抽紧两边，鞋带系好了。')


def steam(x, y):
    for dx in (-48, 0, 48):
        path(f'M{x+dx} {y}q-18 -16 0 -33t0 -34', PAPER, 10)


def bubbles(points):
    for x, y, size in points:
        rings(x, y, (size+5, PAPER), (size, SKY))
        dot(x-size/3, y-size/3, size/4, PAPER)


def home():
    begin('shampoo', LILAC)
    path('M389 119V42H319', INK, 21)
    rect(357, 66, 66, 57, 9, GOLD)
    rect(291, 93, 199, 196, 47, JADE)
    oval(391, 187, 75, 53, PAPER)
    path('M340 184q41 -43 53 0t55 0', JADE, 11)
    bubbles([(536, 130, 31), (578, 73, 20), (245, 136, 23)])
    end('洗发水', '泡泡环绕着带按压泵的绿色洗发水瓶。', '按一泵，揉一揉，头发上全是泡泡。')

    begin('bath', '#989FEE')
    path('M190 144V81Q199 12 264 63', INK, 19)
    drops([(253, 86), (290, 75)])
    path('M264 241L252 281M530 241L544 281', INK, 25)
    path('M145 149H652Q632 265 525 265H270Q167 265 145 149', SEA)
    rect(139, 130, 524, 41, 19, PAPER)
    bubbles([(315, 142, 28), (397, 117, 57), (467, 142, 37), (513, 115, 23)])
    end('泡澡', '蓝色浴缸里冒出一团团泡泡。', '放满一缸水，睡前泡个澡。')

    begin('oven', PEACH)
    rect(212, 28, 376, 262, 22, STEEL)
    rect(236, 91, 328, 175, 11, INK)
    for x in (267, 329, 532):
        dot(x, 60, 19, PAPER)
    rect(282, 107, 236, 17, 8, STEEL)
    rect(311, 180, 178, 51, 11, WOOD)
    oval(400, 182, 89, 29, GOLD)
    rect(257, 230, 286, 12, 6, PAPER)
    end('烤箱', '蛋糕在带三个旋钮的烤箱里鼓起来。', '蛋糕放进去，透过玻璃看它慢慢烤熟。')

    c = begin('microwave')
    rect(142, 45, 516, 231, 25, INK)
    rect(163, 66, 365, 188, 13, STEEL)
    c.bowl(344, 236, 175, PAPER, SEA, GOLD)
    steam(345, 143)
    rect(555, 71, 77, 45, 6, JADE)
    for y in (149, 201):
        for x in (575, 615):
            dot(x, y, 13, PAPER)
    end('微波炉', '微波炉门后有一碗冒热气的汤，右边有按键。', '一碗汤放进去，按键加热。')

    c = begin('mug', MINT)
    shade()
    c.cup(364, 277, 5.4, RED, drink=WOOD)
    steam(366, 96)
    end('马克杯', '有大把手的红色马克杯盛着热咖啡。', '握住杯把，喝一口热咖啡。')

    begin('tin', LILAC)
    rect(206, 145, 387, 127, 45, STEEL)
    oval(400, 249, 192, 39, STEEL)
    oval(400, 150, 193, 59, INK)
    place(378, 103, .91, -9)
    photo(0, 0)
    close()
    photo(471, 149, .71)
    path('M207 150Q396 268 593 150L589 249Q398 310 210 249Z', SEA)
    oval(400, 241, 74, 28, GOLD)
    end('铁盒', '几张照片插在蓝色圆形饼干铁盒里。', '吃完饼干，铁盒还能装老照片。')

    c = begin('carpet')
    c.sofa(400, 116, 332, JADE)
    path('M193 186H607L698 286H102Z', RED)
    path('M228 199H572L623 270H177Z', GOLD)
    for x in (265, 400, 535):
        path(f'M{x} 203l61 31 -61 31 -61 -31Z', RED)
    end('地毯', '绿沙发前铺着一块红黄菱形花纹的地毯。', '脚下铺一块，踩上去软软的。')

    begin('cabinet', PEACH)
    rect(181, 27, 438, 257, 9, WOOD)
    rect(207, 48, 385, 210, 6, INK)
    for x in (312, 481):
        for y in (211, 184, 157, 130):
            oval(x, y, 77, 27, STEEL)
            oval(x, y-9, 77, 27, PAPER)
    for x, dx in ((185, -82), (614, 82)):
        path(f'M{x} 39l{dx} 31v222l{-dx} -15Z', GOLD)
        dot(x+dx*.73, 161, 11, WOOD)
    end('橱柜', '两扇柜门向外打开，里面有两摞盘子。', '洗好盘子，摞进厨房的柜子里。')

    begin('sheet', LILAC)
    path('M269 62H531L672 268H128Z', WOOD)
    path('M274 46H526L651 219V290H149V219Z', JADE)
    rect(270, 42, 260, 69, 33, PAPER)
    for x in range(257, 555, 58):
        path(f'M{x} 162l{(x-400)*.38} 55v62', MINT, 12)
    path('M158 218H643', SKY, 8)
    end('床单', '绿条纹床单铺满床面，从床尾垂下。', '换上新床单，铺平到床脚。')

    begin('trash', MINT)
    path('M236 98H469L447 281H255Z', STEEL)
    rect(210, 77, 287, 40, 12, INK)
    rect(308, 49, 87, 36, 10, INK)
    for x in (292, 348, 404):
        path(f'M{x} 145V250', INK, 13)
    path('M542 137C406 187 419 285 486 285H607C681 285 675 188 553 137L604 75L542 95L497 79Z', JADE)
    path('M517 137H573', GOLD, 14)
    end('垃圾', '垃圾桶旁放着一袋扎好口的垃圾。', '扎紧袋口，出门顺手把垃圾带走。')

    begin('mop', PEACH)
    oval(416, 245, 232, 49, PAPER)
    path('M553 39L359 197', WOOD, 23)
    for x in range(225, 515, 31):
        path(f'M359 189Q{x} 202 {x-11} 267', SEA if x%2 else STEEL, 19)
    rect(308, 158, 108, 43, 12, RED)
    oval(662, 202, 34, 15, PAPER)
    end('拖把', '蓝色拖把头拖过地上洒出的牛奶。', '长杆一拖，布条把牛奶吸走。')

    c = begin('tray', LILAC)
    oval(400, 245, 279, 48, WOOD)
    oval(400, 231, 279, 44, GOLD)
    for x, color in [(244, RED), (398, JADE), (551, WOOD)]:
        c.cup(x, 228, 3.81, PAPER, kind='glass', drink=color)
        path(f'M{x} 138l21 -94h37', INK, 9)
    end('托盘', '金色大托盘上放着三杯不同颜色的饮料。', '三杯饮料一个盘，一趟就端完。')

    begin('teapot')
    path('M515 134C686 29 683 256 501 231M311 212Q216 196 174 98H222L308 132', JADE, 33)
    oval(394, 185, 157, 105, JADE)
    dot(396, 57, 27, JADE)
    oval(396, 90, 112, 27, GOLD)
    for x in (375, 430):
        path(f'M{x} 96l26 86', PAPER, 5)
        rect(x+5, 172, 37, 44, 5, RED)
    end('茶壶', '茶壶左边有壶嘴，右边有把手，两根茶包线垂下。', '茶包泡在壶里，茶水从长嘴倒出来。')

    c = begin('saucer', PEACH)
    oval(400, 223, 248, 63, SEA)
    oval(400, 209, 244, 60, SKY)
    oval(400, 209, 170, 39, SEA)
    c.cup(381, 218, 4.25, PAPER, drink=WOOD)
    shine(633, 171)
    end('茶碟', '白杯子下面垫着一只蓝色小碟。', '杯子下的小碟，接住滴下的茶。')

    begin('napkin', MINT)
    rings(308, 158, (138, STEEL), (126, PAPER), (97, SKY))
    path('M447 237L650 55V267H447Z', RED)
    path('M447 237L565 48L628 237Z', PAPER)
    path('M479 218H596', RED, 10)
    end('餐巾纸', '餐盘旁放着折成三角形的餐巾纸。', '吃完饭，抽一张擦擦嘴。')

    begin('jug', LILAC)
    path('M505 88C695 0 657 259 510 232', STEEL, 27)
    path('M213 38H525L552 241Q548 286 491 286H320Q270 286 274 231L287 109Z', PAPER)
    path('M308 112H511L532 243Q532 265 489 265H320Q290 265 294 230Z', SEA)
    path('M344 127L336 208', SKY, 13)
    end('水壶', '带宽嘴和把手的透明水壶装着蓝色的水。', '提起把手，顺着尖嘴倒水。')

    c = begin('ceramic', PEACH)
    shade()
    c.bowl(400, 269, 410, PAPER, SEA, SKY)
    for x in range(280, 530, 48):
        dot(x, 211-(x-400)**2/620, 17, SEA)
    c.glint(558, 105, 30)
    end('陶瓷的', '白碗上有一圈蓝点，碗沿闪着光。', '摸摸光滑的釉面，想起蓝花陶瓷碗。')

    c = begin('sponge')
    oval(400, 246, 264, 46, SEA)
    rect(228, 81, 332, 175, 36, JADE)
    rect(228, 60, 332, 152, 36, GOLD)
    for x, y, r in ((279, 108, 22), (343, 153, 24), (397, 97, 13), (477, 133, 31), (528, 178, 10)):
        dot(x, y, r, WOOD)
    bubbles([(200, 153, 23), (574, 90, 28)])
    end('海绵', '台面上的黄海绵有许多小孔，旁边漂着泡泡。', '小孔吸饱水，擦擦厨房台面。')

    begin('wax', '#95A4E4')
    oval(402, 269, 152, 26, PAPER)
    rect(329, 117, 142, 153, 16, GOLD)
    rect(329, 108, 142, 44, 20, PAPER)
    for x, h in ((347, 58), (380, 111), (429, 70)):
        rect(x, 113, 27, h, 14, PAPER)
    path('M400 117V88', INK, 9)
    path('M400 97Q339 91 411 20Q456 101 400 97', RED)
    oval(401, 78, 13, 21, GOLD)
    end('蜡', '烛火下白色的蜡沿金黄烛身流下。', '火苗一热，蜡慢慢化成小滴。')

    c = begin('utensil', MINT)
    c.bowl(332, 269, 286, RED, GOLD, PEACH)
    path('M351 176L606 46', WOOD, 39)
    place(344, 184, 1, -27)
    oval(0, 0, 92, 66, WOOD)
    oval(0, -5, 73, 46, GOLD)
    close()
    end('用具', '长柄木勺斜放在红碗上。', '拿来搅拌的木勺，就是一种烹饪用具。')

    begin('washing')
    dot(136, 61, 44, GOLD)
    path('M99 94Q400 144 701 94', INK, 7)
    place(308, 183, .72)
    shirt(RED)
    close()
    rect(474, 104, 139, 157, 8, JADE)
    for x in (250, 367, 495, 585):
        rect(x, 83, 16, 54, 5, WOOD)
    end('洗好的衣物', '阳光下晾衣绳上夹着红上衣和绿毛巾。', '洗完这一批，挂在太阳下晒干。')

    begin('vacuum', PEACH)
    path('M490 166C670 -8 287 17 391 131', INK, 26)
    path('M398 113L243 250', STEEL, 28)
    rect(137, 226, 212, 51, 16, INK)
    rect(439, 136, 197, 126, 51, RED)
    rings(581, 231, (57, INK), (28, STEEL))
    for x in (80, 107, 156, 339, 379):
        dot(x, 243+x%39, 8, WOOD)
    end('用吸尘器打扫', '吸尘器的长管连着贴地的吸头，前方散着灰尘。', '吸头贴地来回走，吸走灰尘。')

    begin('basin', LILAC)
    path('M170 140H630L583 238Q400 326 217 238Z', JADE)
    oval(400, 140, 234, 71, PAPER)
    oval(400, 140, 211, 53, SKY)
    steam(395, 98)
    end('盆', '宽口绿盆装满温水，水面飘着热气。', '两手捧起盆里的温水洗脸。')

    begin('heater')
    for x in (261, 543):
        dot(x, 264, 20, INK)
    rect(197, 115, 398, 136, 13, INK)
    for x in range(218, 568, 62):
        rect(x, 103, 50, 151, 20, RED)
        path(f'M{x+23} 88q-16 -13 0 -31t0 -30', '#FB8535', 9)
    end('取暖器', '红色取暖器的一排散热片上方升起热浪。', '开了取暖器，一股股热气往上冒。')

    begin('machine', MINT)
    rect(269, 25, 262, 268, 21, STEEL)
    rect(282, 32, 236, 247, 16, PAPER)
    rect(302, 48, 108, 29, 5, INK)
    dot(469, 64, 19, JADE)
    rings(400, 180, (96, INK), (76, SEA))
    place(399, 176, .37, 39)
    shirt(RED)
    close()
    bubbles([(434, 210, 15), (372, 224, 9)])
    end('机器', '带旋钮的滚筒洗衣机里翻滚着红衣服。', '按下开关，机器帮你洗衣服。')


def draw():
    tools()
    devices()
    books()
    clothing()
    home()
