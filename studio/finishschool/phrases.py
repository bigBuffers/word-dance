"""Illustrated phrases. Use the same props to show changes of place, time or ownership."""
from common import end, rect, path, oval, close
from basic500.ideas import (
    scene, at, dot, stroke, arrow, tree, house, sun, moon, heads, check, cross, cat, pin,
    book, calendar, clock, flag, coin, shop, heart, bank, seat, bolt,
    N, R, G, Y, B, L, W, D, P, S, M, H, V, A, F,
)
from basic500.living import star, leaf, flower, drop
from basic500.places import walker, run, plane, car, bus, bag, block, boat, crown
from basic500.objects import screen
from school500.people import (face, bust, speech, page, plus, bed, medal, thought, SKIN)
from school500.actions import (shine, envelope, phone, alarm, key, ball, note, package, library)
from school500.qualities import (mark, cloud, test_sheet, dog, umbrella, bowl, open_book, pizza,
                                 globe, mountains, coat, sleep)
from school500.world import apple, flame, magnify

STEEL = '#7996B4'


def school(x, y, s=1):
    at(x, y, s)
    block(-146, -112, 292, 112, B, 7, 2)
    rect(-65, -149, 130, 149, 3, W)
    path('M-83 -139L0 -194 83 -139Z', R)
    clock(0, -109, .25, 8)
    rect(-26, -64, 52, 64, 3, N)
    close()


def stack(x, y, s=1, n=3):
    at(x, y, s)
    for i in range(n):
        book(-84 + (i % 2) * 12, -30 * (i + 1), 158, (B,R,G,P)[i % 4])
    close()


def door(x, y, s=1, col=D):
    at(x, y, s)
    rect(-87, -119, 174, 238, 7, N)
    rect(-76, -108, 152, 227, 4, col)
    rect(-56, -86, 112, 77, 5, S)
    dot(50, 40, 9, Y)
    close()


def pencil(x, y, s=1, a=36):
    at(x, y, s, a)
    rect(-13, -105, 26, 158, 5, Y)
    rect(-13, -117, 26, 30, 6, R)
    path('M-13 49H13L0 83Z', D)
    close()


def calendar_week(x, y, scale, row, color):
    calendar(x, y, scale, range(7*row, 7*row+7), color)


def tent(x, y, s=1):
    at(x, y, s)
    path('M-155 0L-34 -165H63L169 0Z',Y)
    path('M-155 0L-34 -165 66 0Z',R)
    path('M-88 0L-34 -108 12 0Z',N)
    close()


def tea(x, y, s=1):
    at(x, y, s)
    oval(0, 54, 105, 14, N)
    dot(75,-4,39,G)
    dot(75,-4,24,F)
    path('M-76 -45H76Q76 57 0 57Q-76 57 -76 -45Z',G)
    oval(0,-45,76,23,W)
    oval(0,-43,62,16,D)
    stroke('M-23 -84q-20 -18 0 -47M22 -84q-20 -18 0 -47',W,11)
    close()


def lantern(x,y,s=1):
    at(x,y,s)
    stroke('M0 -89V-53M0 41V98',D,7)
    oval(0,0,71,59,R)
    for dx in [-1,1]:
        stroke(f'M{dx*20} -51q{dx*44} 54 0 99',Y,5)
    for dy in [-60,47]:
        rect(-39,dy,78,14,5,Y)
    rect(-11,75,22,38,4,R)
    close()


def cake(x,y,s=1):
    at(x,y,s)
    oval(0,65,131,17,B)
    rect(-102,-36,204,96,13,'#D78646')
    rect(-102,3,204,18,2,F)
    oval(0,-36,102,31,W)
    for i in range(-2,3):
        dot(34*i,-38+3*abs(i),13,R)
    close()


def party(x,y,s=1):
    at(x,y,s)
    for i,c in enumerate([B,R,P]):
        dx=(i-1)*61
        k=abs(dx)*.48
        stroke(f'M{dx} {k-20}L0 112',N,4)
        oval(dx,k-55,42,54,c)
        oval(dx-16,k-79,8,12,W)
    close()


def mask(x,y,s=1,col=R):
    at(x,y,s)
    path('M-98 -89Q0 -154 98 -89L85 27Q0 183 -85 27Z',W)
    path('M-95 -94Q0 -144 95 -94L83 -39 25 -58 0 57 -25 -58 -83 -39Z',col)
    for d in (-1,1):
        path(f'M{d*74} -32L{d*18} -10Q{d*52} 31 {d*74} -32Z',N)
        dot(d*45,-11,7,W)
        stroke(f'M{d*76} 9L{d*34} 37',col,11)
    stroke('M-28 64Q0 49 28 64',N,10)
    close()


def pair(x,y,s=1):
    bust(x-s*65,y,s,B)
    bust(x+s*65,y,s,G,'bob')


def route(x,y,s=1):
    at(x,y,s)
    rect(-144,-101,288,202,12,W)
    stroke('M-82 72H-34V-29H43V25H101V-62',B,12)
    dot(-82,72,15,N)
    pin(101,-49,.5)
    close()


