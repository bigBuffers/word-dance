"""Small outdoor scenes for the basic card trial."""
from common import start, end, oval, rect, path, group, close

sky, mint, cream = '#92DDFF', '#E8FFF1', '#FFF4D9'
grass, sea, blue = '#8FD961', '#33C9DE', '#2364AD'
ink, white, wood = '#34436F', '#FFFFFF', '#985036'
gold, red = '#FFBF23', '#F95140'


def sun(x, y, r=48):
    oval(x, y, r * 1.5, r * 1.5, '#FFF9AE', .5)
    oval(x, y, r, r, gold)
    oval(x-6, y-6, r-6, r-6, '#FFE95A')


def water(y=245, col=sea):
    oval(400, y, 360, 305-y, col)
    path(f'M140 {y}h92m-33 20h47M551 {y+13}h88m-33 -22h66', white, 5)


def boat(x, y, s):
    group(f'translate({x} {y}) scale({s})')
    path('M-174 -52H180L132 0H-107Q-145 -8 -174 -52', red)
    path('M-141 -21H151L132 0H-107Z', ink)
    path('M-42 -245V-52', wood, 9)
    path('M-33 -235Q107 -191 147 -69H-33Z', white)
    path('M-151 -69L-54 -215V-69Z', '#FFE16B')
    path('M-37 -242H46L-37 -214Z', red)
    close()


