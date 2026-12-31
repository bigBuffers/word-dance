"""School verbs and phrases illustrated through their example sentences."""
from common import end, oval, rect, path, close
from basic500.ideas import (
    N, R, G, Y, B, L, W, D, P, S, M, H, V, A, F,
    at, dot, stroke, scene, arrow, heads, tree, house, sun, moon, heart,
    check, cross, cat, clock, calendar, flag, burst, coin, bolt, book, table,
    shop, seat, bank, cash,
)
from basic500.living import head, toast, egg, flower, star, leaf, bird, pup, drop
from basic500.objects import photo, bow
from basic500.places import (
    walker, run, car, bag, plane, gold_cup, bus, block, boat,
)
from school500 import actions as a, people as p, qualities as q, world as w
from school500.actions import SK, T, PINK, STEEL, ICE, shine, page, envelope, phone, bubble, talk
from school500.people import face, bust, magnifier, thought
from school500.qualities import mark, open_book, test_sheet


def school(x,y,s=1):
    at(x,y,s)
    block(-147,-105,294,105,B,6,2)
    house(0,0,1.1)
    clock(0,-119,.19,8)
    close()


def bike(x,y,s=1,col=R):
    at(x,y,s)
    for dx in (-105,105):
        dot(dx,0,66,N)
        dot(dx,0,55,ICE)
        for angle in range(0,180,45):
            at(dx,0,1,angle)
            stroke('M-53 0H53',STEEL,3)
            close()
    stroke('M-105 0L-53 -89H63L-6 0H-105M-6 0L-70 -120M105 0L49 -123H91',col,12)
    stroke('M-96 -121H-45M73 -123H99M-6 0L9 26H22',N,12)
    dot(-6,0,14,N)
    close()


def eye(x,y,s=1,dx=14,dy=0):
    at(x,y,s)
    outline='M-95 0Q0 -102 95 0Q0 102 -95 0Z'
    stroke(outline,N,14)
    path(outline,W)
    dot(dx,dy,37,B)
    dot(dx,dy,25,N)
    dot(dx+9,dy-9,8,W)
    close()


def glass(x,y,s=1):
    at(x,y,s)
    path('M-75 -103H75L57 103H-57Z',N)
    path('M-65 -94H65L48 93H-48Z',W)
    path('M-57 -40Q-20 -56 0 -40T57 -40L44 88H-44Z',B)
    stroke('M-36 -24L-30 40',ICE,8)
    close()


def stars():
    for x,y,r in [(170,95,26),(316,54,20),(463,73,36),(591,45,21),(662,139,28)]:
        star(x,y,r,Y)


def first():
    scene('get on',M)
    clock(136,93,.53,7)
    walker(231,282,.88,'M-44 -70L-14 -108H75','M-36 0L-5 -58 50 -64 63 -19',G)
    bus(533,287,1.27)
    rect(366,112,73,157,8,N)
    stroke('M373 243H431M372 263H432',W,8)
    arrow(289,192,93,-24)
    end('上车','七点钟，乘客抬起一条腿，正要迈进公交车的车门。','抬脚踏上台阶，人就上车了。')

    scene('fact',V)
    oval(393,165,231,98,N)
    oval(393,165,224,91,V)
    sun(390,165,1.28)
    w.earth(592,118,.62)
    arrow(426,258,84,-8,B)
    check(691,214,1.12)
    end('事实','太阳居中，地球沿椭圆轨道公转，旁边打着绿勾。','地球绕太阳公转，这是能验证的事实。')

    scene('be made of',H)
    for j in range(3):
        y=68+j*78
        rect(80,y,227,58,9,T)
        for i in (0,1):
            stroke(f'M95 {y+17+i*22}q41 -15 100 0t91 0',D,6)
        oval(143,y+27,16,9,D)
    arrow(333,168,79)
    table(439,109,290,165)
    stroke('M454 127q55 -19 127 0t123 0',T,6)
    end('由……制成','带木纹的板材连到一张同样带木纹的桌子。','看成品还能认出材料，桌子是木头做的。')

    scene('london')
    for i in range(8):
        x=100+i*52
        rect(x,160,44,125,3,D)
        path(f'M{x} 160l22 -47 22 47Z',N)
        rect(x+12,181,20,65,10,Y)
    rect(478,108,101,177,3,T)
    path('M461 110H595L529 25Z',N)
    clock(528,155,.39,10,10)
    for x in (489,518,547):
        rect(x,210,18,63,8,Y)
    for y in (239,277):
        bus(292,y,.93,R)
    end('伦敦','尖顶大钟楼和议会建筑前驶过红色双层巴士。','大本钟旁坐红色双层巴士，来到伦敦。')

    scene('get up',H)
    sun(113,91,.8)
    rect(94,213,300,47,8,N)
    rect(112,192,110,24,8,W)
    rect(223,169,182,73,9,B)
    for x in (94,385):
        rect(x,174,18,111,4,N)
    walker(515,278,1.12,'M-73 -163L-15 -108H16L74 -169',col=G)
    clock(674,153,.65,6)
    end('起床','太阳升起，六点的钟旁有人离开床伸懒腰。','从被窝里站起来，伸个懒腰。')

    scene('from time to time',V)
    calendar(74,74,.83,[2,13,23],P)
    bust(503,130,1.31,R,'elder')
    bust(632,180,.89,G,'braid')
    heart(627,71,.45)
    end('偶尔','月历上零散标了三天，奶奶和孙女靠在一起。','不是每天都去，只隔些日子看一次奶奶。')

    c=scene('and so on',M)
    c.pencil((92,252),(162,59),w=34,reg=True)
    rect(217,66,144,198,11,B)
    rect(247,105,95,49,5,W)
    for j in range(6):
        stroke(f'M208 {87+j*30}h26',N,8)
    rect(397,46,71,226,4,Y)
    for j in range(11):
        stroke(f'M397 {58+j*20}h{35 if j%5==0 else 18}',N,5)
    for x in (534,602,670):
        dot(x,199,17,P)
    end('等等','铅笔、笔记本、直尺排开，后面还有三个圆点。','文具列到尺子，后面还有一串。')

    scene('result')
    test_sheet(255,161,1.04,2,-8)
    arrow(386,160,74)
    rect(479,68,173,188,14,N)
    check(561,127,1.16,L)
    check(561,199,1.16,L)
    cross(677,168,1.14)
    end('结果','试卷批完了，两个对勾和一个错号被单独展示出来。','考试结束，数数答对多少就是看结果。')

    scene('reason',H)
    bus(221,239,.91)
    dot(298,229,34,N)
    oval(298,258,46,6,N)
    bolt(297,236,.25)
    shine(294,183,.72)
    arrow(393,157,70)
    run(532,282,.85)
    clock(639,110,.64,8,15)
    end('原因','公交车轮胎瘪了，右边学生急着赶路，时钟已过八点。','追问为什么迟到，找到爆胎这个原因。')

    scene('take out',V)
    bag(401,282,P,1.66)
    rect(317,152,168,120,11,P)
    rect(323,149,158,54,13,N)
    book(313,85,182,R,-7)
    arrow(557,227,123,-90)
    end('拿出','紫色书包打开，红书顺着箭头从包里升起。','从里面拿到外面，就是拿出来。')

    scene('moment',M)
    a.palm(233,157,.95,-9)
    clock(505,161,1.08,12,1)
    path('M505 161V84L544 94Z',Y)
    stroke('M505 161L544 94',R,7)
    end('片刻','竖起的手掌请人稍等，表盘上只涂亮了一小段。','指针只走一小段，等一会儿就好。')

    scene('just now',H)
    a.library(209,273,1.03)
    walker(299,278,.75,col=G)
    clock(461,155,.68,10,1)
    arrow(513,269,104,180)
    eye(656,148,.88,-19)
    end('刚才','视线从时钟回到图书馆，书架旁站着一个人。','时间往回拨一点，刚才还见过他。')

    scene('would like',A)
    bust(202,142,1.2,B,'curl','talk')
    bubble(392,106,1.28)
    glass(389,105,.58)
    glass(622,161,.95)
    a.prop(616,230,.72,True)
    end('想要','顾客说话的气泡里画着清水，右边有人托来一杯。','点单时说出心里想要的那杯水。')

    scene('sense',M)
    pup(226,149,1.19,'')
    for j in range(3):
        stroke(f'M378 {133+j*34}q36 -38 80 0t77 -6',G,9)
    oval(636,166,86,56,G)
    a.bone(637,165,.69)
    end('感觉能力','小狗的大鼻子对着骨头飘来的三缕气味。','鼻子隔老远就闻到了，嗅觉真灵。')

    scene('would like to',V)
    walker(270,282,1.13,'M-53 -80L-18 -111H18L67 -153V-207')
    thought(522,134,1.39)
    mark(512,115,1.03)
    end('想要做','学生举起手，头顶的想法里有个大问号。','先有想提问的念头，再举手准备问。')

    scene('death',S)
    w.skyline(220,247,.56)
    w.skyline(594,247,.52)
    rect(72,249,654,43,7,STEEL)
    for x in (189,402,612):
        stroke(f'M{x} 271h53',W,6)
    oval(405,253,108,15,F)
    stroke('M399 249L405 152 392 52M405 171L326 112 323 72M405 135L469 86V48M328 112L293 113M467 87L504 78',D,19)
    leaf(472,224,135,.44,Y)
    end('死亡','街边老树只剩光秃秃的枝干，脚下只剩最后一片枯叶。','曾经繁茂的老树再也不发芽了。')

    scene('experience',M)
    for x in (323,447):
        stroke(f'M{x} 209v69h22',D,22)
    stroke('M296 180Q246 147 221 239',N,24)
    oval(382,196,107,52,T)
    stroke('M450 180L494 88',T,58)
    path('M476 94L477 42 509 74Z',T)
    oval(523,99,58,35,T)
    dot(514,91,6,N)
    dot(562,109,5,N)
    rect(314,147,130,63,15,R)
    walker(377,195,.81,'M-58 -149L-21 -108H15L109 -86','M-3 -50L51 -24 35 31',B)
    star(618,168,29)
    end('体验','孩子坐上有红马鞍的棕马，兴奋地挥起一只手。','第一次骑上马背，那份感觉就是亲身体验。')

    scene('effect',V)
    q.sleep(222,181,.93)
    clock(138,79,.45,3)
    arrow(381,167,72)
    a.angry(598,154,.87)
    end('影响','凌晨三点还在床上，箭头指向一张皱眉的脸。','夜里没睡够，第二天的坏心情就是影响。')

    scene('on the way to')
    path('M75 287L586 157H708L322 287Z',STEEL)
    school(603,168,.74)
    walker(221,260,.78,col=G)
    bag(177,218,B,.57)
    walker(358,229,.97)
    talk(455,85,.63)
    end('在去……的路上','斜路通向校园，背书包的孩子半路遇到了老师。','人还在路上，学校已经看得见。')

    scene('look at',H)
    eye(204,180,1.23,29)
    arrow(357,172,111,-17)
    tree(598,286,.96)
    bird(588,87,R,Y,.59)
    end('看向','眼睛沿箭头望向树上的红色小鸟。','视线对准哪儿，就是在看哪儿。')

    scene('look for',M)
    seat(186,270,1.04,B)
    seat(621,270,1.04,G)
    a.key(385,202,.52,T)
    magnifier(382,195,.88)
    mark(397,74,.95)
    end('寻找','放大镜在两把椅子之间搜寻，地上有一把小钥匙。','出门前弯下腰，到处找钥匙。')

    scene('look like',A)
    bust(245,127,1.4,B,'crop','laugh',tie=True)
    bust(564,168,.98,G,'crop','laugh')
    stroke('M363 149H448M363 182H448',P,13)
    end('长得像','父子俩发型相同，笑起来眼睛都弯成一条线。','看两张笑脸，简直像从一个模子刻出来。')

    scene('look up',N)
    stars()
    eye(352,232,.94,0,-17)
    eye(533,232,.94,0,-17)
    arrow(223,263,112,-90,Y)
    end('抬头看','两只眼睛的瞳孔向上，头顶是明亮的星星。','把目光往上移，看见满天星星。')

    scene('difference',V)
    for x in (233,563):
        phone(x,162,1.03)
        for dx in (-29,0,29):
            dot(x+dx,96,11,B)
        for dx in (-29,0,29):
            dot(x+dx,131,11,P)
    dot(564,131,13,R)
    p.ring(564,131,22,R)
    arrow(409,134,104)
    end('区别','并排的两部手机中，右侧屏幕只有一个小圆点变了。','同样的布局，圈出的不同之处就是区别。')

    scene('take a look')
    bike(476,212,1.03)
    eye(179,105,.91,24)
    arrow(227,157,76,24)
    shine(548,87,.71)
    end('看一看','一只眼睛扫向闪亮的新自行车。','朋友推来新车，转头瞧一眼。')


