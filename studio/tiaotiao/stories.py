"""Wide story panels for meanings that need a relationship or a change of state.

Coordinates on each panel run from (0, 0) to (460, 240). Small objects use
the studio's existing 32-unit vector paths. No fonts or remote references.
"""
from extra import (_p as fill, _line as line, _rect as box, _dot as dot,
                   NAVY, STEEL, SKY, MINT, TEAL, ORANGE, GOLD, RED, BLUE, WHITE, CREAM)


def arrow(x, y, direction=1, color=TEAL):
    return (f'<g transform="translate({x} {y}) scale({direction} 1)">'
            + line('M-24 0H24M6 -18L24 0L6 18', color, 11) + '</g>')


def tick(x, y, yes=True, r=26):
    symbol = 'M-12 0L-3 10L14 -10' if yes else 'M-10 -10L10 10M-10 10L10 -10'
    return (dot(x, y, r+3, WHITE) + dot(x, y, r, TEAL if yes else RED)
            + f'<g transform="translate({x} {y}) scale({r/26:.2f})">'
            + line(symbol, WHITE, 7) + '</g>')


def clock(x, y, hour):
    sector = 'A34 34 0 1 1 -30 17' if hour.startswith('-') else 'A34 34 0 0 1 30 -17'
    return (box(x-11,y-53,22,14,4,TEAL)+dot(x,y,45,TEAL)+dot(x,y,37,WHITE)
            + f'<g transform="translate({x} {y})">' + fill(f'M0 0V-34{sector}Z',GOLD)+'</g>'
            +line(f'M{x} {y-27}v27l{hour}', NAVY,8)+dot(x,y,6,ORANGE))


def dial(x, needle):
    return (f'<g transform="translate({x} 124)">'
            + dot(0,0,86,NAVY)+dot(0,0,75,WHITE)
            + line('M-57 16A59 59 0 0 1 43 -40',TEAL,14)
            + line('M48 -34A59 59 0 0 1 57 16',RED,14)
            + line(f'M0 0L{needle}',ORANGE,10)+dot(0,0,12,NAVY)
            + box(-35,29,70,14,6,SKY)+'</g>')


