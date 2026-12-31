"""Concrete visual stories for abstract vocabulary in the senior school examples."""
from common import end, oval, path, rect, close
from basic500.ideas import (
    N, R, G, Y, B, L, W, D, P, S, M, H, V, A, K, scene, at, dot, stroke, arrow,
    house, sun, moon, heads, check, cross, cat, book, calendar, clock, coin, cash,
    shop, heart, bolt, tree, bank, flag,
)
from basic500.living import star, flower, drop, bird
from basic500.places import walker, car, train, run, gold_cup, bag, crown, boat
from basic500.objects import screen, photo, shoe, bow
from school500.people import (
    SKIN, TAN, PINK, GREY, HAIR, face, bust, ring, speech, rays, page, plus,
    germ, doctor, bed, mic, curtains, soccer, note, magnifier, thought, tear,
)
from school500.world import skyline, earth, apple, broccoli, waves, phone
from school500.actions import fist, envelope, sprout
from school500.qualities import mountains, gown, open_book

ORANGE = '#F18225'
TEAL = '#09817D'


def pentagram(x,y,r=30,c=Y):
    at(x,y,r/30)
    path('M0 -31L10 -11 32 -9 16 7 20 29 0 18 -20 29 -16 7 -32 -9 -10 -11Z',c)
    close()


def rating(x,y,s=1,n=5):
    at(x,y,s)
    rect(-186,-39,372,78,23,N)
    for i in range(5):
        pentagram(70*i-140,0,27,Y if i<n else GREY)
    close()


def capsule(x,y,s=1,a=-32):
    at(x,y,s,a)
    rect(-93,-37,186,74,37,N)
    rect(-86,-30,172,60,30,W)
    path('M0 -30H56A30 30 0 0 1 56 30H0Z',R)
    stroke('M-62 -14H-30',S,9)
    close()


def ban(x,y,r=110):
    ring(x,y,r,R)
    k=r*.7
    stroke(f'M{x-k} {y-k}l{k*2} {k*2}',R,r*.15)


def door(x,y,s=1):
    at(x,y,s)
    rect(-76,-200,152,200,7,N)
    rect(-63,-187,126,187,2,W)
    path('M-63 -187L12 -164V19L-63 0Z',D)
    dot(-6,-74,8,Y)
    close()


def balance(x,y,s=1,tilt=0):
    at(x,y,s)
    stroke('M0 -55V99',N,16)
    rect(-70,89,140,22,6,N)
    stroke(f'M-113 {-60-tilt}L113 {-60+tilt}',N,11)
    dot(0,-60,14,Y)
    for i in (-1,1):
        at(i*113,tilt*i)
        stroke('M-52 37L0 -60 52 37',D,6)
        path('M-57 32H57Q49 76 0 76Q-49 76 -57 32Z',ORANGE)
        close()
    close()


def pencil(x,y,s=1,a=35):
    at(x,y,s,a)
    rect(-14,-86,28,142,5,Y)
    rect(-14,-90,28,25,4,R)
    rect(-14,-70,28,10,1,N)
    path('M-14 56H14L0 92Z',SKIN)
    path('M-6 76H6L0 92Z',N)
    close()


def signature(x,y,s=1):
    at(x,y,s)
    stroke('M-43 9C1 -44 -22 38 -29 13S-9 -18 -7 1S12 -13 16 0Q19 13 43 0',B,6)
    close()


def arm(x,y,x2,y2,col,skin=SKIN,w=25):
    stroke(f'M{x} {y}L{x2} {y2}',col,w)
    dot(x2,y2,w*.6,skin)


def water(y=224):
    path(f'M64 {y}'+('q42 -23 84 0t84 0'*4)+'v66H64Z',B)
    for x in (115,390,610):
        stroke(f'M{x} {y+30}h66',S,8)


def office(x,y,s=1,col=B):
    at(x,y,s)
    rect(-86,-204,172,204,5,col)
    for i in range(3):
        for j in range(3):
            rect(i*50-64,j*42-184,29,22,4,S)
    rect(-28,-51,56,51,3,N)
    stroke('M-99 0H99',N,11)
    close()


def goal(x,y,s=1):
    for r,c in ((113,R),(89,W),(66,R),(42,W),(19,R)):
        dot(x,y,r*s,c)


def bulb(x,y,s=1):
    at(x,y,s)
    dot(0,-12,56,Y)
    path('M-44 17H44L23 57H-23Z',Y)
    stroke('M-22 59H22M-15 74H15',N,10)
    stroke('M0 36V5L-16 -8M0 5L16 -8',ORANGE,8)
    stroke('M-75 -12H-97M75 -12H97M-56 -62L-74 -80M56 -62L74 -80M0 -86V-100',ORANGE,8)
    close()


def fence(x,y,s=1):
    at(x,y,s)
    rect(-108,-68,216,24,4,D)
    for i in (-2,-1,0,1,2):
        path(f'M{i*42-15} 0v-94l15 -19 15 19v94Z',W)
        dot(i*42,-55,4,D)
    close()


def first():
    scene('evidence',M)
    page(266,158,1.32)
    capsule(290,171,1.05)
    magnifier(294,167,1.05)
    arrow(436,158,87)
    heart(620,152,.77)
    cross(630,216,.9)
    end('证据','放大镜检查药丸和报告，指向心脏的箭头旁打了叉。','要说药物伤身，先找出能证明的线索。')

    scene('opportunity',V)
    walker(203,268,1.03,col=G)
    arrow(288,191,137)
    door(551,267,1.15)
    star(609,117,36,Y)
    star(691,66,21,ORANGE)
    end('机会','一个人走向敞开的门，门里闪出金光。','敞开的门就是抓住机会的时刻。')

    scene('administration',S)
    plus(151,81,.95)
    doctor(217,179,.98)
    calendar(329,57,.91,[0,1,4,9,17,18,24],B)
    pencil(650,175,1.06)
    end('管理工作','医院标记旁的工作人员正用铅笔在日历上排班。','把医院里谁值哪天的班安排好。')

    scene('campaign',H)
    skyline(451,212,.8)
    for i,col in enumerate([P,R,B]):
        walker(166+i*206,272,.76,'M-51 -150L-19 -112M19 -112L53 -136',col=col)
        sprout(231+i*206,277,.85)
    tree(692,222,.87)
    end('有组织的活动','城市里三位志愿者一齐举手，身旁各有一棵幼苗。','号召大家一起参加城市植树活动。')

    scene('decade',S)
    for i in range(10):
        calendar(84+64*i,35,.15,[0])
    coin(194,191,.88)
    arrow(305,186,139)
    coin(543,191,.84)
    coin(635,191,.84)
    end('十年','一排十本年历下，原来一枚金币的价签变成两枚。','十本年历翻过，价格刚好翻了一倍。')

    scene('scene',H)
    car(238,242,1,B)
    rect(201,77,34,24,5,R)
    rect(235,77,34,24,5,B)
    rays(268,80,.75)
    for x in (465,644):
        path(f'M{x-42} 265l31 -137h22l31 137Z',ORANGE)
        rect(x-50,256,100,17,5,N)
        rect(x-23,192,46,20,3,W)
    stroke('M395 126L711 87',N,28)
    for i in range(7):
        stroke(f'M{410+47*i} {134-i*6}l10 -20',Y,14)
    end('事发现场','警车停在拉了黄黑警戒带、摆着路锥的区域旁。','警车抵达，警戒带圈出事发地点。')

    scene('approach',M)
    walker(173,267,1.07,col=G)
    arrow(282,198,206)
    walker(600,267,.92)
    speech(459,79,.88,W,-1)
    end('走近','左边的行人正沿箭头走近右边正在说话的人。','先走到别人身边，再开口问路。')

    scene('firm',V)
    office(268,264,1.1)
    balance(523,152,.93)
    end('公司，事务所','一幢小办公楼旁放着象征法律的天平。','想象一群律师在同一家事务所办公。')

    scene('theory',H)
    rect(246,39,449,222,17,TEAL)
    for j in range(4):
        stroke(f'M282 {75+49*j}Q453 {79+65*j} 638 {75+49*j}',M,4)
    for i in range(7):
        stroke(f'M{289+57*i} 60q{(3-i)*14} 82 0 177',M,4)
    earth(456,134,.61)
    clock(626,187,.51,2,10)
    bust(177,156,1.13,P,'elder','talk')
    arm(221,232,329,159,P)
    end('理论','老师在黑板上画出弯曲的网格、地球和时钟。','一套解释时空关系的想法，就是理论。')

    scene('candidate',V)
    for i,col in enumerate([B,G,P]):
        bust(209+i*191,132,1.27,col,['crop','bob','curl'][i],skin=[SKIN,TAN,SKIN][i])
    check(400,248,.95,W)
    pentagram(488,59,31)
    end('候选人','三位求职者并排站立，中间的人身旁有星星和对勾。','在几位人选中找出最合适的一位。')

    scene('range',M)
    path('M142 66H226V151Q309 164 306 215H142Z',D)
    rect(136,210,178,23,7,N)
    shoe(421,196,.44)
    path('M531 143Q586 193 601 166Q702 158 697 219H588L554 174 549 230H530Z',PINK)
    stroke('M109 253H717',D,12)
    end('种类，范围','货架上一字排开长靴、运动鞋和高跟鞋。','从长靴到高跟鞋，各式鞋款任你挑。')

    scene('reality',A)
    bust(162,164,1.12,B,'bob','worried')
    thought(362,115,1.13)
    clock(348,108,.49,1,5)
    clock(610,168,.88,11,58)
    rays(688,91,.7)
    end('实际情况','女孩想象才刚过一点，眼前的时钟却已接近十二点。','想象时间还很多，现实却已快到截止时间。')

    scene('violence',H)
    fist(298,160,1.25)
    fist(502,160,1.25,180)
    ban(400,160,119)
    end('暴力','两只挥向对方的拳头上盖着禁止标志。','看到拳头相向，就要制止暴力。')

    scene('agreement',M)
    office(148,251,.74)
    office(652,251,.74,TEAL)
    page(400,159,1.38)
    signature(350,252,.83)
    signature(446,253,.84)
    check(466,128,1.05)
    end('协议','两家公司之间摆着同一份文件，下方有双方签名。','两家公司都签了字，就达成协议。')

    scene('victim',S)
    house(177,232,1.07)
    bust(334,157,.98,P,'curl','worried')
    bust(591,158,1.08,R,'bob')
    arm(551,220,480,194,R)
    rect(412,161,88,57,7,D)
    apple(434,151,.42)
    broccoli(477,139,.5)
    water()
    end('受害者','洪水淹到房门，志愿者向被困者递出一箱食物。','被洪水围困的人正等待救援。')

    scene('client',H)
    bust(194,156,1.14,G,'curl','talk',TAN,True)
    speech(340,84,.86)
    arrow(293,203,99)
    photo(506,186,.87)
    pencil(635,159,1.1)
    end('客户','一位戴领带的客户正说话，箭头指向待修改的设计稿。','提出设计要求、等你交稿的人。')

    scene('concept',S)
    tree(263,276,1.37)
    apple(396,92,.72)
    arrow(396,146,99,90)
    oval(395,273,49,9,K)
    bust(568,160,1.09,B,'bob','talk')
    bulb(669,86,.58)
    end('概念','老师用苹果往下落的动作解释重力，旁边亮起灯泡。','从苹果落下这件事理解重力的概念。')

    scene('conflict',V)
    for x,i,h,c in [(183,1,'crop',B),(617,-1,'bob',P)]:
        bust(x,149,1.19,c,h,'worried')
        arm(x+54*i,235,x+126*i,166,c)
    fence(400,277,1.14)
    bolt(400,91,.65,R)
    end('争执，冲突','两位邻居从两侧指向同一道栅栏，中间有一道闪电。','双方为栅栏争得像闪电碰撞一样。')

    scene('contract',S)
    page(368,159,1.46)
    signature(349,259,1.1)
    pencil(478,167,1.23,32)
    for y in (64,182):
        calendar(586,y,.32,[0,27],B)
    end('合同','一支笔正落在合同签名处，旁边放着两本年历。','落笔签名，约定今后两年的工作。')

    scene('demand',H)
    car(263,252,1.22,TEAL)
    bolt(265,180,.43,Y)
    for i in range(3):
        for j in range(i+1):
            heads(489+i*79,256-j*57,.54,N)
    arrow(449,139,190,-32)
    end('需求','电动汽车旁，想买车的人一列比一列多，箭头上扬。','想买电动车的人越多，需求就越大。')

    scene('facility',M)
    stroke('M211 277V65H305',N,13)
    rect(265,44,138,80,6,W)
    stroke('M298 130L321 192H349L374 130M333 131V190',B,5)
    stroke('M287 128H380',R,13)
    rect(477,105,192,169,6,W)
    rect(489,117,168,157,5,G)
    for i in range(4):
        stroke(f'M{518+i*39} 120V270',M,4)
    soccer(526,239,1.16)
    end('设施','运动场上装有篮球架和足球门，门前放着足球。','运动场里供人使用的球架和球门。')

    scene('leadership',S)
    for i,c in enumerate([P,B,G]):
        walker(158+126*i,268,.76,col=c)
    walker(565,267,1.16,'M-64 -111L-19 -112M19 -112L96 -162',col=R)
    arrow(184,79,231,0,G)
    end('领导力','领队伸手指出前进方向，身后队员整齐跟进。','让大家知道该往哪里走，队伍就稳了。')

    scene('principle',V)
    bust(181,155,1.11,G,'curl')
    bust(623,155,1.11,B,'bob')
    cash(400,157,.55)
    ban(400,157,107)
    end('原则','两位朋友之间的钞票被禁止符号圈住。','即使是好朋友也坚持不借钱的准则。')

    scene('aspect',S)
    dot(323,159,121,W)
    path('M323 159V38A121 121 0 1 0 444 159Z',B)
    path('M323 159L220 222A121 121 0 0 0 444 159Z',TEAL)
    path('M339 143V22A121 121 0 0 1 460 143Z',Y)
    arrow(550,93,88,180)
    coin(631,95,.81)
    end('方面','圆形图表中单独抽出一块，金币旁的箭头指向这一块。','整个项目分成许多方面，成本只是其中之一。')