def door(x,y,s=1):
    at(x,y,s)
    rect(-89,-226,178,226,8,D)
    rect(-72,-209,144,209,3,N)
    path('M-71 -208L20 -192V-19L-71 0Z',Y)
    dot(1,-104,7,T)
    close()


def balloon(x,y,s=1,col=R):
    at(x,y,s)
    stroke('M0 60Q26 94 0 153',N,5)
    oval(0,0,62,77,col)
    oval(-26,-33,11,20,W)
    path('M0 63L-13 90H13Z',col)
    close()


def second():
    scene('society')
    w.skyline(399,216,.84)
    stroke('M166 154L398 80 628 154M282 154L395 72 517 154',P,7)
    for i,col in enumerate((G,N,P,G,N)):
        bust(166+116*i,201, .78,col,('elder','crop','bob','braid','curl')[i])
    phone(400,86,.43)
    heart(400,83,.23)
    end('社会','手机把城市中不同年龄、不同身份的人连接起来。','住在一座城，彼此联系，大家组成社会。')

    scene('new york')
    w.skyline(510,275,.92)
    rect(488,55,48,167,3,N)
    stroke('M512 103V24',N,8)
    path('M157 277L201 131H259L315 277Z',G)
    stroke('M202 252L232 168M272 251L248 207',L,6)
    stroke('M217 158L147 108V72M238 160L273 202',G,25)
    face(226,106,.68,'bob',skin=L)
    path('M189 90L175 52 209 72 224 29 241 72 276 53 259 90Z',G)
    rect(128,56,37,23,3,D)
    w.flame(147,59,.3)
    rect(111,268,222,22,4,STEEL)
    end('纽约','高举火炬的自由女神像旁是摩天大楼群。','隔着港湾看自由女神像和纽约天际线。')

    scene('new zealand',M)
    q.mountains(378,206,1)
    oval(402,247,302,39,L)
    for dx in (286,329):
        stroke(f'M{dx} 208v60',D,10)
    oval(306,192,83,61,D)
    dot(374,157,36,T)
    path('M396 157L491 229 399 178Z',Y)
    dot(380,151,6,N)
    flag(516,273,1.35)
    rect(520,58,163,94,2,N)
    for x,y in [(635,76),(602,95),(659,90),(639,127)]:
        star(x,y,10,R)
    stroke('M525 62L583 101M583 62L525 101M554 62V102M525 82H583',W,6)
    stroke('M552 62V101M525 82H583',R,4)
    end('新西兰','长嘴几维鸟站在雪山前，身后是新西兰国旗。','看南十字星旗和几维鸟，想到新西兰。')

    scene('matter',H)
    bust(219,139,1.25,G,'bob','worried')
    bubble(385,97,1.02)
    mark(389,94,.89)
    bust(586,144,1.17,B,'crop','hurt')
    p.bandage(602,104,.52)
    end('问题','一个人看着额头贴了创可贴的朋友，气泡里冒出问号。','看到朋友不舒服，赶紧问出了什么事。')

    scene("women's day",A)
    for x,i in ((191,0),(319,1),(450,2)):
        bust(x,144,1.12,(G,B,P)[i],('elder','bob','braid')[i],'laugh')
        flower(x+18,241,.38)
    calendar(526,75,.51,[7])
    for x in (566,625,680):
        flower(x,235,.34,PINK)
    end('妇女节','不同年龄的女性各拿鲜花，月历第八天被标出。','三月八日，给身边的女性送一朵花。')

    scene('find out')
    shop(306,277,1.09)
    clock(236,193,.38,9)
    magnifier(236,193,.8)
    mark(557,101,1.35)
    arrow(557,186,57,90)
    check(556,275,.78)
    end('查明','放大镜对准商店门上的时钟，问号变成对勾。','走近看清营业时间，答案就找到了。')

    scene('describe',V)
    bust(157,167,1.05,R,'braid','talk')
    bubble(353,117,1.42)
    bust(356,93,.83,G,'curl',tie=True)
    door(610,274,.99)
    bust(621,146,1.1,G,'curl',tie=True)
    end('描述','说话者的气泡里重现了门口卷发、系领带的男子。','把看到的长相穿着用话说出来。')

    scene('type',H)
    for i,x in enumerate((201,405,609)):
        dot(x,156,94,W)
        a.note(x-28,169,.89,(B,G,R)[i])
        for j in range(5):
            h=(14,32,20,41,21)[(i+j)%5]
            rect(x-58+24*j,220-h,14,h,5,(B,G,R)[i])
    heart(417,245,.54)
    end('类型','三张音乐卡上音符和节奏条不同，中间那张有颗心。','不同节奏分成几类，挑出最爱的那类。')

    scene('organization',M)
    for i,c in enumerate((B,P,G)):
        bust(252+i*149,103,.93,c,('crop','bob','curl')[i])
        heart(252+i*149,182,.25)
    a.package(401,249,.59)
    a.prop(254,212,.8)
    a.prop(551,212,.8,True)
    end('组织','三位志愿者戴着同样的爱心标志，合力托起捐赠物资。','人们为了同一件事聚在一起，组成组织。')

    scene('have a good time',V)
    balloon(165,113,.97,P)
    balloon(634,106,.93,R)
    for x,col,hair in [(315,G,'crop'),(488,B,'bob')]:
        walker(x,279,.9,'M-74 -158L-15 -109H15L76 -158',col=col)
        face(x,139,.81,hair,'laugh')
        path(f'M{x-30} 110l28 -71 32 71Z',Y)
    for x,y in ((243,65),(404,95),(560,45)):
        star(x,y,19)
    end('玩得开心','彩色气球之间，两个人戴派对帽，举手大笑。','派对上笑得合不拢嘴，玩得真开心。')

    scene('condition')
    car(324,262,1.29,T)
    shine(279,120,.98)
    p.ring(604,154,69,W)
    check(606,159,1.33)
    end('状况','棕色旧车擦得发亮，检查后获得绿色对勾。','看看车还能不能好好开，这就是检查车况。')

    scene('after all',H)
    bust(199,145,1.21,B,'crop','sad')
    p.tear(159,161,.59)
    bust(598,139,1.28,G,'bob','talk')
    bubble(404,114,1.33,W,True)
    p.soccer(407,110,1.07)
    heart(395,238,.47)
    end('毕竟','一个人掉眼泪，安慰他的朋友嘴边有个足球气泡。','输球难过时想想，毕竟只是一场比赛。')

    scene('look after',M)
    walker(303,275,1.21,'M-61 -77L-20 -109H19L118 -63',col=B)
    walker(507,275,.7,'M-93 -111L-17 -110H20L63 -71',col=G)
    face(507,167,.6,'baby')
    heart(453,92,.68)
    bag(217,228,R,.73)
    end('照看','背着书包的大孩子弯下胳膊，牵着小弟弟的手。','放学记得牵好弟弟，照看好他。')

    scene('go to school')
    bus(217,269,.94)
    for x in (117,185,252,320):
        face(x,169,.45,'crop')
    arrow(386,193,83)
    school(609,255,.89)
    end('去上学','校车窗里坐着孩子，前方是带钟楼的学校。','早上坐上校车，目的地就是学校。')

    scene('deal',A)
    bust(178,127,1.09,B)
    bust(622,127,1.09,G,'bob')
    check(400,97,1.36)
    arrow(297,170,208,0,G,True)
    rect(108,215,139,60,20,N)
    stroke('M96 212H258M177 196V209',N,12)
    for j in range(3):
        oval(622,270-18*j,83,20,B)
        oval(622,264-18*j,83,18,W)
    end('约定','一人面前有锅，一人面前有碗碟，双向箭头上打了勾。','我做饭你洗碗，双方都点头就说定了。')

    scene('try on',V)
    rect(409,32,236,261,32,P)
    rect(425,46,204,231,22,ICE)
    at(236,165,.9)
    q.gown(0,0,R)
    close()
    arrow(350,151,63)
    face(529,93,.82,'bob')
    at(529,194,.62)
    q.gown(0,0,R)
    close()
    end('试穿','红裙子旁边的落地镜里，女孩已经穿上它。','在镜子前穿一穿，看看合不合身。')

    scene('at most',H)
    clock(332,156,1.09)
    path('M332 156V77A79 79 0 0 1 400 116Z',Y)
    stroke('M332 156L415 108',R,9)
    stroke('M423 92L440 122',N,12)
    a.palm(566,151,.88,0)
    end('最多','钟面标出十分钟的扇形，旁边举手示停。','分针最多走两大格，到十分钟就停。')

    scene('one after another',M)
    door(640,272,1.01)
    for i in range(3):
        walker(168+i*149,271,.8,col=(P,G,R)[i])
    arrow(145,76,350)
    end('一个接一个','三个孩子朝门排开，依次往里走。','前一个进门，后一个再跟上。')

    scene('put on',B)
    for x,y in ((102,76),(675,91),(621,247)):
        q.snow(x,y,.79)
    q.coat(231,173,.78,R)
    arrow(370,177,65,0,Y)
    face(536,101,.96)
    q.coat(536,211,.72,R)
    end('穿上','雪花飘落，红外套从左侧移到孩子身上。','外套从衣架到身上，穿好就暖了。')

    scene('put out',V)
    stroke('M114 281Q100 152 207 155',R,30)
    rect(183,129,104,46,8,N)
    for j in range(4):
        stroke(f'M284 148Q406 {65+j*37} 511 {159+j*24}',B,10)
    w.flame(559,270,1.53)
    for x,y in ((482,197),(563,245),(607,209)):
        drop(x,y,19)
    end('扑灭','消防水管喷出的水柱和水滴正浇向火焰。','把水浇到火上，让火熄灭。')

    scene('with the help of',H)
    bust(169,133,1.24,G,'bob')
    bust(641,172,.9,B,'braid')
    stroke('M211 209L336 222M581 218L493 224',SK,27)
    q.mountains(412,238,.55)
    flag(391,145,.62)
    rect(298,236,228,24,6,D)
    check(540,78,.93)
    end('在……帮助下','老师和学生一起托着插上小旗的雪山模型。','老师搭把手，模型终于做好了。')

    scene('talk about',A)
    bust(178,153,1.09,B,'crop','talk')
    bust(619,153,1.09,P,'bob','talk')
    bubble(325,90,.91)
    a.ball(324,91,38)
    bubble(488,115,.89,W,True)
    a.note(479,138,.65,G)
    table(262,241,278,51)
    egg(395,214,.59)
    end('谈论','餐桌旁两个人的气泡里出现了球和音符。','吃午饭聊球赛和音乐，它们就是话题。')

    scene('talk to sb.',M)
    rect(267,47,293,154,9,G)
    stroke('M313 95H437M313 130H394',W,7)
    bust(597,119,1.36,B,'crop',tie=True)
    bust(179,181,.93,P,'braid','talk')
    talk(349,175,.96,H)
    end('与某人交谈','黑板前，学生对着系领带的老师开口说话。','下课走到老师面前，对他说几句话。')

    scene('success',V)
    for i in range(3):
        rect(116+i*132,257-42*i,132,38+42*i,3,B)
    run(259,203,.88)
    gold_cup(583,270,1.14)
    shine(582,75,.54)
    end('成功','运动员一步步向上跑，台阶尽头是金杯。','努力登上最高一级，捧起胜利的奖杯。')

    scene('trade')
    for x,col in ((172,G),(615,P)):
        block(x-84,145,172,123,col,3,2)
        stroke(f'M{x} 145V45',N)
        rect(x,47,76,46,3,col)
    arrow(298,108,185)
    arrow(485,228,185,180,B)
    a.package(393,63,.39)
    cash(395,263,.38)
    end('贸易','两地之间货箱向右运，钞票往相反方向送。','货物送出去，货款收回来，两地做生意。')


