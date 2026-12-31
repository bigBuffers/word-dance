"""Space, transport, quantities and relationships. Shared objects carry contrasting visual cues."""
from common import start, end, oval, rect, path, group, close

INK = '#194665'
SKY = '#86D7EF'
SEA = '#387EBC'
TEAL = '#15887D'
RED = '#E75442'
GOLD = '#FFBD43'
CREAM = '#FFF5D8'
WHITE = '#FFFFFF'


def day(w):
    start(w, SKY, '#F8F5CC')


def desk(w):
    start(w, '#FFE2AB', '#FFF6E7')
    oval(400, 296, 215, 13, '#B07645', .13)


def night(w):
    start(w, '#142350', '#4A6DA4')
    for x, y in [(79,130),(226,67),(711,89),(580,225),(147,258),(639,291),(533,44),(96,50)]:
        oval(x,y,3,3,WHITE)


def earth(x,y,s):
    group(f'translate({x} {y}) scale({s})')
    oval(0,0,112,112,'#9BDAEB')
    oval(0,0,106,106,SEA)
    oval(-8,-8,95,96,'#39A6DA')
    path('M-99 -22 Q-90 -84 -35 -96 L-2 -86 -20 -62 -45 -59 -39 -38 -60 -5 -38 10 -50 14 -80 -6Z','#8ED765')
    path('M-50 9 L-25 4 11 28 -4 50 -26 62 -33 92 -44 79 -39 56 -60 38Z','#B3E15F')
    path('M24 -66 L57 -82 Q88 -61 99 -28 L76 -17 90 2 70 12 61 49 43 60 38 29 19 12 37 -13 57 -10 40 -31 20 -29Z','#89CF50')
    path('M-37 -99 Q0 -112 37 -99 L6 -93 -12 -83Z',WHITE)
    close()


def plane(x,y,s,angle):
    group(f'translate({x} {y}) rotate({angle}) scale({s})')
    path('M-155 -10 L-183 -70 H-153 L-94 -10 M20 -9 L-26 -77 H-60 L-39 0',RED)
    path('M-178 -19 H117 Q146 -19 182 9 Q193 33 101 33 H-97 Q-145 29 -178 -19Z',WHITE)
    path('M-147 13 H179 Q178 33 101 33 H-97 Q-132 28 -147 13','#B2D9EC')
    path('M116 -13 H141 L161 1 H118Z',INK)
    for i in range(-5,5):
        rect(i*21,-8,13,11,4,SEA)
    path('M-31 7 L-90 73 H-48 L46 7Z',SEA)
    close()


def clock(x,y,hour):
    group(f'translate({x} {y})')
    oval(0,0,83,83,TEAL)
    oval(0,0,74,74,WHITE)
    for i in range(12):
        group(f'rotate({30*i})')
        rect(-3,-67,6,12 if i%3==0 else 7,3,INK)
        close()
    group(f'rotate({30*hour})')
    path('M0 0V-36',INK,13)
    close()
    path('M0 0V-53',RED,7)
    oval(0,0,8,8,RED)
    close()


def arrow(x,y,s=1,deg=0):
    group(f'translate({x} {y}) rotate({deg}) scale({s})')
    path('M-152 0 L123 0','#854825',12)
    path('M103 -22 L167 0 103 22 113 0Z',INK)
    for p in (-157,-128,-99):
        path(f'M{p} -29 l24 8 17 21 -24 0Z M{p} 29 l24 -8 17 -21 -24 0Z',RED)
    close()


def bullseye(x,y,s):
    for i,r in enumerate([110,101,82,62,42,22]):
        oval(x,y,s*r,s*r,[INK,WHITE,RED,WHITE,RED,GOLD][i])


def thermometer(s,h):
    group(f'translate({s} 160)')
    rect(-38,-133,76,218,37,INK)
    rect(-31,-126,62,211,31,WHITE)
    oval(0,91,50,50,INK)
    oval(0,91,43,43,WHITE)
    oval(0,91,33,33,RED)
    rect(-12,-104,24,202,12,'#D7E8F1')
    rect(-11,90-h,22,h,11,RED)
    for y in range(-90,51,25):
        rect(15,y,13,4,2,INK)
    close()


def ruler(x,y):
    rect(x,y,446,68,8,GOLD)
    for i in range(43):
        rect(x+12+i*10,y,3,31 if i%5==1 else 15,1,'#895330')


def road():
    rect(0,128,800,157,0,'#586478')
    for x in range(20,800,115):
        rect(x,196,68,8,2,WHITE)
    rect(0,268,800,5,0,WHITE)


