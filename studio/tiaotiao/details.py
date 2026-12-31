"""Original vocabulary-specific miniatures. All coordinates fit the 32-unit prop grid."""
from extra import (_dot as dot, _line as pen, _p as fill, _rect as box, _spin as rotate,
                   NAVY, STEEL, SKY, MINT, TEAL, ORANGE, GOLD, RED, BLUE, OAK, HONEY, WHITE, CREAM)

LABELS = {
    '芯':'微处理器','风车':'风车','木星':'带大红斑的木星','棱镜':'三棱镜','暖气':'暖气片',
    '元音':'三个字母 a','分子':'分子模型','≈':'约等号','灯丝':'灯泡里的灯丝','分岔':'岔路',
    '垂线':'相交成直角的两条线','轨道':'太阳和行星的椭圆轨道','振幅':'从波形中线到波峰的箭头',
    '弹性':'拉开的橡皮筋','移植':'肾脏','红雀':'红雀','木轭':'木轭','经线':'标出经线的地球',
    '放射':'从中心伸向四周的道路','分块':'分格的方块','折路':'曲折的山路','发霉':'长霉斑的面包',
    '木钉':'从木板伸出的钉子','体秤':'体重秤','分配':'分发到两组的小球','小数':'小数点和数字',
    '回归线':'地球上的两条回归线','连字符':'两个字块间的短横线','不定式':'表示不定式的小词和加号',
    '下标':'水分子式右下方的数字','零':'框中的零','东方明珠':'东方明珠塔','针灸':'穴位上的细针',
    '👩‍🦱':'卷发的女子','👱‍♀':'金发的女子','绝缘':'金属导线和绝缘外皮','电极':'两极标记',
    '横梁':'桥面下横向架设的支撑梁','拍槌':'木槌','电容':'电容器','电阻':'色环电阻器',
    '半径':'圆心到边缘的线段','格架':'木格架','滑翔机':'滑翔机','陡坡':'山间的陡坡',
}
GLOBE = (dot(16,16,14,BLUE)+dot(16,16,12.8,SKY)
         +pen('M3 16H29M16 3V29M16 3C5 6 5 26 16 29C27 26 27 6 16 3',TEAL,.7))