def first():
    scene('realise', V)
    shop(210,258,.94)
    cross(242,204,.92)
    bust(466,130,1.23,G,'crop','shock')
    mark(533,65,.89,False,R)
    clock(660,134,.7,10)
    end('意识到','关门的店铺旁，顾客瞪大眼睛看向晚钟。','看到店门关了，才意识到时间这么晚。')

    scene('next to', S)
    rect(101,35,598,114,20,N)
    for i in range(4):
        x=184+144*i
        rect(x-62,47,124,90,9,W)
        seat(x,281,1.01,B if i!=2 else Y)
    bust(328,124,.9,G)
    arrow(472,54,92,90)
    end('紧挨着','公交车里，箭头指向乘客右边紧邻的空座。','不隔一个座位，就坐在我旁边。')

    scene('the week after next', M)
    calendar_week(125,54,.92,2,G)
    for i in range(3):
        arrow(91,134+40*i,32,0,R if i==2 else STEEL)
    test_sheet(595,161,.96)
    end('下下周','日历从本周起往下数两行，整行标绿，旁边有试卷。','越过下周，再往下一行才考试。')

    scene('national day',H)
    flag(165,265,1.3)
    star(213,103,21,Y)
    calendar_week(347,57,.89,0,R)
    end('国庆节','红旗旁的日历上连续七天标成红色。','看到飘起的红旗，想起国庆长假。')

    scene('make money',M)
    stack(192,222,1.52)
    arrow(365,161,96)
    for i in range(4):
        coin(560+(i%2)*88,112+(i//2)*91,.65)
    end('赚钱','一摞书沿箭头换成四枚钱币。','卖出旧书，换回钱币。')

    scene('in fact',S)
    thought(212,142,.99)
    path('M140 160L198 111 258 160Z',L)
    arrow(325,169,93)
    path('M445 264L584 29 731 264Z',N)
    path('M522 135L584 29 656 144 594 104Z',W)
    end('实际上','想象中的小丘与眼前陡峭的高山并排出现。','以为是小坡，实际上是座大山。')

    scene('in other words',V)
    speech(204,130,1.47,W,1,False)
    clock(203,129,.41,9,20)
    stroke('M342 117H456M342 148H456',N,13)
    speech(585,130,1.47,W,-1,False)
    face(585,130,.84,'crop','sleep')
    end('换句话说','两个对话框中间画等号，一边是迟到的钟，一边是闭眼的人。','同一件事，换个说法再讲一遍。')

    scene('on business',S)
    bust(172,133,1.29,N,tie=True)
    bag(275,278,D,1.03)
    plane(423,95,.53,-16)
    block(533,143,152,138,B)
    end('出差','打领带的人提着公文包，飞机飞往一栋办公楼。','提着公文包飞去外地工作。')

    scene('so far',H)
    stroke('M111 238H688',N,7)
    for i in range(4):
        x=183+140*i
        open_book(x,145,.49,G if i<3 else STEEL)
        if i<3:check(x,236,.7)
    stroke('M532 58V287',R,9)
    end('到目前为止','红线前的三本书各有一个勾，线后的第四本还没有。','数到现在这条线，已经读完三本。')

    scene('as long as',M)
    house(173,258,1.09)
    clock(410,151,.91,3)
    arrow(541,146,157,0,G)
    end('想多久就多久','房子旁的时钟后，绿箭头向右延伸。','留在屋里，时间可以一直延长。')

    scene('make friends with', S)
    tent(402,263,1.11)
    bust(168,139,1.16,G,'braid','laugh')
    bust(623,139,1.16,B,'curl','laugh')
    heart(401,69,.58)
    end('与……交朋友','两位笑着的孩子站在帐篷两边，中间出现一颗心。','夏令营的一顶帐篷，让两个孩子成为朋友。')

    scene('far away', H)
    house(198,278,1.19)
    house(677,99,.5,B)
    for i in range(9):dot(330+33*i,221-i*13,7,D)
    end('很远','近处的大房子与远处的小房子之间有一长串脚印。','走了那么远，房子看起来都变小了。')

    scene('in the end', M)
    stroke('M86 224H189V87H393V237H489V155H565',D,17)
    pin(87,216,.85)
    block(561,71,139,172,B)
    bed(630,203,.39)
    check(538,78,.81)
    end('最后','弯弯绕绕的路线尽头是一栋带床铺标志的旅馆。','绕了好几个弯，最后找到了旅馆。')

    scene("lose one's life",V)
    house(209,222,1.07)
    for i in range(3):
        stroke(f'M81 {191+i*38}q46 -32 92 0t92 0t92 0t92 0t92 0t92 0t72 0',B,23)
    heart(536,102,.89,STEEL)
    stroke('M589 41L487 159',N,11)
    end('丧生','洪水漫过房屋，一颗灰色的心被斜线划过。','洪水中失去生命，心跳停止。')

    scene("lose one's way",M)
    for i in (132,255,537,659):tree(i,251+27*(i%2),1.19)
    walker(395,277,.82)
    mark(404,70,.87)
    end('迷路','树木围住小路，行人头顶冒出问号。','身边都是一样的树，找不到方向。')

    scene('once more',S)
    speech(213,179,1.31)
    speech(572,179,1.31)
    stroke('M213 107C231 12 543 12 572 105',R,12)
    path('M542 90L579 117 587 76Z',R)
    end('再一次','一条弧形箭头把相同的两个对话框连在一起。','同一句话，再说一遍。')

    scene('at least',H)
    open_book(210,152,1.23)
    clock(505,159,.96,12,30)
    arrow(637,161,85,0,G)
    end('至少','打开的书旁，分针指向半小时，绿色箭头继续向前。','到半小时才够，还可以读得更久。')

    scene("do one's best", M)
    test_sheet(304,161,1.1)
    pencil(431,164,1.16)
    for i in range(5):rect(521+i*38,225-i*37,28,43+37*i,5,G)
    star(684,53,29)
    end('尽全力','试卷旁的铅笔还在写，能量条一直升到最高。','把每一格力气都用上，认真答完。')

    scene('have no idea',V)
    bust(231,135,1.25,G,'crop','worried')
    thought(495,145,1.35)
    key(455,132,.75)
    mark(567,124,.96)
    end('完全不知道','皱眉的人想到一把钥匙，旁边是大问号。','钥匙在哪里？脑中只有问号。')

    scene('die of', H)
    sun(152,99,1.08)
    drop(302,140,40)
    cross(302,137,1.46)
    arrow(375,153,81)
    stroke('M526 254Q529 55 650 207',D,12)
    leaf(550,172,-52,.88,D)
    leaf(638,189,165,.74,D)
    stroke('M488 270H703',D,10)
    end('死于','烈日下水滴被划去，植株枯黄下垂。','没有水，植物因干渴而枯死。')


def curtain():
    rect(117,34,566,238,7,N)
    for x in [112,594]:
        rect(x,26,94,258,12,R)
        rect(x-4,154,102,24,6,Y)
    rect(112,24,576,38,8,R)
    rect(86,265,628,27,8,D)


def japan(x,y,s=1):
    at(x,y,s)
    rect(-110,-73,220,146,6,W)
    dot(0,0,46,R)
    close()


def dial(x,y,s=1):
    at(x,y,s)
    phone(0,0,1)
    dot(0,-7,46,G)
    stroke('M-20 -32Q-29 2 21 17M-25 -27L-11 -36M16 22L28 8',W,13)
    close()


def schooldays():
    scene('stay up',V)
    moon(133,91,1.04)
    clock(263,171,.74,12)
    open_book(496,198,1.19)
    pencil(637,143)
    end('熬夜','月亮已升高，钟指向十二点，作业还摊在桌上。','夜深了，笔还在动。')

    scene('cut down',M)
    tree(165,271,1.35)
    arrow(317,169,108)
    rect(500,205,33,61,4,D)
    at(547,230,1,78)
    tree(0,0,.95)
    close()
    stroke('M504 178L493 144M538 179L556 151',R,9)
    end('砍倒','原本站立的树倒向一边，只留下树桩。','看树干从直立变成横躺。')

    scene('go to college',S)
    walker(175,276,1.13)
    arrow(260,179,92)
    bank(531,267,.91)
    path('M391 61L517 19 648 61 517 102Z',N)
    stroke('M630 61V113',Y,10)
    end('上大学','学生走向有学士帽标志的大学大楼。','走进大学，期待戴上学士帽。')

    scene('of course',M)
    pencil(224,162,1.25)
    arrow(353,149,97)
    speech(576,146,1.36,W,-1,False)
    check(576,149,1.36)
    end('当然可以','铅笔指向一个带有绿色对勾的对话框。','借支笔吗？一口答应。')

    scene('care for',H)
    tea(303,196,1.28)
    speech(568,141,1.28,W,-1,False)
    mark(566,141,.96)
    end('想要','一杯冒热气的茶旁有个问号气泡。','递上一杯茶，问对方想不想喝。')

    scene('be late for',A)
    clock(172,146,.93,8,10)
    run(373,275,.99)
    school(592,263,.9)
    end('迟到','时钟已经过了八点，学生还在向学校奔跑。','上课时间到了，还没进校门。')

    scene('theatre',V)
    curtain()
    face(348,155,1.44,'curl','laugh')
    face(495,158,1.38,'bob','laugh')
    for i in range(8):dot(211+i*54,280,22,N)
    end('剧院','观众面对拉开的红幕，台上两位演员笑得正欢。','坐在观众席上，看台上演喜剧。')

    scene('japan',S)
    japan(224,145,1.21)
    path('M424 256L565 52 715 256Z',B)
    path('M498 149L565 52 632 144 590 133 564 158 543 127Z',W)
    stroke('M453 276H689',G,8)
    end('日本','白底红日旗旁是白色山顶的富士山。','红日旗和富士山让人想到日本。')

    scene("make up one's mind",H)
    pizza(182,158,1.24)
    bust(397,142,1.23,G,'crop','worried')
    mark(476,77,.81)
    bowl(614,234,.99)
    end('拿定主意','一个人夹在披萨和汤之间，皱眉思考。','两样都想吃，到底选哪样？')

    scene('make a decision',V)
    clock(178,158,1.02,4)
    stroke('M330 160H419L531 71H645M419 160L531 244H645',N,12)
    check(679,70,1.06)
    cross(679,243,.98)
    end('做决定','时钟旁两条分岔的路，一条打勾，一条打叉。','考虑一会儿，选定一条路。')

    scene('break into',V)
    car(274,257,1.33)
    stroke('M220 82l19 34 -22 17 42 19M239 116l24 -18',N,8)
    arrow(404,137,100,-13)
    bag(608,198,G,1.55)
    moon(705,64,.59)
    end('强行闯入','夜晚的车窗裂开，包被从车里拿了出来。','砸破车窗，闯进去偷走包。')

    scene('take action',M)
    flame(170,263,1.01)
    arrow(277,168,94)
    rect(536,119,102,156,25,R)
    stroke('M584 116V81H635M587 91Q489 42 479 117',N,18)
    rect(536,171,102,48,3,W)
    for i in range(4):drop(443+27*i,166+13*(i%2),13)
    end('采取行动','火苗刚燃起，灭火器已朝它喷出水滴。','趁小火还没变大，赶紧动手。')

    scene('be full of',S)
    rect(237,96,326,174,7,D)
    for i in range(2):stack(307+169*i,175,.96,4)
    rect(231,135,338,148,12,'#DC9049')
    rect(375,135,51,148,1,Y)
    end('装满','两摞旧书高出纸箱边缘，几乎盖不上。','箱子装得满满的，书都露出来了。')

    scene('a couple of',H)
    shop(210,235,.91)
    apple(482,172,1.38)
    apple(650,172,1.38)
    stroke('M398 240v27H732V240',G,8)
    end('两个，几个','商店旁边两个苹果被同一个括号圈在一起。','顺手买两个苹果，就这么几个。')

    scene('be covered with',S)
    mountains(397,279,1.36)
    path('M214 181L348 34 456 187 389 159 349 190 287 142Z',W)
    for i in range(8):dot(146+i*72,52+(i%3)*26,9,W)
    end('被……覆盖','白雪从山顶一直铺到山腰，空中还飘着雪。','山像盖上了白色的被子。')

    scene('a piece of',V)
    cake(249,157,1.28)
    arrow(425,172,87)
    rect(561,126,117,99,5,D)
    rect(561,168,117,19,1,F)
    path('M561 128L612 75 678 128Z',W)
    dot(611,93,18,R)
    end('一块','完整的圆蛋糕旁单独摆出一小块。','从整只蛋糕切下这一块。')

    scene('listen to',H)
    bus(222,240,.93)
    face(511,167,1.61,'bob','laugh')
    stroke('M420 169V145C420 23 604 23 604 145V169',N,18)
    for x in (420,605):rect(x-17,138,34,66,11,B)
    note(699,104,.84)
    end('听','公交车旁，戴耳机的人闭眼微笑，音符从耳边飘出。','坐车时把耳机戴好，听音乐。')

    scene('as soon as',M)
    house(217,262,1.38)
    arrow(370,159,88)
    dial(575,172,.97)
    shine(699,114,.9)
    end('一……就……','从家门到亮起的手机之间只有一个短箭头。','一到家，马上打电话。')

    scene('in hospital',S)
    rect(121,37,558,238,15,W)
    plus(227,125,1.34)
    bed(476,229,1.24)
    end('住院','医疗十字标志旁，病人正躺在病床上休息。','生病住进医院，在病床上休息。')

    scene('make a fire',V)
    tent(241,265,1.02)
    stroke('M467 269L647 216M468 218L650 268',D,28)
    flame(562,226,1.34)
    end('生火','帐篷前交叉的木柴上燃起橙黄色火苗。','架起木柴，点燃篝火。')


def routine():
    scene('go wrong',S)
    stroke('M110 248H281L440 103H660M281 248H638',W,61)
    arrow(336,203,122,-42)
    cross(624,103,1.39)
    clock(673,241,.47,9,15)
    end('出错，走错','岔路口的红箭头通往一个叉号，旁边的钟显示时间过去了。','拐错一条路，耽误了时间。')

    scene('have sports',M)
    calendar(88,69,.76,[2,9,16,23],G)
    run(476,274,1.06)
    ball(625,221,52)
    end('参加体育活动','日历的周三一列标绿，学生跑向足球。','每周三一起到操场踢球。')

    scene('big deal',H)
    at(211,168,1.04,-26)
    stroke('M-73 60L53 -37',STEEL,35)
    path('M30 -60L93 -87 64 -47 82 -28 119 -57 91 -2 56 1Z',STEEL)
    close()
    alarm(451,160,.94)
    cross(452,149,2.1,N)
    check(657,165,1.39)
    end('大事','扳手旁的警告标志被划掉，后面打了勾。','修得好，没什么大不了。')

    scene('deal with',S)
    for i in range(4):bowl(208,266-i*43,.84,True)
    arrow(352,169,106)
    rect(503,145,180,92,31,B)
    stroke('M638 143V73Q638 36 583 63V93',N,13)
    drop(584,120,15)
    for x in range(535,658,38):dot(x,159,19,W)
    end('处理','摞起来的碗旁有箭头指向水槽和洗碗泡沫。','吃完饭，把碗拿到水槽处理掉。')

    scene('in the past',H)
    rect(107,31,579,262,15,'#F1D1A5')
    arrow(302,76,144,180,D)
    walker(322,264,.88,col=D)
    school(524,253,.8)
    end('过去，以前','泛黄的画面里有人步行上学，箭头向左指。','时间往回拨，回到走路上学的日子。')

    scene('go to bed',V)
    clock(194,154,.91,9)
    star(361,87,25,Y)
    sleep(530,197,1.01)
    end('上床睡觉','月亮升起，时钟指向九点，床上躺着一个人。','晚上九点，钻进被窝。')

    scene('make the bed',M)
    for i in (0,1):
        x=109+i*372
        rect(x,54,200,212,18,W)
        rect(x+37,66,126,46,17,S)
        if i:
            rect(x+4,132,192,128,9,B)
            check(x+96,195,.87,W)
        else:
            path('M116 154L225 121 184 188 275 159 291 245 127 232Z', B)
    arrow(346,164,91)
    end('整理床铺','左边被子皱成一团，右边铺得平平整整。','把起皱的被子铺平，床就整齐了。')

    scene('fill in',S)
    rect(209,36,355,248,14,W)
    for y in (59,135,211):rect(235,y,291,51,6,S)
    stroke('M255 86q12 -28 23 -1t32 0t27 0t36 -4',N,8)
    pencil(422,86,.83,53)
    end('填写','表格的第一条空栏里已写入笔迹，下面两栏还空着。','用笔把空白的格子填上。')

    scene('get ready for',H)
    bag(178,240,B,1.63)
    stack(328,235,.78)
    check(282,66,1.06)
    bus(589,248,.96)
    end('为……做好准备','书和书包旁打了勾，黄色校车已经驶来。','校车快到了，先收拾好书包。')

    scene('lay the table',M)
    rect(88,39,624,248,21,D)
    for x in (251,550):
        dot(x,165,81,W)
        dot(x,165,57,F)
        stroke(f'M{x-112} 102v28h26V102m-13 28v102M{x+101} 96v136',Y,9)
    end('摆好餐具','木桌上两套盘子和刀叉已经摆放整齐。','晚饭前把盘子和刀叉摆到桌上。')

    scene('leave a message',H)
    door(244,162,1.07)
    page(474,171,.99,-8)
    pencil(583,140,1.09)
    end('留言','关着的门旁留下一张写满字的小纸条和一支笔。','人不在，写下想说的话。')

    scene('at present',V)
    stroke('M128 275H668',STEEL,11)
    dot(405,275,17,R)
    for i in (-1,1):bust(396+i*143,107,1.04,G,'elder')
    bust(403,131,.85,B)
    end('目前','时间线上的红点正对着和祖父母站在一起的孩子。','时间线上的这一点，就是现在。')

    scene('un',S)
    block(180,37,152,243,B,5,7)
    block(313,180,316,100,W,7,2)
    for i,col in enumerate((R,B,G,Y,P)):
        x=369+60*i
        stroke(f'M{x} 185V97',N,5)
        rect(x,100,44,37,1,col)
    end('联合国','高楼和低矮的会议厅外，五面彩旗并排飘扬。','各国旗帜聚在联合国大楼前。')

    scene('for example',H)
    rect(106,34,588,243,32,F)
    apple(283,183,1.34)
    for j in range(3):
        for i in range(3-j):dot(462+47*i+j*23,122+j*42,24,P)
    leaf(503,112,61,.66)
    arrow(285,47,43,90)
    end('例如','水果盘里有苹果和葡萄，箭头挑出苹果。','说到水果，举个例子就是苹果。')

    scene('above all',M)
    test_sheet(219,172,.94)
    for i,col in enumerate((N,STEEL,STEEL)):
        rect(412,65+i*78,249-i*44,26,12,col)
    star(359,77,36,Y)
    end('最重要的是','试卷旁的清单中，最上面一项有一颗金星。','把最重要的事放在最上面。')

    scene('huge amounts of',V)
    for i in range(3):stack(176+i*137,267,.74,5+i*2)
    clock(622,157,.96,9)
    end('大量的','一摞比一摞高的作业本旁放着一只大钟。','这么多作业，得花大量时间。')

    scene('in charge of',S)
    bust(397,105,.93,N,'bob',tie=True)
    arrow(544,72,66,180)
    for i in range(6):heads(158+i*96,277,.78,B)
    end('负责管理','一位老师站在一排学生前方，箭头指着老师。','看谁在前面带领全班。')

    scene('worry about',H)
    face(227,165,1.76,'bob','worried')
    thought(484,136,1.37)
    test_sheet(479,121,.68,1)
    end('为……担心','皱眉的人头顶浮着一张打了叉的试卷。','还没考试，脑子里已经担心做错。')

    scene('in trouble',A)
    clock(183,161,.95,9,20)
    bust(397,128,1.17,B,'crop','worried')
    alarm(603,163,1.08)
    end('有麻烦','迟到的学生愁眉不展，旁边有红色警告标志。','又迟到了，这下麻烦了。')

    scene('in the middle of',M)
    oval(401,169,292,123,L)
    oval(401,169,226,94,F)
    oval(401,169,205,77,L)
    tree(400,201,1.03)
    end('在……中间','一棵树正好长在公园环形小路的中心。','从四面往里看，树就在正中间。')


def cinema(x,y,s=1):
    at(x,y,s)
    rect(-143,-91,286,182,9,N)
    rect(-127,-61,254,122,4,B)
    path('M-22 -41L46 0 -22 41Z',W)
    for sign in (-1,1):
        for i in range(8):rect(-130+34*i,sign*76-7,19,14,3,F)
    close()


def shopping(x,y,s=1):
    at(x,y,s)
    stroke('M-124 -81H-89L-57 51H94',N,13)
    path('M-80 -56H129L98 22H-60Z',B)
    for i in (-1,1):dot(17+i*62,78,19,N)
    close()


def living():
    scene('dream of',S)
    bust(206,149,1.17,G,'curl','sleep')
    thought(480,127,1.36)
    at(481,120,.42)
    rect(-243,-110,484,209,57,S)
    plane(0,0,.9)
    close()
    end('梦想','闭上眼睛的孩子头顶，想象泡泡里飞着一架飞机。','闭上眼，就想象自己在驾驶飞机。')

    scene('in front of',S)
    school(394,230,1.03)
    tree(378,286,1.32)
    end('在……前面','大树挡住了后方校门的一部分。','先看见树，再看见树后面的学校。')

    scene('be born',A)
    for x in [150,635]:house(x,258,.8)
    path('M281 115Q400 3 519 115Q462 433 281 115Z',W)
    face(401,122,1.03,'baby')
    path('M303 150L455 246Q396 298 360 258Z',S)
    star(530,66,33,Y)
    end('出生','两座小房子之间，刚出生的宝宝裹在白色襁褓里。','小镇迎来一个新生命。')

    scene("in one's opinion",V)
    bust(205,156,1.12,P,'bob','laugh')
    speech(479,128,1.67,W,1,False)
    cinema(451,131,.51)
    heart(559,128,.39)
    end('在某人看来','笑着的人在对话框里给影片画了一颗心。','我给电影一颗心，这是我的看法。')

    scene('ai',S)
    screen(385,150,358,228,F)
    for i in range(3):
        for j in range(2):
            stroke(f'M281 {86+i*60}L383 {115+j*61} 480 145',STEEL,5)
    for i in range(3):dot(281,86+i*60,17,B)
    for i in range(2):dot(383,115+i*61,21,G)
    dot(480,145,26,R)
    open_book(591,219,.92)
    end('人工智能','屏幕上三排相连的节点把多个输入汇集到一个输出，旁边摊着课本。','课堂上用连线图看人工智能怎样处理信息。')

    scene('by plane', S)
    cloud(193,193,.91)
    cloud(622,217,.67)
    plane(396,151,.98,-11)
    end('乘飞机','一架客机斜向上穿过云层。','飞到云层上方去旅行。')

    scene('refer to',M)
    bust(205,135,1.23,B,'bob','talk')
    speech(499,138,1.71,W,1,False)
    japan(497,135,.77)
    end('提到','说话者的对话框中有一面日本国旗。','聊天时，说起了去日本的那趟旅行。')

    scene('go to sleep',V)
    clock(167,166,.84,10)
    face(390,166,1.18)
    arrow(478,154,63)
    face(634,165,1.22,'crop','sleep')
    moon(701,57,.5)
    end('入睡','钟指十点，同一个人从睁眼变成闭眼熟睡。','从清醒到睡着，眼睛合上了。')

    scene('at weekends', M)
    calendar(78,69,.78,[5,6,12,13,19,20,26,27],G)
    for x in (462,659):heads(x,253,1.39,B)
    ball(555,228,48)
    end('在周末','日历每周最后两天标绿，两个孩子在踢球。','每周最后两天，约朋友踢球。')

    scene('on average',V)
    for i,h in enumerate([117,175,142,149,120,167]):
        rect(96+64*i,254-h,39,h,6,B)
    stroke('M78 109H476',R,10)
    sleep(614,180,.78)
    end('平均','代表睡眠时间的柱子高低不同，红线横穿它们的平均高度。','把几晚睡的时间摊平，看红线。')

    scene('make a living',H)
    rect(112,55,207,184,10,W)
    sun(176,105,.51)
    mountains(212,227,.51)
    pencil(332,158,.9)
    arrow(393,150,87)
    coin(569,141,.94)
    house(666,267,.67)
    end('谋生','一幅画换来钱币，钱币后面是一座小房子。','靠卖画挣钱，维持日常生活。')

    scene('be responsible for',S)
    rect(109,44,275,141,9,G)
    bust(249,158,1.05,P)
    arrow(253,59,32,90,W)
    stroke('M455 238L571 46',D,18)
    path('M453 195L507 226 472 286 367 253Z',Y)
    for i in range(4):dot(540+i*29,258+11*(i%2),8,D)
    end('负责','箭头指着黑板前的一名学生，旁边有扫帚和灰尘。','今天教室的清扫交给我。')

    scene('be afraid of',A)
    bust(208,127,1.32,B,'bob','shock')
    drop(288,125,18)
    arrow(315,221,53,180)
    dog(562,264,1.11)
    end('害怕','孩子瞪大眼睛，看到狗便向后退，额边有汗珠。','看到狗就冒汗，想往后躲。')

    scene('make a mistake',H)
    test_sheet(309,163,1.07,2)
    magnify(527,134,1.04)
    cross(525,135,1.25)
    end('犯错','练习纸上最后一项打了红叉，放大镜把它放大。','前面都对，这一项做错了。')

    scene('by bus',M)
    bus(237,233,1.15)
    arrow(439,172,74)
    school(633,245,.76)
    end('乘公交车','黄色公共汽车朝学校的方向行驶。','上学的交通工具是公交车。')

    scene('united nations',S)
    globe(400,161,1.23)
    for i,col in enumerate([B,G,Y,R]):
        x=86+90*i if i<2 else 595+(i-2)*90
        stroke(f'M{x} 235V81',N,6)
        rect(x,83,73,49,4,col)
        heads(x+28,251,.77,N)
    end('联合国','地球两边，不同旗帜下的代表站在一起。','世界各国的代表聚到一起。')

    scene('traditional chinese medicine',H)
    tea(497,195,1.23)
    for angle in (-49,7,56):leaf(221,202,angle,1.43,G)
    for i in range(5):oval(161+i*34,240-8*(i%2),23,12,D)
    end('中医，中药','绿叶和几片褐色草药摆在一杯热茶旁。','认出草药和煎好的药茶。')

    scene('depend on',M)
    bust(215,109,1.27,G,'bob')
    bust(579,109,1.27,B)
    stroke('M264 188L376 235M517 188L417 235',SKIN,21)
    bust(394,192,.85,R)
    heart(395,75,.62)
    end('依靠','小孩站在父母中间，两侧都有大人伸出的手。','小手需要大手的支持。')

    scene('be familiar with',S)
    route(291,157,1.21)
    walker(555,273,.92)
    check(675,87,1.16)
    end('熟悉','地图上路线清楚，行人旁是一个绿色对勾。','这条路怎么走，早已心里有数。')

    scene('get familiar with',M)
    route(173,167,.83)
    mark(172,154,.79)
    arrow(312,162,119)
    clock(370,88,.41,4)
    route(597,168,.91)
    check(610,169,.79)
    end('逐渐熟悉','两张相同的地图，从问号经过一段时间变成对勾。','从不认识路，到慢慢熟悉它。')


def social():
    scene('search for',H)
    magnify(363,141,1.18)
    key(361,139,.77,Y)
    for x in [141,634]:mark(x,151,.78,True,STEEL)
    end('寻找','两侧是问号，中间放大镜对准钥匙。','放大每个角落，找那把钥匙。')

    scene('be connected with',M)
    screen(216,140,246,173,W)
    rect(76,222,280,19,8,STEEL)
    stroke('M354 235C405 284 432 133 503 173',N,11)
    rect(523,43,138,173,5,W)
    rect(472,110,222,110,12,STEEL)
    rect(510,166,154,21,8,N)
    page(585,229,.63)
    end('与……连接','笔记本电脑通过一条黑线连着正在出纸的打印机。','沿着线看看两端连接了什么。')

    scene('belong to',V)
    bag(212,239,G,1.74)
    arrow(347,157,116)
    bust(596,120,1.31,P,'braid')
    end('属于','手提包的箭头指向一位扎辫子的女孩。','包的主人是姐姐。')

    scene('jump to a conclusion',S)
    for i in range(4):
        page(125+i*131,188,.72)
    check(661,191,1.53)
    stroke('M139 108Q391 -43 641 96',R,12)
    path('M593 94L659 104 633 52Z',R)
    cross(396,55,.93,N)
    end('草率下结论','红箭头越过几页材料直接指向结论，途中有叉号。','别跳过中间的证据，急着下结论。')

    scene('be used to',H)
    for i in range(3):
        x=172+i*225
        sun(x,76,.76)
        clock(x,197,.68,6)
    check(694,240,1.04)
    end('习惯于','三个早晨的闹钟都指向六点，最后有个勾。','每天都早起，慢慢成了习惯。')

    scene('rely on',V)
    path('M109 254L277 202 410 250 704 216V279H109Z',S)
    rect(128,158,529,29,7,D)
    for x in (205,568):rect(x,182,37,99,4,N)
    walker(361,156,.62)
    arrow(485,254,64,-29)
    end('依靠，信赖','人走在桥面上，箭头指向稳稳托着桥面的桥墩。','有了可靠的支撑，才敢走过去。')

    scene('complain about',A)
    bust(209,140,1.13,B,'crop','sad')
    speech(431,96,1.25,W,1,False)
    stroke('M369 91l22 -26 18 52 25 -46 20 43 27 -26',R,10)
    bowl(585,261,1.14)
    end('抱怨','皱眉的人面对饭菜，嘴边的气泡里是红色乱线。','对着饭菜说出一串不满。')

    scene('make fun of',V)
    bust(209,147,1.08,R,'curl','laugh')
    speech(404,100,1.12)
    cross(399,99,1.33)
    bust(594,137,1.18,B,'bob','sad')
    end('取笑','一人笑着说话，另一人很难过，对话框上有红叉。','拿别人的口音开玩笑，会让人难过。')

    scene('be surprised at',H)
    bust(188,137,1.19,G,'crop','shock')
    mark(256,83,.98,False,R)
    cake(497,157,1.69)
    end('对……感到惊讶','一个人瞪大眼睛，面前的蛋糕比自己还宽。','这么大的蛋糕，惊得张大了嘴。')

    scene('be careful with',S)
    bowl(295,252,1.23)
    for x in (240,297,354):stroke(f'M{x} 112q-21 -28 0 -68',W,12)
    alarm(598,148,1.02)
    end('小心对待','冒着三股热气的汤碗旁有红色警示标志。','看到热气，小心端这碗汤。')

    scene('get tired of',M)
    for i in range(3):bowl(148+138*i,224,.56)
    bust(620,136,1.18,B,'crop','hurt')
    end('厌倦','三碗一模一样的汤旁，有人皱眉闭眼。','又是同一种饭菜，已经吃腻了。')

    scene('be proud of',S)
    bust(256,120,1.31,P,'bob','laugh')
    bust(533,167,.97,G)
    medal(534,242,.47)
    heart(390,94,.65)
    end('为……自豪','小男孩戴着奖牌，姐姐看着他开心地笑。','弟弟得了奖，姐姐也挺起胸膛。')

    scene('plenty of',V)
    clock(163,161,.92,7)
    stroke('M304 165H516',G,14)
    for i in range(6):dot(322+i*36,165,9,W)
    bus(643,218,.73)
    end('充足的','钟和公交车之间有一条很长的时间线。','车还远，时间绰绰有余。')

    scene('in addition',H)
    bag(217,234,B,1.77)
    plus(391,154,.91)
    page(553,166,1.19)
    pencil(666,142,.91,19)
    end('此外，另外','购物袋后面是一个加号，再后面是纸和笔。','已经买了一袋，另外还要加上纸笔。')

    scene('compete with',S)
    for i in range(2):
        y=121+i*127
        x=287+i*144
        stroke(f'M112 {y+20}H682',B,22)
        face(x,y-19,.74,'bob' if i else 'crop')
        stroke(f'M{x-110} {y}L{x-70} {y-58} {x-27} {y}',SKIN,19)
    stroke('M666 36V287',R,11)
    end('与……比赛','两位游泳者在平行的泳道里争先游向红色终点线。','两人比一比，谁先游到终点。')

    for w,n in [('twenty-one',21),('twenty-three',23)]:
        scene(w,H if n==21 else M)
        for i in range(n):
            x=120+(i%10)*61
            y=63+(i//10)*86
            if n==21:
                rect(x-10,y-11,20,38,3,B if i<20 else R)
                flame(x,y-14,.21)
            else:
                heads(x,y+29,.65,G if i<20 else R)
        if n==21:cake(505,245,.62)
        else:school(555,282,.43)
        if n==21:end('二十一','两排各十根蓝蜡烛，下面还有一根红蜡烛和生日蛋糕。','十加十，再加一根生日蜡烛。')
        else:end('二十三','两排各十名学生，另有三名红衣学生。','十人一排，两排还多三人。')

    scene('in brief',M)
    page(202,161,1.33)
    arrow(339,160,107)
    rect(491,121,213,81,12,W)
    stroke('M521 160H662',N,13)
    end('简而言之','一页文字沿箭头缩成一张只有一行的小纸条。','把整页内容压缩成一句话。')

    scene('be supposed to',H)
    library(266,260,1.13)
    speech(555,141,1.27)
    cross(559,147,1.73)
    end('应该','图书馆书架旁的对话框上打了一个叉。','来到图书馆，应该保持安静。')

    scene('do some shopping',M)
    school(187,206,.81)
    arrow(327,158,86)
    shopping(571,164,1.08)
    apple(577,92,.69)
    end('买些东西','从学校通向购物车的箭头旁，有一只红苹果。','放学后，顺便买点东西。')


def pastry(x,y,s=1):
    at(x,y,s)
    for i in range(12):
        at(0,0,1,30*i)
        dot(0,-60,25,D)
        close()
    dot(0,0,77,D)
    dot(0,0,70,Y)
    dot(0,0,60,'#D97827')
    flower(0,0,.63,Y)
    close()


def swim(x,y,s=1):
    at(x,y,s)
    face(0,0,.98,'bob','laugh')
    stroke('M-147 27L-103 -50 -44 8',SKIN,26)
    for i in range(2):
        stroke(f'M-180 {38+42*i}q34 -25 64 0t64 0t64 0t64 0t64 0t64 0',B,18)
    close()


def stars(x,y,s=1):
    at(x,y,s)
    for j in range(5):
        a=72*j
        at(0,0,1,a)
        path('M-21 -16L0 -76 21 -16Z',Y)
        close()
    dot(0,0,31,Y)
    close()


def celebrate():
    scene('go shopping',H)
    calendar(92,69,.76,[5,12,19,26],R)
    arrow(414,161,52)
    shop(601,239,.77)
    bag(509,271,G,.99)
    end('去购物','日历每周六都涂成红色，箭头指向商店和购物袋。','周六到了，拿着袋子去商店。')

    scene('play a trick on',V)
    face(181,173,1.39,'curl','laugh')
    package(400,220,.84)
    stroke('M402 157L383 138 427 122 387 102 415 75',G,9)
    cat(415,65,.78)
    face(614,170,1.48,'bob','shock')
    end('捉弄','玩具猫突然从盒子里弹出，一个人吓一跳，另一个人笑起来。','礼物盒里藏了个小把戏。')

    scene('fall asleep',V)
    open_book(198,151,.94)
    arrow(348,161,57)
    sleep(568,194,1.03)
    end('睡着','打开的书旁边，床上的人已经闭上了眼睛。','书还没合上，人就睡着了。')

    scene('be pleased with',M)
    bust(247,123,1.37,G,'elder','laugh')
    test_sheet(506,158,1.04)
    star(638,77,41)
    end('对……满意','老师笑着给全对的作业加了一颗星。','看到作业都做对了，老师很高兴。')

    scene('spring festival',H)
    lantern(145,119,.99)
    lantern(647,119,.99)
    for x in (326,465):bust(x,121,1.07,B,'elder','laugh')
    rect(359,173,77,107,6,R)
    dot(397,211,20,Y)
    end('春节','红灯笼下，笑眯眯的长辈拿出一个红包。','春节去拜年，灯笼和红包都是红的。')

    scene('spring festival couplets',H)
    door(400,176,.98)
    rect(302,26,196,38,1,R)
    for x in [255,545]:
        rect(x-26,68,52,218,3,R)
        for j in range(5):
            y=92+38*j
            stroke(f'M{x-11} {y}h22m-10 -11v22m-10 -2l18 -14',Y,4)
    end('春联','门的左右各贴着一条长长的红纸，门楣上还有横批。','一左一右成对贴，横批放在上面。')

    scene('beijing opera',V)
    curtain()
    mask(393,166,.85,R)
    end('京剧','红幕拉开，舞台中央出现一张红白相间的京剧脸谱。','大幕一开，红脸谱登台。')

    scene('peking opera',H)
    mask(269,171,1.04,N)
    mask(526,171,1.04,R)
    end('京剧','黑白脸谱与红白脸谱并排亮相。','同一出京剧，两种鲜明的脸谱。')

    scene('calm down', M)
    face(212,158,1.64,'crop','hurt')
    bolt(101,108,.67,R)
    arrow(346,157,104,0,G)
    face(578,154,1.64)
    end('冷静下来','同一个人从皱眉紧闭眼睛变成放松微笑。','停一停，绷紧的脸慢慢放松。')

    scene('keep a diary',V)
    moon(151,106,.89)
    open_book(397,168,1.36)
    pencil(575,124,1.04)
    heart(331,195,.37)
    end('记日记','月亮升起，打开的本子上有笔迹和一颗心。','每晚把今天的心情写进本子里。')

    scene('mobile phone',S)
    phone(327,168,1.06)
    dot(327,149,45,R)
    stroke('M313 133a24 24 0 1 0 28 0M327 119V147',W,7)
    test_sheet(546,161,.88)
    end('手机','一部带红色电源键的触屏手机放在试卷旁。','考试前，按下手机的关机键。')

    scene('mid-autumn festival',V)
    rect(115,23,569,267,35,N)
    dot(316,153,99,Y)
    for x,y in [(189,68),(504,84),(627,130)]:star(x,y,18,W)
    pastry(518,203,.88)
    end('中秋节','深蓝夜空里一轮圆月，下方摆着圆月饼。','月亮圆，月饼也圆。')

    scene('be satisfied with',M)
    test_sheet(271,159,1.06)
    bust(521,130,1.25,P,'bob','laugh')
    check(642,124,1.09)
    end('对……感到满意','考卷上全是对勾，学生露出满意的笑容。','分数达到自己的期待，笑了。')

    scene('go on a picnic',M)
    sun(150,96,.91)
    tree(621,255,1.33)
    path('M166 274L238 145H491L592 274Z',R)
    for i in range(3):stroke(f'M{240+i*121} 268L{281+i*79} 150',W,12)
    stroke('M210 213H545',W,13)
    apple(305,173,.82)
    basket(414,182,.76)
    end('去野餐','树下铺好红白格布，上面有苹果和篮子，太阳高照。','好天气，带上餐篮去树下吃。')

    scene('be fond of',A)
    bust(232,130,1.26,G,'bob','laugh')
    heart(392,120,.69)
    path('M479 123H619L549 287Z',D)
    for x,y,col in [(519,110,W),(580,110,'#FA7894'),(553,66,Y)]:dot(x,y,45,col)
    end('喜欢','笑着的孩子和三球冰淇淋之间有一颗红心。','看到冰淇淋就心动。')

    scene('lose temper',A)
    bust(300,145,1.16,R,'crop','hurt')
    for x in (164,415):bolt(x,127,.69,R)
    bust(571,183,.87,B,'crop','sad')
    end('发脾气','哥哥一脸怒气，身边迸出两道闪电，弟弟难过地低着嘴角。','火气一冒出来，就容易伤到身边的人。')

    scene('be keen on',S)
    swim(356,157,1.25)
    heart(622,93,.87)
    end('热爱，热衷于','女孩笑着在水中划臂，旁边是一颗大红心。','一到水里就开心，真热爱游泳。')

    scene('enjoy oneself',V)
    party(189,158,1.02)
    bust(411,133,1.34,G,'bob','laugh')
    note(618,152,1.12)
    star(576,231,32)
    end('玩得开心','气球和音符之间，参加派对的人笑得眯起眼。','跟着音乐尽情玩。')

    scene('beijing roast duck',H)
    oval(396,226,255,64,B)
    oval(396,216,237,57,W)
    oval(389,170,141,78,'#AB512C')
    stroke('M493 174Q618 195 565 80',D,41)
    oval(564,72,43,26,D)
    path('M598 70L662 85 598 91Z',Y)
    dot(568,67,5,N)
    stroke('M346 156L222 105',F,26)
    oval(324,151,79,38,'#D57436')
    for x in (358,408,458):stroke(f'M{x} 118l-12 17',Y,6)
    end('北京烤鸭','白瓷盘上摆着一只外皮棕红发亮的烤鸭。','记住盘中油亮的鸭皮和长长的鸭颈。')

    scene('surf the internet',S)
    screen(377,150,405,228,F)
    globe(366,148,.89)
    path('M453 157L585 219 519 231 493 282Z',N)
    end('上网浏览','电脑里显示地球，鼠标指针移向它。','点开网页，在网上四处浏览。')

    scene('lantern festival',V)
    lantern(175,132,1.08)
    lantern(631,132,1.08)
    bowl(399,258,1.25)
    for i in range(5):dot(327+36*i,149-18*(i%2),24,W)
    end('元宵节','两盏红灯笼下放着一碗白白圆圆的汤圆。','灯笼亮，汤圆香，元宵节到了。')

    scene('go sailing',S)
    sun(172,99,1.12)
    for i in range(3):stroke(f'M99 {216+i*27}q44 -24 88 0t88 0t88 0t88 0t88 0t88 0t88 0',B,14)
    boat(449,212,1.18,True)
    end('去航行，玩帆船','阳光下白帆鼓起，小船驶过蓝色波浪。','把帆升起来，乘风出发。')

    scene('antarctica',S)
    path('M63 278L189 152 291 201 444 66 684 278Z',W)
    for x,s in [(307,1.07),(493,.86)]:
        at(x,242,s)
        oval(0,-66,58,103,N)
        oval(0,-43,43,68,W)
        for dx in (-1,1):
            dot(dx*16,-118,8,W)
            oval(dx*26,28,26,10,Y)
        path('M-22 -95H22L0 -78Z',Y)
        close()
    end('南极洲','两只黑白企鹅站在冰雪覆盖的大陆上。','想到南极洲，先想起冰上的企鹅。')

    scene('briton',H)
    rect(127,71,243,155,2,N)
    stroke('M127 71L370 226M127 226L370 71',W,32)
    stroke('M127 71L370 226M127 226L370 71',R,11)
    for col,width in [(W,45),(R,25)]:stroke('M250 71V226M127 149H370',col,width)
    bust(556,119,1.39,B,'curl','laugh')
    medal(554,220,.59)
    end('英国人','英国国旗旁站着胸前挂奖牌的获胜者。','看获奖者身旁的旗帜，认出他来自英国。')

    scene('per cent',M)
    for i in range(100):
        rect(157+23*(i%10),47+23*(i//10),18,18,4,B if i%10<5 else W)
    dot(510,102,31,N)
    dot(647,223,31,N)
    stroke('M506 243L649 69',N,17)
    end('百分之','一百个小格中正好一半涂蓝，旁边是百分号。','一百份里涂了五十份，就是百分之五十。')

    scene('go sightseeing',H)
    rect(154,93,313,138,3,R)
    for i in range(3):rect(181+96*i,153,62,78,31,N)
    path('M107 98Q182 109 212 48H395Q446 109 514 98Z',Y)
    rect(447,145,209,123,21,N)
    rect(481,122,56,36,9,N)
    dot(552,206,47,W)
    dot(552,206,33,B)
    end('去观光','一架相机对着有金色屋顶和红墙的古建筑。','游览名胜，举起相机拍一张。')

    scene('a.m.',S)
    sun(241,129,1.38)
    stroke('M90 202H391',G,23)
    clock(553,161,1.12,8)
    end('上午','太阳刚升出地平线，钟面显示八点。','太阳升起后的早上八点。')

    scene('pla',M)
    for i in range(3):bust(231+i*163,138,1.13,G)
    for x in (231,394,557):
        rect(x-61,56,122,59,11,G)
        rect(x-66,96,132,22,8,N)
        stars(x,80,.25)
    end('中国人民解放军','三位穿绿色军装、戴星徽军帽的军人整齐列队。','看统一的军装和帽徽，联想到军队。')

    scene('mooncake',H)
    oval(398,189,253,88,W)
    pastry(357,151,1.53)
    pastry(529,197,.91)
    end('月饼','白盘子里是两块圆形点心，边缘呈波浪形，饼面有花纹。','看一圈花边和印花，想起月饼。')

    scene('qipao',V)
    path('M349 37H451V64L521 91 496 144 465 128 483 288H317L335 128 304 144 279 91 349 64Z',R)
    stroke('M349 64Q447 69 447 126V270',Y,7)
    for i in range(3):stroke(f'M433 {113+26*i}h30',Y,8)
    flower(360,213,.43,W)
    end('旗袍','红色长裙上有立领、斜襟和几排金色盘扣。','顺着立领往下看，记住侧边盘扣。')

    scene('cpc',H)
    rect(264,42,300,193,4,R)
    stroke('M261 41V284',D,13)
    path('M407 62Q551 154 441 209Q397 230 329 151Q495 241 407 62Z',Y)
    stroke('M344 99L448 197M320 124L374 70',Y,19)
    end('中国共产党','红旗上有金色的镰刀和锤头图案。','三个首字母对应中国共产党的英文全称。')

    scene('tcm',M)
    for x in [138,232,326]:
        rect(x,48,88,206,6,D)
        for i in range(3):
            rect(x+9,55+66*i,70,59,6,'#C8824F')
            dot(x+46,84+i*66,9,Y)
    tea(560,210,1.16)
    leaf(650,149,62,.73)
    end('中医，中药','中药柜的小抽屉旁放着草叶和药茶。','一格格的药柜，让人想到中医药。')


def basket(x,y,s=1):
    at(x,y,s)
    stroke('M-70 -33Q0 -174 70 -33',D,11)
    path('M-103 -42H103L69 52H-69Z',Y)
    stroke('M-91 -12H91M-82 20H82',D,7)
    close()


def rain(x,y,s=1):
    at(x,y,s)
    cloud(0,0,.93,STEEL)
    for j in range(5):
        for i in range(2):stroke(f'M{-81+j*43} {57+i*34}l-10 18',B,7)
    close()


def cookie(x,y,s=1):
    at(x,y,s)
    dot(0,0,75,D)
    dot(0,0,66,'#EBAC5C')
    for x1,y1 in [(-24,-43),(34,-19),(-8,2),(-41,24),(16,41)]:dot(x1,y1,11,D)
    close()


def teacher(x,y,s=1,hair='crop'):
    at(x,y,s)
    rect(-135,-83,270,163,13,G)
    stroke('M-114 -48H-16M-114 -14H-49M-114 20H-30',W,8)
    bust(51,7,1.24,N,hair)
    stroke('M-21 105L-67 -7',D,9)
    close()


def guitar(x,y,s=1):
    at(x,y,s,-28)
    oval(-64,0,63,73,D)
    oval(5,0,51,54,D)
    rect(24,-15,163,30,3,N)
    dot(-12,0,25,N)
    rect(161,-23,61,46,9,D)
    for k in (-1,0,1):stroke(f'M-81 {k*7}H195',Y,2)
    close()


def self_taught(female):
    bust(349,129,1.34,P if female else B,'bob' if female else 'crop')
    guitar(377,197,.84)
    note(627,93,.83)
    stroke('M253 231C77 206 149 52 253 117',R,13)
    path('M210 118L267 124 246 73Z',R)


def question_house(x,y,s=1):
    at(x,y,s)
    house(0,0,1.61)
    mark(0,-113,.98)
    close()


def knocks(x,y,s=1):
    at(x,y,s)
    for i in (0,1,2):
        stroke(f'M{16*i} {-23-10*i}q23 {23+i*10} 0 {46+i*20}',R,8)
    close()


def connect():
    scene('as',S)
    walker(241,266,1.01)
    note(339,90,.84)
    note(412,145,.51,G)
    school(561,255,.9)
    end('一边……一边……','走向学校的女孩身旁飘着音符。','走路的同时，也在唱歌。')

    scene('if',S)
    rain(201,119,1.24)
    arrow(346,157,86)
    house(581,264,1.29)
    face(582,196,.45)
    end('如果','一朵正在下雨的云，通过箭头连着有人在屋内的房子。','先看条件，如果下雨，就待在家。')

    scene('into',M)
    cat(204,126,1.29)
    stroke('M309 97Q468 17 525 193',R,13)
    path('M491 166L530 215 550 151Z',R)
    path('M396 211L453 164H681L623 211Z',D)
    rect(397,211,226,78,3,'#D78B42')
    cat(550,204,.79)
    rect(397,224,226,39,1,'#D78B42')
    end('进入……里面','一只猫沿着弧形箭头从箱外跳进箱子。','看箭头从外面落到里面。')

    scene('than',H)
    walker(274,268,.73,col=B)
    walker(511,268,1.18,col=G)
    stroke('M202 273H613M342 114H409M443 30H607',N,7)
    arrow(406,35,76,90,R,True)
    end('比','兄弟俩站在同一条线上，箭头标出身高差。','脚站齐，看哥哥比我高多少。')

    scene('something',V)
    bust(195,137,1.22,G,'crop','talk')
    speech(403,120,1.26,W,1,False)
    dot(402,117,23,R)
    bust(600,136,1.19,B,'bob')
    end('某件事','两人之间只有一个对话框，里面是一个实心圆点。','有一件事想告诉你，内容还没说。')

    scene('another',H)
    cookie(195,159,1.14)
    plus(371,155,.94)
    cookie(563,159,1.14)
    arrow(674,66,57,127)
    end('再一个','第一块饼干右边是加号和箭头标出的第二块。','已经有一块，再来一块。')

    scene('own',M)
    rect(184,40,432,233,16,F)
    bed(317,226,.78)
    bust(507,137,1.01,P,'braid')
    key(569,208,.62,D)
    end('自己的','卧室内只有一个孩子，手边放着房间钥匙。','这个房间归我，钥匙也在我手里。')

    scene('while',S)
    face(263,131,1.29,'bob','talk')
    bowl(399,270,.91)
    speech(542,105,1.26)
    cross(540,105,1.64)
    end('在……的时候','吃饭的人面前有碗，旁边是打叉的说话气泡。','在吃饭的时候，不要开口说话。')

    scene('same',M)
    rect(129,38,537,210,17,W)
    rect(193,58,412,93,8,G)
    pair(389,167,1.06)
    end('同一个','两名学生站在同一块黑板下，一间教室把他们围住。','你和我，共用同一间教室。')

    scene('against',S)
    for i in range(3):
        heads(112+i*62,235,.92,R)
        heads(563+i*62,235,.92,B)
    ball(397,187,58)
    arrow(169,86,131,0,R)
    arrow(626,86,131,180,B)
    end('与……对阵','红蓝两队站在足球两边，箭头相向。','各站一边，今天两队交锋。')

    scene('such',H)
    sun(170,124,1.24)
    face(404,162,2.06,'curl','laugh')
    for i in range(3):mark(565+i*61,156,1+i*.16,False,R)
    end('如此，这么','太阳旁是一张大笑脸，三个感叹号越来越大。','这一天竟然这么开心！')

    scene('few',V)
    for i in range(8):heads(130+i*76,201,.97,G if i in (2,4) else STEEL)
    for x in (282,434):heart(x,77,.37)
    end('很少，几乎没有','一排人中只有两人标着红心，其余是灰色。','见过很多人，能算朋友的却很少。')

    scene('each',S)
    for i,col in enumerate((B,R,G)):
        x=200+200*i
        heads(x,142,1.15,col)
        open_book(x,228,.64,col)
    end('每一个','三名学生各自面前都有一本与衣服同色的书。','逐个看，每人各一本。')

    scene('during',V)
    cinema(276,128,1.03)
    face(549,174,1.53,'crop','sleep')
    stroke('M138 273H668',N,8)
    dot(488,273,18,R)
    end('在……期间','电影画面旁有人闭眼睡着，红点落在播放进度条中段。','电影还在放，人已经睡着了。')

    scene('without',H)
    for x in [145,239]:dot(x,154,49,N);dot(x,154,35,S)
    stroke('M186 145H197',N,13)
    stroke('M136 48L269 248',R,14)
    for i in (-1,0,1):
        oval(553+i*37,156+i*13,104,79,STEEL,.42)
    end('没有，缺少','眼镜被红线划掉，旁边的轮廓重叠成一团。','没戴眼镜，眼前就模糊了。')

    scene('though',S)
    rain(185,107,.97)
    door(393,155,.98)
    walker(553,274,.78)
    arrow(636,171,76)
    end('虽然，尽管','门外正在下雨，行人仍沿箭头走出去。','虽然外面在下雨，还是出了门。')

    scene('both',M)
    teacher(226,134,1)
    teacher(564,134,1,'bob')
    for x in (226,564):check(x,83,.66,W)
    end('两者都','两位老师各站在一块黑板前，两块黑板都打了勾。','爸爸是，妈妈也是，两个人都是。')

    scene('since',H)
    calendar(107,81,.58,[0],R)
    house(563,202,1.09)
    dot(203,266,17,R)
    arrow(207,266,475,0,G)
    end('自从，从……起','日历下的红点是起点，箭头一直延伸到现在的家。','从搬进来的那天开始，一直住到现在。')

    scene('until',M)
    seat(182,265,1.26)
    bust(181,116,1.02,B)
    clock(385,144,.73,5)
    walker(607,260,1)
    arrow(553,209,69,180)
    stroke('M478 62V276',R,9)
    end('直到……为止','一人在椅子上等着，另一人正朝标线走回来。','等到他回来，等待才结束。')

    scene('among',H)
    for i in range(5):
        x=144+130*i
        seat(x,266,.91,STEEL)
        bust(x,127,.95,R if i==2 else B,'bob' if i==2 else 'crop')
    arrow(404,18,40,90)
    end('在……之中','五人并排坐着，箭头指向大家中间的红衣女孩。','看看她的两边，都是朋友。')


def relationships():
    scene('nothing',S)
    rect(136,31,209,260,17,N)
    rect(150,46,180,228,10,W)
    for i in (114,191):rect(150,i,180,11,1,STEEL)
    arrow(377,157,82)
    pizza(588,156,1.43)
    end('什么也没有','冰箱的每一层都空着，箭头转向一块披萨。','冰箱里什么都没了，只能点餐。')

    scene('whether',V)
    party(171,167,.95)
    stroke('M305 150H419L520 68H626M419 150L520 244H626',N,12)
    mark(397,76,.82)
    check(661,69,.96)
    cross(661,243,.94)
    end('是否','气球旁的问号后有两条路，分别通向勾和叉。','要不要来派对？两个答案都有可能。')

    scene('anything',H)
    tea(199,194,.92)
    rect(344,95,97,143,12,B)
    rect(357,122,71,101,4,S)
    path('M484 93H580L566 236H496Z',W)
    path('M494 132H570L560 227H503Z',Y)
    stroke('M539 188V73H578',G,8)
    mark(681,152,1.18)
    end('任何东西','三种不同饮料排在一起，末尾是个问号。','想喝点什么？选哪种都可以。')

    scene('within',M)
    rect(91,33,618,254,84,G)
    rect(102,44,596,232,78,F)
    house(211,228,.91)
    walker(398,248,.84)
    school(561,230,.77)
    end('在……范围内','住宅、行人和学校都在同一个绿色边框内。','走路就能到，学校在步行范围内。')

    scene('himself',S)
    self_taught(False)
    end('他自己','男孩独自拿着吉他，一支弯箭头指回他自己。','没有老师，他自己教自己。')

    scene('although',S)
    rain(195,108,1.08)
    run(405,271,1.02)
    ball(533,242,45)
    tree(661,270,1.12)
    end('虽然，尽管','雨滴还在落，孩子却在树旁追着足球跑。','虽然在下雨，还是在外面玩。')

    scene('toward',M)
    dog(212,244,.91,True)
    arrow(367,142,128)
    walker(602,262,1.08)
    end('朝，向','一只狗腾空跑动，箭头从狗指向站着的人。','顺着箭头，小狗朝我跑来。')

    scene('everything',H)
    bag(586,257,B,2.19)
    coat(171,101,.51)
    open_book(168,235,.55)
    phone(307,155,.72)
    arrow(393,156,78)
    check(580,183,.88,W)
    end('所有东西','衣服、书和手机旁，箭头指向带对勾的行李包。','一件也没落下，全部装包。')

    scene('including',V)
    rect(104,59,586,218,36,W)
    pair(289,142,1.08)
    bust(543,136,1.14,P,'elder')
    arrow(656,128,54,180)
    end('包括','同一框里站着年轻人和奶奶，箭头特意指向奶奶。','算上这一位，奶奶也在里面。')

    scene('someone',H)
    door(453,161,1.04)
    knocks(314,153,1.14)
    heads(231,229,1.28,N)
    mark(228,147,.52,True,W)
    end('有人','门外有一个带问号的人影，门边有敲门动静。','有人来了，还不知道是谁。')

    scene('themselves',M)
    for i,col in enumerate((B,R)):
        x=224+i*335
        face(x,93,1.09,'bob' if i else 'crop')
        coat(x,218,.68,col)
        stroke(f'M{x+99} 235q96 -41 11 -116',G,11)
        path(f'M{x+91} 109l11 42 31 -28Z',G)
    end('他们自己','两个孩子各穿一件外套，身边的弯箭头各自指回自己。','两个人都独立穿好自己的衣服。')

    scene('everyone',M)
    for i in range(5):
        x=147+i*126
        heads(x,243,1.39,B)
        check(x,66,.96)
    end('每个人，大家','五个人排成一行，每个人头顶都有绿色对勾。','点名时人人都答到了。')

    scene('itself',S)
    cat(371,161,1.84)
    oval(384,211,15,28,'#FC738E')
    oval(419,249,33,26,Y)
    stroke('M499 247C655 227 631 70 494 101',R,13)
    path('M521 123L472 107 509 69Z',R)
    end('它自己','小猫伸舌头舔自己的前爪，弯箭头也指回小猫。','这个动作落在它自己身上。')

    scene('anyone',S)
    question_house(415,286,.99)
    for x in (179,651):mark(x,134,.86)
    end('任何人，有人','屋子中央和两旁都出现了问号。','朝屋里问，有没有人在家？')

    scene('myself',H)
    bust(249,126,1.29,G,'crop')
    chef(246,66)
    cake(534,178,1.19)
    arrow(419,91,61,180)
    end('我自己','一位戴厨师帽的人独自站在蛋糕旁，箭头指向他。','这只蛋糕是我一个人做的。')

    scene('per',M)
    for i in range(3):
        x=188+208*i
        heads(x,145,1.17,G)
        rect(x-81,169,162,86,14,W)
        coin(x,211,.52)
    end('每，每一','三个观众下方各有一张带钱币标志的票。','一人一张票，按人头算。')

    scene('upon',V)
    open_book(204,189,.97)
    bank(505,253,.82)
    crown(502,94,.85)
    end('从前（once upon a time）','打开的故事书旁，有戴着金色王冠的宫殿。','翻开童话书，从“很久很久以前”讲起。')

    scene('whatever',H)
    rect(92,45,609,212,14,W)
    pizza(200,153,.92)
    apple(399,173,1.26)
    bowl(580,218,.81)
    for x in (200,399,580):check(x,263,.82)
    end('无论什么','菜单上的披萨、苹果和汤下面都打了绿色对勾。','想点什么都行，随你选。')

    scene('herself',V)
    self_taught(True)
    end('她自己','短发女孩拿着吉他，红箭头绕回来指着她。','她自己就是自己的吉他老师。')

    scene('everybody',S)
    teacher(404,95,.79,'bob')
    for i in range(6):
        x=152+98*i
        heads(x,290,.76,B)
        heart(x,199,.32)
    end('每个人，大家','面向老师的一排学生，每个人头顶都有一颗爱心。','看看每一个学生，大家都喜欢老师。')


def chef(x,y):
    rect(x-51,y-28,102,66,7,W)
    for dx in (-39,0,39):dot(x+dx,y-17,27,W)


def pepper(x,y):
    at(x,y,.93)
    path('M-79 -55Q-55 -94 -22 -44Q9 46 79 48Q-46 104 -79 -55Z',R)
    stroke('M-52 -56L-71 -93',G,14)
    close()


def possess():
    scene('outside',M)
    house(203,252,1.24)
    stroke('M337 89V270',N,8)
    run(466,260,.89)
    tree(641,254,1.17)
    flower(581,269,.39)
    end('在外面','房子在一边，孩子在另一边的花草和树木间跑动。','走出屋子，外面是花园。')

    scene('yourself',H)
    for i in range(3):apple(257+i*65,140,.73)
    basket(321,232,1.13)
    apple(585,135,1.04)
    arrow(428,144,74)
    stroke('M522 220Q586 257 649 212L713 213',SKIN,34)
    end('你自己（请自便）','一只手从果篮旁接过一个苹果。','不用等人来分，自己拿个水果吧。')

    scene('throughout',V)
    path('M97 76L229 34 319 98 436 46 690 89 653 242 497 279 325 239 188 273Z',G)
    for x,y in [(189,137),(302,180),(414,139),(515,192),(607,143)]:lantern(x,y,.54)
    end('遍及，到处','一片绿色区域从东到西、从南到北都挂着红灯笼。','无论走到哪里，都能看见节日的灯笼。')

    scene('somebody',M)
    door(353,160,1.06)
    knocks(516,153,.94)
    mark(630,164,1.24)
    end('有人，某个人','门后传来敲击声，一个大问号悬在门边。','听见有人敲门，身份还是问号。')

    scene('whom',S)
    envelope(208,151,.97)
    arrow(362,155,63)
    mark(479,157,.87)
    for i,col in enumerate((B,G,R)):heads(605,91+96*i,.78,col)
    end('谁（作宾语）','一封信沿箭头送出，三位可能的收件人前有个问号。','寄给谁？问的是收件人。')

    scene('nor',H)
    for i in range(2):
        x=154+332*i
        bust(x,117,1.14,P if i else B,'bob' if i else 'crop','sad')
        pepper(x+128,177)
        cross(x+125,167,1.45,N)
    end('也不','兄妹二人的辣椒上都打了叉。','我不喜欢辣椒，她也不喜欢。')

    scene('nobody',V)
    knocks(156,144)
    door(312,160,.99)
    rect(467,43,186,227,17,F)
    heads(561,228,1.35,STEEL)
    cross(560,161,2.21)
    end('没有人','门边有敲门声，门内的人影被红叉划掉。','敲了门，却没有人来应门。')

    scene('unless',M)
    rain(232,106,1.09)
    cross(232,138,2.06)
    arrow(369,158,75)
    tree(607,239,1.19)
    walker(507,257,.74)
    end('除非，如果不','雨云被大叉划去，右边的行人走进公园。','只要不下雨，就去公园。')

    scene('worth',H)
    rect(199,24,88,272,18,D)
    clock(243,163,.82,4,25)
    stroke('M380 135H471M380 177H471',N,13)
    for i in range(6):coin(555+86*(i%2),72+87*(i//2),.58)
    end('价值，值……钱','一只旧手表和六枚钱币用等号连起来。','手表能换回一堆钱，说明它很值钱。')

    scene('anybody',V)
    question_house(304,277,.91)
    speech(583,124,1.31,W,1,False)
    mark(581,123,1.06)
    end('有人，任何人','房屋旁有一个带大问号的喊话气泡。','现在有人在家吗？喊一声问问。')

    scene('ourselves',M)
    for x in (202,345):
        bust(x,131,1.07,G if x==202 else B)
        chef(x,76)
    cake(559,185,1.06)
    stroke('M144 262V277H406V262',N,8)
    end('我们自己','两位戴厨师帽的人被一个括号连起来，旁边摆着蛋糕。','这个蛋糕是我们两个人亲手做的。')

    scene('except',H)
    rect(104,49,404,226,20,W)
    for i in range(4):
        heads(166+i*92,225,1.03,G)
        check(166+i*92,88,.67)
    heads(631,221,1.02,B)
    cross(629,88,.88)
    end('除了……之外','四名到场者在框内，只有一名被标叉的人在外面。','只把汤姆排除在外，其他人都来了。')

    scene('towards',S)
    walker(184,261,1.11)
    arrow(309,158,103)
    school(584,254,1.05)
    end('朝着，向着','女孩和校门之间有一支向右的箭头。','她正往校门的方向走。')

    scene('plenty',M)
    clock(191,156,.89,5)
    for i in range(5):rect(325+i*34,114,25,92,7,G)
    cinema(621,163,.76)
    end('充足，大量','时钟和电影画面之间，五格绿色时间条都是满的。','电影还早，时间还很充足。')

    scene('addition',S)
    for x in [147,323,514,641]:apple(x,170,.9)
    plus(237,161,.79)
    stroke('M404 138H456M404 179H456',N,10)
    end('加法','一个苹果加一个苹果，等于并排的两个苹果。','把两边的苹果合在一起数。')

    scene('mine',H)
    seat(245,266,1.47,G)
    bust(516,126,1.31,B)
    arrow(401,175,64,180)
    seat(655,260,.83,STEEL)
    end('我的（东西）','一个人指向绿色椅子，旁边还有一把灰色空椅。','这把椅子归我，那边还有空位。')

    scene('yours',M)
    bust(159,135,1.11,B)
    umbrella(397,147,.92)
    mark(397,53,.61)
    arrow(528,178,60)
    bust(664,135,1.11,G,'bob')
    end('你的（东西）','伞放在两个人中间，问号下的箭头指向对方。','这把伞是你的吗？')

    scene('hers',S)
    bust(196,131,1.08,N)
    cross(267,149,.93)
    bag(395,241,B,1.82)
    arrow(497,159,56)
    bust(637,130,1.16,P,'bob')
    end('她的（东西）','蓝色手提包一边是叉号，另一边的箭头指向女孩。','这个蓝包归她。')

    scene('ours',H)
    pair(209,120,1.08)
    stroke('M84 265H334',G,11)
    arrow(389,164,64,180)
    car(586,237,1.06,R)
    end('我们的（东西）','红车旁的箭头指向站在一起的两个人。','两个人一起说，这辆车是我们的。')

    scene('till',V)
    moon(113,74,.76)
    shop(275,247,.87)
    arrow(423,159,74)
    clock(614,160,.91,9)
    stroke('M722 48V269',R,10)
    end('直到','月亮升起后商店仍在营业，箭头指向九点钟。','一直开着门，到晚上九点才结束。')

    scene('theirs',M)
    house(206,202,.79,B)
    house(531,230,1.31,R)
    pair(211,235,.53)
    for i in range(3):heads(474+i*64,279,.65,G)
    arrow(714,130,71,180)
    end('他们的（东西）','两户人家各有一幢房，箭头指向他们那幢大房子。','我们的小，他们的大。')


def draw():
    first()
    schooldays()
    routine()
    living()
    social()
    celebrate()
    connect()
    relationships()
    possess()