def draw():
    night('planet')
    earth(400,165,1.28)
    path('M237 193 Q148 300 447 221 Q660 159 525 139','#DDFAFF',4)
    oval(557,165,10,10,GOLD)
    end('行星','蓝绿色地球悬在星空中，细细的轨道绕过它。','站在太空看，脚下的地球也是一颗行星。')

    desk('globe')
    rect(323,277,154,20,9,INK)
    rect(392,232,16,50,3,INK)
    path('M351 27 A123 123 0 0 1 452 251 M363 27 L445 253',INK,9)
    earth(405,139,.92)
    for r in (42,80):
        group('translate(405 139) rotate(-20)')
        path(f'M0 -98 A{r} 98 0 0 0 0 98 A{r} 98 0 0 0 0 -98 M-96 0H96','#8AD6E5',2)
        close()
    oval(392,169,9,9,RED)
    end('地球仪','蓝绿色的球体有经纬网、倾斜的支架和底座。','桌上的地球，绕着斜轴转一圈。')

    night('satellite')
    earth(194,228,.76)
    group('translate(506 122) rotate(-17)')
    for x in [-200,64]:
        for i in range(4):
            for j in range(2):
                rect(x+34*i,-37+j*39,32,37,2,'#81D6F8')
        rect(x,-5,128,6,0,SEA)
    rect(-63,-58,126,113,12,GOLD)
    rect(-36,-36,73,70,9,'#B16742')
    path('M-63 16 Q-76 88 8 108Z',WHITE)
    oval(-64,102,9,9,GOLD)
    close()
    for x in (302,334,366):
        path(f'M{x} 167 q30 11 25 42','#8DF3FF',5)
    end('人造卫星','带两块太阳能板的卫星向地球发送信号。','两片太阳能板像翅膀，天上的卫星正往地面传信号。')

    day('aircraft')
    for x in [130,630]:
        oval(x,214,107,20,WHITE,.65)
        oval(x-23,206,47,36,WHITE,.65)
    plane(400,151,1.51,-6)
    end('飞机，航空器','一架白色客机有红色尾翼、成排舷窗和蓝色机翼。','看机翼、舷窗和尾翼，认出整架飞机。')

    day('flight')
    clock(182,142,9)
    for x in range(122,604,36):
        oval(x,287-(x-122)**2/2300,8,4,TEAL)
    oval(121,286,13,13,RED)
    plane(521,115,.89,-19)
    end('航班','时钟指向九点，一条虚线航路连着起飞的客机。','定好出发时间，沿着航线飞的这一班。')

    day('land')
    rect(0,233,800,79,0,'#627C8F')
    for x in range(20,800,96):
        rect(x,272,53,8,3,WHITE)
    plane(410,156,1.04,-4)
    for x in [351,490]:
        path(f'M{x} 172v46',INK,7)
        oval(x,221,15,15,INK)
    path('M677 78 V211 M653 182 L677 211 701 182',RED,12)
    end('降落','客机放下起落架，轮子贴近跑道，旁边箭头朝下。','轮子落到跑道上，飞机降落了。')

    day('noon')
    oval(400,74,48,48,GOLD)
    for x in (75,140,223,580,660,731):
        oval(x,225,47,17,WHITE,.65)
    clock(400,219,12)
    end('正午','太阳高悬，钟表的时针和分针叠在十二点。','太阳在头顶，两根针也一起朝正上方。')

    for word,heights,caption in [
        ('chart',[88,142,77,185,108,154],('图表','六根颜色不同、高低不一的柱子排在坐标轴上。','柱子高低排成图，成绩差别一眼看清。')),
        ('sharply',[54,61,62,71,208],('急剧地','前几根柱子相差很小，最后一根突然升高。','先缓缓走，最后一下陡然冲上去。')),
        ('decrease',[193,155,114,68],('减少','从左到右，柱子一根比一根矮，箭头朝下。','从高到低，数量逐渐减少。')),
        ('triple',[70,210],('增至三倍','左边是一格，右边用同样大小的三格叠成一柱。','一格变三格，正好是原来的三倍。'))]:
        desk(word)
        rect(134,15,532,291,18,WHITE)
        path('M181 50 V274 H628',INK,5)
        for i,h in enumerate(heights):
            x=212+i*360//(len(heights)-1)
            if word=='triple':
                for j in range(h//70):
                    rect(x-8,206-70*j,68,66,7,TEAL if i else RED)
                path('M321 168H515 M490 145L515 168 490 191',INK,10)
            else:
                rect(x,270-h,40,h,6,[TEAL,SEA,GOLD][i%3] if word=='chart' else TEAL)
        if word=='sharply':path('M227 186L495 170 580 37 M544 48L580 37 585 76',RED,10)
        if word=='decrease':path('M242 47L597 166 M577 127L597 166 551 177',RED,10)
        end(*caption)

    day('dozen')
    rect(133,33,534,257,26,TEAL)
    for i in range(12):
        x,y=189+84*(i%6),103+114*(i//6)
        oval(x,y,39,52,'#136461')
        oval(x,y,32,47,CREAM)
        oval(x-11,y-11,10,19,WHITE)
    end('一打，十二个','一盒鸡蛋整齐地排成两排，每排六个。','数两排，每排六颗，一打就是十二颗。')

    day('twice')
    for x,col in ((274,WHITE),(526,INK)):
        rect(x-112,19,224,280,26,col)
        oval(x,94,45,45,GOLD)
        if x>400:oval(x+20,78,43,43,INK)
        rect(x-12,176,24,101,12,RED)
        rect(x-12,155,24,51,7,RED)
        for y in range(155,203,10):rect(x+11,y,33,8,3,SKY)
    end('两次','太阳和月亮下各有一把牙刷。','早上刷一次，晚上刷一次，一共两次。')

    day('arrow')
    bullseye(672,162,.65)
    arrow(336,163,1.52)
    end('箭','带红色尾羽和尖头的长箭飞向远处的小靶。','前头尖、后头有羽毛，箭尖指向靶子。')
    day('target')
    bullseye(438,164,1.31)
    arrow(296,202,.88,-15)
    end('靶子，目标','一支箭射中红白同心圆中央的黄色靶心。','一圈一圈向内看，最中心就是要击中的目标。')

    desk('line')
    ruler(176,162)
    path('M189 155 H536',INK,8)
    path('M535 155L562 99 587 132Z','#CB8D61')
    path('M535 155L545 134 554 146Z',INK)
    path('M562 99L657 13 683 46 587 132Z',RED)
    end('线，直线','尺子上沿有一条笔直的深蓝线，铅笔停在尽头。','笔尖沿着尺子滑过去，留下一条直线。')
    day('measure')
    rect(174,110,450,61,8,'#AF7041')
    for x in (190,570):rect(x,170,38,130,5,'#845032')
    ruler(176,109)
    path('M180 50H620 M204 30L180 50 204 70 M596 30L620 50 596 70',INK,8)
    end('测量','刻度尺横跨桌面，两端的箭头标出桌子的宽度。','从这头对到那头，量量桌子有多宽。')

    day('thermometer')
    thermometer(400,163)
    end('温度计，体温计','一支带刻度的细长温度计，下端有红色圆泡。','看细管旁的一排刻度，读出温度计里的红线有多高。')
    night('temperature')
    thermometer(262,179)
    thermometer(541,72)
    path('M400 75 V234 M367 197L400 234 433 197',GOLD,13)
    end('温度，气温','夜空下两个温度计的红柱由高变低。','夜里红柱落下去，气温也跟着下降。')

    day('pyramid')
    oval(660,81,56,56,GOLD)
    rect(0,188,800,312,0,'#FFE3AE')
    for x,y,s in [(585,219,.62),(221,244,.65),(397,291,1)]:
        group(f'translate({x} {y}) scale({s})')
        path('M-195 0L0 -250 187 -16 54 14Z','#ECB451')
        path('M0 -250L187 -16 54 14Z','#B36332')
        close()
    end('金字塔','沙地上立着三座顶部尖、底部宽的金字塔。','四面斜着收上去，在最高处碰成一个尖。')
    night('tent')
    rect(0,194,800,78,0,SEA)
    rect(0,260,800,240,0,'#94C998')
    path('M150 291L293 55 520 67 666 273 460 301Z','#E97736')
    path('M150 291L293 55 460 301Z',GOLD)
    path('M233 293L295 144 377 297Z',INK)
    path('M94 294L293 55 520 67 731 287',CREAM,4)
    end('帐篷','湖边有一顶橙色帐篷，两根拉绳固定在草地上。','拉紧绳子撑起小屋，钻进三角门露营。')

    desk('shape')
    oval(401,250,226,50,WHITE)
    for y,col in ((44,'#AC5744'),(30,'#FFF3DC'),(15,'#D98652'),(0,'#FC797D')):
        group(f'translate(400 {y})')
        path('M0 233 C-341 46 -88 -14 0 68 C128 -30 287 72 0 233Z',col)
        close()
    end('形状','一个粉色夹层蛋糕，上面凹下去，底部收成爱心尖。','沿着蛋糕边缘描一圈，画出来的就是它的形状。')

    day('signal')
    rect(327,10,146,292,25,INK)
    for y,col in [(62,'#98545D'),(155,'#BA9148'),(248,'#32ED8F')]:oval(400,y,37,37,col)
    for x in (292,508):
        for i in (-1,0,1):path(f'M{x} {244+i*19} l{30 if x>400 else -30} {i*13}',TEAL,8)
    end('信号，交通信号灯','交通灯下方的绿色灯亮起来，向两侧发光。','绿灯亮起，发出可以通行的信号。')
    day('crossing')
    road()
    rect(200,128,404,138,0,'#586478')
    for x in range(214,585,49):rect(x,136,26,121,0,WHITE)
    path('M650 96V275',INK,10)
    rect(603,36,92,84,12,SEA)
    path('M649 50L687 105H612Z',WHITE)
    end('人行横道','黑色路面上有一排横穿道路的白条纹。','一排白条纹像斑马，沿着它们过马路。')
    day('speed')
    road()
    for x,y in [(67,122),(166,152),(52,181),(142,215)]:rect(x,y,174,8,4,WHITE)
    path('M342 149L444 70H570L668 152Z',RED)
    path('M393 134L455 84H491V134Z M507 84H561L623 134H507Z',INK)
    rect(319,135,400,91,31,RED)
    rect(669,153,48,21,10,GOLD)
    for x in (400,624):
        oval(x,223,44,44,INK)
        oval(x,223,21,21,WHITE)
    end('速度','红色小汽车在公路上疾驰，车后拖着长长的白线。','车尾的风线向后拖，车速快得追不上。')