WHITEBOARD = box(1,4,30,24,4,NAVY)+box(2,5,28,21,3,WHITE)
DETAILS = {
 '元音': ''.join(f'<g transform="translate({n} 15)">'+box(-4.8,-6,9.6,13,2,col)
               +pen('M-2 -2.7 C4 -5 3 0 2.5 4M2.5 0C-4 -1 -4 6 2.5 3',WHITE,1.5)+'</g>'
               for n,col in [(5.5,ORANGE),(16,TEAL),(26.5,RED)]),
 '放射':dot(16,16,14,MINT)+rotate(box(14.3,1,3.4,12,1,NAVY)+pen('M16 3V10',WHITE,.65),*range(0,360,45))
        +dot(16,16,6,CREAM)+dot(16,16,4,ORANGE),
 '石英':fill('M2 22L3 9L10 14L15 3L19 1L24 9L22 17L30 11L29 24L18 30L7 28Z','#408EC0')
       +fill('M8 24L11 13L19 1L24 9L18 28Z',SKY)+fill('M11 13L19 1L17 12Z',WHITE)
       +fill('M18 28L17 12L24 9Z','#77BADD')+fill('M10 26L3 9L10 14ZM19 29L30 11L27 22Z','#D7FAFD'),
 '木钉':box(2,15,28,13,2,OAK)+box(2,15,28,9,2,HONEY)+pen('M6 18H13M21 21H27',OAK,.7)
       +pen('M16 18L20 5M16 4L24 6',NAVY,3)+pen('M16 17L19 7',STEEL,1),
 '经线':GLOBE+pen('M16 3C27 6 27 26 16 29',RED,2.2),
 '回归线':GLOBE+pen('M4.6 10.8H27.4M4.6 21.2H27.4',RED,1.8),
 '分块':box(1,1,30,30,2,WHITE)+''.join(box(2+i*7,2+j*7,6.4,6.4,.5,
        [TEAL,SKY,BLUE,ORANGE][(i+2*j)%4]) for i in range(4) for j in range(4)),
 '滤网':pen('M2 13H30',NAVY,2)+fill('M4 14C4 29 26 29 26 14Z',STEEL)
       +box(4,10,22,5,2,SKY)+''.join(dot(8+4*i+j*2,17+3*j,.9,NAVY) for j in range(3) for i in range(4-j))
       +pen('M10 25V27M16 26V30M21 25V27',BLUE,1.6),
 '折路':fill('M1 29L16 2L31 29Z',TEAL)+fill('M11 11L16 2L21 11L16 9Z',WHITE)
       +pen('M13 28L22 24L10 20L19 16L14 14',CREAM,2.3),
 '拍槌':box(4,25,20,4,1,OAK)+box(6,23,16,3,1,HONEY)
       +'<g transform="rotate(29 13 12)">'+box(12,10,19,4,1.5,OAK)+box(7,4,12,16,1,OAK)
       +box(8,9,10,6,1,GOLD)+box(6,3,14,3,1,HONEY)+box(6,18,14,3,1,HONEY)+'</g>',
 '发霉':fill('M4 14C-5 -3 37 -3 28 14V27H4Z',OAK)+fill('M6 13C-2 0 34 0 26 13V25H6Z',CREAM)
       +''.join(dot(x,y,r,col) for x,y,r,col in [(10,10,3,TEAL),(14,12,2,MINT),(21,18,4,TEAL),(15,21,2,MINT),(19,19,1,SKY),(23,7,1,TEAL)]),
 '体秤':box(2,2,28,28,5,TEAL)+box(3,2,26,24,4,MINT)+box(7,5,18,10,4,WHITE)
       +pen('M10 10Q16 4 22 10',NAVY,1)+pen('M16 13L19 8',RED,1.5)
       +box(6,17,6,7,3,TEAL)+box(20,17,6,7,3,TEAL),
 '横梁':box(4,10,5,19,1,STEEL)+box(23,10,5,19,1,STEEL)+box(1,7,30,4,1,NAVY)
       +box(2,12,28,4,.5,ORANGE)+pen('M4 13H28',GOLD),
 '分配':dot(16,6,4,ORANGE)+pen('M16 11L7 18M16 11L25 18M7 15V18H10M22 18H25V15',NAVY,1.7)
       +box(1,20,13,10,2,TEAL)+box(18,20,13,10,2,BLUE)
       +''.join(dot(x,25,2.6,GOLD) for x in (5,10.5,22,27.5)),
 '小数':WHITEBOARD+pen('M9 12V20M19 12H15V16Q21 15 19 19Q18 21 15 20M23 12H26V20H23Z',NAVY,1.5)
       +dot(12,20,1.3,RED),
 '连字符':box(1,8,10,16,2,BLUE)+box(21,8,10,16,2,TEAL)+box(12.5,14.5,7,3,.8,RED),
 '不定式':WHITEBOARD+pen('M8 9V19Q8 22 11 20M6 13H11M23 16H28M25.5 13.5V18.5',NAVY,2)
        +'<ellipse cx="16" cy="17" rx="3" ry="4" fill="none" stroke="#2056A6" stroke-width="2"/>',
 '下标':WHITEBOARD+pen('M6 10V19M6 14.5H12M12 10V19M21 11Q27 8 27 15T21 19Q18 16 21 11Z',NAVY,2)
       +pen('M14 19Q15 17 17 19Q18 20 14 23H18',RED,1.5),
 '红宝石':fill('M1 12L8 5H24L31 12L16 29Z','#D52154')+fill('M1 12L8 5H24L31 12Z','#FF7993')
        +fill('M9 12L16 5L23 12L16 29Z','#F63D6A')+fill('M3 11L9 6H13L8 11Z',WHITE),
 '零':WHITEBOARD+'<ellipse cx="16" cy="15.5" rx="5.5" ry="7.5" fill="none" stroke="#ED5542" stroke-width="3"/>',
}