def lamp(x,y,s=1,on=True):
    at(x,y,s)
    dot(0,0,68,N)
    dot(0,0,59,Y if on else STEEL)
    rect(-32,44,64,46,8,N)
    stroke('M-18 58H18M-18 73H18',W,5)
    if on:
        shine(0,-47,.88,Y)
    close()


def window(x,y,s=1,broken=False):
    at(x,y,s)
    rect(-124,-110,248,220,7,N)
    rect(-114,-100,228,200,3,ICE)
    stroke('M0 -108V108M-114 0H114',N,9)
    if broken:
        stroke('M-87 -96L-74 -55 -110 -23M-74 -55L-43 -46 -13 -13M-43 -46L-24 -85',N,6)
        path('M-87 -66L-65 -74 -35 -53 -55 -26 -73 -41Z',STEEL)
    close()


def third():
    scene('lay',M)
    rect(261,186,393,81,16,W)
    rect(251,225,419,33,7,P)
    for x in range(251,670,66):
        rect(x,171,20,124 if x in (251,647) else 70,8,D)
    rect(251,169,415,17,7,T)
    oval(342,108,128,44,B)
    face(256,98,.9,'baby','sleep')
    a.prop(294,107,.63)
    arrow(539,55,90,90)
    end('轻轻放下','手臂托着蓝色襁褓，箭头朝下指向婴儿床。','托稳小宝宝，慢慢把他放进床里。')

    scene('turn up',V)
    for i,c in enumerate((P,G,B,R,P)):
        bust(167+113*i,121,.79,c,('bob','crop','curl','braid','elder')[i])
    table(91,194,618,90)
    for x in (166,401,622):
        seat(x,293,.61)
    end('到场','长会议桌一侧只有五人入座，另一侧的椅子都是空的。','会议开始了，数一数实际来了几人。')

    scene('standard',H)
    test_sheet(544,163,1.06,3)
    walker(260,281,1.09,'M-38 -53L-18 -110H18L38 -53','M-13 0V-55H13V0',G)
    stroke('M148 280V47M136 69H380',N,10)
    for j in range(6):
        stroke(f'M148 {97+31*j}h23',N,5)
    end('标准','学生站得笔直，标尺上有一道高高的横线，右边的清单逐项打勾。','拿一把尺子衡量行为，达到要求才算过关。')

    scene('give sb. a hand')
    walker(228,276,1.05,'M-54 -74L-20 -109H21L101 -67')
    walker(572,276,1.05,'M-101 -67L-20 -109H20L61 -72',col=G)
    a.package(398,160,.74)
    a.prop(343,171,.44)
    a.prop(454,171,.44,True)
    shine(397,76,.65)
    end('帮某人一把','两人一左一右，各伸一只手托住纸箱。','一个人搬不动，朋友伸手帮一把。')

    scene('take part in',M)
    for j in range(3):
        stroke(f'M132 {212+j*41}H667',STEEL,5)
        run(434+103*j,215+37*j,.76,(P,G,B)[j])
    run(189,274,1.14)
    arrow(285,161,118,-18)
    flag(650,158,.77)
    end('参加','红衣学生沿箭头跑向学校运动会的参赛队伍。','迈进跑道，自己也成了参赛者。')

    scene('act',A)
    w.flame(557,271,1.37)
    w.flame(628,269,.78)
    run(269,269,.99,G)
    rect(319,152,69,97,17,R)
    rect(328,182,51,36,5,W)
    stroke('M353 148V120H395L413 134',N,12)
    clock(134,87,.54,1)
    end('采取行动','火苗刚蹿起，有人已提着灭火器跑来。','趁火势还小，赶快行动。')

    scene('gun',V)
    bust(215,133,1.34,B,'crop','laugh')
    stroke('M265 217L355 215',SK,23)
    a.fist(366,222,.79)
    rect(354,95,210,82,20,G)
    rect(387,146,65,121,10,Y)
    for y in (199,216,233):
        stroke(f'M358 {y}H416',SK,13)
    rect(567,99,44,74,10,R)
    rect(397,56,121,50,21,B)
    dot(479,135,17,L)
    for x,y in ((649,132),(691,104),(724,154)):
        drop(x,y,15)
    end('枪','男孩握着彩色玩具水枪，红色枪口喷出水滴。','握把、枪身和枪口，玩具水枪也有这些。')

    scene('guess',H)
    bust(218,127,1.39,G,'curl')
    thought(509,143,1.47)
    rect(423,127,138,53,9,PINK)
    for x in (451,490,533):
        stroke(f'M{x} 125V94',B,8)
        dot(x,85,7,Y)
    mark(604,114,.83)
    end('猜测','孩子旁的想象气泡里出现生日蛋糕，边上是问号。','没告诉你吹过几次蜡烛，来猜猜看。')

    scene('now and again',M)
    house(566,271,1.38,G)
    bust(547,195,.72,R,'elder')
    walker(203,268,.88,col=B)
    for x in range(278,433,32):
        dot(x,222,8,P)
    calendar(269,57,.42,[0,17,26])
    end('偶尔','小月历只有三个日期点亮，孩子沿小路去奶奶家。','有空就走一趟，隔一阵又去一回。')

    scene('each other')
    bust(182,127,1.27,G,'braid')
    bust(609,130,1.24,P,'bob')
    arrow(304,108,180)
    arrow(487,236,183,180,B)
    book(327,53,136,R)
    w.apple(400,184,.62)
    end('互相','两个女孩之间，一本书向右传，一个苹果向左递。','我帮你，你也帮我，方向正好相反。')

    scene('all right',V)
    bike(239,233,.62)
    bust(471,160,1.09,G,'crop')
    p.bandage(494,133,.42)
    check(620,128,1.67)
    end('没事','自行车旁，贴着创可贴的孩子仍在微笑，身旁有绿勾。','摔过一跤还能笑着报平安，没事了。')

    scene('keep off')
    tree(203,241,1.19)
    oval(388,253,308,42,L)
    for x in range(226,573,71):
        w.grass(x,261,.53)
    stroke('M536 143V257',D,19)
    dot(536,122,90,W)
    oval(553,104,24,39,N)
    oval(535,163,17,21,N)
    p.ring(536,122,84,R)
    stroke('M475 63L597 182',R,15)
    end('远离，勿踏入','草坪边立着标志，红色斜杠划过一个脚印。','看到脚印被划掉，脚就留在草地外。')

    scene('show off',H)
    bike(327,226,.92)
    walker(293,174,.76,'M-83 -161L-19 -112H20L88 -163','M-54 -10L0 -57 61 -9',G)
    for i in range(2):
        bust(572+i*95,180,.83,B if i else P,'crop','shock')
    star(440,80,26)
    star(134,159,22)
    end('炫耀','新车闪闪发光，车主张开双臂引来两个同学瞪大眼睛。','故意让大家都看我的新车，就是在炫耀。')

    scene('mention',M)
    bust(195,147,1.18,B,'bob','talk')
    talk(418,100,1.25)
    balloon(492,223,.48)
    balloon(571,184,.56,P)
    cross(539,205,1.8)
    end('提到','女孩说了许多话，派对气球却在气泡外被划掉。','聊了半天，连派对的事都没提。')

    scene('america')
    house(279,274,1.29)
    stroke('M411 273V43',N,11)
    for i in range(13):
        rect(416,46+10*i,265,10,0,R if i%2==0 else W)
    rect(416,46,108,70,0,N)
    for j in range(9):
        for i in range(6-j%2):
            dot(426+17*i+8*(j%2),52+j*7,2.4,W)
    end('美国','住宅旁飘着红白相间、带蓝底白星的美国国旗。','看见星条旗，想到住在美国的叔叔。')

    scene('turn off',V)
    lamp(198,153,1.07)
    arrow(309,152,153)
    lamp(607,151,1.07,False)
    rect(346,207,82,78,13,W)
    rect(368,219,37,56,8,N)
    rect(373,245,27,24,5,G)
    end('关掉','开关按下，左边亮着的灯泡变成右边暗灰色的灯泡。','啪嗒一声，光没了。')

    scene('live on',M)
    for x in (141,205,266):
        stroke(f'M{x} 267V71',G,18)
        for y in (124,203):
            stroke(f'M{x-8} {y}h16',L,8)
    leaf(169,146,-57,.62,G)
    arrow(312,157,83)
    for x in (477,619):
        dot(x,91,46,N)
    dot(549,170,112,W)
    for x in (508,587):
        oval(x,157,26,35,N)
        dot(x,153,8,W)
    oval(547,202,18,11,N)
    stroke('M430 254L541 223',G,17)
    leaf(467,243,-70,.54,L)
    end('以……为食','一排青竹指向熊猫，它嘴边正叼着竹子。','熊猫每天靠吃竹子生活。')

    scene('point out',V)
    rect(127,57,397,222,12,W)
    rect(141,72,116,192,7,S)
    for y in (72,174):
        rect(273,y,98,89,7,A)
    rect(392,72,117,91,9,M)
    tree(449,154,.46)
    rect(392,175,117,88,7,H)
    a.fist(630,193,.76,180)
    stroke('M621 166L484 128',SK,22)
    shine(522,101,.59)
    end('指出','摊开的彩色地图上，手指正指着有树的绿色区域。','手指落在地图上的公园，位置就清楚了。')

    scene('exist',H)
    w.rex(282,154,1.48)
    arrow(427,151,87)
    oval(615,153,91,104,T)
    oval(615,153,80,93,D)
    stroke('M615 205V141M615 155L572 119M615 162L661 119M615 155V86',F,16)
    end('存在过','恐龙旁边，岩石上保留着三趾脚印化石。','今天还看得见脚印，说明恐龙曾经存在。')

    c=scene('belong',M)
    c.pencil((126,234),(317,77),w=39,reg=True)
    arrow(344,164,96)
    bust(567,126,1.31,G)
    stroke('M662 217L608 245 558 226',SK,24)
    end('属于','箭头从一支笔连到笔的主人，他正指着自己。','问谁的笔，指着自己说是我的。')

    scene('suppose',A)
    bust(214,151,1.18,G,'bob')
    thought(466,133,1.44)
    calendar(363,69,.44,[10])
    check(584,174,1.23)
    end('认为，推想','脑海里的日历标出一天，旁边有个对勾。','心里想了一遍，我看这个日期应该对。')

    scene('enable')
    tree(146,275,.99)
    phone(400,159,1.07)
    open_book(400,156,.47)
    w.skyline(621,274,.52)
    check(400,80,.52)
    end('使能够','手机里的书在树下和城市楼群之间展开。','有了手机应用，走到哪儿都能读书。')

    scene('dare',V)
    window(212,161,.89,True)
    bust(390,182,.88,B,'crop','worried')
    talk(466,82,.64)
    cross(472,84,.9)
    bust(586,137,1.13,G,'bob')
    bust(690,151,1,N,'crop')
    end('敢','窗户裂了，孩子望着父母，说话的气泡被叉掉。','看见碎玻璃，话到嘴边却不敢说。')

    scene('calm',M)
    door(608,275,1.05)
    walker(297,271,1.05,'M-36 -65L-17 -107H16L51 -72',col=G)
    arrow(394,130,88,0,G)
    stroke('M118 144Q138 123 166 144T215 144M119 175Q140 154 166 175T215 175',B,8)
    end('冷静的','平稳的呼吸线旁，一个人按绿色箭头走向出口。','稳住呼吸，慢慢走向出口。')

    scene('download',H)
    w.cloud(230,109,1.23)
    rect(197,72,65,65,13,P)
    star(230,105,21)
    stroke('M227 176V229H554',B,13)
    phone(555,163,1.04)
    arrow(554,81,83,90,G)
    rect(528,185,53,53,11,P)
    star(555,211,19)
    end('下载','云中的星形应用顺着线路进入手机屏幕，箭头向下。','把网上的应用存进手机，图标就出现了。')