def panel(x,y,s=1):
    at(x,y,s)
    rect(-152,-85,304,170,12,D)
    rect(-143,-76,286,152,7,TEAL)
    close()


def trios(x,y,s=1,mood='smile'):
    at(x,y,s)
    for i,(h,c) in enumerate(zip(('crop','bob','curl'),(P,B,G))):
        bust(132*(i-1),0,1,c,h,mood,TAN if i==2 else SKIN)
    close()


def gear(x,y,s=1):
    at(x,y,s)
    for a in range(0,180,45):
        at(0,0,1,a)
        rect(-17,-86,34,172,4,N)
        close()
    ring(0,0,50,N)
    dot(0,0,62,N)
    dot(0,0,29,W)
    close()


def spare(x,y,s=1):
    heads(x,y,s,GREY)
    cross(x,y-35*s,.55*s)


def second():
    scene('failure',A)
    goal(512,135,.92)
    arrow(291,277,194,0,N)
    bust(190,148,1.16,B,'curl','sad')
    cross(661,212,1.15)
    end('失败','箭落在靶子下面，旁边的人垂下了眉毛。','这一箭没中，下次再瞄准。')

    scene('comment',V)
    photo(400,113,1.14)
    speech(402,243,1.04)
    heart(573,230,.58)
    face(260,243,.77,'bob')
    end('评论','照片下有一个头像和一条对话气泡，旁边飘出红心。','在照片下面留一句暖心的话。')

    scene('document',S)
    page(342,154,1.32,-8,B)
    page(386,167,1.39)
    signature(374,267,1.2)
    pencil(492,188,1.06,43)
    envelope(622,118,.61)
    end('文件','几张纸上有整齐的文字行和签名，旁边是铅笔与信封。','签好字，装进信封寄出去。')

    scene('reaction',H)
    speech(209,137,1.37)
    arrow(330,161,96)
    face(571,162,1.98,'curl','laugh',TAN)
    rays(668,103,.95)
    end('反应','说话气泡通过箭头指向一张开怀大笑的脸。','听到一句话，立刻笑出声。')

    scene('perspective',M)
    earth(392,161,1.05)
    face(147,98,.96,'bob')
    face(647,214,.96,'crop')
    arrow(221,99,69,22)
    arrow(566,217,70,198)
    end('视角，看法','两个人从不同方向看同一个地球，箭头指向不同位置。','换个地方看世界，就有另一种视角。')

    scene('context',V)
    rect(132,37,536,244,15,W)
    for i in range(5):
        for j in range(5):
            rect(159+j*98,64+i*40,79 if (i+j)%2 else 83,23,6,Y if i==j==2 else GREY)
    arrow(256,155,80)
    arrow(541,155,78,180)
    end('上下文','一段文字中有一个黄色词块，两侧的箭头都指向它。','看看前后的词，就能猜中间的生词。')

    scene('committee',S)
    trios(400,113,.98)
    oval(400,223,267,62,D)
    page(400,216,.56,90)
    pencil(527,219,.49,60)
    end('委员会','三位委员围坐在椭圆桌旁，桌中央摆着一份计划。','围着一张桌子共同商量学校大事。')

    scene('function',M)
    heart(401,160,1.25)
    for i in (0,180):
        at(400,163,1,i)
        stroke('M-66 -79C-284 -208 -275 174 -102 70',R if not i else B,18)
        arrow(-157,94,59,-23,R if not i else B)
        close()
    stroke('M332 150H373L391 114 413 178 433 150H467',W)
    end('功能','红蓝两条循环箭头连接一颗跳动的心脏。','心脏不停地把血泵出去，这就是它的功能。')

    scene('justice',H)
    balance(400,169,1.16)
    for x in (269,531):
        heads(x,193,.75,B)
    end('公正','一架天平两端各站一人，两边一样高。','法律的天平对每个人都一样平。')

    scene('abuse',V)
    for i in range(6):
        capsule(351+(i%2)*98,107+i//2*55,.48,(-1)**i*22)
    ban(400,161,122)
    end('滥用','许多散落的药丸被一个红色禁止标志盖住。','药物不能随意大量使用。')

    scene('session',M)
    calendar(102,59,.88,[1,8,15,22])
    panel(569,112,.98)
    clock(571,112,.54,6,0)
    for x in (481,572,663):
        heads(x,279,.76,B)
    end('一次培训','日历每周同一天被标出，三名学员面对挂钟和黑板。','每周二下班后，大家来上一节培训课。')

    scene('consequence',V)
    moon(200,138,.82)
    cross(215,171,1.18)
    arrow(318,163,119)
    face(579,168,1.78,'bob','hurt')
    stroke('M526 185h34M597 185h34',P,9)
    end('后果','被打叉的月亮旁，箭头指向眼下发黑的疲惫面孔。','熬夜之后，黑眼圈就出现了。')

    scene('breast',M)
    bird(347,157,D,HAIR,1.27)
    oval(413,178,41,58,ORANGE)
    arrow(624,188,149,180)
    end('鸟的胸部','箭头指向知更鸟喙下、翅膀前方的一片橙色羽毛。','认知更鸟，就看它鲜橙色的胸脯。')

    scene('theme',H)
    stroke('M115 65Q400 201 685 65',N,6)
    for i in range(9):
        path(f'M{140+i*65} {120-3.3*(i-4)**2}l26 47 25 -47Z',[P,G,B][i%3])
    bust(230,186,.93,B,'braid')
    bust(571,186,.93,P,'curl')
    heart(400,126,1.05)
    stroke('M268 251Q402 187 533 251',SKIN,20)
    end('主题','彩旗下的两位同学手拉手，一颗大红心在正中间。','校园节所有活动都围绕友谊展开。')

    scene('union',S)
    panel(395,143,1.35)
    trios(398,146,1.07)
    stroke('M216 254Q400 305 584 254',ORANGE,28)
    open_book(399,242,.6)
    end('工会','三位老师并肩站在黑板前，一条金色弧线把大家连起来。','教师们联合起来，一起表达诉求。')

    scene('outcome',M)
    doctor(223,135,1.27)
    arrow(341,163,93)
    page(553,151,1.32)
    check(583,213,1.35)
    end('结果','从医生指向检查报告的箭头落在一个绿色对勾旁。','检查结束后，等的就是这一纸结果。')

    scene('extent',H)
    speech(187,122,1.07)
    rect(309,119,341,76,14,N)
    for i in range(5):
        rect(317+65*i,128,59,58,8,G if i<3 else W)
    check(409,157,.85,W)
    arrow(508,253,51,-90)
    end('程度','意见气泡旁的五格刻度只填满三格，箭头标出停止处。','赞同到这里，还没有完全赞同。')

    scene('component',S)
    car(296,248,1.32,B)
    gear(615,132,1.03)
    arrow(529,167,68,149)
    end('组成部件','一枚放大的齿轮通过箭头指向汽车前部。','小零件装进车里，整辆车才能运转。')

    scene('contribution',M)
    trios(242,138,.84)
    for i,c in enumerate([P,B,G]):
        rect(466+i*71,204,65,65,6,c)
    rect(537,134,65,65,6,Y)
    arrow(423,153,88)
    rays(616,123,.84)
    end('贡献','队员们共同搭起积木台，箭头指向最后添上的黄色积木。','每人添一块，团队的成果就更高。')

    scene('capacity',V)
    for i in range(3):
        for j in range(7):
            x,y=147+j*83,52+79*i
            rect(x-34,y,68,64,12,B)
            heads(x,y+54,.54,W)
    stroke('M102 272H689',N,11)
    end('容纳量','三排座位全部坐满，每把椅子都对应一个人。','数数满座时能坐下多少人。')

    scene('relief',A)
    face(248,164,1.86,'bob','laugh')
    stroke('M294 211q87 40 111 12M326 195q71 17 88 -8',W,11)
    trios(560,157,.72)
    check(557,76,.94)
    end('宽慰','三位朋友平安地站在一起，女孩笑着长舒一口气。','听见大家平安，心里那块石头落地了。')

    scene('rating',S)
    shop(399,262,.88)
    rating(400,76,1.24)
    end('评分','店铺上方的深色评分栏中五颗星全部亮起。','五颗星都亮了，这家店得了满分。')

    scene('motion',V)
    train(229,147,.99)
    for i in range(3):
        stroke(f'M{79+24*i} {171+i*30}H201',B,9)
    stroke('M249 88Q296 51 348 88T449 88T550 88',P,11)
    end('运动，晃动','火车身旁有速度线，车顶上有上下起伏的波浪线。','车轮一动，坐在车里也跟着晃。')

    scene('gender',S)
    rect(202,39,396,238,17,W)
    heads(270,146,.98,N)
    stroke('M349 85H554M349 128H481',GREY,15)
    ring(322,207,29,P)
    stroke('M322 236V266M303 252H341',P,7)
    ring(451,225,29,TEAL)
    stroke('M472 204L509 167V197M479 167H509',TEAL,7)
    end('性别','个人信息表上，头像和两行资料下面有性别符号。','填写个人资料时辨认这一栏的符号。')


def pump(x,y,s=1):
    at(x,y,s)
    stroke('M39 -26C109 -20 79 112 111 67Q129 42 111 -34L88 -65',N,12)
    rect(-63,-96,126,192,15,R)
    rect(-50,-77,100,76,8,W)
    stroke('M-73 96H73',N,16)
    drop(0,-35,17)
    close()


def mug(x,y,s=1):
    at(x,y,s)
    ring(63,6,40,ORANGE)
    rect(-70,-74,140,171,12,ORANGE)
    for x in (-39,0,39):
        rect(x,-35,14,109,7,Y)
    for x in (-51,-19,12,47):
        dot(x,-66,26,W)
    dot(-16,-80,29,W)
    close()


def lectern(x,y,s=1):
    at(x,y,s)
    rect(-107,8,214,70,6,D)
    stroke('M-121 0H121',HAIR,15)
    stroke('M73 -5L61 -57',N,7)
    dot(58,-58,14,N)
    close()


def cap(x,y,s=1):
    at(x,y,s)
    rect(-62,0,124,39,6,N)
    path('M-97 -5L0 -39 97 -5 0 26Z',N)
    stroke('M77 2V52',Y,8)
    dot(77,54,10,Y)
    close()


def third():
    scene('tank',H)
    car(286,246,1.15)
    pump(603,153,1.03)
    stroke('M538 184Q492 257 461 217L421 187',N,12)
    ring(410,182,19,Y)
    arrow(462,74,74,112)
    end('油箱','加油管接到汽车的加油口，箭头指向储油位置。','车要跑远路，先把这里加满油。')

    scene('coverage',S)
    screen(508,152,359,213,M,True)
    soccer(494,145,1.65)
    bust(205,145,1.22,B,'bob','talk')
    mic(280,183,.89,19)
    end('新闻报道','记者拿着麦克风，身旁的电视屏幕上是足球画面。','把球赛现场讲给电视观众听。')

    scene('bond',V)
    bust(182,149,1.19,B,'crop')
    bust(618,149,1.19,G,'curl',skin=TAN)
    for x,c in [(351,B),(449,G)]:
        at(x,154,1,-31)
        rect(-90,-47,180,94,45,c)
        rect(-72,-29,144,58,28,V)
        close()
    heart(401,149,.46)
    end('纽带','两位朋友之间有两只交叠的链环，连接处是一颗心。','共同的经历把两颗心连在一起。')

    scene('expectation',A)
    bust(168,171,1.02,G,'bob','sad')
    thought(366,122,1.19)
    rating(355,113,.55)
    screen(617,164,213,147,V)
    rating(618,162,.45,2)
    end('期望','女孩心里想象着五星电影，眼前的屏幕却只显示两星。','心里盼着五星，实际只有两星。')

    scene('beer',S)
    mug(300,160,1.23)
    drop(186,161,13)
    rect(478,213,205,48,21,ORANGE)
    rect(467,182,224,42,18,D)
    stroke('M476 178L522 187 566 171 615 185 683 167',G,14)
    path('M475 161Q485 40 685 121L690 161Z',Y)
    end('啤酒','一杯冒着白色泡沫的金黄啤酒放在汉堡旁。','大把手的玻璃杯里，金色酒液顶着白沫。')

    scene('minister',V)
    bank(273,237,.84)
    bust(500,107,1.12,N,'bob','talk',TAN,True)
    lectern(500,203,1.07)
    open_book(500,244,.37)
    end('部长','政府大楼旁，教育部长正站在带有书本图案的讲台后发言。','代表教育部门宣布新计划的人。')

    scene('intervention',M)
    bust(252,143,.91,Y,'braid','worried')
    bust(538,114,1.25,G,'bob','talk')
    arm(480,218,383,187,G)
    open_book(359,238,.67)
    pencil(404,160,.74)
    end('干预','孩子读书遇到困难，老师伸手用笔指出书上的一行。','刚遇到困难就及时伸手帮助。')

    scene('incident',S)
    for x in (165,620):
        rect(x,78,62,202,5,D)
        rect(x-12,62,86,22,5,HAIR)
    stroke('M178 76H661',N,20)
    walker(316,258,.73)
    soccer(442,249,.83)
    bag(520,266,B,.88)
    rays(457,185,.78)
    end('小事件','校门下，足球滚到书包旁，几根红线标出意外发生处。','校门口突然发生了一件小插曲。')

    scene('bomb',H)
    oval(396,258,155,25,D)
    dot(380,166,86,N)
    rect(353,65,54,38,9,N)
    stroke('M382 69Q389 30 449 50',D,10)
    oval(349,131,17,24,GREY)
    stroke('M126 236L669 182',Y,32)
    for i in range(12):
        stroke(f'M{135+i*46} {248-i*4.6}l12 -24',N,14)
    end('炸弹','一枚旧式黑色炸弹前横着黄黑警戒带。','发现遗留炸弹，远离警戒区域。')

    scene('tone',V)
    phone(248,162,.94)
    path('M316 130L389 104 370 46 666 67 628 129 682 222 411 191 376 248 375 168Z',R)
    waves(412,133,1.22)
    end('语气','手机里跳出尖角的红色消息框，里面是剧烈起伏的声波。','同一句话，用生气的语气说就带了刺。')

    scene('alternative',H)
    walker(159,260,1.03,col=B)
    stroke('M232 165H356V88H519M356 165V242H519',N,16)
    cross(485,87,1.09)
    arrow(392,242,116,0,G)
    house(609,244,.93)
    end('其他选择','行人面对岔路，一条路被叉号挡住，另一条通回家里。','旅行的路走不通，只剩回家这一种选择。')

    scene('column',S)
    path('M129 86L400 27 671 86Z',B)
    for i in range(4):
        x=197+135*i
        rect(x-38,90,76,185,4,W)
        for j in (-1,0,1):
            stroke(f'M{x+j*18} 128V251',GREY,6)
        rect(x-49,90,98,25,7,N)
        rect(x-49,260,98,24,5,N)
    arrow(76,182,73)
    end('柱子','四根有纵向凹槽的石柱撑起屋顶，箭头指向最左一根。','从台基一直撑到屋顶的长石柱。')

    scene('interaction',A)
    bust(215,150,1.2,G,'bob','laugh')
    bust(584,191,.82,Y,'baby','laugh')
    arrow(326,146,161,0,B,True)
    speech(387,65,.72)
    heart(421,225,.57)
    end('互动','家长与婴儿互相微笑，中间有双向箭头和说话气泡。','你笑一下，宝宝也笑一下。')

    scene('personality',M)
    bust(369,147,1.25,R,'curl','laugh',TAN)
    arm(424,230,488,129,R,TAN)
    rays(505,116,.81,ORANGE)
    speech(615,156,.91,W,1,False)
    heart(616,155,.39)
    sun(178,133,1.09)
    end('性格','笑容灿烂的人主动挥手问候，旁边有太阳和爱心。','像太阳一样热情，见人就笑着打招呼。')

    scene('agenda',S)
    rect(252,36,309,250,16,W)
    for i in range(3):
        y=86+i*74
        dot(309,y,28,[Y,B,P][i])
        stroke(f'M365 {y}H516',N,14)
    coin(309,86,.47)
    arrow(129,86,107)
    end('议程','会议清单分三行，箭头指向第一行的金币图标。','按顺序讨论，第一项先谈预算。')

    scene('expense',H)
    calendar(95,81,.64,[0])
    house(568,248,1.17)
    coin(344,112,.74)
    arrow(339,201,104)
    end('开支','月历旁一枚金币沿箭头流向房子。','每月付出去的房租是一笔大开支。')

    scene('initiative',S)
    bust(257,150,1.19,P,'bob')
    arm(306,233,399,193,P)
    stroke('M370 234L464 103',N,26)
    path('M442 120Q403 43 471 42L458 82 492 96 514 56Q550 135 452 134Z',N)
    gear(601,183,.94)
    bulb(159,96,.71)
    end('主动性','女孩自己想到办法，拿起扳手准备修好齿轮。','没人催促，自己先动手解决问题。')

    scene('transition',M)
    house(182,254,.91)
    arrow(293,123,134)
    office(575,260,1.05,TEAL)
    open_book(576,128,.5)
    walker(383,264,.44)
    end('转变','孩子从一所小学校走向有书本标志的大教学楼。','从小学迈进初中，进入新阶段。')

    scene('resistance',A)
    page(207,150,1.19)
    arrow(308,156,77)
    trios(563,169,.8,'worried')
    cross(512,80,1.01)
    end('抵制','新规文件指向一群人，大家面前举起红叉。','新规定一出来，大家一起表示反对。')

    scene('exposure',H)
    sun(218,105,1.18)
    bust(514,159,1.13,G,'crop','hurt')
    for i in range(3):
        arrow(313,70+i*44,97,22,ORANGE)
    for x in (485,543):
        dot(x,174,12,R)
    end('暴露，日晒','几束阳光直照在没有遮挡的脸上，双颊晒得通红。','在太阳底下待太久，脸都晒红了。')

    scene('foundation',S)
    house(411,211,1.08)
    rect(217,209,388,57,4,GREY)
    for i in range(8):
        dot(242+i*46,236,9,N)
    rect(148,267,522,25,5,D)
    arrow(97,232,98)
    end('地基','房子下有厚厚的灰色混凝土层，箭头指向它。','盖房子先打好下面这一层。')

    scene('occasion',V)
    gown(399,166,R)
    bow(402,172,Y,.31)
    for x in (164,634):
        stroke(f'M{x} 134q18 58 0 121',N,4)
        oval(x,99,42,64,P if x==164 else G)
        star(x-15,78,12,W)
    end('特别的场合','两只庆典气球之间挂着一条系金蝴蝶结的红裙子。','到了值得庆祝的日子才穿这条裙子。')

    scene('discipline',M)
    panel(400,88, .77)
    check(400,83,.96,W)
    for i in range(4):
        x=172+152*i
        bust(x,195,.75,B,['crop','bob','curl','braid'][i])
        open_book(x,260,.46)
    end('纪律','四名学生整齐坐在黑板前，各自打开课本。','大家遵守课堂纪律，才能专心看书。')

    scene('prospect',S)
    bust(231,151,1.13,G,'bob')
    cap(231,86,.94)
    arrow(333,217,181,-35,G)
    office(617,255,1.01)
    star(513,69,30,Y)
    end('前景','毕业生戴着学士帽，一支上升的箭头通向明亮的办公楼。','看向毕业以后，工作机会越来越好。')


def puzzle(x,y,s=1):
    at(x,y,s)
    stroke('M-37 -38C-38 -99 72 -93 36 -25Q0 -4 0 23',N,20)
    dot(0,59,13,N)
    close()


def packet(x,y,s=1,col=R):
    at(x,y,s)
    rect(-65,-84,130,168,7,col)
    stroke('M-61 -64H61M-61 65H61',N,7)
    dot(0,0,45,W)
    oval(0,0,18,31,D)
    stroke('M0 -22q-9 13 0 22t0 22',Y,4)
    close()


def bowl(x,y,s=1):
    at(x,y,s)
    oval(0,0,90,25,N)
    oval(0,0,77,14,S)
    path('M-90 0Q-74 21 0 21T90 0Q73 83 0 83Q-73 83 -90 0Z',W)
    close()


def film(x,y,s=1):
    at(x,y,s)
    rect(-124,-96,248,192,12,N)
    rect(-110,-61,220,122,2,W)
    for i in range(6):
        for j in (-1,1):
            rect(-111+i*39,78*j-9,26,18,4,GREY)
    close()


def idcard(x,y,s=1):
    at(x,y,s)
    rect(-158,-101,316,202,17,W)
    rect(-158,-101,316,40,10,B)
    rect(-139,-44,103,126,7,M)
    bust(-88,1,.69,G,'crop')
    stroke('M-7 -29H121M-7 3H91',GREY,11)
    close()


def fourth():
    scene('mystery',V)
    rect(141,78,214,169,6,W)
    for i in range(5):
        stroke(f'M{164+i*41} 81V247',N,10)
    cat(613,165,1.21)
    puzzle(463,151,1.25)
    end('谜团','笼子的门紧闭，猫却待在外面，中间是一个大问号。','明明笼门关着，猫是怎么出来的？')

    scene('poverty',S)
    house(240,219,1.03)
    bowl(491,156,1.48)
    coin(623,237,.42)
    end('贫困','房子旁放着一只空饭碗，只剩孤零零的一枚小硬币。','家里的钱连一顿饭都难以凑齐。')

    scene('entry',H)
    bank(527,268,.91)
    door(524,265,.66)
    walker(197,262,1.02)
    arrow(276,195,168)
    end('进入，入场','参观者沿箭头走向博物馆敞开的大门。','从门口跨进博物馆。')

    scene('missile',S)
    stroke('M176 274H652M267 272V192M504 272V138',N,22)
    at(402,161,1,-14)
    path('M-182 -29H144Q209 -28 254 0Q209 28 144 29H-182Z',GREY)
    path('M145 -29Q211 -29 254 0Q215 28 145 29Z',R)
    path('M-183 -24L-206 -72H-169L-96 -24ZM-183 24L-206 72H-169L-96 24Z',N)
    close()
    end('导弹','博物馆外，尖头带尾翼的导弹模型固定在展示架上。','看展台上的尖头长身和尾翼。')

    scene('distribution',M)
    rect(119,123,174,114,5,D)
    for x in (162,244):
        broccoli(x,110,.78)
    for i in range(3):
        y=73+90*i
        arrow(317,159,133,(i-1)*31)
        apple(519,y,.54)
        face(622,y,.79,['bob','curl','crop'][i])
    end('分发','一箱食物旁分出三支箭头，每位领取者都有一个苹果。','把一箱食物一份份发给大家。')

    scene('command',S)
    boat(239,249,1.12)
    bust(241,133,.98,N,'crop','talk')
    rect(188,61,106,32,6,W)
    stroke('M189 96H294',N,10)
    speech(408,94,1.09,W,1,False)
    arrow(353,93,103)
    ring(592,195,68,ORANGE)
    water(233)
    end('命令','船长站在船上发出指令，气泡里的箭头指向救生圈。','船长一声令下，大家赶快离船。')

    scene('objective',M)
    goal(519,159,1.08)
    face(518,158,.71,'crop','laugh')
    arrow(170,202,203,-9,N)
    end('目标','飞箭直指靶心，靶心里是一位满意顾客的笑脸。','把让顾客满意放在靶心。')

    scene('intention',V)
    bust(243,165,1.08,P,'bob')
    thought(479,143,1.48)
    office(458,152,.49)
    check(536,139,.85)
    end('意图，打算','上班族头顶的想法气泡中，办公楼旁画了一个对勾。','心里已经打算好继续留在公司。')

    scene('absence',S)
    panel(400,89,.8)
    for i in range(3):
        x=194+i*206
        if i!=1:
            bust(x,169,.87,B,['crop','','bob'][i])
        else:
            rect(355,161,90,89,14,GREY)
            arrow(401,79,67,90,Y)
        rect(x-90,232,180,60,4,D)
    end('缺席','黑板前两名学生之间空着一张课桌，箭头指向空椅子。','本该有人坐的位置，今天却空着。')

    scene('disability',M)
    path('M107 284L586 133H694V284Z',GREY)
    stroke('M108 282L585 132H693',N,9)
    ring(342,158,48,N)
    face(343,68,.74,'bob')
    stroke('M346 111V142H394L429 165H446',B,22)
    arrow(476,121,109,-18)
    end('残障','一名使用轮椅的学生沿学校新修的缓坡上行。','无障碍坡道让轮椅也能到达高处。')

    scene('brand',H)
    for i,c in enumerate([P,G,R]):
        x=195+i*205
        packet(x,153,1.27,c)
        if i!=1:
            dot(x,153,46,W)
    heart(195,153,.48)
    pentagram(605,153,41,ORANGE)
    end('品牌','三袋咖啡分别印着爱心、咖啡豆和星星商标。','买同一种咖啡，认准袋上的商标。')

    scene('routine',S)
    sun(154,123,.99)
    arrow(239,158,79)
    run(414,255,1.12,G)
    arrow(504,158,76)
    apple(650,125,.78)
    bowl(648,170,.84)
    end('日常习惯','从早晨的太阳到跑步的人，再到一碗早餐，箭头依次连接。','每天早上重复一遍，先跑步再吃早餐。')

    scene('phrase',H)
    open_book(397,175,1.45)
    for x in (438,480,522):
        rect(x,107,35,23,4,ORANGE)
    stroke('M437 92V79H563V92',N,6)
    puzzle(663,97,.75)
    end('短语','书页上相邻的三个词块被同一个括号圈在一起。','几个词连在一起，表达一个意思。')

    scene('advocate',M)
    doctor(231,143,1.16)
    speech(498,140,1.89,W,1,False)
    broccoli(449,132,.92)
    check(561,134,1.16)
    end('提倡','医生的对话框里有一棵西兰花和一个绿色对勾。','医生主动建议大家多吃蔬菜。')

    scene('draft',S)
    page(399,153,1.31,-7)
    pencil(542,144,1.13)
    stroke('M335 104L438 92M350 177L438 167M341 214l37 -23 19 22',R,6)
    path('M158 230L179 171 220 193 249 243 186 260Z',W)
    stroke('M172 220L205 228 203 197',GREY,4)
    end('初稿','纸上有划掉的句子和修改符号，旁边放着铅笔与纸团。','刚写好的第一版，还要继续修改。')

    scene('rank',H)
    bust(250,138,1.31,TEAL,'bob')
    rect(168,225,45,20,4,Y)
    arrow(324,201,115,-13)
    rect(465,118,227,79,10,TEAL)
    for x in (517,578,639):
        pentagram(x,156,23)
    end('军衔','军官肩上的徽章被放大，露出并排的三颗星。','看肩章上的星星，辨认军官的级别。')

    scene('revolution',V)
    ring(206,175,74,D)
    stroke('M132 175H280M206 101V248M154 123L258 227M154 227L258 123',D,8)
    arrow(317,164,105)
    path('M463 263V135L530 98V135L590 98V135L658 98V263Z',B)
    rect(630,44,35,219,3,N)
    gear(553,191,.65)
    end('重大变革，革命','旧式木轮通过箭头连向装有机器的工厂。','从手工作坊走进机器工厂，生产方式大变。')

    scene('tournament',M)
    for i in range(4):
        for j in range(4):
            rect(97+i*55,44+j*55,55,55,0,W if (i+j)%2 else GREY)
    dot(235,144,31,N)
    path('M215 165H255L270 225H202Z',N)
    stroke('M197 228H274',N,17)
    gold_cup(561,262,1.11)
    end('锦标赛','黑白棋盘上立着一枚棋子，旁边是金闪闪的冠军奖杯。','棋手们一轮轮比赛，争夺冠军奖杯。')

    scene('mode',V)
    phone(387,161,.98)
    path('M335 140H364L395 110V196L364 170H335Z',N)
    stroke('M409 125Q442 153 409 180',N,8)
    stroke('M335 100L438 206',R,11)
    rect(519,136,133,62,31,G)
    dot(619,167,23,W)
    end('模式','手机喇叭图案被斜线划过，旁边的开关已经开启。','拨动开关，手机切到静音模式。')

    scene('finance',S)
    bank(335,263,.93)
    for i in range(4):
        coin(531+i*35,217-i*29,.69)
    arrow(496,93,122,-22,G)
    end('金融','银行大楼前排着金币，上方有向上的箭头。','银行里处理和管理资金的工作。')

    scene('proof',H)
    cash(224,147,.67,-12)
    arrow(350,157,87)
    page(556,152,1.35)
    ring(596,216,49,R)
    check(596,216,.87,R)
    end('证明，凭据','从钞票出发的箭头指向盖着付款确认章的收据。','付过钱，拿出收据就能证明。')

    scene('license',M)
    idcard(394,159,1.31)
    car(476,254,.42)
    check(619,203,1.01)
    end('驾驶执照','一张有个人照片和小汽车图案的证件旁有绿色对勾。','驾驶考试合格才能拿到这张证。')

    scene('profession',H)
    panel(431,147,1.3)
    open_book(482,146,.77)
    bust(208,149,1.18,B,'bob','talk')
    arm(257,234,349,160,B)
    stroke('M345 161L401 91',D,6)
    end('职业','老师拿着教鞭，站在画着课本的黑板前讲课。','把每天给学生上课当作自己的工作。')

    scene('presentation',V)
    screen(474,124,318,189,W)
    for i in range(3):
        rect(376+i*76,141-i*39,48,49+i*39,5,[B,G,R][i])
    bust(190,130,1.04,G,'curl','talk')
    arm(235,202,319,123,G)
    for x in (361,452,543,634):
        heads(x,293,.74,N)
    end('演讲展示','讲者站在柱状图旁，指着屏幕为同学们讲解。','面对全班，一边展示图表一边讲。')


def seal(x,y,s=1):
    at(x,y,s)
    path('M-21 19L-30 82 0 60 30 82 21 19Z',R)
    dot(0,0,40,ORANGE)
    pentagram(0,0,27,Y)
    close()


def lock(x,y,s=1):
    at(x,y,s)
    stroke('M-43 -12V-32A43 44 0 0 1 43 -32V-12',N,14)
    rect(-65,-25,130,97,14,Y)
    dot(0,14,15,N)
    stroke('M0 18V43',N,13)
    close()


def kettle(x,y,s=1):
    at(x,y,s)
    stroke('M-124 -35H124M-97 -68H97M-14 -82H14',N,15)
    rect(-95,-40,190,119,31,R)
    stroke('M-70 -17V26',A,12)
    close()


def guitar(x,y,s=1,a=0):
    at(x,y,s,a)
    oval(-116,0,73,81,D)
    dot(-43,0,58,D)
    rect(-27,-17,205,34,8,HAIR)
    rect(147,-26,66,52,9,D)
    for i in range(3):
        stroke(f'M{161+i*20} -30V30',N,7)
    dot(-83,0,32,Y)
    dot(-83,0,24,N)
    stroke('M-148 -29V26',N,13)
    for i in (-1,0,1):
        stroke(f'M-147 {i*8}H147',W,2)
    close()


def fifth():
    scene('psychology',V)
    for i,m in enumerate(('laugh','hurt','shock')):
        face(207+i*186,144,1.24,['crop','bob','curl'][i],m)
    magnifier(393,145,1.17)
    end('心理学','三张脸表现不同的情绪，放大镜正观察中间的表情。','观察人们的表情，研究心里的感受。')

    scene('tendency',H)
    bust(205,151,1.2,B,'crop','worried')
    drop(273,144,12)
    for i in range(3):
        speech(391+i*103,192-i*54,.83,[W,G,B][i])
    stroke('M450 257L662 148M503 260L665 177',N,6)
    end('倾向','紧张的人脸上冒汗，说话气泡一个紧跟一个。','他一紧张，说话就容易加速。')

    scene('scholarship',S)
    cap(250,111,1.19)
    open_book(251,210,.96)
    cash(528,140,.91,-8)
    seal(596,205,1.04)
    end('奖学金','学士帽和打开的书本旁放着带奖章的钞票。','为奖励学业而发的一笔钱。')

    scene('proportion',M)
    for i in range(5):
        walker(153+i*119,234,.72,col=B if i<4 else GREY)
    stroke('M105 245V266H557V245',B,12)
    arrow(333,61,33,90)
    end('比例','五个行人中四个穿蓝衣，下方括号把这四位归到一起。','五个人里占了四个，看这一部分有多大。')

    scene('guideline',S)
    page(302,153,1.39)
    for i in range(3):
        check(227,107+i*60,.49)
    lock(531,157,1.27)
    end('准则','带对勾的规则清单旁放着一把锁。','保护数据，逐条照着安全准则做。')

    scene('flavor',V)
    for x,c in [(198,D),(400,PINK),(602,L)]:
        path(f'M{x-58} 134h116l-58 146Z',ORANGE)
        dot(x,113,67,c)
        stroke(f'M{x-38} 108q4 -27 30 -33',W,9)
    end('口味','三只蛋筒分别盛着巧克力色、草莓色和浅绿色的冰淇淋。','都是冰淇淋，你最想尝哪一种味道？')

    scene('consumption',S)
    house(224,259,1.07)
    bolt(225,189,.54,Y)
    sun(410,85,.71)
    for i in range(4):
        rect(428+i*61,203-i*39,44,57+i*39,3,B if i<3 else R)
    arrow(477,138,141,-35)
    end('消耗量','房子带有闪电标记，夏日太阳旁的用电量柱子越来越高。','天越热，家里用掉的电越多。')

    scene('comedy',A)
    film(401,152,1.34)
    face(336,154,1.04,'bob','laugh')
    face(464,154,1.04,'curl','laugh')
    heart(401,112,.25)
    end('喜剧','电影胶片框里有两张大笑的脸和一颗心。','让人笑出声的爱情电影。')

    scene('miracle',H)
    car(226,242,.99)
    bolt(374,158,.69,R)
    trios(546,166,.82)
    check(546,74,.88)
    for x in (443,669):
        star(x,82,28,ORANGE)
    end('奇迹','汽车旁闪现碰撞符号，三个人却都平安地微笑着。','明明撞了车，竟然一个人也没受伤。')

    scene('rhythm',M)
    rect(136,134,208,107,10,R)
    oval(240,241,104,27,R)
    oval(240,134,104,30,N)
    oval(240,134,93,20,W)
    stroke('M112 38L219 119M366 37L254 121',D,11)
    for i in range(4):
        note(428+i*70,191,.73,N)
        dot(428+i*70,223,9,ORANGE)
    end('节奏','鼓槌敲在鼓面上，右边四个音符等距离排列。','鼓点一下又一下，间隔一样长。')

    scene('horror',V)
    stroke('M220 39V118',N,5)
    for i in (-1,1):
        for j in range(4):
            stroke(f'M220 {122+j*15}l{i*64} {j*18-34}l{i*26} {j*15-20}',N,8)
    dot(220,144,41,N)
    for x in (205,234):
        dot(x,146,7,W)
    face(529,168,1.89,'bob','shock')
    rays(629,88,.86)
    drop(401,190,17)
    end('惊恐','蜘蛛从丝线上垂下来，女孩瞪大眼睛张嘴尖叫。','看见蜘蛛的一瞬间吓出冷汗。')

    scene('clue',S)
    rect(146,49,250,185,7,D)
    for i in range(2):
        for j in range(2):
            rect(159+118*i,62+j*85,106,74,3,W)
    at(505,156,1,-25)
    oval(0,-21,27,32,D)
    oval(0,33,22,15,D)
    close()
    magnifier(505,157,1.13)
    end('线索','窗边留下一个鞋印，放大镜把它圈住。','小小的鞋印也能帮侦探破案。')

    scene('lap',M)
    bust(299,104,1.08,G,'bob')
    stroke('M284 222H481V281M330 240H529V282',N,36)
    oval(417,176,85,39,D)
    cat(487,158,.87)
    stroke('M368 175Q322 156 346 117',D,23)
    arrow(685,221,126,180)
    end('坐着时的大腿上方','一个人坐着双膝弯曲，猫正趴在大腿上。','坐下来，猫就能跳上这块小平台。')

    scene('virtue',H)
    bust(237,143,1.17,G,'crop')
    bust(408,145,.78,B,'braid')
    open_book(355,236,.66)
    heart(580,155,1.16)
    pentagram(580,156,40)
    end('美德','大人耐心陪孩子读书，旁边一颗红心里亮着金星。','耐心陪着孩子读完，也是美好的品德。')

    scene('legend',S)
    bust(163,156,1.12,G,'elder','talk')
    speech(320,96,.79)
    mountains(559,201,.79)
    water(220)
    rect(486,219,138,68,7,D)
    stroke('M504 219V283M605 219V283M488 240H620',Y,7)
    star(565,204,23,Y)
    end('传说','老人讲着故事，山下的湖水里藏着一只闪光的宝箱。','湖底有宝藏的故事，一代代传下来。')

    scene('organ',V)
    bust(357,115,1.49,TEAL,'crop')
    heart(380,231,.56)
    arrow(638,185,193,166)
    end('器官','红心位于人体胸腔左侧，箭头指向它。','心脏是身体里一直工作的器官。')

    scene('export',S)
    packet(186,147,1.1)
    arrow(288,126,146)
    boat(374,262,.7)
    earth(583,149,1.11)
    end('出口','咖啡袋旁的箭头越过货船，指向地球上的远方。','把本国咖啡运出去，卖给国外市场。')

    scene('civilization',H)
    sun(235,93,.74)
    path('M119 258L310 48 465 258Z',Y)
    path('M310 48L365 258H465Z',ORANGE)
    path('M348 258L507 104 652 258Z',SKIN)
    path('M507 104L557 258H652Z',D)
    for i in (0,1,2):
        stroke(f'M{536+i*62} 64l17 -13 15 17 -17 17Z',D,6)
    end('文明','沙漠里矗立着金字塔，旁边有一列古老的刻画符号。','想到古埃及留下的建筑和文字。')

    scene('integrity',M)
    bust(192,142,1.14,G,'bob')
    bust(601,146,1.14,B,'crop')
    arm(248,221,355,182,G)
    arm(546,217,435,180,B)
    cash(394,162,.49)
    arrow(336,84,113,0,G)
    heart(590,241,.37)
    end('正直','捡到钱的人把钞票递回失主手中，失主胸前亮起红心。','捡到别人的钱，主动还给失主。')

    scene('humanity',S)
    earth(399,159,1.16)
    for i in range(3):
        face(147+34*abs(i-1),79+i*85,.74,['crop','bob','elder'][i],skin=SKIN if i else TAN)
        face(653-34*abs(i-1),79+i*85,.74,['braid','curl','bob'][i],skin=TAN if i else SKIN)
    germ(399,153,.46,P)
    end('全人类','来自不同地方、年龄各异的人围着地球，地球上出现病菌。','面对共同的威胁，地球上的人谁也不能少。')

    scene('motive',V)
    bust(205,163,1.15,N,'crop','worried')
    thought(453,145,1.34)
    puzzle(423,131,.71)
    coin(509,142,.55)
    end('动机','人物头顶的想法气泡里浮现出金币和问号。','他为什么这么做，难道是为了钱？')

    scene('inspection',S)
    car(325,242,1.29,G)
    magnifier(447,199,.8)
    page(615,142,.89)
    check(629,154,.94)
    end('检查','放大镜对着汽车前轮，旁边的检查表已经打勾。','车辆细节逐项查看，合格再打勾。')

    scene('possession',H)
    guitar(365,164,1.05,-12)
    heart(657,82,.52)
    star(151,106,31,ORANGE)
    end('个人财物','一把旧木吉他旁飘着爱心和闪光。','自己拥有的旧吉他也能是心头宝。')

    scene('domain',A)
    trios(400,117,1)
    oval(400,247,278,45,D)
    kettle(401,211,.79)
    broccoli(231,210,.7)
    apple(551,219,.62)
    end('领域，范围','一家人围在锅边，桌上摆着蔬菜和水果。','原本妈妈独有的厨房天地，现在大家一起帮忙。')


def battery(x,y,s=1):
    at(x,y,s)
    rect(80,-23,35,46,6,N)
    rect(-99,-58,198,116,12,N)
    rect(-88,-47,176,94,5,L)
    bolt(0,0,.4,N)
    close()


def bars(x,y,s=1):
    at(x,y,s)
    rect(-103,-110,206,220,4,GREY)
    rect(-89,-95,178,193,0,W)
    for i in range(5):
        stroke(f'M{-76+i*38} -95V98',N,12)
    close()


def brass(x,y,s=1):
    at(x,y,s)
    stroke('M-138 -23H48M-78 -20Q-123 -18 -116 20Q-112 48 -79 44H19Q62 43 37 4H-22',ORANGE,17)
    stroke('M-150 -40V-7M-76 -53V39M-48 -53V39M-20 -53V39',Y,11)
    path('M10 -38Q126 -42 140 -88V50Q117 4 10 -9Z',Y)
    oval(135,-20,16,68,ORANGE)
    close()


def sixth():
    scene('radiation',V)
    sun(282,163,1.35)
    for i in range(5):
        at(282,163,1,(i-2)*10)
        stroke('M117 0q22 -19 44 0t44 0t44 0t44 0t44 0',ORANGE,8)
        close()
    rect(646,61,37,196,17,SKIN)
    end('辐射','太阳发出许多波浪形光线，向远处的皮肤传播。','从太阳向外传递的能量。')

    scene('innovation',M)
    car(332,253,1.23,B)
    battery(326,188,.5)
    bulb(565,123,1.01)
    end('创新','电动汽车车身带有电池标记，车前亮起一盏灯泡。','新点子让汽车有了新的动力。')

    scene('format',S)
    for i in range(2):
        x=210+378*i
        page(x,153,1.22)
        heads(x-44,124,.63,TEAL)
    arrow(329,153,127)
    rect(576,197,141,61,10,R)
    check(642,228,.78,W)
    end('格式','同一份简历从左边转到右边，多出了文件类型标签和对勾。','简历内容一样，换成要求的文件格式。')

    scene('reserve',H)
    for i in range(4):
        heads(167+i*98,138,.87,TEAL)
    oval(314,197,208,60,D)
    path('M292 197L316 136H361L377 197Z',W)
    check(335,169,.49)
    clock(608,151,.83,7,0)
    end('预订','四人桌上立着确认牌，旁边的时钟指向七点。','七点来吃饭，提前把四人桌留好。')

    scene('liberty',S)
    bars(216,158,1.05)
    arrow(367,167,130,0,G)
    walker(611,266,1.19,'M-76 -157L-19 -112M19 -112L76 -157',col=G)
    end('自由','一个人离开铁栏杆，走到外面高高举起双手。','走出牢门，重新获得自由。')

    scene('jazz',V)
    at(388,172,1.27,-10)
    brass(0,0)
    close()
    note(607,124,1.01,P)
    note(196,120,.75,TEAL)
    end('爵士乐','金色小号微微上扬，周围跳动着大小不同的音符。','听见小号吹出摇摆的节拍。')

    scene('guidance',M)
    bust(179,143,1.19,G,'bob','talk')
    arm(227,231,350,155,G)
    for i in range(3):
        book(428,66+74*i,174,[B,R,P][i])
    arrow(319,111,91,21)
    check(654,159,.82)
    end('指导','老师指向三本课本中的一本，旁边亮起对勾。','有老师指点，就知道怎么选课了。')

    scene('constitution',H)
    bank(400,246,.85)
    open_book(403,215,1.07,R)
    speech(399,103,.87)
    seal(531,227,.63)
    end('宪法','政府大楼前摊开一本有印章的法典，上方浮着讲话气泡。','国家根本大法保护人们说话的权利。')

    scene('bias',S)
    balance(403,151,1.27,-31)
    face(259,179,.81,'elder')
    face(544,102,.78,'crop')
    end('偏向，偏见','年长者和年轻人各在天平一端，天平明显倾斜。','因为年龄就把天平偏向一边。')

    scene('metaphor',V)
    clock(227,157,.87,4,0)
    stroke('M362 139H436M362 177H436',N,14)
    coin(567,156,1.39)
    end('隐喻','一只时钟和一枚金币之间画着等号。','说时间就是金钱，把时间直接比作钱。')

    scene('servant',S)
    house(216,248,1.05)
    bust(472,114,1.23,TEAL,'crop')
    kettle(461,226,.67)
    stroke('M594 223L655 50',D,14)
    path('M573 186L624 206 628 281 527 245Z',Y)
    end('家仆','宅邸中受雇的工作人员身前有锅，身旁有扫帚。','受雇在别人家里做饭、打扫。')

    scene('shortage',A)
    plus(179,149,1.11)
    doctor(333,150,1.09)
    for x in (492,622):
        spare(x,267,1.86)
    end('短缺','医院里只有一位医护人员在岗，旁边两个空位都标着叉号。','需要三个人值班，可只来了一人。')

    scene('genius',V)
    panel(380,146,1.39)
    stroke('M247 163L296 93 339 163Z',W,7)
    plus(400,130,.63,Y)
    ring(503,130,35,W)
    bust(365,196,.81,B,'braid','laugh')
    bulb(633,93,.74)
    end('天才','数学图形前的女生自信地笑着，旁边亮起灯泡。','难题刚出现，她就想到了答案。')

    scene('sacrifice',H)
    bust(164,156,1.06,G,'bob')
    bust(280,160,1.04,B,'crop')
    coin(385,149,.54)
    arrow(433,150,61)
    bust(586,132,.9,P,'braid')
    open_book(577,230,.72)
    end('牺牲，付出','父母把手边的金币留给正在读书的孩子。','父母省下自己的花销，供孩子上学。')

    scene('bow',V)
    curtains()
    for x in (274,490):
        stroke(f'M{x} 178V273M{x} 178L{x-40} 273',N,23)
        stroke(f'M{x} 178l64 -67',TEAL,51)
        stroke(f'M{x+49} 132l10 85',SKIN,17)
        at(x+96,112,1,36)
        face(0,0,.82,'crop','sleep')
        close()
    end('鞠躬','幕布前两位演员一起弯腰低头向观众致意。','演出结束，演员弯下腰谢幕。')

    scene('dignity',M)
    bust(242,145,1.24,B,'elder')
    bust(558,145,1.24,P,'bob',skin=TAN)
    heart(400,113,.65)
    arrow(321,209,154,0,TEAL,True)
    end('尊严','两个人平等相对，中间有一颗心和双向箭头。','尊重彼此，让每个人都有尊严。')

    scene('accent',S)
    bust(205,143,1.18,G,'bob','talk')
    speech(458,118,1.68,W,1,False)
    for i,c in enumerate([B,W,R]):
        rect(370+25*i,92,25,54,0,c)
    waves(473,124,.61)
    mic(284,182,.91)
    end('口音','女孩讲话的气泡里有法国三色旗和起伏的声波。','说英语时，仍能听出法国的腔调。')

    scene('patience',A)
    clock(206,152,.87,5,25)
    bust(491,131,1.19,B,'crop')
    bust(595,144,.82,G,'braid','worried')
    open_book(565,242,.65)
    end('耐心','时间一点点过去，老师仍微笑着陪小朋友读同一本书。','孩子还没懂，就再慢慢教一遍。')

    scene('sympathy',S)
    bust(300,149,1.12,B,'curl','sad')
    tear(278,165,.7)
    bust(514,147,1.16,G,'bob','worried')
    arm(462,233,365,211,G)
    heart(408,82,.49)
    end('同情','一人难过地落泪，身旁的人轻轻把手搭在他的肩头。','看到对方难过，心里也想安慰他。')

    scene('rival',V)
    office(198,260,1.01,TEAL)
    office(602,260,1.01,P)
    arrow(295,137,83)
    arrow(508,137,83,180)
    bolt(400,189,.57,Y)
    end('竞争对手','两栋办公楼相向而立，两支箭头在闪电处迎面相撞。','两家公司都在争同一块市场。')

    scene('patent',H)
    battery(233,162,.99)
    arrow(369,164,78)
    page(555,147,1.19)
    seal(611,207,.97)
    end('专利','新电池设计旁有一份盖着金色印章的文件。','新发明申请获准后得到的专有权利。')

    scene('frontier',S)
    mountains(398,233,1.06)
    fence(400,267,1.18)
    for x in (193,602):
        walker(x,271,.91,col=TEAL)
        rect(x-36,92,72,26,9,TEAL)
    flag(374,186,.87)
    end('边境','山间有一道边界栅栏和一面旗子，两名士兵站岗。','两国交界处有人守卫。')

    scene('kingdom',M)
    mountains(357,256,1.11)
    house(545,263,.91,P)
    crown(543,116,.91)
    end('王国','山脚的宫殿上方悬着一顶金王冠。','山间的小国由戴王冠的君主统治。')

    scene('harmony',H)
    house(234,252,1.12,R)
    house(573,252,1.12,B)
    bust(343,189,.79,TEAL,'curl',skin=TAN)
    bust(458,189,.79,P,'bob')
    heart(399,99,.62)
    end('和睦','两座不同颜色的房子间，邻居相视而笑，头顶飘着爱心。','住得近，彼此也相处得好。')


def fiddle(x,y,s=1,a=-35):
    at(x,y,s,a)
    oval(0,27,50,43,D)
    oval(0,-30,43,35,D)
    rect(-26,-45,52,90,13,D)
    stroke('M0 -18V-134',N,14)
    dot(0,-136,14,D)
    for i in (-1,1):
        stroke(f'M{i*4} -123V47',Y,2)
    stroke('M-110 -27L105 16',N,7)
    close()


def bike(x,y,s=1):
    at(x,y,s)
    for i in (-1,1):
        ring(i*91,22,61,N)
    stroke('M-91 22L-31 -56 2 22H-91M2 22L68 -56H-31M91 22L60 -89H89',R,10)
    stroke('M-41 -74L-31 -56',N,11)
    stroke('M-62 -74H-20',N,14)
    close()


def sheep(x,y,s=1):
    at(x,y,s)
    for i in (-1,1):
        stroke(f'M{i*40} 14V81',N,16)
    for i in range(4):
        dot(-61+38*i,-15-13*(i in (1,2)),43,W)
        dot(-60+40*i,9,38,W)
    face_x=72
    oval(face_x,-9,40,46,N)
    oval(face_x,-31,62,15,N)
    for j in (57,86):
        dot(j,-12,8,W)
    dot(72,-50,23,W)
    close()


def seventh():
    scene('charm',A)
    for i in range(3):
        house(213+179*i,258,[.82,1.18,.87][i],[D,R,TEAL][i])
    flower(275,241,.52)
    flower(555,243,.51)
    heart(582,76,.48)
    star(196,79,25,ORANGE)
    end('魅力','古朴的小屋间开着鲜花，上方浮着爱心和闪光。','一眼就喜欢上的老街风情。')

    scene('summary',M)
    page(213,156,1.31)
    arrow(347,153,113)
    rect(516,94,161,117,8,W)
    stroke('M537 124H648M537 154H626M537 184H609',N,10)
    end('摘要','一整页文章通过箭头变成一张只写三行的小纸条。','把长文章的重点缩成几句话。')

    scene('competence',S)
    bust(256,150,1.16,G,'bob')
    page(481,157,1.32)
    for i in range(3):
        check(537,94+i*60,.61)
    pentagram(661,151,48)
    end('能力，胜任','女孩完成清单上所有任务，右侧有一颗金星。','交给她的任务，每项都办得好。')

    scene('adaptation',V)
    sheep(214,155,.71)
    arrow(330,160,83)
    for i in range(6):
        dot(533+i%3*56,121+i//3*65,59,W)
    sheep(578,157,.99)
    for x in (450,592,705):
        stroke(f'M{x-15} 52h30m-15 -15v30m-12 -26l24 24m0 -24l-24 24',B,5)
    end('适应','箭头从普通的羊指向雪地中披着厚厚绒毛的羊。','在寒冷地区，厚毛更有利于保暖。')

    scene('appetite',H)
    mountains(201,208,.77)
    face(371,155,1.68,'curl','talk')
    drop(397,218,14)
    apple(553,157,.79)
    broccoli(642,149,.88)
    bowl(599,192,1.06)
    end('食欲','翻过山的人张大嘴巴，看到满碗食物直流口水。','走了很久的山路，见到什么都想吃。')

    scene('prejudice',S)
    for i,sk in enumerate([TAN,SKIN]):
        bust(247+i*306,147,1.28,TEAL,'crop',skin=sk,tie=True)
        page(300+i*306,224,.57)
    stroke('M365 139H443M365 174H443',N,13)
    ban(405,157,87)
    end('偏见','两人持有相同的履历，两人之间的等号却被划去。','条件相同，却因肤色被区别对待。')

    scene('mercy',H)
    balance(254,149,.96)
    heart(254,139,.52)
    arrow(439,152,81)
    bars(605,191,.63)
    arrow(604,42,58,90,G)
    end('宽大，仁慈','带红心的司法天平旁，箭头指向缩短的铁栏杆。','法官心怀仁慈，减轻了判罚。')

    scene('chorus',V)
    curtains()
    trios(398,146,1.09,'talk')
    for x in (241,389,547):
        open_book(x,237,.47)
    note(315,85,.55)
    note(475,78,.55)
    end('合唱团','幕布前的三位学生捧着歌本，一起张口歌唱。','一排人看着歌本，同声唱起来。')

    scene('orchestra',S)
    trios(398,131,1.14)
    fiddle(240,212,.72)
    brass(426,220,.63)
    fiddle(575,216,.72,32)
    end('管弦乐队','三名乐手并排演奏，两把弦乐器之间有一支金色小号。','弦乐和管乐一起奏响。')

    scene('theft',V)
    bike(237,160,.92)
    arrow(410,133,105)
    lock(590,200,.79)
    cross(590,192,1.21)
    for i in range(3):
        at(436+i*87,241+i%2*22,.43,73)
        oval(0,-24,22,32,D)
        oval(0,24,18,12,D)
        close()
    end('偷窃','自行车旁的箭头指向坏了的锁，地面留下几枚印迹。','转身回来，车不见了，只剩一把坏锁。')

    scene('venue',M)
    mountains(470,211,.94)
    water(225)
    stroke('M221 275V149C221 -6 572 -6 572 149V275',W,25)
    for i in range(5):
        flower(248+i*74,58+18*(i-2)**2,.39,PINK if i%2 else R)
    heart(401,154,.69)
    end('活动场地','鲜花装点的婚礼拱门立在山湖前。','来宾到湖畔这一处参加婚礼。')

    scene('duration',H)
    film(281,133,1.02)
    clock(553,136,.85,1,30)
    arrow(163,270,482,0,B,True)
    end('持续时间，时长','电影胶片和时钟下方有标出起点与终点的双向箭头。','从电影开场到结束，一共过了多久？')

    scene('semester',V)
    calendar(109,65,.83,[7,8,9,10,11,14,15,16,17,18],P)
    for i in range(5):
        book(467+i%2*25,76+i*38,190,[R,Y,B,G,P][i])
    end('学期','标出一段上课时间的日历旁，叠着五本不同课程的书。','在这一段上课的日子里要修五门课。')

    scene('contrary',M)
    path('M387 121Q224 11 133 127Q209 85 212 182Q320 158 396 247Q493 151 589 181Q598 87 667 127Q596 13 413 121Z',N)
    path('M328 63L401 115 475 63 453 182H349Z',HAIR)
    for x in (373,427):
        dot(x,138,15,W)
        dot(x,138,7,N)
    arrow(264,247,101,-47,Y)
    end('与……相反','展开翅膀的蝙蝠睁着明亮的眼睛，箭头指向眼睛。','和许多人想的相反，蝙蝠看得见。')

    scene('applicant',A)
    trios(309,122,1.13)
    for x in (174,312,460):
        page(x,225,.65)
    arrow(549,157,62)
    rect(630,96,90,128,9,B)
    stroke('M649 129H697',N,11)
    end('申请人','三位求职者手持申请表，前方是投递箱。','每个递交申请表的人都是申请人。')

    scene('poison',H)
    rect(318,37,164,63,7,N)
    rect(352,77,96,39,5,B)
    rect(285,96,230,182,27,TEAL)
    path('M401 111L315 251H487Z',Y)
    dot(401,186,26,N)
    dot(391,183,7,W)
    dot(411,183,7,W)
    stroke('M377 214L427 235M427 214L377 235',N,8)
    end('毒物','清洁剂瓶上贴着醒目的三角形骷髅警告标志。','看见危险标记，记得让孩子远离。')

    scene('consultation',S)
    doctor(230,147,1.14)
    bust(573,157,1.05,G,'curl','worried')
    speech(394,91,1.04,W,-1,False)
    plus(394,90,.61)
    page(394,220,.62,90)
    pencil(449,203,.61)
    end('问诊','医生倾听病人说话，桌上有问诊记录和一支笔。','把不舒服的地方当面告诉医生。')

    scene('recreation',M)
    mountains(451,252,1.13)
    sun(601,82,.76)
    walker(248,273,1.22,'M-52 -68L-19 -112M19 -112L73 -123')
    stroke('M339 95L314 270',D,10)
    tree(145,270,.91)
    end('休闲活动','晴天里，一个人拄着登山杖沿山间小路行走。','周末爬爬山，放松身心。')

    scene('addict',V)
    moon(164,92,.95)
    bust(340,132,1.18,B,'crop','laugh')
    for i in range(3):
        x=237+i*193
        ring(x+46,215,23,D)
        rect(x-47,181,94,77,13,W)
        oval(x,183,44,11,D)
    heart(549,99,.69)
    end('上瘾的人，迷','弯月下，夜班工作者身前摆着三杯咖啡，头顶飘出红心。','一杯接一杯，成了咖啡迷。')

    scene('liberation',S)
    skyline(400,239,1.05)
    for i in range(4):
        walker(198+i*132,274,.65,'M-74 -159L-19 -112M19 -112L74 -159',col=[R,P,G,Y][i])
    for x in (153,268,508,660):
        star(x,67+(x%3)*20,29,ORANGE)
    end('解放','城市大楼前，人们高举双臂欢庆，空中闪着礼花。','城市重获自由，人们走上街头庆祝。')

    scene('ecology',M)
    bird(293,136,W,TEAL,.68)
    sprout(484,243,1.27)
    water(219)
    magnifier(467,127,1.04)
    end('生态学','湿地里有水鸟和水草，放大镜正在观察它们的环境。','在野外研究生物和周围环境的关系。')

    scene('qualification',S)
    panel(252,159,.86)
    bust(246,153,.99,G,'bob')
    page(523,145,1.26)
    seal(584,206,1)
    end('资格，资格证','黑板前的教师旁边有一张带金色印章的证书。','这张证书说明她具备任教资格。')

    scene('hybrid',M)
    pump(177,130,.65)
    plus(292,112,.61,N)
    battery(412,110,.72)
    car(568,268,.98,TEAL)
    bolt(575,215,.31)
    end('混合动力的','加油机与电池由加号连在一起，旁边是一辆汽车。','同一辆车既用油也用电。')

    scene('gratitude',V)
    doctor(573,148,1.15)
    envelope(272,155,1.16)
    arrow(409,155,72)
    end('感激','带红心的卡片通过箭头送到医护人员面前。','把心中的谢谢写在卡片上送过去。')


def wheel(x,y,s=1):
    at(x,y,s)
    ring(0,0,84,D)
    for a in range(0,180,45):
        at(0,0,1,a)
        stroke('M-79 0H79',D,10)
        close()
    dot(0,0,16,N)
    close()


def eighth():
    scene('mankind',H)
    wheel(226,151,1.13)
    arrow(366,155,72,0,G)
    earth(581,147,.99)
    trios(574,209,.7)
    end('人类','木轮旁的箭头指向地球，地球前站着不同的人。','轮子的发明推动全人类向前走。')

    scene('pub',A)
    shop(389,258,1.09,D)
    rect(367,34,114,103,10,N)
    mug(419,88,.43)
    end('酒吧','街边小店的招牌上画着一杯冒白沫的啤酒。','认准啤酒杯招牌，朋友在里面碰面。')

    scene('capsule',M)
    capsule(297,164,1.39)
    path('M498 55H648L628 270H518Z',W)
    path('M513 134H633L621 259H525Z',B)
    stroke('M531 153L537 214',S,10)
    end('胶囊','一粒由红白两半组成的长圆形胶囊旁放着一杯水。','两段小外壳合在一起，里面装着药。')

    scene('empathy',V)
    doctor(234,152,1.16)
    bed(565,234,.94)
    for x in (322,474):
        heart(x,92,.58)
    arrow(372,92,53,0,P,True)
    end('同理心','医护人员和病床之间，两颗心由双向箭头连接。','站在病人的处境里感受他的心情。')

    scene('symphony',H)
    curtains()
    brass(290,223,.69)
    fiddle(495,204,.87,27)
    for i in range(3):
        stroke(f'M258 {74+i*21}Q403 {21+i*21} 538 {74+i*21}',GREY,4)
    note(344,111,.71)
    note(424,102,.64)
    end('交响乐','音乐厅幕布前，小号和弦乐器上方汇成同一排音符。','许多乐器共同奏出一部作品。')

    scene('blog',S)
    screen(384,145,431,228,W,True)
    photo(292,148,.79)
    stroke('M396 98H540M396 136H490M396 174H531M396 212H460',GREY,11)
    pencil(597,154,1.13)
    end('博客','电脑网页上，旅行风景照片旁有刚写下的几行文章。','一边旅行一边把见闻写到网上。')

    scene('wrinkle',V)
    path('M224 95L331 39Q403 122 463 39L579 95 536 169 492 143V277H312V143L260 169Z',W)
    stroke('M331 130L425 154 366 173 469 194M343 208L451 238 358 249',GREY,10)
    arrow(635,166,140,180)
    end('皱褶','白衬衫中间有几道折来折去的不平线条，箭头指向褶子。','衬衫上弯弯折折的地方需要熨平。')

    scene('comprehension',M)
    open_book(255,174,1.13)
    arrow(412,165,61)
    face(591,171,1.46,'braid','laugh')
    bulb(675,79,.55)
    end('理解','从打开的课本指向读者，读者笑着，头顶亮起灯泡。','从读完一段文字到心里真正明白。')

    scene('institute',S)
    bank(361,258,.91)
    rect(536,64,83,20,7,N)
    path('M557 79V142L483 261H674L600 142V79Z',W)
    path('M549 176H608L656 250H503Z',TEAL)
    for x,y in ((578,216),(555,238),(592,180)):
        dot(x,y,9,L)
    end('研究所','一座学术机构大楼旁有一只盛着绿色液体的实验瓶。','专门做研究的机构里有实验室。')

    scene('bound',M)
    for i in range(3):
        x=195+174*i
        y=252-i*39
        rect(x-77,y,154,22+i*39,6,TEAL)
        walker(x,y-10,.62,col=B)
    check(678,89,1.18)
    end('一定会','练习者一步一步站上更高的台阶，最高处有绿色对勾。','只要一直练习，就一定能更进一步。')

    scene('patriotism',S)
    trios(365,161,1.05,'laugh')
    flag(576,236,1.19)
    heart(364,242,.36)
    soccer(181,246,.83)
    end('爱国热情','球迷们在比赛中高举旗帜为国家队欢呼，胸前有红心。','国际赛场上，为自己的国家队加油。')

    scene('directory',V)
    open_book(348,164,1.48,B)
    for i in range(3):
        heads(221,135+i*37,.29,TEAL)
    phone(605,146,.74)
    magnifier(451,167,.89)
    end('电话簿','放大镜在一页页联系方式中查找，旁边放着手机。','翻开联系人清单，找到要拨的号码。')

    scene('modernization',H)
    house(198,244,1.01)
    arrow(314,156,81)
    skyline(570,252,.76)
    star(676,64,27,ORANGE)
    end('现代化','一座低矮的旧房子经过箭头，变成林立的高楼。','看这座城，几十年里从老房变成高楼。')

    scene('butcher',M)
    bust(368,119,1.32,W,'curl')
    path('M302 182H426L459 267H275Z',B)
    rect(146,236,521,43,7,D)
    for x in (249,512):
        oval(x,216,72,33,W)
        oval(x,216,64,26,R)
        oval(x-24,212,16,11,A)
    end('肉贩','系蓝围裙的肉店店员站在柜台后，台面上放着两块鲜肉。','去肉店买肉，柜台后招呼你的那个人。')

    scene('envy',V)
    bust(270,141,1.12,B,'bob','worried')
    for i in range(4):
        book(83+i*7,159+i*31,112,[P,G,R,N][i])
    thought(532,152,1.44)
    face(480,150,.82,'crop','sleep')
    sun(589,128,.56)
    end('羡慕','忙碌的人面对成堆工作，心里想着另一个人轻松晒太阳的样子。','看别人工作这么轻松，自己也好想那样。')

    scene('clone',S)
    sheep(208,155,.98)
    arrow(356,150,92)
    sheep(571,155,.98)
    end('克隆','一只小羊通过箭头对应另一只外形完全相同的小羊。','一只羊和它一模一样的复制伙伴。')

    scene('rhyme',H)
    cat(221,161,1.22)
    path('M472 195L508 77H628L664 195Z',P)
    rect(452,189,231,37,17,N)
    stroke('M496 165H640',Y,14)
    note(368,136,.72,B)
    note(391,215,.72,B)
    end('押韵','猫和帽子之间，两个相同的音符上下呼应。','读一读猫和帽子的英文，听听相同的尾音。')

    scene('dynasty',A)
    for i in range(2):
        y=94+i*78
        rect(267-i*45,y,266+i*90,76,0,R)
        path(f'M{195-i*42} {y+3}q71 20 {112+i*42} -43h186q{51+i*42} 63 {112+i*42} 43Z',Y)
    for i in range(4):
        rect(261+i*86,181,21,66,3,D)
    rect(199,248,401,31,6,N)
    pencil(677,157,1.02)
    end('朝代','飞檐层叠的古代宫殿旁有书写用的笔。','想到唐朝，想起那个时代的宫殿和诗篇。')

    scene('millimeter',S)
    rect(265,42,214,235,8,W)
    rect(281,152,182,112,2,B)
    for i in range(11):
        stroke(f'M479 {152+i*11}h{54 if i%5==0 else 24}',N,4)
    arrow(606,161,73,180,R)
    drop(367,88,21)
    end('毫米','雨量筒内积水到第十条细刻度，箭头指着最上面的小格。','十个一毫米的小格，合起来是一厘米。')

    scene('pronunciation',M)
    face(254,155,1.91,'bob','talk')
    waves(356,191,1.37)
    check(637,178,1.24)
    end('发音','说话者张口发出清晰的声波，声波尽头是一个对勾。','张口把每个音发清楚，别人就听懂了。')

    scene('defence',S)
    rect(474,60,213,214,9,W)
    rect(490,77,181,196,7,G)
    for i in range(2):
        walker(399+i*121,259,.97,'M-53 -126L-19 -112M19 -112L53 -126',col=B)
    soccer(212,200,1.17)
    arrow(277,198,72)
    end('防守','足球正飞向球门，两名蓝衣队员站在球门前拦截。','守住门前，不让球过去。')

    scene('petrol',H)
    pump(244,161,1.17)
    path('M553 39Q392 271 555 271Q707 271 553 39Z',ORANGE)
    oval(515,196,13,25,Y)
    end('汽油','加油机旁是一滴放大的金黄色油滴。','停车到加油机旁，补充汽车要用的燃料。')

    scene('fibre',S)
    stroke('M210 267L211 125',G,15)
    for x,y in [(163,136),(265,136),(216,90),(216,154)]:
        dot(x,y,49,W)
    arrow(322,148,82)
    for i in range(6):
        stroke(f'M445 {85+i*29}q45 -36 95 -2t123 -9',W,12)
    end('纤维','白色棉桃旁的箭头指向六根放大的细丝。','棉花拆开，能看到一根根细丝。')

    scene('radium',V)
    bust(249,141,1.22,W,"bob")
    stroke("M208 249V224H232V249",TEAL,5)
    rect(403,112,246,164,8,GREY)
    dot(526,187,83,Y)
    for a in range(0,360,120):
        at(526,187,1,a)
        path('M-32 -55A64 64 0 0 1 32 -55L9 -16H-9Z',N)
        close()
    dot(526,187,11,N)
    rays(544,80,.81)
    end('镭','女科学家身旁是带有放射性警告标记的容器。','记住居里夫人发现的强放射性元素。')


def draw():
    first()
    second()
    third()
    fourth()
    fifth()
    sixth()
    seventh()
    eighth()
