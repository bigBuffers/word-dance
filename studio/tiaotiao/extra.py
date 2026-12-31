"""Original, text-free 32-unit vector props for the Tiaotiao vocabulary scenes."""


def _p(d, fill):
    return f'<path d="{d}" fill="{fill}"/>'


def _line(d, color, width=1):
    return (f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{width}"'
            ' stroke-linecap="round" stroke-linejoin="round"/>')


def _rect(x, y, w, h, r, fill):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}"/>'


def _dot(x, y, radius, fill):
    return f'<circle cx="{x}" cy="{y}" r="{radius}" fill="{fill}"/>'


def _spin(art, *angles):
    return ''.join(f'<g transform="rotate({a} 16 16)">{art}</g>' for a in angles)


NAVY, STEEL, SKY = '#304669', '#7393ae', '#9de7ff'
MINT, TEAL = '#24c6af', '#08798c'
ORANGE, GOLD = '#ed8126', '#ffcf33'
RED, BLUE = '#e34a45', '#216ed1'
OAK, HONEY = '#995435', '#e3a15a'
WHITE, CREAM = '#fff', '#fff5d4'


CUSTOM = {
    '木星': (
        _dot(16, 16, 15, '#ffe2b5')
        + _p('M4 7a15 15 0 0 1 24 0Q16 10 4 7', '#e89a68')
        + _p('M2.25 10Q9 12 16 11T30.7 13L31 16Q21 13 15 15T1 14Z', '#bc6243')
        + _p('M1 17Q9 19 15 18T30.95 17L30.15 21Q22 20 15 22T2.25 22Z', '#eb9963')
        + _p('M4 25Q10 27 16 25T29.75 22Q20 32 4 25', '#be6345')
        + _p('M6 27Q16 30 26 27Q17 35 6 27', '#e8975b')
        + '<g transform="rotate(-11 21 21)"><ellipse cx="21" cy="21" rx="6" ry="3.5" fill="#ffd09c"/>'
          '<ellipse cx="21" cy="21" rx="4.5" ry="2.4" fill="#ce3d28"/></g>'
        + _line('M5 13Q6 8 12 5', CREAM, 1.7)
    ),
    '芯': (
        _spin(_line('M9 6V2M14 6V2M19 6V2M24 6V2', ORANGE, 2.5), 0, 90, 180, 270)
        + _rect(5, 5, 22, 22, 3, NAVY) + _rect(9, 9, 14, 14, 2, TEAL)
        + _rect(9, 9, 14, 12, 2, MINT) + _p('M10 15V10H17L10 17Z', '#a5ffea')
        + _dot(7.5, 24.5, 1, GOLD)
    ),
    '风车': (
        _p('M12 11L8 30H24L20 11Z', CREAM)
        + _p('M19 12L19 30H24L20 11Z', '#edb567')
        + _p('M13 30V26a3 3 0 0 1 6 0V30', OAK)
        + _p('M7 14Q9 11 15 6Q16 5 17 6L25 14Z', RED)
        + _line('M5 30H27', TEAL, 1.8)
        + '<g transform="translate(0 -2)">'
        + _spin(_p('M15 2H20V11H15Z', HONEY)
                + _line('M15 16V2H20V11H15M16 5H20M16 8H20', OAK, 1), 40, 130, 220, 310)
        + _dot(16, 16, 3, NAVY) + _dot(16, 16, 1.3, GOLD) + '</g>'
    ),
    '棱镜': (
        _p('M2 28L13 8L21 4L31 23L23 28Z', '#66aae9')
        + _p('M13 8L21 4L31 23L23 28Z', '#3985ce')
        + _p('M2 28L13 8L23 28Z', SKY)
        + _p('M6 25L13 11L15 15L10 25Z', '#dafaff')
        + _line('M1 23L8 17L18 17', WHITE, 1.6)
        + _p('M18 17L31 18V21Z', RED) + _p('M18 17L31 21V24Z', GOLD)
        + _p('M18 17L31 24V27Z', MINT) + _p('M18 17L31 27V30Z', '#8751bb')
    ),
    '活塞': (
        _rect(10, 1, 12, 4, 1, NAVY) + _rect(13, 4, 6, 14, 0, STEEL)
        + _rect(14, 5, 2, 11, 0, SKY) + _rect(6, 14, 20, 6, 1, ORANGE)
        + _rect(6, 15, 20, 2, 0, GOLD) + _rect(6, 20, 20, 8, 0, '#59b7ef')
        + _line('M5 9V29H27V9', NAVY, 3) + _line('M9 23H18M21 23H22', SKY, 1.6)
    ),
    '暖气': (
        _line('M6 25V30M25 25V30M2 15H30M2 23H30', NAVY, 2.1)
        + ''.join(_rect(x, 10, 5, 18, 2, '#ce5537') + _rect(x, 10, 4, 16, 2, '#ff9c5b')
                  + _line(f'M{x+1.6} 13V22', '#ffdfad', .9) for x in (2, 8, 14, 20, 26))
        + _line('M9 8Q12 6 9 5T9 1M16 8Q19 6 16 5T16 1M23 8Q26 6 23 5T23 1', RED, 1.5)
    ),
    '分子': (
        _line('M16 16L6 6M16 16L23 7M16 16L6 23M16 16L26 26', STEEL, 3)
        + _dot(16, 16, 7, NAVY) + _dot(14, 14, 2, STEEL)
        + ''.join(_dot(x, y, r, '#54aed5') + _dot(x-.6, y-.7, r-.7, '#d2f6fa')
                  + _dot(x-1.3, y-1.5, 1.2, WHITE) for x, y, r in [(6, 6, 4.5), (24, 8, 4),
                                                                      (6, 23, 4), (25, 25, 5.5)])
    ),
    '≈': (
        _rect(1, 1, 30, 30, 7, BLUE)
        + _line('M6 13C13 4 19 19 26 10M6 22C13 13 19 28 26 19', WHITE, 3)
    ),
    '灯丝': (
        _rect(13, 24, 6, 7, 2, NAVY)
        + _p('M11 24C11 20 5 20 5 12A11 11 0 0 1 27 12C27 20 21 20 21 24Z', '#ffda61')
        + _line('M14 23L12 13M18 23L20 13', OAK, 1.2)
        + _line('M11 13L13 10L15 13L17 10L19 13L21 10', RED, 1.8)
        + _line('M8 10Q9 6 13 5', CREAM, 2)
        + _rect(10, 22, 12, 6, 2, STEEL) + _line('M11 25H21', NAVY, 1)
    ),
    '分岔': (
        _rect(1, 2, 30, 28, 5, '#7fd687')
        + _p('M9 30L12 19L2 5H7L16 14L25 5H30L20 19L23 30Z', '#485675')
        + _line('M16 28V24M16 21V18M12 14L10 11M20 14L22 11M7 8L5 5M25 8L27 5', WHITE, 1.2)
    ),
    '邮票': (
        _rect(4, 2, 24, 28, 1, CREAM)
        + ''.join(_dot(x, y, 1.45, CREAM) for x in (4, 28) for y in range(3, 30, 4))
        + ''.join(_dot(x, y, 1.45, CREAM) for x in range(6, 28, 4) for y in (2, 30))
        + _rect(6, 4, 20, 24, .5, '#78d3f3')
        + _dot(20, 10, 3, GOLD) + _p('M6 23L13 10L19 21L22 16L26 21V28H6Z', TEAL)
        + _p('M13 10L10 16L13 15L16 16Z', WHITE)
        + _p('M6 22Q15 29 26 22V28H6Z', MINT)
    ),
    '垂线': (
        _rect(1, 1, 30, 30, 4, '#fff8e3')
        + _line('M4 24H28M11 4V28', BLUE, 2.5)
        + _line('M13 17H18V22', RED, 2.5)
    ),
    '轨道': (
        _rect(0, 4, 32, 24, 5, '#353679')
        + '<ellipse cx="16" cy="16" rx="13" ry="8" stroke="#a8baff" stroke-width="1.2" fill="none"/>'
        + _dot(7, 16, 4.4, ORANGE) + _dot(6.5, 15.5, 3.6, GOLD)
        + _dot(28, 16, 3.5, BLUE) + _dot(27, 15, 2.5, MINT)
        + _dot(17, 13, .8, WHITE) + _dot(21, 21, .7, WHITE) + _dot(12, 26, .6, WHITE)
    ),
    '保温瓶': (
        _line('M23 11Q29 11 28 16L27 20Q26 22 22 22', NAVY, 3)
        + _rect(7, 6, 17, 25, 4, BLUE) + _rect(7, 8, 14, 22, 4, '#37b8ed')
        + _rect(10, 12, 3, 13, 1.5, SKY) + _rect(7, 28, 17, 3, 1, NAVY)
        + _rect(8, 1, 15, 8, 2, NAVY) + _rect(8, 1, 12, 5, 2, STEEL)
        + _line('M9 7H22', SKY, .8)
    ),
    '振幅': (
        _rect(1, 1, 30, 30, 4, WHITE) + _line('M3 16H29', STEEL, 1)
        + _line('M3 16C7 2 12 2 16 16S25 30 29 16', BLUE, 1.8)
        + _line('M9.5 15V6M7.7 9L9.5 6L11.3 9', RED, 1.6)
        + _dot(9.5, 16, 1, RED)
    ),
    '弹性': (
        '<ellipse cx="16" cy="16" rx="13" ry="3" stroke="#ed6249" stroke-width="3" fill="none"/>'
        + _line('M10 8H2M5 5L2 8L5 11M22 24H30M27 21L30 24L27 27', BLUE, 2)
        + _line('M13 5H19M13 27H19', ORANGE, 2.6)
        + '<path d="M8 6L6 17L9 26M24 6L26 17L23 26" stroke="#ab7940" stroke-dasharray="1 3" fill="none"/>'
    ),
    '陡坡': (
        _p('M1 29L4 24L21 3H31V29Z', '#af6939')
        + _p('M1 29L4 24L21 3H31V7H23L6 29Z', '#6cc558')
        + _p('M1 28L20 2H28L7 28Z', NAVY)
        + _line('M7 24L9 21M12 17L15 13M18 9L21 5', WHITE, 1)
        + _line('M15 26H27V11M22 17L27 11L30 17', GOLD, 1.7)
    ),
    '格架': (
        _line('M4 30V3H28V30M4 26H28', OAK, 3)
        + _line('M12 4V26M20 4V26M5 11H27M5 19H27', HONEY, 2.5)
        + _line('M4 27Q1 24 6 17T5 6M28 27Q25 20 29 16', TEAL, 1.4)
        + _p('M4 13Q-1 12 1 6Q6 6 4 13M7 12Q6 6 13 7Q13 13 7 12M27 22Q20 23 20 16Q26 16 27 22', '#51b557')
    ),
    '雨衣': (
        _p('M9 11C7-2 25-2 23 11L28 15L31 23L26 25L23 20L25 31H7L9 20L6 25L1 23L4 15Z', GOLD)
        + _p('M11 10Q10 4 16 4T21 10L16 14Z', OAK)
        + _p('M1 23L6 25L8 22L2 20ZM31 23L26 25L24 22L30 20ZM9 21H14V26H9ZM18 21H23V26H18Z', ORANGE)
        + _line('M9 11L16 15L23 11M16 15V30', ORANGE, 1.3)
        + _line('M8 28H24', CREAM, 1.5)
        + _dot(18, 17, .75, NAVY) + _dot(18, 20, .75, NAVY)
    ),
    '针灸': (
        _p('M1 26Q2 17 10 15T22 15L31 20V29H1Z', '#ffc08d')
        + _p('M1 26Q12 22 18 25T31 24V29H1Z', '#e98b6e')
        + _dot(8, 21, 1.5, RED) + _dot(16, 18, 1.5, RED) + _dot(24, 21, 1.5, RED)
        + _line('M8 21L5 7M16 18V4M24 21L27 7', NAVY, .9)
        + _line('M5 9L4 5M16 7V2M27 9L28 5', TEAL, 2)
    ),
    '移植': (
        _line('M14 13C12 20 20 20 16 30', '#e19c50', 2.4)
        + _line('M13 13L25 10', BLUE, 2.7) + _line('M13 14L25 15', RED, 2.7)
        + _p('M16 4C5-3-3 15 6 24C13 31 19 24 15 18Q12 14 16 11Q21 7 16 4Z', '#bd3456')
        + _p('M13 4Q1 4 6 20Q9 26 13 23Q6 14 15 8Q17 5 13 4', '#f05b69')
        + _line('M6 10Q7 7 10 6', '#ffa888', 1.5)
        + _dot(24, 23, 7, TEAL) + _line('M24 19V27M20 23H28', WHITE, 2.7)
    ),
    '气压计': (
        _dot(16, 16, 15.5, NAVY) + _dot(16, 16, 13.6, '#f8f8ed')
        + _spin(_line('M16 4V6', NAVY, 1.2), *range(-120, 121, 20))
        + _dot(22, 11, 2.5, GOLD)
        + _p('M6 13Q5 10 8 10Q10 6 12 10Q15 10 14 13Z', STEEL)
        + _line('M6 17L19 16', RED, 1.8)
        + _dot(16, 16, 2.5, NAVY)
        + _p('M16 20Q10 26 16 27Q22 26 16 20', '#54a9e5')
    ),
    '滑翔机': (
        _p('M17 16L1 4L5 3L22 12L30 12L31 16L22 17L9 30L5 29Z', '#eaf7ff')
        + _p('M1 4L5 3L9 5L5 7ZM9 30L5 29L8 25L12 27Z', RED)
        + _p('M2 17L1 11L4 10L8 16L5 22H2Z', BLUE)
        + _p('M2 16Q15 15 20 12C26 9 31 12 31 15Q30 18 19 17H2Z', '#87bddd')
        + _p('M3 15Q19 12 22 11Q28 9 30 14Q16 13 3 16Z', WHITE)
        + _p('M20 13Q25 8 28 13Z', NAVY)
    ),
    '木轭': (
        _line('M3 9L4 20C4 29 12 29 12 20V9M29 9L28 20C28 29 20 29 20 20V9', OAK, 3)
        + _p('M1 5Q7 2 13 6H19Q25 2 31 5V14Q25 11 20 15H12Q7 11 1 14Z', HONEY)
        + _line('M2 13Q7 10 12 14H20Q25 10 30 13', OAK, 2)
        + _rect(13, 5, 6, 11, 1, NAVY)
        + _dot(16, 18, 4, NAVY) + _dot(16, 18, 2, CREAM)
        + _dot(4, 8, 1, OAK) + _dot(28, 8, 1, OAK)
    ),
    '金字塔': (
        _dot(23, 8, 5.8, GOLD)
        + _p('M13 22L24 12L31 23Z', HONEY)
        + _p('M24 12L31 23L27 22Z', OAK)
        + _p('M1 26L12 6L27 25L17 29Z', '#eeb362')
        + _p('M12 6L17 29L27 25Z', '#c67532')
        + _p('M8 13L12 6L17 12L14 14Z', '#ffe698')
        + _line('M7 17L14 18M5 21L15 22M10 18V21M8 24L15 25', '#d18e4c', .9)
        + _p('M1 26Q11 26 17 28Q21 25 31 24V29H1Z', '#ffcd76')
    ),
    '东方明珠': (
        _rect(1, 20, 6, 9, .5, '#729ac5') + _rect(3, 17, 3, 5, .5, '#729ac5')
        + _p('M25 28V15H29L31 28Z', '#5184b9') + _p('M22 29V18H25V29Z', '#7cb6d7')
        + _line('M16 1V10', RED, .95)
        + _line('M12 29L14 8M20 29L18 8M16 29V8M8 29L16 18L24 29', STEEL, 1.6)
        + _dot(16, 5, 1.4, RED)
        + _dot(16, 10, 3.9, '#db2c66') + _dot(16, 20, 5.6, '#db2c66')
        + _line('M12 10H20M10 20H22', NAVY, 1)
        + _line('M14 8L15 7.5M13 18L14.5 16.7', '#ffb9c5', 1.3)
        + _line('M2 29H30M4 31H17M20 31H29', '#209fd6', 1.5)
    ),
    '黑豹': (
        _line('M10 16Q1 14 2 8Q3 4 6 6', '#232035', 2.2)
        + _p('M10 16L15 24H18Q21 28 13 27L8 19M21 16L18 26Q17 30 23 28L21 25L25 17', '#42395d')
        + _p('M3 24L8 19C3 8 15 12 18 13Q25 8 26 17L29 23Q34 24 31 26H27L22 19Q16 22 12 20L6 26H1Q0 24 3 24', '#211d37')
        + _dot(19, 10, 2.7, '#292541') + _dot(28, 10, 2.7, '#292541')
        + _p('M18 14C18 6 29 6 29 14C29 23 18 23 18 14', '#393655')
        + _line('M20 13L22 14M26 14L28 13', '#c4eb4d', 1.4)
        + _dot(23, 17, 2, '#676481') + _dot(25, 17, 2, '#676481')
        + _p('M22 15H26L24 17Z', '#211d37')
    ),
    '红雀': (
        _line('M1 26L30 24M26 24L29 20', OAK, 2)
        + _p('M15 20L3 30L1 28L10 16Z', '#b7183d')
        + _line('M15 21L17 25M20 20L21 25', OAK, 1.4)
        + _p('M7 22Q8 15 15 9L15 2L19 5L19 1Q29 6 26 12Q24 27 7 22', '#ed383a')
        + _p('M4 21Q11 12 16 13Q22 15 12 20Z', '#b32640')
        + _line('M10 18L15 15', '#f87053', 1.2)
        + _p('M23 6Q27 6 27 10L22 15Q16 7 23 6', '#382139')
        + _p('M25 8L32 11L25 13L24 11Z', ORANGE)
        + _dot(23, 8.8, .95, WHITE)
        + _p('M26 24Q26 19 31 18Q32 23 26 24', '#4da859')
    ),
    '母狮': (
        _dot(6, 8, 5, '#c67735') + _dot(26, 8, 5, '#c67735')
        + _dot(6, 8, 3.2, OAK) + _dot(26, 8, 3.2, OAK)
        + _p('M3 17Q5 5 16 5Q27 5 29 17Q29 24 23 25Q16 33 9 25Q3 24 3 17', '#eba452')
        + _p('M13 7Q16 5 19 7L17 17H15Z', '#f8bd68')
        + _dot(16, 25, 4, CREAM) + _dot(12, 22, 5, CREAM) + _dot(20, 22, 5, CREAM)
        + _p('M12 18Q16 16 20 18L16 21Z', '#4d312d')
        + _line('M16 20V23Q14 26 12 24M16 23Q18 26 20 24', '#774337', 1)
        + _dot(10, 14, 2, '#3d2425') + _dot(22, 14, 2, '#3d2425')
        + _dot(9.5, 13.4, .7, WHITE) + _dot(21.5, 13.4, .7, WHITE)
        + _line('M3 20L9 21M4 24L9 23M23 21L29 20M23 23L28 24', WHITE, .65)
    ),
    '留声机': (
        _rect(3, 21, 24, 9, 1, OAK) + _rect(2, 20, 26, 3, 1, '#cb8140')
        + '<ellipse cx="14" cy="20" rx="10" ry="2.5" fill="#37283b"/>'
        + '<ellipse cx="14" cy="20" rx="4" ry="1" fill="#ef5b46"/>'
        + _line('M8 26H17', HONEY, 1.5) + _dot(23, 26, 1.5, GOLD)
        + _line('M25 22V13Q27 8 22 9M25 16L20 20', ORANGE, 2)
        + _p('M7 3Q15 4 21 10L24 11V14Q15 13 10 17Z', GOLD)
        + '<g transform="rotate(-21 8 10)"><ellipse cx="8" cy="10" rx="6" ry="9" fill="#ffad20"/>'
          '<ellipse cx="8" cy="10" rx="4.6" ry="7.5" fill="#9f5421"/></g>'
        + _line('M27 3V8', BLUE, 1.4) + _dot(25.6, 8, 1.8, BLUE)
        + _p('M27 2Q32 2 31 6L27 5Z', BLUE)
    ),
    '绝缘': (
        '<g transform="rotate(-38 16 16)">'
        + _rect(-1, 10, 21, 12, 3, '#24548c')
        + _rect(-1, 11, 19, 8, 2, BLUE)
        + _line('M1 13H15', '#7cc1fc', 1.5)
        + '<ellipse cx="18" cy="16" rx="3.4" ry="6" fill="#afcdde"/>'
        + '<ellipse cx="18" cy="16" rx="2.6" ry="4.6" fill="#423f64"/>'
        + _line('M18 14L31 12M18 16H33M18 18L31 20', '#cd6729', 2)
        + _line('M18 14L31 12M18 16H33M18 18L31 20', '#ffbb55', .85)
        + '</g>'
    ),
    '电阻': (
        '<g transform="rotate(-28 16 16)">'
        + _line('M0 16H32', STEEL, 2)
        + _p('M6 16Q6 8 12 11H20Q26 8 26 16Q26 24 20 21H12Q6 24 6 16', '#e4af73')
        + _line('M9 12V20', '#86503d', 2)
        + _line('M13 12V20', NAVY, 2) + _line('M17 12V20', RED, 2)
        + _line('M22 12V20', GOLD, 2) + _line('M8 14H24', '#ffe9c3', .75)
        + '</g>'
    ),
    '电容': (
        _line('M12 20V30M20 20V27', STEEL, 1.8)
        + _rect(6, 4, 20, 19, 3, NAVY)
        + '<ellipse cx="16" cy="22" rx="10" ry="2.5" fill="#1b2b53"/>'
        + _rect(6, 4, 20, 18, 2.5, BLUE) + _rect(9, 5, 3, 16, 1.5, '#56b7f6')
        + _rect(19, 5, 5, 17, .5, SKY)
        + _line('M20.5 10H22.5M20.5 15H22.5M20.5 20H22.5', NAVY, 1.3)
        + '<ellipse cx="16" cy="4.5" rx="10" ry="3" fill="#eff9ff"/>'
        + _line('M11 3L21 6M11 6L21 3', STEEL, 1)
    ),
    '电极': (
        _rect(3, 11, 26, 19, 3, BLUE) + _rect(4, 13, 24, 15, 2, SKY)
        + _p('M4 18Q9 16 16 18T28 18V26Q28 29 25 29H7Q4 29 4 26Z', '#32b8df')
        + _rect(7, 9, 5, 16, 1, '#cd5b36') + _rect(20, 9, 5, 16, 1, NAVY)
        + _dot(9.5, 6, 5, RED) + _dot(22.5, 6, 5, BLUE)
        + _line('M6.8 6H12.2M9.5 3.3V8.7M20 6H25', WHITE, 1.7)
        + _dot(14.5, 24, .8, WHITE) + _dot(17, 21, 1.1, WHITE) + _dot(15, 19, .6, WHITE)
    ),
}