def cuffs(x,y,s=1):
    at(x,y,s)
    for i in (-76,76):
        p.ring(i,0,41,N)
        rect(i-18,-53,36,23,4,STEEL)
    stroke('M-30 0H30',N,14)
    close()


def police(x,y,s=1):
    at(x,y,s)
    bust(0,0,1,N)
    rect(-46,-63,92,41,9,B)
    rect(-51,-29,102,10,4,N)
    star(0,-45,13)
    close()


def bars(x,y,s=1,col=G,fall=False):
    at(x,y,s)
    for i in range(4):
        h=35+33*(3-i if fall else i)
        rect(i*39-75,-h,31,h,5,col)
    stroke('M-89 0H87',N,8)
    close()


def fourth():
    scene('dislike',V)
    sun(127,83,.72)
    clock(245,168,.87,6)
    cross(314,228,1.24)
    a.angry(540,158,.89)
    end('不喜欢','太阳刚出来，六点闹钟被打了叉，旁边是一张皱眉的脸。','周末一听见早起的闹铃就皱眉。')

    scene('enrich',M)
    open_book(399,214,1.17)
    bird(199,95,P,Y,.54,'fly')
    w.earth(401,82,.55)
    a.note(562,125,.91)
    flower(634,169,.54)
    end('丰富','书页上方飞出小鸟、地球、音符和花朵。','打开一本书，生活里多了好多色彩。')

    scene('disappoint',A)
    test_sheet(211,148,.96,0,-8)
    arrow(329,157,74)
    bust(495,145,1.18,G,'bob','sad')
    bust(628,132,1.29,B,'crop','worried')
    end('使失望','试卷上全是红叉，爸爸妈妈都垂下了嘴角。','原本满心期待，看到成绩却笑不出来。')

    scene('favour',M)
    bust(177,141,1.16,P,'curl','talk')
    window(553,157,.97)
    arrow(504,148,92,0,B)
    a.fist(422,211,.58)
    talk(314,83,.72)
    end('帮忙','有人开口请求，另一只手正按箭头方向把窗推上。','帮我个忙吧，顺手把窗户关上。')

    scene('worst',V)
    q.cloud(153,168,.66,W,1)
    q.cloud(334,148,.86,STEEL,2)
    q.cloud(584,121,1.19,N,2)
    bolt(565,207,.82)
    end('最糟糕的','三团雨云一团比一团大，最后一团还劈下闪电。','几场雨放一起，打雷闪电的这场最糟。')

    scene('grey',STEEL)
    w.cloud(249,110,1.09,'#B4C2CF')
    w.cloud(502,119,1.32,'#53677D')
    house(401,279,.83)
    tree(596,272,.72)
    end('灰色的','低垂的灰色云层笼罩着房子和树木。','下雨前，蓝天像蒙上一层灰。')

    scene('involve')
    rect(126,120,226,136,13,D)
    stroke('M203 119V85H279V119',D,17)
    rect(126,144,226,21,3,T)
    rect(220,148,39,35,4,Y)
    plane(538,106,.62)
    bag(558,283,G,1.28)
    stroke('M362 161L431 112M362 172L473 221',N,7)
    end('涉及，需要','公文包伸出两条线，分别连到飞机和行李。','接了这份工作，就少不了收拾行李坐飞机。')

    scene('organisation',H)
    house(409,262,1.46,G)
    heart(409,127,.47)
    bust(204,155,1.11,P,'bob')
    bust(603,152,1.11,B,'elder')
    a.key(352,231,.57,Y)
    a.prop(325,224,.53)
    end('机构','爱心屋前，志愿者托着钥匙迎接老人。','一群人专门帮无家可归者安家，组成慈善机构。')

    scene('occur',S)
    sun(122,162,.73)
    rect(74,223,644,64,7,STEEL)
    for x in range(105,650,90):
        stroke(f'M{x} 264h47',W,6)
    car(275,239,.92)
    car(534,239,.92,G)
    burst(403,160,.56,R)
    end('发生','清晨的公路上两车相碰，中间闪出撞击的火花。','本来各自开着车，突然发生了事故。')

    scene('identify',M)
    car(232,272,1.02,B)
    face(230,168,.67,'curl')
    for i,hair in enumerate(('braid','curl','crop')):
        face(511+i*66,82+i*73,.7,hair)
    p.ring(577,155,48,G)
    arrow(372,158,132)
    end('辨认','驾驶座上的卷发司机和右边圈出的头像相同。','从几张脸里认出刚才开车的那个人。')

    scene('determine',V)
    w.flame(215,255,1.32)
    arrow(325,145,103,0,B)
    stroke('M498 218Q600 164 554 101',N,18)
    rect(511,98,91,49,8,N)
    stroke('M533 103V69M582 103V69',N,10)
    bolt(582,158,.4,R)
    magnifier(552,143,1.19)
    end('查明','从火焰追查到放大镜下冒电火花的插头。','查到哪个插头出了故障，才确定起火原因。')

    scene('indicate',M)
    q.sleep(216,182,.78)
    arrow(365,152,79)
    rect(491,45,191,230,9,W)
    bars(586,251,.99)
    moon(537,91,.37)
    open_book(626,87,.29)
    end('表明','睡床旁是一页研究图表，月亮和书下的柱子越来越高。','图表把睡眠和记忆的关系显示了出来。')

    scene('affect',H)
    clock(177,136,.83,3)
    moon(279,226,.58)
    arrow(295,143,93)
    thought(537,159,1.45)
    open_book(497,145,.57)
    mark(601,119,.85)
    end('影响','凌晨三点的时钟旁，脑海里的书页边冒出问号。','睡得少了，读过的东西也想不起来了。')

    scene('means')
    bust(148,141,1.16,G)
    envelope(372,149,.7)
    stroke('M255 129H277M241 149H277M263 168H277',B,8)
    arrow(483,156,58)
    for x,y in ((631,138),(578,240),(681,240)):
        heads(x,y,.95,P)
    end('方式，手段','一封电子邮件从发件人快速飞向三名团队成员。','用什么联系大家？邮件就是一种方式。')

    scene('tend',A)
    q.bowl(212,233,1.11,True)
    for x in (367,424,481):
        dot(x,159,12,P)
    bust(607,136,1.31,B,'crop','sleep')
    clock(329,83,.48,1)
    end('往往会','午餐碗空了，时钟刚到一点，人已经闭上眼睛。','每到吃完午饭就犯困，常常如此。')

    scene('relate',V)
    q.sleep(233,179,.98)
    p.plus(623,87,.85)
    p.germ(608,231,.84)
    stroke('M388 156H445L534 90M445 156L536 222',N,10)
    dot(445,156,13,R)
    end('有关联','床边的线分成两支，连到医疗十字和病菌图案。','顺着健康问题往回找，都和睡眠有关。')

    scene('admit',H)
    bust(199,143,1.23,B,'crop','sad')
    bubble(442,141,1.42)
    for x in (375,443,510):
        seat(x,192,.48)
    clock(442,99,.27,9)
    cross(441,150,.77)
    stroke('M117 210L139 244 191 228',SK,22)
    end('承认','男子指着自己，话框里是打了叉的会议座位和时钟。','主动说出来，忘了开会的人就是我。')

    scene('assume',M)
    bust(153,146,1.19,G)
    thought(353,118,1.08)
    face(342,105,.8,'bob')
    for x in (477,631):
        q.bowl(x,249,.68)
    seat(620,176,.79,P)
    end('以为','脑海里想着朋友会来，桌上备了两份餐，椅子却还空着。','还没证实朋友来不来，就先给她备一份。')

    scene('insist')
    bust(183,141,1.22,G,'bob','talk')
    calendar(323,42,.53,range(28))
    for x in (350,404,458):
        check(x,214,.5)
    toast(625,210,.57)
    egg(631,237,.68)
    end('坚持要求','妈妈开口叮嘱，整本月历都被标亮，旁边是早餐。','每天都得吃，妈妈一次也不肯让步。')

    scene('commit',V)
    bank(203,241,.75)
    run(333,282,.82,N)
    cash(360,201,.31,15)
    arrow(421,151,66)
    cuffs(616,151,.97)
    end('犯下','人拿着钞票从银行跑出，前面等着一副手铐。','抢走钱的那一刻就犯下了罪行。')

    scene('threaten',A)
    a.angry(183,159,.81)
    bubble(429,126,1.31)
    phone(370,122,.43)
    police(464,107,.64)
    door(648,265,.89)
    arrow(504,228,93)
    end('威胁','愤怒的人指示对方出门，说话气泡里出现手机和警察。','再不离开我就报警，用后果逼人离开。')

    scene('participate',M)
    school(191,197,.69)
    for i,x in enumerate((281,425,569)):
        walker(x,277,.96,'M-66 -164L-16 -110H19L65 -160',col=(G,P,B)[i])
    p.soccer(401,256,.87)
    flag(662,208,.77)
    end('参与','学校运动场上，三个同学都举起双手报名踢球。','大家都愿意上场，一起参与比赛。')

    scene('intend',V)
    bust(181,141,1.19,B,'bob')
    thought(375,111,1.1)
    for i,col in enumerate((B,W,R)):
        rect(311+37*i,74,37,64,0,col)
    calendar(503,84,.61,[0],G)
    open_book(434,238,.62)
    end('打算','心里想着法国国旗和书，下个月的日历上标好了第一天。','打算下个月开始学法语，先把日子圈好。')

    scene('adopt',H)
    cash(212,163,.78,-11)
    arrow(362,151,91)
    phone(579,159,1.03)
    rect(532,112,92,65,9,G)
    stroke('M534 129H619',N,11)
    check(581,214,.66)
    end('采用','现金旁的箭头指向手机支付卡，屏幕上出现绿勾。','决定以后用新办法付钱，就是采用它。')

    scene('acknowledge',M)
    test_sheet(265,155,1.02,2)
    p.ring(309,227,32,R)
    bust(575,143,1.17,B,'crop','sad')
    arrow(479,198,110,165)
    stroke('M648 218L614 252 564 230',SK,22)
    end('承认','男子一手指向自己，箭头指着被圈出的错题。','正视圈出的红叉，承认这题我做错了。')