def compose(assets):
    def obj(key, x, y, size, flip=1):
        return (f'<g transform="translate({x} {y}) scale({flip*size/32:g} {size/32:g}) translate(-16 -16)">'
                + assets[key] + '</g>')

    def pair(a, b, left, right):
        return (obj(a,105,95,142)+obj(b,355,95,142)
                + obj(left,105,185,86)+obj(right,355,185,86))

    def label(x,y,face,thing):
        return (box(x-76,y-52,152,100,36,WHITE)
                +fill(f'M{x-10} {y+47}l26 21v-26Z',WHITE)
                +obj(thing,x,y,90)+obj(face,x,y+120,110))

    def stack(x, n):
        return ''.join(box(x-36,194-24*i,72,22,6,'#C27419')
                       +box(x-32,194-24*i,64,17,5,GOLD)
                       +box(x-21,196-24*i,7,13,2,CREAM) for i in range(n))

    def papers(x, y, n):
        return ''.join(box(x+i*31,y,49,64,6,BLUE)+box(x+i*31+4,y+4,41,56,4,WHITE)
                       +tick(x+i*31+24,y+32,r=16) for i in range(n))

    def steps(x, y, height):
        return box(x-54,y,108,height,7,ORANGE)+box(x-54,y,108,12,5,GOLD)

    def car(x,y,speed):
        streaks = ''.join(line(f'M{x-40} {y+i*19}h-{speed*(4-abs(i))}', ORANGE,8)
                          for i in [-1,0,1] if speed)
        return streaks+obj('🚗',x,y,115,-1)

    result = {}
    def add(key, description, drawing):
        result['@'+key] = (description,drawing)

    add('accountability','两位成员各自领到一件任务，分别打勾确认完成',
        ''.join(obj(person,x,58,100)+line(f'M{x} 112v20',NAVY,8)+box(x-78,130,156,97,17,WHITE)
                +obj(task,x-22,180,79)+tick(x+48,185,r=22)
                for x,person,task in [(110,'👧','📝'),(345,'👦','📊')]))
    add('amplification','吉他的细小声波通过音箱后变得更大',
        obj('🎸',60,117,117)+obj('🔊',224,120,126)
        +''.join(line(f'M{x} {120-h}v{2*h}',TEAL,10)
                 for x,h in [(128,12),(145,27),(162,12),(307,28),(334,62),(361,94),(388,62),(415,28)]))
    add('separation','纸张和瓶子分别落进两只不同颜色的桶',
        ''.join(obj(k,x,50,85)+line(f'M{x} 106v28m-14 -13l14 14 14 -14',NAVY,8)
                +box(x-74,148,148,84,15,c)+box(x-83,145,166,14,6,NAVY)+obj('♻',x,194,59)
                for k,x,c in [('📰',110,SKY),('🍾',350,GOLD)]))
    add('loyalty','晴天和雨天，小狗都跟着同一个人',
        ''.join(obj(k,x,51,80)+obj('🚶',x-34,158,136)+obj('🐕',x+47,181,89)
                for x,k in [(93,'☀'),(355,'🌧')])+obj('❤',223,122,67))
    add('efficiency','两台电脑完成相同任务，右侧用时更短',
        ''.join(obj('💻',x,76,151)+tick(x+44,65,r=24)+clock(x,187,time)
                for x,time in [(99,'-22 13'),(359,'22 -10')])+arrow(229,122))
    add('compatibility','拼图块对准手机上的空位，装入后亮起绿勾',
        box(245,4,149,232,18,NAVY)+box(254,18,131,198,13,SKY)
        +box(302,221,35,6,3,WHITE)+obj('🧩',90,117,144)+arrow(195,116)
        +obj('🧩',319,117,112)+tick(387,178,r=34))
    add('accumulation','雪一层层积在路边，最后埋住车轮',
        box(12,130,436,90,16,NAVY)+line('M32 168H84M201 168H247M366 168H423',GOLD,8)
        +obj('🚗',123,124,132)+obj('🚗',350,124,132)
        +fill('M10 217Q81 186 191 197Q246 184 277 161Q290 140 345 152Q399 123 450 136V232H10Z',WHITE)
        +line('M12 217Q81 186 191 197Q246 184 277 161Q290 140 345 152Q399 123 450 136',BLUE,6)
        +obj('❄',102,40,53)+obj('❄',340,34,60)+obj('❄',414,53,46)+arrow(231,89))
    add('distinction','左边是一天的天气，右边是一叠跨年的气候记录',
        obj('📅',91,97,144)+obj('🌦',97,166,103)
        +line('M244 32L194 206',NAVY,10)
        +obj('📅',385,78,135)+obj('📅',352,100,134)+obj('📅',319,122,134)+obj('📈',369,168,118))
    add('productivity','两个时钟时间相同，右侧却做完更多份工作',
        clock(98,73,'22 14')+clock(350,73,'22 14')+papers(55,143,2)+papers(260,143,5)+arrow(207,131))
    add('connection','电脑和地球之间的信号线上爬着一只蜗牛',
        obj('💻',82,130,153)+obj('🌍',387,131,132)
        +line('M146 146H323',TEAL,10)+obj('🐌',234,104,102,-1)+obj('📶',234,190,59))
    add('unconditional','答对或答错，孩子都收到同样的一颗爱心',
        pair('👧','👧','❤','❤')+tick(167,70)+tick(415,70,False)+line('M210 172H250M210 197H250',NAVY,9))
    add('awareness','一双眼睛注意到地球旁的高温计',
        obj('👀',85,123,145,-1)+arrow(194,118)+obj('🌍',320,134,188)+obj('🌡',388,69,118))
    add('perseverance','日历上接连打勾，书本旁终于出现奖牌',
        box(16,21,230,202,14,WHITE)+box(16,21,230,44,12,RED)
        +''.join(tick(54+j%4*51,96+j//4*49,r=18) for j in range(12))
        +obj('📚',350,157,151)+obj('🏅',372,73,126))
    add('morality','捡到钱包，交到伸出的手上打勾，藏进衣袋打叉',
        obj('👛',58,121,104)+line('M121 118H147L198 61H226M147 118L198 178H226',NAVY,8)
        +obj('🫴',298,71,123)+obj('👛',318,34,62)+tick(410,61)
        +obj('👛',291,153,73)+fill('M234 159H343V206L289 232L234 206Z',BLUE)
        +line('M245 169H332V201L289 221L245 201Z',SKY,5)+tick(410,178,False))
    add('equity','个子矮的孩子多垫一层，两人都能越过围栏看到球赛',
        obj('⚽',232,43,75)+box(14,94,432,125,12,'#C69162')
        +''.join(box(i,86,23,132,6,'#EFC68D') for i in range(22,429,36))
        +box(22,115,417,15,4,'#C69162')+box(22,169,417,15,4,'#C69162')
        +box(77,77,83,119,20,BLUE)+box(308,77,68,71,22,TEAL)
        +obj('👦',119,62,117)+obj('👧',342,63,105)
        +steps(119,195,38)+steps(342,150,39)+steps(342,194,39))
    add('permission','家长在同意书上签字后，校车才出发',
        obj('👪',66,122,120)+obj('📝',217,121,158)+tick(263,64)+arrow(294,158)+obj('🚌',380,131,134))
    add('cooperation','行李箱打开，配合放大镜检查后出现绿勾',
        obj('🧳',83,116,143)+arrow(169,118)+box(214,96,174,102,13,BLUE)
        +box(214,24,174,67,13,TEAL)+box(225,108,152,76,10,WHITE)
        +obj('👕',278,149,84)+obj('🔍',354,96,126)+tick(412,173))
    add('acceleration','仪表指针从低速升到高速，中间是秒表',
        dial(95,'-48 8')+dial(365,'50 -21')+obj('⏱',230,72,88)+arrow(230,152))
    add('obligation','家长送背书包的孩子去学校，路上标着必做任务',
        obj('👩',64,108,105)+obj('👧',153,133,86)+obj('🎒',122,183,79)
        +obj('📋',229,75,112)+tick(245,87,r=22)+arrow(234,167)+obj('🏫',368,128,174))
    add('judgment','先权衡两边的选项，再选定其中一个',
        obj('⚖',100,121,185)+arrow(224,121)+box(275,22,153,194,15,WHITE)
        +tick(314,78)+tick(314,158,False)+line('M358 78H402M358 158H402',NAVY,9))
    add('independence','一个人带着自己的行李和钥匙迈向新家',
        obj('🚶',103,120,204,-1)+obj('🧳',52,178,101)+obj('🔑',175,118,86)
        +arrow(239,108)+obj('🏠',357,128,181))
    add('advancement','从一副听诊器到能看到骨骼的检查设备',
        obj('🩺',100,152,145)+line('M154 85L272 37H237M272 37L257 73',TEAL,10)
        +box(290,28,144,152,12,NAVY)+box(298,36,128,135,8,'#154372')
        +line('M350 159L351 132M376 159L372 132M346 117L336 99M362 115V94M378 116L384 97',SKY,10)
        +line('M332 89L326 65M349 82L346 51M366 80V46M383 85L388 58M392 104L407 83',WHITE,9)
        +line('M338 120L319 104',WHITE,8)+box(348,179,24,28,3,NAVY)+box(313,200,94,17,8,NAVY))
    add('inference','看到哈欠，想到深夜还醒着的情景，旁边留着问号',
        obj('🥱',81,146,152)+dot(169,112,9,WHITE)+dot(193,87,16,WHITE)
        +box(208,16,229,181,65,NAVY)+obj('🌙',275,80,93)+obj('👀',348,141,98)+obj('❓',402,49,58))
    add('accelerate','绿灯亮起，同一辆车后的速度线越来越长',
        box(13,29,57,137,16,NAVY)+dot(41,57,15,STEEL)+dot(41,97,15,STEEL)+dot(41,137,18,'#69FA69')
        +line('M12 205H448',NAVY,10)+car(135,148,0)+car(255,148,5)+car(397,148,14)
        +line('M108 77L413 28L381 17M413 28L387 57',TEAL,10))
    add('outspoken','大家都保持沉默，一人站出来公开反对',
        obj('🤫',70,118,109)+obj('🤫',183,118,107)+obj('🗣',303,152,137)
        +box(339,9,108,97,29,WHITE)+fill('M361 101L352 129L391 98Z',WHITE)+tick(393,57,False,34))
    add('undivided','把手机静音放到一旁，专注倾听说话人',
        obj('📱',58,125,128)+obj('🔇',91,158,75)+line('M157 36L137 208',STEEL,8)
        +obj('🗣',242,121,142)+obj('👂',391,121,121))
    add('disagreement','两个人各想吃一种晚饭，中间画着叉',
        label(106,65,'👧','🍜')+label(348,65,'👦','🍕')+tick(227,128,False,30))
    add('probability','同样大小的圆盘中，四分之三区域有雨，四分之一晴',
        dot(225,120,115,WHITE)+dot(225,120,107,BLUE)
        +fill('M225 120V13A107 107 0 0 1 332 120Z',GOLD)
        +line('M225 13V227M118 120H332',WHITE,7)
        +''.join(obj(k,x,y,65) for x,y,k in [(179,74,'🌧'),(179,166,'🌧'),(271,166,'🌧'),(271,74,'☀')]))
    add('motivation','同样是运动，电量从快耗尽变成满格，人物也动了起来',
        obj('😞',98,77,123)+obj('🪫',98,188,87)+arrow(218,123)
        +obj('🏃',348,73,140,-1)+obj('🔋',350,186,95))
    add('compromise','两边的金币堆一高一低，箭头都指向中间的折中数量',
        stack(51,2)+stack(229,4)+stack(410,6)+arrow(135,101)+arrow(315,101,-1)+obj('🤝',228,58,108))
    add('unbelievable','长出一双翅膀的小猪在云朵上飞',
        obj('☁',69,190,99)+obj('☁',383,160,116)+obj('🪽',117,79,148,-1)
        +obj('🪽',331,79,148)+obj('🐷',225,96,159)
        +line('M145 220Q225 196 303 220',STEEL,7))
    add('clarity','计划中原来乱成一团的线路变成三个有序步骤',
        box(8,26,165,186,18,WHITE)
        +line('M32 62Q224 191 93 159T101 73T89 119T79 92T127 180',RED,10)
        +arrow(215,121)+box(259,26,188,186,18,WHITE)
        +''.join(tick(296,y,r=18)+line(f'M334 {y}h80',NAVY,11) for y in [68,118,168]))
    add('tolerance','两个人偏好不同的食物，仍愿意握手',
        label(96,65,'👧','🍜')+label(360,65,'👦','🍕')+obj('🤝',226,161,128)+obj('🌍',227,55,76))
    add('unsuccessful','靶心空着，一支飞镖偏离圆靶落在右下方',
        ''.join(dot(170,110,r,c) for r,c in [(107,RED),(83,WHITE),(61,RED),(37,WHITE),(16,RED)])
        +line('M406 139L290 217',NAVY,10)
        +fill('M282 224L301 191L319 215Z',NAVY)
        +fill('M364 163L376 120L423 93L411 134L451 139L405 169Z',BLUE)+tick(354,54,False,31))
    add('bun','表面撒着芝麻的小圆面包',
        fill('M92 156C92 1 368 1 368 156Q368 217 230 217Q92 217 92 156Z','#AE5725')
        +fill('M92 146C92 -3 368 -3 368 146Q359 183 230 183Q101 183 92 146Z','#F7AB42')
        +line('M125 112Q138 70 203 58','#FFDB8E',15)
        +line('M194 95l9 5M244 84l-4 10M281 105l9 -5M238 127l12 3M163 125l8 -7',CREAM,9))
    return result