# These concrete nouns need their own silhouettes even when the headword is hidden.
DETAILS.update({
    '卷笔刀': (
        fill('M2 14L20 4L30 10V21L12 29L2 24Z', '#0B889E')
        + fill('M2 14L20 4L30 10L12 20Z', '#32DFC5')
        + fill('M2 14L12 20V29L2 24Z', '#07657C')
        + '<ellipse cx="7" cy="21.6" rx="3.3" ry="3.8" transform="rotate(-31 7 21.6)" fill="#1A3246"/>'
        + fill('M5 14L21 5.7L27 9.5L11 18Z', STEEL)
        + fill('M6 14L22 6L26 8.5L10 16.7Z', WHITE)
        + pen('M11 16L25 8.9','#C2DCE8',1.5)
        + dot(16,11.4,1.6,NAVY)+pen('M15.3 11.8L16.7 11',WHITE,.65)
        + pen('M16 21L25 16.6M16 24L25 19.6',MINT,1)
    ),
    '计算器': (
        box(4,1,24,30,3,NAVY)+box(4,1,24,27.8,3,'#4A749B')+box(6.2,3,19.6,8,1.5,'#ABF3DB')
        +pen('M14 5H16V7H14V9H16M18 5H20V9M22 5H24V9H22Z',NAVY,.82)
        +''.join(box(6.4+5*i,13+5*j,4.2,3.7,1,ORANGE if i==3 else CREAM)
                 for i in range(4) for j in range(3))
        +pen('M22.5 14.8H24.5M23.5 13.8V15.8M22.5 19.8H24.5M22.5 24.3H24.5M22.5 25.5H24.5',WHITE,.65)
    ),
    '铅笔盒': (
        box(1,5,30,22,3,TEAL)+box(2,6,28,9,2,MINT)+box(2,16,28,9,2,SKY)
        +box(10,14,12,2,.7,NAVY)+box(13,25,6,2,.5,GOLD)
        +''.join(box(5,17.5+2.4*i,18,1.9,.35,c)+fill(f'M23 {17.5+2.4*i}l4 .95l-4 .95Z',OAK)
                 for i,c in enumerate((RED,GOLD,BLUE)))
        +box(5,8,12,5,1,CREAM)+pen('M7 10H14',TEAL,.8)
        +box(20,8,6,5,1,'#F296A6')+box(20,8,3,5,.8,WHITE)
    ),
    '烘干机': (
        box(4,1,24,30,2.5,STEEL)+box(4,1,23,28.5,2.5,'#D7EEF2')+box(5,2,21,5,1,WHITE)
        +dot(9,4.5,1.45,BLUE)+box(16,3,8,3,1,NAVY)+dot(22,4.5,.7,MINT)
        +dot(15.6,18,9.6,NAVY)+dot(15.6,18,7.6,SKY)
        +fill('M8.5 18Q12 14 17 19T23 17Q22 26 15 25T8.5 18Z',ORANGE)
        +pen('M12 16Q13 11 18 13',WHITE,1.6)+box(23,15,2.7,6,.8,STEEL)
    ),
    '鸟笼': (
        '<circle cx="16" cy="4" r="2.4" stroke="#88552A" stroke-width="1.5" fill="none"/>'
        +fill('M4 28V18A12 12 0 0 1 28 18V28Z','#FFF9DA')
        +pen('M4 28V18A12 12 0 0 1 28 18V28M4 24H28',OAK,1.6)
        +pen('M9 6H23M5 15H27',HONEY,1.3)
        +dot(18,17,3.8,TEAL)+dot(15,20,4.8,MINT)+dot(19,16,1,NAVY)
        +fill('M21 16L25 18L21 19Z',ORANGE)+fill('M17 19Q14 17 7 23Q18 23 17 19Z',BLUE)
        +pen('M10 27V16Q10 8 16 6M22 27V16Q22 8 16 6M16 7V27',HONEY,.95)
        +box(2,26,28,4,1.6,OAK)+box(2,26,28,1.7,.8,HONEY)
    ),
    '温室': (
        fill('M1 13L10 4H22L31 13V28H1Z',SKY)
        +fill('M1 13L10 4L19 13V28H1Z','#D5FAEF')
        +''.join(fill(f'M{x} 27q-6 -1 -6 -8q5 0 6 5q1 -9 5 -9q0 9 -5 12',TEAL) for x in (9,23))
        +pen('M1.5 27V13L10 4H22L30.5 13V27ZM1.5 13H30M10 4L19 13V27M16 4L25 13V27M10 13V27',NAVY,1.15)
        +box(0.7,26,30.6,3,1,OAK)
    ),
    '灌木': (pen('M10 27L9 21M19 27L20 18',OAK,2.2)
           +''.join(dot(x,y,r,c) for x,y,r,c in [(7,20,6,TEAL),(16,16,9,'#298F70'),(26,20,5,TEAL),
                       (7,16,5,'#74BC60'),(20,14,6,'#57BA67'),(15,20,6,'#4DA953'),(13,12,5,'#93CE58')])
           +''.join(dot(x,y,1.05,CREAM) for x,y in [(8,15),(17,10),(13,20),(24,18)])),
    '微波炉': (box(1,6,30,20,2,NAVY)+box(1,5,30,19,2,STEEL)+box(3,7,19,15,1.5,NAVY)
            +dot(26.5,10,2,GOLD)+dot(26.5,16,2,SKY)+box(24.5,20,4,1,0,WHITE)
            +fill('M6 15H19Q12 26 6 15Z',WHITE)+pen('M6 15H19',ORANGE,1.3)
            +pen('M10 13q-1 -1 0 -2t0 -2M14 13q-1 -1 0 -2t0 -2',SKY,.8)+box(21,8,2,13,1,WHITE)),
})
LABELS.update({'微波炉':'装着汤碗的微波炉','鸟笼':'带栖木和小鸟的笼子','铅笔盒':'打开的彩色铅笔盒',
               '卷笔刀':'带有圆形插孔和金属片的卷笔刀','计算器':'带数字屏和按键的计算器'})