def podium(x,y,s=1):
    at(x,y,s)
    bust(0,0,1,B,'bob','talk')
    p.mic(62,36,.65,-20)
    rect(-89,85,178,95,8,D)
    rect(-99,74,198,20,5,T)
    star(0,128,29)
    close()


def fifth():
    scene('struggle',V)
    bust(208,136,1.33,G,'crop','hurt')
    p.tear(261,108,.57)
    rect(343,65,361,170,7,G)
    a.maths(477,151,.88)
    mark(636,146,1.02,True,W)
    open_book(243,243,.65)
    end('费力应付','学生看着黑板上的算式，急得额头冒汗。','想了半天仍算不出，这道题做得真吃力。')

    scene('conclude',H)
    podium(222,106,.98)
    bubble(449,119,1.28)
    open_book(450,117,.61)
    arrow(463,241,119)
    stroke('M604 197V279',N,14)
    end('结束','演讲者的最后一个气泡里是故事书，下方箭头到竖线为止。','故事讲完，整场演讲也到此结束。')

    scene('ensure',M)
    for x in (188,385,582):
        lamp(x,126,.92,False)
        check(x,257,.84)
    end('确保','三盏灯都已熄灭，每一盏下方都打了勾。','离开前逐盏确认，一盏都没漏。')

    scene('due to',STEEL)
    w.cloud(308,109,1.15,'#DCE4EC')
    plane(261,145,.79)
    for x,y in ((153,184),(374,212),(247,239)):
        w.cloud(x,y,.82,'#DCE4EC')
    arrow(464,141,56,0,Y)
    clock(634,149,.88,4,25)
    end('由于','低空浓雾挡住飞机，旁边的时钟提示延误。','为什么要再等？由于大雾，航班推迟了。')

    scene('cite',V)
    open_book(211,146,.94)
    stroke('M127 149H184',R,7)
    arrow(338,149,97)
    page(550,161,.99)
    stroke('M496 151H609M496 259H563',R,8)
    stroke('M626 151Q693 175 665 249H586',B,6)
    end('引用，注明出处','书中的红线内容被引进文章，弧线连到页底出处。','借来别人的一句话，记得写清它从哪来。')

    scene('acquire',H)
    bust(172,119,1.36,G,'bob','talk')
    talk(377,95,.88)
    arrow(344,210,94)
    bust(624,187,.81,B,'baby','talk')
    talk(525,140,.57,W,True)
    end('习得','大人的话框和宝宝的小话框里有相同的三个点。','大人说，孩子听，渐渐就学会了。')

    scene('regard',M)
    for x in (115,201,287):
        heads(x,256,1.34,N)
    thought(510,137,1.46)
    bust(489,115,.85,B,'bob')
    star(577,115,28)
    end('认为，把……看作','三人共同的想法里有一位佩星的老师。','大家心目中的她，是一位优秀教师。')

    scene('arrest')
    police(203,125,1.31)
    for x in (405,587):
        bust(x,128,1.23,G if x==405 else T,'crop','worried')
        cuffs(x,237,.62)
    end('逮捕','一名警察站在两名戴上手铐的男子旁边。','警察将两名嫌疑人带走。')

    scene('bother',A)
    bust(223,134,1.23,B)
    open_book(209,233,.76)
    a.palm(403,168,.74,-18)
    mark(314,98,.86,False,R)
    bust(609,150,1.12,G,'curl','talk')
    end('打扰','一个人正看书，旁边的人举手叫他，他吃惊地抬头。','正在忙时有人插进来问话，就被打扰了。')

    scene('preserve',H)
    rect(227,34,349,227,8,T)
    photo(400,145,1.31)
    for x in (193,610):
        stroke(f'M{x} 191V281',N,13)
        dot(x,184,19,Y)
    stroke('M194 197Q401 325 610 197',R,13)
    end('保存，保护','老画装入厚画框，前面还拉起一条红色隔离绳。','让古画免受损伤，留给以后的人看。')

    scene('urge',V)
    p.doctor(203,128,1.32)
    bubble(382,118,.89)
    mark(378,116,.94,False,R)
    q.sleep(600,188,.78)
    end('力劝','医生郑重地叮嘱，话框里是感叹号，旁边有人安睡。','医生再三提醒，一定要睡够。')

    scene('enhance',M)
    run(195,265,1.07)
    arrow(312,154,98)
    open_book(531,223,.78)
    face(522,92,.97,'crop','laugh')
    arrow(672,246,166,-90,G)
    end('增强','跑步者旁有打开的书和笑脸，右边箭头向上。','坚持跑步，记得更牢，心情也更好。')

    scene('evaluate',V)
    bust(196,132,1.27,P,'bob')
    test_sheet(421,151,.93,2)
    magnifier(454,172,.78)
    for i in range(3):
        star(629,76+81*i,33,Y if i<2 else STEEL)
    end('评价','老师拿放大镜查看试卷，右侧三颗星中亮起两颗。','一项项看完表现，再给出评价。')

    scene('vary')
    for x,count in ((215,1),(573,3)):
        w.apple(x,164,1.03)
        for i in range(count):
            coin(x+(i-(count-1)/2)*65,251,.44)
    sun(213,72,.71)
    q.snow(571,69,.96)
    arrow(327,158,118,0,P,True)
    end('有差异','同样的苹果在太阳下只需一枚硬币，雪天却需三枚。','换了季节，同样的东西价格也会变。')

    scene('pray',H)
    for x,h in ((220,'crop'),(394,'braid'),(566,'bob')):
        bust(x,108,1.04,G if x==394 else B,h,'sleep')
        stroke(f'M{x-39} 207l34 -30v-20M{x+39} 207l-34 -30v-20',SK,15)
    table(112,225,565,67)
    q.bowl(386,259,.39)
    end('祈祷','餐桌前，一家人闭上眼睛，双手合在胸前。','开饭前合掌闭目，静静祈祷。')

    scene('favor',M)
    school(579,198,.79)
    car(226,269,.97)
    face(229,169,.63,'bob')
    walker(494,269,.62,col=G)
    walker(613,269,.64)
    arrow(452,208,72,180)
    heart(333,83,.54)
    end('帮忙','有人开车到校门口，两个孩子正走向汽车。','替朋友接孩子，帮了她一个忙。')

    scene('arise',A)
    car(245,261,1.04)
    a.alarm(298,83,.66)
    stroke('M309 256L332 216',Y,11)
    arrow(429,145,83)
    phone(608,159,.97)
    mark(610,142,1.12)
    end('出现，发生','汽车上方突然冒出警告标志，旁边是求助的手机。','路上突然出了问题，马上打电话。')

    scene('interpret',V)
    page(213,154,.97,-6)
    arrow(320,160,70)
    thought(561,147,1.46)
    q.mountains(562,201,.58)
    moon(504,101,.44)
    end('理解，解读','一页诗句化作脑海里的月夜和群山。','读到这首诗，你脑海里浮现了什么？')

    scene('imply',H)
    bust(174,133,1.26,G,'crop','talk')
    talk(348,92,.79)
    test_sheet(590,164,.96,2)
    for i in range(6):
        dot(333+31*i,163+i*12,6,P)
    p.ring(631,231,32,R)
    end('暗示','人只说了几句，虚线却悄悄连向试卷上的错题。','话里没直说，听的人却明白指的是错题。')

    scene('dismiss')
    clock(152,86,.55,11,55)
    walker(266,274,1.03,'M-44 -76L-18 -114H107',col=G)
    door(647,275,.92)
    for i in range(2):
        run(424+i*110,269,.71,(P,B)[i])
    arrow(377,88,162)
    end('让……下课','差五分钟到十二点，老师示意学生往教室门外走。','老师一挥手，大家就可以离开教室了。')

    scene('owe',M)
    bust(178,142,1.18,G)
    bust(625,130,1.28,B,'crop',tie=True)
    q.pizza(329,190,.77)
    cash(439,111,.42,-11)
    for x in range(299,542,38):
        dot(x,259,7,R)
    mark(497,206,.71)
    end('欠','兄弟俩中间有午餐和钱，待还的钱款旁标着问号。','哥哥先垫了饭钱，我还欠他这一笔。')

    scene('sustain',V)
    for i in range(6):
        rect(165+i*74,242-i*29,54,44+29*i,4,G)
    arrow(153,212,459,-22,B)
    a.prop(526,148,.76)
    end('维持','柱子持续升高，一只手托住一直向上的趋势。','已经在增长，还要一直保持这个势头。')

    scene('qualify',H)
    for i in range(2):
        calendar(107+63*i,70+52*i,.61,[0,27],(B,G)[i])
    arrow(429,169,87)
    bust(617,135,1.23,N,tie=True)
    check(697,227,.85)
    end('符合资格','两本日历代表两年，求职者身旁有一个对勾。','两年经验够了，才有申请的资格。')

    scene('impress',A)
    podium(197,101,.99)
    for i in range(3):
        bust(389+120*i,161,.98,(G,B,P)[i],('crop','bob','curl')[i],'shock')
        star(389+120*i,66,26)
    end('给人留下深刻印象','台上的人握着话筒演讲，三位听众睁大眼睛，头顶星星。','精彩的话听过一次，久久忘不掉。')

    scene('explode')
    balloon(192,114,1.04,R)
    arrow(303,135,91)
    burst(560,146,1.12,R)
    star(557,145,43,Y)
    path('M505 173L471 195 490 206Z M602 66L620 87 639 45Z M632 166L653 190 623 193Z',R)
    stroke('M561 237Q601 273 573 293',N,5)
    end('爆炸，爆裂','红气球突然迸开，碎片四散，只剩下松垂的线。','鼓鼓的气球砰的一声炸开了。')