def draw():
    c = start('forest', sky, mint)
    c.far_trees(231, 123, 670, 157)
    oval(400, 250, 356, 58, grass)
    path('M312 306Q310 258 429 240Q483 224 386 204Q573 230 463 255Q382 283 462 307', cream)
    for x, y, h in [(308,220,150),(498,230,171),(207,251,220),(588,259,227),(119,275,171),(669,282,169)]:
        c.tree(x, y, h, h*.4)
    end('森林', '一条小路蜿蜒伸进茂密的树林。', '沿着小路走，前后左右都是树。')

    c = start('deep', sky, mint)
    path('M42 87Q194 9 351 68Q552 -4 758 87Z', grass)
    path('M42 87H758C499 115 625 302 403 302S314 122 42 87',
         c.lin('depth', 0, sea, 1, '#22388A'))
    path('M401 107V270M375 247L401 270L427 247', white, 10)
    for x,y in [(295,137),(493,202)]:
        oval(x,y,25,14,gold)
        path(f'M{x+18} {y}l22 -15v30Z', red)
        oval(x-13,y-3,3,3,ink)
    end('深的', '湖水越往下颜色越深，白箭头从湖面指向湖底。', '往下游了好久，还没到湖底。')

    c = start('wide', sky, mint)
    oval(400,195,362,108,grass)
    path('M284 96Q406 164 95 251Q357 347 705 251Q409 149 511 96Z', sea)
    path('M185 243H615M217 217L185 243L217 269M583 217L615 243L583 269', white, 10)
    c.tree(162,181,137,54)
    c.tree(621,157,111,48)
    boat(398,206,.5)
    end('宽的', '小船在河中央，双向箭头横跨河面。', '两岸相隔这么远，得坐船过河。')

    c = start('rock', sky, mint)
    path('M44 205Q195 92 380 181Q553 82 757 205Z', grass)
    water(225)
    oval(346,266,249,43,grass)
    path('M197 235L247 97L412 54L530 93L573 226L487 270H263Z', '#7686AB')
    path('M197 235L247 97L412 54L530 93L309 134Z', '#C3D2E3')
    path('M530 93L573 226L487 270L456 184Z', '#525A86')
    c.bush(228,264,42)
    end('岩石', '河边草地上有一块棱角分明的大石头。', '河边这块大石头，平平的顶能坐人。')

    c = start('valley', sky, mint)
    sun(412,89)
    path('M44 167L220 27L403 178L606 45L757 175L404 268Z', '#51AE83')
    path('M44 167Q144 104 382 191Q634 88 757 175Q483 430 44 167', grass)
    path('M389 184C527 210 235 208 411 243Q539 267 422 299L314 293Q480 274 346 245C229 203 478 217 389 184', sea)
    c.tree(179,218,91,34)
    c.tree(595,236,124,49)
    end('山谷', '小河沿着两座青山之间的低地流淌。', '两边高，中间低，小河沿着谷底走。')

    c = start('sunshine', '#FFE390', cream)
    for deg in range(0,360,30):
        group(f'rotate({deg} 400 136)')
        path('M400 46V22', '#FF981A', 12)
        close()
    sun(400,136,72)
    oval(400,274,324,35,grass)
    for x in (212,582):
        c.bush(x,279,64,red)
    c.bench(400,255,169,39)
    end('阳光', '金色阳光洒在花园里的长椅和花丛上。', '坐上长椅，暖暖的阳光晒在背上。')

    for storm in (False, True):
        c = start('stormy' if storm else 'rainy', '#243174' if storm else '#7DAEDB', '#E9F4FF')
        for x,y,r in [(284,87,53),(378,72,60),(467,79,44),(525,100,35)]:
            oval(x,y,r+25,r,ink if storm else '#5672AA')
        for i in range(14):
            for j in range(3):
                path(f'M{180+i*38} {46+(i*41)%63+j*78}l-22 39', white if storm else blue, 5)
        if storm:
            path('M384 77L288 203H369L311 300L476 156H397L463 77Z','#FFEB56')
            c.house(596,288,145,94,floors=1)
            end('暴风雨的', '乌云下闪电划破夜空，斜雨打向小屋。', '闪电一亮，看见大雨被风吹斜了。')
        else:
            oval(400,287,226,21,sea)
            path('M400 170V251a20 20 0 0 1 -40 0', ink, 10)
            c.umbrella(400,143,182)
            end('下雨的', '一把红伞挡住雨丝，地上积了一摊水。', '滴答滴答，下雨天撑起红伞。')

    c = start('hurricane', '#4885CE', '#BFEBFF')
    path('M44 180Q56 35 142 93L156 134Q256 155 182 223Q52 309 44 180', '#FFE498')
    path('M55 180Q66 48 133 101L147 142Q241 161 175 214Q64 289 55 180', grass)
    for x,y in [(91,153),(133,184),(101,199)]:
        oval(x,y,22,22,'#26966E')
    for a in (0,180):
        group(f'rotate({a} 432 160)')
        path('M183 239C295 -68 649 -17 526 211C427 342 276 188 432 143Q363 188 445 202C578 156 447 -51 183 239', white)
        close()
    oval(432,160,27,27,blue)
    end('飓风', '从空中看，海岸附近的云带围绕风眼旋转。', '海上巨大的云旋涡，中心有只风眼。')

    c = start('wind', '#77CEEA', mint)
    oval(400,265,351,42, '#ACDCA3')
    path('M121 115H450C548 115 501 10 444 59M214 154H612Q698 153 664 97M136 196H387Q464 204 422 249', blue, 12)
    c.leaves([(166,78,28),(340,142,-24),(569,216,21),(604,66,-37)], s=1.9)
    end('风', '几片树叶被风卷过空旷的田野。', '看不见风，却能看见被卷起的叶子。')

    c = start('desert', '#FFB478', cream)
    sun(501,94,61)
    path('M41 213Q225 13 446 169Q601 99 758 215Q432 369 41 213', '#FFDB70')
    path('M41 213Q165 102 331 123Q211 164 188 243Z', '#EF903C')
    path('M168 249Q544 113 758 215Q451 374 168 249', '#FFB339')
    for i in range(7):
        oval(307+i*38,272-i*11+i%2*13,13-i,6,wood)
    end('沙漠', '烈日下连绵的沙丘上留着一串脚印。', '走过一座沙丘，前面还是沙丘。')

    c = start('volcano', sky, cream)
    for x,y,r in [(400,105,38),(331,71,49),(413,59,45),(488,75,42)]:
        oval(x,y,r+18,r,'#606184')
    path('M124 294L339 128H462L685 294Z', '#714554')
    path('M124 294L339 128H403L302 294Z', '#AC5953')
    path('M257 191L339 128L295 77L385 123L408 56L425 121L508 89L462 128L583 218L463 168L478 204L412 158L359 262L370 166Z', red)
    path('M334 132L392 146L385 94L419 139L457 126L389 176Z', gold)
    end('火山', '火山口喷出灰云，火红的熔岩沿山坡流下。', '山顶开了口，喷出灰和滚烫的熔岩。')

    c = start('flood', '#91AFE0', mint)
    for x,y in [(227,232),(592,221),(391,221)]:
        c.house(x,y,150,130)
    path('M42 185q80 -51 157 0t153 0t151 0t137 0t118 0Q429 422 42 185', '#299ECF')
    path('M137 215q47 -30 95 0t95 0M381 268q53 -31 99 0M515 213q35 -20 85 0', white, 7)
    end('洪水', '洪水漫进村庄，淹没了房门。', '水涨到窗边，门都看不见了。')

    c = start('wave', sky, cream)
    oval(400,269,345,40,'#FFCF75')
    path('M56 259C295 218 275 -4 497 44Q593 62 581 177C492 56 361 220 700 259Q460 337 56 259', blue)
    path('M56 259C295 218 275 -4 497 44Q593 62 581 177Q513 -4 282 276Z', sea)
    for x,y,r in [(444,59,26),(492,70,36),(540,97,37),(568,142,29),(619,105,11),(588,51,14)]:
        oval(x,y,r,r,white)
    path('M278 230Q322 125 418 91M475 226Q555 265 674 260', white, 9)
    end('海浪', '蓝色大浪卷起白色浪花扑向沙滩。', '海水卷起来，哗地一声拍上岸。')

    c = start('cliff', sky, mint)
    water()
    path('M81 103L401 83L363 266L192 298Z', '#BA775A')
    path('M283 105L401 83L363 266L286 282Z', wood)
    path('M81 103Q243 57 401 83L391 109L114 131Z',grass)
    path('M339 268q59 -50 117 0t105 0', white, 11)
    c.bush(178,101,55)
    end('悬崖', '海浪冲向陡直的崖壁，崖顶长着青草。', '草地突然到头，往下看才是海。')

    c = start('iceberg', '#5AB4EE', mint)
    water(239,blue)
    path('M125 245L208 115L284 108L341 25L393 69L463 182L511 246Z', white)
    path('M125 245L284 108L237 209L341 25L326 245L393 69L463 182L511 246Z', '#90E7FF')
    path('M237 209L326 148L326 245H196Z', '#409FE4')
    boat(614,254,.5)
    end('冰山', '巨大的蓝白冰山漂浮在小帆船旁。', '海面漂着一座冰做的山。')

    c = start('sand', sky, cream)
    oval(400,259,321,50, '#FFCF74')
    for x,y in [(352,45),(232,114),(473,114)]:
        rect(x,y+29,94,229-y,6, '#DD873C')
        rect(x,y+29,66,229-y,4, '#FFB94D')
        for i in range(3):
            rect(x+33*i,y,28,52,5,'#FFB94D')
    rect(304,174,191,84,5,'#FFBF52')
    path('M364 258V232a35 35 0 0 1 70 0V258Z','#BA692F')
    for i in range(39):
        oval(180+i*12,264+i*11%33,4,3,'#D78227')
    end('沙子', '沙滩上一座用金黄沙粒堆成的小城堡。', '一把把沙子，能堆成小城堡。')

    c = start('mud', '#ADFAE2', cream)
    oval(400,265,263,43,wood)
    for x,y in [(312,42),(466,64)]:
        group(f'translate({x} {y})')
        path('M-49 0H58V211H-132Q-150 138 -49 131Z',gold)
        rect(-61,0,131,24,6,red)
        path('M-133 215V180Q-88 151 -58 183Q-9 220 18 160Q41 125 58 156V215Z', '#783D28')
        oval(12,112,17,22,wood)
        oval(-19,91,9,10,wood)
        close()
    end('泥', '两只黄色雨靴沾满了褐色的泥。', '踩进泥坑，黄靴子变成了花靴子。')

    for buds in (False,True):
        c = start('bud' if buds else 'branch', sky, cream)
        path('M62 290Q267 175 678 152L416 198Q221 229 62 310Z',wood)
        path('M272 225L189 114M555 172L632 98',wood,14)
        c.leaves([(189,114,-145),(632,99,14),(654,155,36)], cols=('#31A85B',), s=2)
        if buds:
            for x,y in [(242,179),(339,202),(431,188),(539,169),(629,109)]:
                group(f'translate({x} {y}) rotate({x%60-30})')
                path('M0 1Q-67 -43 0 -98Q76 -43 0 1', '#F53D79')
                path('M-24 -25Q-33 -58 0 -98Q12 -63 -24 -25', '#FFADCB')
                path('M0 1L-31 -31L0 -17L30 -31Z','#208852')
                close()
            end('花苞', '樱桃枝上长着一串还没打开的粉色花苞。', '花瓣还紧紧抱在一起。')
        else:
            c.bird(399,181,3)
            end('树枝', '小蓝鸟落在一根分叉的树枝上。', '树干伸出的手臂，正好让小鸟歇脚。')

    c = start('shadow', '#FFDC95', mint)
    sun(92,78,39)
    oval(409,261,355,47,grass)
    path('M210 244L546 235V278L210 258Z',ink)
    oval(557,258,148,37,ink)
    c.tree(214,254,199,79)
    end('影子', '大树在草地上向右投下长长的影子。', '太阳在左边，树影伸向右边。')

    c = start('tiny', cream, mint)
    c.window(174,35,453,239,curtains=False,shafts=False)
    c.bird(481,275,1.2,col=red)
    end('极小的', '一只小小的红鸟停在大窗台上。', '窗台这么长，小鸟只占一小点。')

    c = start('dawn', '#FF8A83', '#FFFAC1')
    oval(398,179,110,110,'#FFE493',.5)
    oval(398,200,91,91,'#FFF167')
    path('M52 212Q200 96 401 222Q593 137 748 212Q412 370 52 212', '#7967AB')
    path('M400 75V37M311 99L284 64M488 99L517 64',cream,9)
    end('黎明', '粉红色天空下，太阳刚从山间露出半个脸。', '天刚亮，太阳探出头来了。')

    c = start('dusk', '#504088', '#FFE2BB')
    oval(397,276,357,28,'#8379AF')
    c.house(514,270,216,112,floors=1)
    path('M232 276V106',ink,17)
    oval(232,96,81,80,'#FFBF65',.4)
    oval(232,96,39,39,'#FFF590')
    path('M178 81L232 39L287 81Z',ink)
    end('黄昏', '天空转暗，家门口的路灯刚亮起。', '天快黑了，路灯亮起来了。')

    c = start('sail', '#289DDD', mint)
    water(264)
    boat(400,278,1)
    end('船帆', '船桅旁一面大白帆被风鼓起。', '大白帆兜住风，带着小船向前走。')