def battery(x,y,s=1,bars=4):
    at(x,y,s)
    rect(-114,-56,228,112,12,N)
    rect(-104,-46,208,92,8,W)
    rect(109,-25,25,50,5,N)
    for i in range(bars):
        rect(-95+i*49,-37,42,74,4,G if bars>1 else R)
    close()


def factory(x,y,s=1):
    at(x,y,s)
    rect(-122,-195,42,163,5,N)
    path('M-136 0V-118L-41 -150V-118L50 -150V-118L140 -150V0Z',STEEL)
    for i in range(4):
        rect(-115+i*63,-83,47,52,4,H)
    close()


def sixth():
    scene('devote',M)
    calendar(91,80,.82,[5,6,12,13,19,20,26,27])
    arrow(410,161,65)
    house(593,256,1.18)
    heart(594,151,.38)
    bust(527,197,.78,G,'bob')
    end('投入，奉献','日历上四个周末全连向爱心收容所和志愿者。','每周都把两天时间留给志愿工作。')

    scene('persuade',H)
    bust(165,139,1.21,G,'bob','talk')
    bubble(365,117,1.28)
    q.mountains(363,165,.58)
    bust(628,147,1.16,B)
    check(518,204,.92)
    bag(561,269,R,.8)
    end('说服','谈话气泡里是雪山，哥哥点头同意，背包也准备好了。','说得哥哥动了心，愿意一起去徒步。')

    scene('atlantic',S)
    rect(80,41,633,240,28,B)
    path('M81 59L174 49 257 75 210 120 177 123 187 157 228 148 283 188 220 269 169 194 121 160 81 122Z',L)
    path('M705 73L617 51 574 104 597 122 553 129 527 176 601 196 619 259 686 193 663 126 705 122Z',L)
    boat(405,153,.73)
    arrow(289,225,234,0,W)
    end('大西洋','船横渡美洲与欧洲、非洲之间的蓝色洋面。','从美洲向东航行，穿过这片大西洋。')

    scene('reinforce',V)
    for i in range(3):
        stroke(f'M247 {80+i*71}H629',N,12)
    for x in range(286,619,60):
        stroke(f'M{x} 44V258',N,12)
    for j in range(4):
        for i in range(1+j):
            rect(171+i*100,47+59*j,96,55,5,STEEL)
    arrow(658,43,87,90)
    end('加固','灰墙缺口露出一排交叉的钢筋，另一根钢筋正往下插。','把钢筋埋进墙里，让墙更结实。')

    scene('resign',H)
    block(103,70,163,193,B)
    envelope(291,223,.52)
    walker(478,274,1.04,col=G)
    arrow(396,96,86,180)
    arrow(541,152,76,0,G)
    shop(677,266,.48)
    end('辞职','一封信送回办公楼，员工离开公司，朝自己的小店走去。','交上辞职信，离开原来的岗位。')

    scene('interrupt',A)
    bust(162,153,1.12,G,'bob','talk')
    talk(319,92,.77)
    a.palm(411,171,.91,0)
    car(602,246,.86,Y)
    rect(578,108,59,26,6,N)
    mark(596,66,.59,False,R)
    end('打断','说话气泡前突然举起一只手，右边的出租车已经到了。','话只说到一半，就有人插进来提醒。')

    scene('integrate',M)
    calendar(107,49,.49,[6,20])
    envelope(197,231,.57)
    arrow(322,111,109,21)
    arrow(318,230,112,-24)
    phone(558,162,1.08)
    calendar(507,76,.27,[6,20])
    envelope(559,194,.33)
    end('整合','日历和电子邮件分别沿箭头进入同一部手机。','两个功能汇到同一个应用里，一起用。')

    scene('criticise',V)
    a.angry(173,132,.74)
    bubble(349,95,.74)
    cross(351,99,.81)
    bust(430,173,.92,B,'crop','sad')
    for x in (565,672):
        bust(x,139,1.09,G if x==565 else P,'bob','shock')
    end('批评','生气的大人在别人面前指出错误，孩子低着嘴角。','当众说出孩子哪里做错了，孩子很难过。')

    scene('sponsor')
    bank(229,258,.82)
    cash(415,110,.46)
    arrow(405,191,91,0,G)
    run(568,261,.95,R)
    flag(665,223,.76)
    end('赞助','钞票从银行送向有跑者和旗帜的赛场。','银行出钱支持比赛，就是赞助。')

    scene('entitle',A)
    rect(109,98,209,124,9,P)
    for x in (108,317):
        dot(x,156,18,A)
    star(211,157,42,Y)
    arrow(349,162,110)
    glass(574,156,.98)
    stroke('M593 184L629 50H679',R,10)
    check(683,220,.79)
    end('使有权获得','星形图案的票券指向一杯带吸管的饮料，旁边有对勾。','有了这张票，就能免费领一杯。')

    scene('motivate',M)
    walker(176,269,1.16,'M-70 -160L-16 -112H16L91 -150',col=G)
    bubble(381,107,1.14)
    gold_cup(378,159,.54)
    run(548,258,1.06,B)
    p.soccer(677,238,.83)
    end('激励','教练挥手谈着奖杯，队员精神十足地冲向足球。','听到教练鼓劲，脚下又有了力量。')

    scene('trap',H)
    stroke('M191 232Q108 262 120 172',D,7)
    oval(214,210,68,43,STEEL)
    dot(269,194,39,STEEL)
    dot(243,163,24,N)
    dot(280,190,6,N)
    dot(308,199,8,PINK)
    rect(391,241,263,23,5,T)
    path('M454 228L514 162 562 228Z',Y)
    dot(521,200,10,T)
    stroke('M392 241L430 56H619L650 243',N,10)
    for x in (462,506,551,592):
        stroke(f'M{x} 57V155',N,5)
    w.grass(690,260,.84)
    end('陷阱','小鼠靠近诱饵，一块奶酪放在捕鼠笼里。','奶酪引它进笼，笼子就是陷阱。')

    scene('restrict',V)
    w.skyline(558,246,.78)
    car(218,266,.93)
    stroke('M385 268V102H632',N,22)
    for x in range(393,624,41):
        stroke(f'M{x} 101h18',R,21)
    dot(400,103,42,R)
    stroke('M379 103H424',W,13)
    end('限制','进入市中心的汽车被红白路障和禁行标志挡住。','不是每辆车都能开进来，通行受到限制。')

    scene('tune',H)
    bust(256,151,1.18,P,'curl','laugh')
    thought(512,145,1.57)
    for i,col in enumerate((R,G,P)):
        a.note(423+72*i,144+i%2*30,.81,col)
    stroke('M401 232Q581 309 670 208',B,7)
    arrow(669,210,50,-80,B)
    end('曲调','几个彩色音符在脑海里一遍遍打转。','听完还在心里哼的，就是那段曲调。')

    c=scene('modify',M)
    a.jar(173,153,.78,W)
    cross(173,157,1.14)
    page(438,160,.98)
    stroke('M377 144L499 137',R,8)
    stroke('M382 202H492',G,8)
    c.pencil((497,200),(660,71),w=31,reg=True)
    end('修改','空糖罐旁，食谱的一行划掉了，铅笔补上新的一行。','糖用完了，把原来的做法改一改。')

    scene('boost',V)
    q.sleep(227,185,.97)
    arrow(400,171,69,-15)
    battery(594,182,.93)
    sun(593,73,.64)
    end('提升','床上的人安睡，太阳升起时电池已经满格。','睡饱一觉，第二天像充满了电。')

    scene('convey',A)
    for i,h in enumerate(('crop','braid','elder','elder')):
        bust((143,373,581,678)[i],162,.94,(G,P,B,T)[i],h)
    for x in (201,439):
        arrow(x,104,102,0,P)
        heart(x+49,62,.35)
    end('传达','爱心从说话的人传到中间的女孩，再传到两位长辈那里。','请你把我的谢意带给他们。')

    scene('relieve',M)
    face(183,152,1.75,'crop','hurt')
    bolt(245,95,.56,R)
    at(387,153,1,-37)
    rect(-66,-28,132,56,26,W)
    rect(-66,-28,70,56,23,R)
    close()
    face(622,154,1.67,'crop','smile')
    bolt(676,97,.21,R)
    end('缓解','服药前眉头紧锁，服药后舒展了，疼痛闪电也变小了。','疼痛减轻了，不再像刚才那么难受。')

    scene('dedicate',H)
    bust(184,126,1.26,G,'bob')
    a.prop(343,190,.87)
    heart(367,165,.68)
    house(574,252,1.11,P)
    pup(564,211,.48,'')
    calendar(345,39,.27,[5,6,12,13,19,20,26,27])
    end('奉献','志愿者把爱心托向住着小狗的收容所，月历点亮周末。','周末留给照顾小动物，把时间和爱都献出来。')

    scene('tolerate',V)
    a.speaker(204,151,1.15)
    face(546,148,1.72,'curl','hurt')
    for x in (460,635):
        oval(x,163,19,48,SK)
        stroke(f'M{x} 185v74',SK,29)
    end('忍受','喇叭不断传出声浪，听的人紧闭双眼，双手捂耳。','吵得两手捂耳，实在忍不下去了。')

    scene('comprise')
    rect(105,39,585,244,24,W)
    for i in range(10):
        heads(174+i%5*113,147+115*(i//5),.92,(B,G,P,R,N)[i%5])
    end('由……组成','一个大框里有两排成员，每排五个人，衣服颜色各异。','把不同部门的十个人放在一起，就是整个委员会。')

    c=scene('outline',H)
    rect(139,46,193,232,8,W)
    for j in range(3):
        dot(174,89+j*65,9,P)
        stroke(f'M199 {89+j*65}h98',N,9)
        stroke(f'M222 {111+j*65}h57',STEEL,6)
    arrow(372,160,81)
    page(586,163,.99)
    c.pencil((249,240),(372,84),w=21,reg=True)
    end('提纲','左页列出三个要点，右页展开成一篇文章。','先搭好三个要点，再把内容写满。')

    c=scene('stimulate',M)
    sun(131,68,.62)
    c.cup(238,250,s=4.7,drink=D,steam_h=8)
    bolt(406,149,.72,R)
    head(594,154,.79,'wide','smile')
    end('刺激，使兴奋','早晨的一杯咖啡旁，一道闪电连向睁大的双眼。','喝过浓咖啡，大脑一下子醒了过来。')

    scene('cease',V)
    factory(214,253,.94)
    calendar(476,49,.49,[27])
    stroke('M324 264H680',N,18)
    for x in (372,468):
        a.package(x,214,.36)
    dot(613,218,54,R)
    rect(584,207,58,22,3,W)
    end('停止','工厂传送带前出现停止标志，月历圈出了最后一天。','月底一到，生产线停了下来。')

    scene('cure',H)
    p.doctor(192,123,1.32)
    p.germ(408,153,.86)
    arrow(512,157,85)
    face(679,151,.99,'crop','smile')
    cross(550,157,1.43)
    end('治愈','医生面前有感冒病菌，通往健康笑脸的箭头被划掉。','感冒症状减轻和感冒彻底治好，要分清。')


def seventh():
    scene('chew',H)
    toast(154,152,.58)
    arrow(257,149,72)
    oval(493,157,128,74,R)
    oval(493,157,113,57,D)
    for x in range(417,573,40):
        for y in (107,179):
            rect(x,y,34,29,7,W)
    for x in (426,472,503,546,579):
        dot(x,156,9,Y)
    arrow(495,38,40,90)
    arrow(495,279,40,-90)
    end('咀嚼','面包在上下两排牙齿之间变成了小碎块。','牙齿一上一下，慢慢把食物嚼碎。')

    scene('exhaust',M)
    q.mountains(240,217,.92)
    for i,x in enumerate((333,452,571)):
        bust(x,181,.89,(G,B,T)[i],'crop','hurt')
        p.tear(x+42,152,.69)
    battery(496,69,.67,1)
    end('使筋疲力尽','翻过山的三人满头大汗，电量只剩一小格。','长途跋涉把大家的力气都耗光了。')

    scene('drown')
    a.palm(377,157,.98,8)
    for j,c in enumerate((B,N)):
        y=201+44*j
        path(f'M92 {y}q52 -45 104 0t104 0t104 0t104 0t104 0t104 0V291H92Z',c)
    a.alarm(615,106,.74)
    end('溺水','起伏的水面上只露出一只求救的手，旁边有警告标志。','水漫过头顶很危险，别独自游泳。')

    scene('clarify',V)
    bubble(192,134,1.12)
    mark(191,134,1.04)
    arrow(345,146,94)
    bubble(592,137,1.23)
    for i in range(3):
        stroke(f'M513 {102+34*i}h101',N,9)
        check(664,103+i*34,.35)
    end('解释清楚','第一个话框只有问号，第二个话框列出三条清晰的说明。','把疑问一条条解释清楚。')

    scene('offend',A)
    bust(211,138,1.22,P,'curl','laugh')
    bubble(409,106,1.06)
    face(414,109,.79,'crop','laugh')
    bolt(454,203,.58,R)
    a.angry(614,166,.72)
    end('冒犯','一个人笑着说笑话，另一个却皱起眉头。','自己觉得好笑，听的人却觉得受了冒犯。')

    scene('choke',H)
    toast(218,156,.77)
    bust(501,117,1.45,B,'crop','hurt')
    dot(502,190,18,Y)
    p.rays(495,211,.76)
    stroke('M564 155l46 -18M573 169l58 6M555 181l44 25',N,9)
    end('噎住','一块面包卡在喉咙处，吃东西的人痛苦地咳起来。','面包没咽下去，卡在嗓子里了。')

    scene('apologise',M)
    clock(169,101,.67,8,25)
    at(329,149,.94,22)
    bust(0,0,1.14,B,'crop','sad')
    close()
    bubble(425,77,.79)
    heart(428,80,.39)
    bust(610,131,1.28,G,'bob')
    end('道歉','时钟已经过点，迟到的人低头致歉，气泡里有一颗心。','迟到了，诚恳地向对方说声对不起。')

    scene('alert',N)
    moon(159,108,.81)
    police(383,133,1.28)
    eye(600,131,1.01,22)
    shine(595,90,.67,Y)
    end('警觉的','夜色中保安坚守岗位，放大的眼睛盯着周围。','夜班也要睁大眼睛留意动静。')

    scene('correspond',V)
    for x in (214,582):
        rect(x-105,56,210,218,7,W)
        bars(x,247,1.03,G if x==214 else B,x!=214)
    cross(400,164,1.35)
    end('相符','两页图表一升一降，中间打了红叉。','一份说上升，一份说下降，怎么也对不上。')

    scene('fulfil',M)
    bust(156,165,1,B,'braid')
    thought(340,116,1.03)
    p.doctor(335,92,.59)
    arrow(381,228,94)
    p.doctor(594,124,1.38)
    star(687,87,22)
    end('实现','女孩想象自己穿白大褂，长大后真的成了医生。','从脑海里的梦想，到眼前的现实。')

    c=scene('collaborate',H)
    bust(174,144,1.18,G,'bob')
    bust(625,139,1.21,B,'curl')
    phone(400,164,1.05)
    for i in range(4):
        rect(352+i%2*51,98+i//2*56,43,44,8,(R,G,B,P)[i])
    c.pencil((368,194),(234,229),w=22,reg=True)
    stroke('M553 221L451 160',SK,15)
    end('合作','两人从左右两边一起设计同一部手机里的应用界面。','你画图，我调位置，一起做出应用。')

    scene('recite',M)
    rect(149,39,482,154,8,G)
    bust(269,147,1.24,P,'braid','talk')
    bubble(473,109,1.14)
    for i in range(4):
        stroke(f'M417 {68+26*i}h{119-i%2*23}',N,7)
    book(446,236,155,R)
    end('背诵','学生站在黑板前说出四行诗，课本却合在一旁。','合上书，凭记忆把诗念出来。')

    scene('inquire')
    phone(191,160,.98)
    mark(199,145,1.16)
    talk(362,112,.67)
    block(484,91,191,178,B,4,3)
    for x in (506,552,598,644):
        star(x,59,18)
    coin(430,228,.65)
    end('询问','电话里出现问号，另一头是带星级的旅馆和金币。','想知道房价，就打电话去问。')

    scene('civilisation',H)
    sun(575,90,.81)
    path('M84 259L292 49 497 259Z',Y)
    path('M292 49L426 259H497Z',D)
    path('M380 264L549 125 712 264Z',T)
    path('M549 125L643 264H712Z',D)
    stroke('M93 277H715',B,19)
    end('文明','太阳照着两座古埃及金字塔，前方流过蓝色的河。','尼罗河畔的金字塔，见证了古埃及文明。')

    scene('starve',V)
    bust(313,125,1.43,B,'crop','hurt')
    stroke('M255 229L318 258 366 226',SK,26)
    bolt(310,250,.42,R)
    q.bowl(559,247,1.05,True)
    end('饿极了','一个人紧紧捂着肚子，眼前的碗却是空的。','肚子饿得咕咕叫，什么时候才开饭？')

    scene('tailor',M)
    bust(185,133,1.29,P,'bob')
    q.coat(547,152,.98,B)
    p.ring(303,180,20,T)
    p.ring(315,234,20,T)
    stroke('M322 185L435 226M334 230L433 152',N,9)
    dot(364,200,9,Y)
    end('裁缝','一把张开的剪刀贴着蓝夹克的袖口，裁缝正准备裁短。','量好袖长再动剪刀，这是裁缝的活。')

    scene('subscribe',A)
    calendar(96,84,.79,[2,9,16,23])
    arrow(416,167,74)
    for i in range(3):
        x=518+26*i
        rect(x,51+23*i,128,173,8,(P,B,N)[i])
    w.earth(632,165,.47)
    stroke('M598 233H665',W,8)
    end('订阅','每周同一天被标亮，旁边叠起几本画着地球的科学杂志。','订好一次，每个星期都能收到新一期。')

    scene('centimetre',V)
    table(207,87,279,191)
    rect(570,55,91,223,5,Y)
    for i in range(21):
        stroke(f'M570 {64+i*10}h{43 if i%5==0 else 19}',N,4)
    arrow(525,90,181,90,B,True)
    end('厘米','竖尺立在桌边，双向箭头从地面量到桌面。','量桌子有多高，常用厘米作单位。')

    scene('infer',A)
    bust(191,128,1.34,G,'bob','laugh')
    arrow(322,162,103)
    thought(562,138,1.28)
    envelope(562,128,.58,H)
    star(642,91,22)
    end('推断','从女孩的笑脸出发，箭头指向想象中的好消息。','没看见信的内容，看她笑就猜到是喜讯。')

    scene('digest',M)
    a.bottle(198,257,1.38)
    glass(288,198,.61)
    arrow(365,167,89)
    path('M539 44H576V108C702 51 726 256 586 252Q519 238 502 285L463 265Q495 197 537 194Q585 186 539 144Z',PINK)
    for i in range(6):
        dot(578+24*(i%3),155+i//3*35,13-i,W)
    end('消化','牛奶进入胃里，白色圆点逐渐变小。','喝下去后，身体还要把它分解吸收。')

    scene('amuse',H)
    for x in (155,288):
        dot(x,136,43,R)
    face(219,153,1.58,'curl','laugh',W)
    dot(220,158,22,R)
    path('M159 87L217 27 269 87Z',P)
    bow(224,252,G,.73)
    for x in (459,612):
        bust(x,146,1.19,B if x==459 else G,'crop','laugh')
    end('逗乐','红鼻子小丑戴着大领结，逗得两个孩子开怀大笑。','看看孩子笑成什么样，小丑把他们逗乐了。')

    scene('annoy',V)
    moon(142,87,.69)
    a.speaker(231,186,.86)
    for i in range(2):
        a.note(317+71*i,124+i*54,.67)
    a.angry(574,157,.89)
    end('惹恼','月亮升起后喇叭还在放音乐，邻居气得皱紧眉头。','夜里吵得睡不着，难怪邻居生气。')

    scene('millimetre',H)
    rect(112,103,99,117,7,N)
    rect(141,58,42,207,10,STEEL)
    rect(197,123,185,78,4,STEEL)
    for i in range(6):
        stroke(f'M{196+i*29} 124l26 76',N,6)
    arrow(429,123,78,90,B,True)
    rect(489,50,115,225,7,Y)
    for i in range(9):
        stroke(f'M489 {70+i*26}h{73 if i%5==0 else 33}',N,6)
    end('毫米','放大的螺丝杆两边对着细尺，两箭头间正好三小格。','很细的螺丝，看尺上最小的毫米刻度。')

    scene('behaviour',M)
    walker(196,274,.91,'M-90 -74L-14 -114H16L93 -77')
    arrow(323,162,109)
    walker(552,274,1.03,'M-31 -50L-15 -110H19L58 -145V-208','M-14 0V-52H14V0',B)
    check(692,169,.93)
    end('行为，表现','课堂上原来随意张开双手的学生现在站好举手。','看看上课时怎么做，就知道表现有没有进步。')

    scene('depress',S)
    q.cloud(252,111,.99,N,3)
    bust(554,127,1.35,B,'bob','sad')
    arrow(684,83,147,90,P)
    end('使情绪低落','乌云下着雨，一个人垂着嘴角，旁边箭头向下。','阴雨下个不停，心情也跟着沉了下去。')


def sage(x,y,s=1):
    at(x,y,s)
    path('M-112 160Q-120 64 -42 42H40Q128 68 107 160Z',D)
    path('M-66 54L35 160H63L-43 42ZM67 51L-34 160H-58L42 44Z',F)
    face(0,0,1.17,'crop')
    rect(-66,-70,132,39,7,N)
    rect(-40,-97,80,36,6,N)
    path('M-47 15Q-19 45 0 37Q27 40 47 15Q43 92 0 125Q-42 84 -47 15Z',STEEL)
    stroke('M-30 34Q0 5 30 34',N,9)
    close()


def scales(x,y,s=1):
    at(x,y,s)
    rect(-122,-94,244,94,22,G)
    rect(-149,-101,298,17,6,N)
    dot(0,-44,35,W)
    stroke('M0 -44L17 -60',R,8)
    close()


def eighth():
    scene('refresh',M)
    run(200,255,1.07,G)
    stroke('M638 240V57H501V74',N,13)
    rect(448,71,107,21,7,B)
    for i in range(5):
        drop(435+i*34,123+i%2*21,10)
    face(503,220,1.17,'crop','laugh')
    star(364,157,23)
    star(595,213,28)
    end('使神清气爽','跑步后在花洒下冲凉，脸上露出轻松的笑容。','冲去汗水，人又清爽起来。')

    scene('astonish',H)
    test_sheet(165,180,.79,1)
    arrow(264,183,97,-30)
    test_sheet(450,128,.86,3)
    face(636,163,1.46,'bob','shock')
    mark(706,73,.75,False,R)
    end('使惊讶','试卷从一题正确变成全对，老师惊讶地睁大眼睛。','进步这么快，老师都看呆了。')

    scene('analyse',V)
    for x in (168,260,352):
        rect(x-24,84,48,170,22,W)
        rect(x-17,145,34,100,17,B)
        rect(x-32,74,64,17,5,STEEL)
        drop(x,47,14)
    w.lens(546,77,.91)
    end('分析','三支试管里装着水样，显微镜已经准备好。','把水样带进实验室，看看里面有什么。')

    scene('calorie',M)
    dot(244,157,111,D)
    dot(244,147,105,'#ECAA5C')
    for x,y in ((198,101),(252,77),(301,117),(265,154),(200,172),(293,208),(233,222)):
        dot(x,y,13,D)
    arrow(393,159,80)
    w.flame(572,256,1.54)
    end('卡路里','巧克力饼干旁画出代表能量的红黄火焰。','饼干藏着能量，用卡路里来计量。')

    scene('rejuvenate')
    sun(246,95,.83)
    w.coast(209)
    oval(247,266,184,29,H)
    q.umbrella(173,193,.55)
    walker(369,274,1.13,'M-79 -159L-18 -111H18L77 -162',col=G)
    battery(598,145,.66)
    end('使恢复活力','海边阳光下，有人举起双臂，旁边电池满格。','海滩休息两天，整个人又充满了活力。')

    scene('gramme',H)
    w.wheat(172,271,.84,-10)
    w.wheat(209,271,.73,12)
    scales(482,278,1.04)
    q.bowl(479,179,.94,True)
    path('M379 94Q474 -2 582 94Q478 126 379 94Z',W)
    end('克','麦穗旁，盛着一小堆面粉的碗放在厨房秤上。','做点心时一点点加面粉，按克来称。')

    scene('confucius',M)
    sage(332,130,1)
    for i in range(9):
        rect(456+i*20,68,17,180,6,Y)
    for y in (100,216):
        stroke(f'M452 {y}H639',D,7)
    end('孔子','戴古冠、留长须的老师身边立着一卷竹简。','想起两千多年前用竹简授课的孔子。')

    scene('kilogramme')
    scales(349,278,1.09)
    for x,y in ((255,132),(349,132),(440,132),(305,83),(396,83)):
        w.apple(x,y,.86)
    w.weight(610,181,.97)
    end('千克，公斤','秤盘上摞着一堆苹果，旁边放着大砝码。','买一公斤苹果，指的就是一千克。')

    scene('confucianism',H)
    sage(198,142,.82)
    open_book(376,173,.66)
    heart(551,75,.54)
    bust(527,159,1.05,G,'elder')
    bust(650,181,.84,B,'braid')
    end('儒家思想','孔子和书卷旁，孩子与长辈靠在一起，头顶有爱心。','从孔子的教导，想到家庭中的敬老与关爱。')

    scene('former',V)
    rect(108,55,246,146,6,G)
    bust(194,145,1.15,P,'bob')
    arrow(440,111,96,180)
    envelope(462,214,.68)
    bust(628,154,1.09,B,'crop')
    end('以前的','回望箭头指向黑板前的老师，一封信把师生连在一起。','现在还写信给我的，是以前教过我的老师。')

    scene('beneath',A)
    table(179,63,436,219)
    oval(407,228,106,45,Y)
    cat(358,213,.99)
    for x in (339,378):
        dot(x,212,9,Y)
        stroke(f'M{x-7} 211q7 8 14 0',N,4)
    arrow(542,122,88,90,B)
    end('在……下方','小猫闭眼蜷在桌面正下方，两边是桌腿。','顺着桌面往下看，猫就在底下。')

    scene('prior',M)
    calendar(101,68,.86,[8],G)
    clock(351,232,.4,10)
    arrow(516,143,71,180,B)
    envelope(622,152,.61)
    cross(689,205,.86)
    end('在先的','新的邀请送来时，日历上已经标好一个约会。','新邀请到来之前，已经先和别人约好了。')

    scene('alongside',S)
    for j in range(5):
        for i in range(5):
            rect(117+i*104+j%2*45,39+j*46,99,41,4,'#DB906A')
    bike(414,214,1.1,G)
    end('在……旁边','一辆绿色自行车紧挨砖墙停着，车身与墙平行。','车轮顺着砖墙排开，车就停在墙边。')

    c=scene('behalf',H)
    bust(171,121,1.32,N,tie=True)
    arrow(287,116,83)
    bust(454,130,1.07,P,'bob')
    envelope(568,211,.75)
    c.pencil((562,207),(678,63),w=26,reg=True)
    end('代表','经理把写信的任务交给同事，同事拿起笔代他写信。','落笔的是我，表达的是经理的意思。')

    scene('aboard')
    w.cloud(141,90,.76)
    plane(404,165,1.2,0)
    for i in range(8):
        face(253+i*34.8,158,.28,'crop' if i%2 else 'bob')
    check(669,79,1.01)
    end('在飞机上','机身一排舷窗里都露出乘客的脸，右上角打了勾。','从舷窗看见大家都坐好了，已经全员登机。')


def draw():
    first()
    second()
    third()
    fourth()
    fifth()
    sixth()
    seventh()
    eighth()
