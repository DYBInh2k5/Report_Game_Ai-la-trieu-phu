# -*- coding: utf-8 -*-
import pygame
import random
import sys
import numpy as np
from pygame import mixer
import math
import os

# ── Khởi tạo ──────────────────────────────────────────────────────────────────
pygame.init()
mixer.init()

SCREEN_WIDTH  = 1400
SCREEN_HEIGHT = 900
screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption("Ai Là Triệu Phú")

# ── Màu sắc ───────────────────────────────────────────────────────────────────
BLACK       = (0,   0,   0)
WHITE       = (255, 255, 255)
GOLD        = (255, 215, 0)
DARK_BLUE   = (0,   0,   80)
NAVY_BLUE   = (0,   20,  60)
LIGHT_BLUE  = (0,   100, 255)
GREEN       = (0,   200, 0)
RED         = (200, 0,   0)
DARK_RED    = (140, 0,   0)
ORANGE      = (255, 140, 0)
PURPLE      = (100, 0,   150)
DARK_PURPLE = (50,  0,   100)
GRAY        = (80,  80,  80)

# ── Font hỗ trợ tiếng Việt ────────────────────────────────────────────────────
def get_viet_font(size, bold=True):
    """Tìm font hỗ trợ tiếng Việt tốt nhất trên hệ thống"""
    candidates = ['Segoe UI', 'Tahoma', 'Arial Unicode MS', 'Arial', 'Verdana',
                  'Times New Roman', 'Calibri', 'Microsoft Sans Serif']
    for name in candidates:
        try:
            f = pygame.font.SysFont(name, size, bold=bold)
            # Kiểm tra font có hiển thị được ký tự có dấu không
            w = f.render("ắ", True, WHITE).get_width()
            if w > size // 5:
                return f
        except:
            continue
    return pygame.font.SysFont('arial', size, bold=bold)

F_TITLE  = get_viet_font(68)
F_LARGE  = get_viet_font(44)
F_MEDIUM = get_viet_font(30)
F_SMALL  = get_viet_font(23)
F_TINY   = get_viet_font(17)

# ── Helper: vẽ text nhiều dòng ────────────────────────────────────────────────
def draw_wrapped(surface, text, font, color, rx, ry, rw, rh):
    words = text.split(' ')
    lines, line = [], ''
    for word in words:
        test = (line + ' ' + word).strip()
        if font.size(test)[0] <= rw - 30:
            line = test
        else:
            if line: lines.append(line)
            line = word
    if line: lines.append(line)
    lh     = font.get_height() + 4
    total  = len(lines) * lh
    y0     = ry + (rh - total) // 2
    for i, ln in enumerate(lines):
        s = font.render(ln, True, color)
        surface.blit(s, s.get_rect(centerx=rx + rw//2, y=y0 + i*lh))

# ── Helper: vẽ lục giác ───────────────────────────────────────────────────────
def draw_hex(surface, color, x, y, w, h, border=GOLD, bw=2):
    off = h // 2
    pts = [(x+off,y),(x+w-off,y),(x+w,y+h//2),
           (x+w-off,y+h),(x+off,y+h),(x,y+h//2)]
    pygame.draw.polygon(surface, color, pts)
    if bw > 0:
        pygame.draw.polygon(surface, border, pts, bw)

# ══════════════════════════════════════════════════════════════════════════════
class SoundManager:
    def __init__(self):
        self.sounds  = {}
        self.snd_dir = os.path.join('assets', 'sounds')

    def _beep(self, freq, dur, kind='normal'):
        sr  = 22050
        buf = np.zeros((int(dur * sr), 2), dtype=np.int16)
        for i in range(len(buf)):
            t = i / sr
            if kind == 'tension':
                v = math.sin(2*math.pi*freq*t) * (1 if (t*2)%1 < 0.2 else 0)
            else:
                v = math.sin(2*math.pi*freq*t)
            s = int(v * 16384 * max(0, 1 - t/dur))
            buf[i] = [s, s]
        return pygame.sndarray.make_sound(buf)

    def load(self):
        files    = {'select':'select.mp3','correct':'correct.mp3',
                    'wrong':'wrong.mp3','tension':'tension.mp3',
                    'intro':'intro.mp3','lifeline':'lifeline.mp3'}
        fallback = {'select':(600,0.2),'correct':(880,1.0),
                    'wrong':(200,1.2,'tension'),'tension':(120,3.0,'tension'),
                    'intro':(440,2.0),'lifeline':(1000,0.4)}
        for name, fname in files.items():
            path = os.path.join(self.snd_dir, fname)
            try:
                self.sounds[name] = pygame.mixer.Sound(path)
            except:
                self.sounds[name] = self._beep(*fallback[name])

    def play(self, name, loops=0):
        if name in self.sounds:
            self.sounds[name].play(loops=loops)

    def stop(self):
        pygame.mixer.stop()
        pygame.mixer.music.stop()

    def music(self, fname, loops=-1):
        path = os.path.join(self.snd_dir, fname)
        if os.path.exists(path):
            try:
                pygame.mixer.music.load(path)
                pygame.mixer.music.play(loops)
            except:
                pass

# ══════════════════════════════════════════════════════════════════════════════
class Button:
    def __init__(self, x, y, w, h, label, is_ans=False):
        self.rect     = pygame.Rect(x, y, w, h)
        self.label    = label
        self.is_ans   = is_ans
        self.color    = DARK_BLUE
        self.txt_col  = GOLD
        self.active   = True
        self.selected = False

    def draw(self, surf):
        if not self.active:
            draw_hex(surf, GRAY, *self.rect, border=GRAY, bw=1)
            t = F_SMALL.render(self.label, True, GRAY)
            surf.blit(t, t.get_rect(center=self.rect.center))
            return
        col = LIGHT_BLUE if self.selected else self.color
        bdr = WHITE  if self.selected else GOLD
        draw_hex(surf, col, *self.rect, border=bdr)
        if self.is_ans:
            my = self.rect.centery
            if self.rect.centerx < SCREEN_WIDTH // 2:
                pygame.draw.line(surf, GOLD, (0, my), (self.rect.left, my), 2)
        t = F_SMALL.render(self.label, True, self.txt_col)
        surf.blit(t, t.get_rect(center=self.rect.center))

    def clicked(self, pos):
        return self.active and self.rect.collidepoint(pos)

# ══════════════════════════════════════════════════════════════════════════════
QUESTIONS = [
    # Dễ – level 1
    {"q":"Thủ đô của Việt Nam là gì?",
     "o":["Hà Nội","Sài Gòn","Đà Nẵng","Cần Thơ"],"a":0,"lv":1},
    {"q":"Một tuần có bao nhiêu ngày?",
     "o":["5 ngày","6 ngày","7 ngày","8 ngày"],"a":2,"lv":1},
    {"q":"Con vật nào sau đây là động vật có vú?",
     "o":["Cá chép","Gà","Mèo","Trăn"],"a":2,"lv":1},
    {"q":"Màu của lá cây khỏe mạnh thường là màu gì?",
     "o":["Đỏ","Vàng","Xanh lá","Tím"],"a":2,"lv":1},
    {"q":"Số nào sau đây là số chẵn?",
     "o":["3","5","8","9"],"a":2,"lv":1},
    {"q":"Quả gì có vỏ gai, bên trong múi vàng, mùi rất đặc trưng?",
     "o":["Mít","Dưa hấu","Sầu riêng","Xoài"],"a":2,"lv":1},

    # Trung bình – level 2
    {"q":"Hành tinh nào gần Mặt Trời nhất?",
     "o":["Trái Đất","Sao Hỏa","Sao Thủy","Sao Kim"],"a":2,"lv":2},
    {"q":"Đại dương nào lớn nhất thế giới?",
     "o":["Đại Tây Dương","Thái Bình Dương","Ấn Độ Dương","Bắc Băng Dương"],"a":1,"lv":2},
    {"q":"Kim loại nào dẫn điện tốt nhất?",
     "o":["Sắt","Vàng","Bạc","Đồng"],"a":2,"lv":2},
    {"q":"Tác giả của tác phẩm 'Truyện Kiều' là ai?",
     "o":["Nguyễn Du","Nguyễn Trãi","Chu Văn An","Hồ Xuân Hương"],"a":0,"lv":2},
    {"q":"Đỉnh núi nào cao nhất Việt Nam?",
     "o":["Fansipan","Mẫu Sơn","Bà Đen","Tam Đảo"],"a":0,"lv":2},
    {"q":"Lễ hội Đền Hùng được tổ chức vào ngày nào âm lịch?",
     "o":["5/5","10/3","15/8","1/1"],"a":1,"lv":2},

    # Khó – level 3
    {"q":"Ai là người đầu tiên đặt chân lên Mặt Trăng?",
     "o":["Yuri Gagarin","Neil Armstrong","Buzz Aldrin","Phạm Tuân"],"a":1,"lv":3},
    {"q":"Loại quả nào chứa hàm lượng Vitamin C cao nhất?",
     "o":["Cam","Chanh","Ổi","Sơ ri"],"a":3,"lv":3},
    {"q":"Tốc độ ánh sáng trong chân không là bao nhiêu?",
     "o":["~300.000 km/s","~150.000 km/s","~450.000 km/s","~600.000 km/s"],"a":0,"lv":3},
    {"q":"Đơn vị tiền tệ của nước Anh là gì?",
     "o":["Euro","Dollar","Bảng Anh","Yên"],"a":2,"lv":3},
    {"q":"Quốc gia nào có diện tích lớn nhất thế giới?",
     "o":["Trung Quốc","Mỹ","Nga","Canada"],"a":2,"lv":3},
    {"q":"Nguyên tố hóa học nào có ký hiệu là Au?",
     "o":["Bạc","Đồng","Vàng","Sắt"],"a":2,"lv":3},
]

PRIZES = [200,400,600,1_000,2_000,
          3_000,6_000,10_000,14_000,22_000,
          30_000,40_000,60_000,85_000,150_000]

SAFE = [4, 9]   # index mốc an toàn (câu 5 và câu 10)

# ══════════════════════════════════════════════════════════════════════════════
class Game:
    def __init__(self):
        self.snd   = SoundManager()
        self.snd.load()
        self.clock = pygame.time.Clock()
        self.state = 'MENU'

        # Cache glow surface
        self._glow = pygame.Surface((1000, 1000), pygame.SRCALPHA)
        for r in range(500, 0, -10):
            a = int(40*(1 - r/500))
            pygame.draw.circle(self._glow, (0,100,255,a), (500,500), r)

        self._build_ui()
        self._new_game()

    # ── Xây dựng UI ───────────────────────────────────────────────────────────
    def _build_ui(self):
        cx = SCREEN_WIDTH // 2

        # --- Menu ---
        self.btn_start      = Button(cx-200, 420, 400, 72, "BẮT ĐẦU", False)
        self.btn_exit_menu  = Button(cx-200, 510, 400, 72, "THOÁT",   False)
        self.btn_exit_menu.color   = DARK_RED
        self.btn_exit_menu.txt_col = WHITE

        # --- In-game ---
        self.btn_stop = Button(cx-50, 12, 160, 44, "DỪNG CHƠI", False)
        self.btn_stop.color   = DARK_RED
        self.btn_stop.txt_col = WHITE

        names = ["50:50", "Gọi điện", "Khán giả"]
        self.btn_life = []
        for i, lbl in enumerate(names):
            b = Button(140 + i*170, 12, 150, 44, lbl, False)
            b.color   = DARK_PURPLE
            b.txt_col = GOLD
            self.btn_life.append(b)

        # Đáp án: A top-left, B top-right, C bot-left, D bot-right
        self.btn_ans = []
        xs = [80, 560]
        ys = [615, 695]
        for i in range(4):
            b = Button(xs[i%2], ys[i//2], 450, 65, '', True)
            self.btn_ans.append(b)

        # --- End ---
        self.btn_again     = Button(cx-200, 530, 400, 72, "CHƠI LẠI", False)
        self.btn_exit_end  = Button(cx-200, 618, 400, 72, "THOÁT",    False)
        self.btn_exit_end.color   = DARK_RED
        self.btn_exit_end.txt_col = WHITE

    # ── Ván mới ───────────────────────────────────────────────────────────────
    def _new_game(self):
        self.q_idx     = 0
        self.lifelines = [True, True, True]
        self.time_limit = 40
        self.start_time = pygame.time.get_ticks()
        self.removed   = []
        self.hint_call = ''
        self.hint_aud  = None
        self._reset_ans()
        for b in self.btn_life:
            b.active  = True
            b.color   = DARK_PURPLE
            b.txt_col = GOLD

        lv1 = random.sample([q for q in QUESTIONS if q['lv']==1], 5)
        lv2 = random.sample([q for q in QUESTIONS if q['lv']==2], 5)
        lv3 = random.sample([q for q in QUESTIONS if q['lv']==3], 5)
        self.questions = lv1 + lv2 + lv3

    def _reset_ans(self):
        self.removed   = []
        self.hint_call = ''
        self.hint_aud  = None
        for b in self.btn_ans:
            b.color    = DARK_BLUE
            b.txt_col  = GOLD
            b.selected = False
            b.active   = True
            b.label    = ''

    # ── Vòng lặp chính ────────────────────────────────────────────────────────
    def run(self):
      while True:
        if self.state == 'PLAYING':
            elapsed = (pygame.time.get_ticks() - self.start_time) // 1000
            remaining = self.time_limit - elapsed

            if remaining <= 0:
                self.state = 'END'

        self._events()
        self._draw()
        self.clock.tick(60)

    def _events(self):
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                pygame.quit(); sys.exit()
            if ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE:
                pygame.quit(); sys.exit()

            if ev.type == pygame.MOUSEBUTTONDOWN:
                p = ev.pos

                if self.state == 'MENU':
                    if self.btn_start.clicked(p):
                        self._new_game()
                        self.state = 'PLAYING'
                        self.snd.stop()
                        self.snd.play('select')
                        self.snd.music('nhac_nen_cau_1_5.mp3')
                    elif self.btn_exit_menu.clicked(p):
                        pygame.quit(); sys.exit()

                elif self.state == 'PLAYING':
                    # Đáp án
                    for i, b in enumerate(self.btn_ans):
                        if i not in self.removed and b.clicked(p):
                            self._answer(i)
                            return
                    # Quyền trợ giúp
                    if self.btn_life[0].clicked(p) and self.lifelines[0]:
                        self._use_5050()
                    elif self.btn_life[1].clicked(p) and self.lifelines[1]:
                        self._use_call()
                    elif self.btn_life[2].clicked(p) and self.lifelines[2]:
                        self._use_audience()
                    # Dừng chơi
                    if self.btn_stop.clicked(p):
                        self.snd.stop()
                        self.state = 'END'

                elif self.state == 'END':
                    if self.btn_again.clicked(p):
                        self.state = 'MENU'
                    elif self.btn_exit_end.clicked(p):
                        pygame.quit(); sys.exit()

    # ── Trả lời ───────────────────────────────────────────────────────────────
    def _answer(self, idx):
        self.btn_ans[idx].selected = True
        self.snd.play('select')
        self.snd.play('tension')
        self._draw(); pygame.time.wait(2000)

        correct = self.questions[self.q_idx]['a']

        if idx == correct:
            self.snd.stop()
            self.snd.play('correct')
            self.btn_ans[correct].selected = False
            for _ in range(3):
                self.btn_ans[correct].color = BLACK;  self._draw(); pygame.time.wait(200)#nó sẽ nhấp nháy nếu đáp án đó là đáp án đúng
                self.btn_ans[correct].color = DARK_BLUE; self._draw(); pygame.time.wait(200)
            self.btn_ans[correct].color = GREEN
            self._draw(); pygame.time.wait(1000)

            self.q_idx += 1
            self._reset_ans()
            if self.q_idx == 5:  self.snd.music('nhac_nen_cau_6_10.mp3')
            if self.q_idx == 10: self.snd.music('nhac_nen_cau_11_15.mp3')
            if self.q_idx == 15:
                self.snd.stop(); self.state = 'END'
        else:
            self.snd.stop()
            self.snd.play('wrong')
            self.btn_ans[idx].selected = False  
            self.btn_ans[idx].color    = ORANGE
            self.btn_ans[correct].color = GRAY#nó sẽ hiển thị đáp án đúng nếu chọn câu trả lời sai  
            self._draw(); pygame.time.wait(2500)

            # Lùi về mốc an toàn
            safe = 0
            for m in SAFE:
                if self.q_idx > m:
                    safe = m + 1
            self.q_idx = safe
            self.snd.stop()
            self.state = 'END'

    # ── Quyền trợ giúp ────────────────────────────────────────────────────────
    def _use_5050(self):
        self.lifelines[0] = False
        self.btn_life[0].active = False
        self.snd.play('lifeline')
        c = self.questions[self.q_idx]['a']
        self.removed = random.sample([i for i in range(4) if i != c], 2)

    def _use_call(self):
        self.lifelines[1] = False
        self.btn_life[1].active = False
        self.snd.play('lifeline')
        c = self.questions[self.q_idx]['a']
        self.hint_call = f"Người thân: Tôi nghĩ đáp án là {'ABCD'[c]}"

    def _use_audience(self):
        self.lifelines[2] = False
        self.btn_life[2].active = False
        self.snd.play('lifeline')
        c    = self.questions[self.q_idx]['a']
        data = [random.randint(5,15) for _ in range(4)]
        data[c] += random.randint(40,60)
        tot  = sum(data)
        pct  = [int(d/tot*100) for d in data]
        pct[c] += 100 - sum(pct)
        self.hint_aud = pct

    # ── Tiền thưởng ───────────────────────────────────────────────────────────
    def _prize(self):
        if self.q_idx == 0: return 0
        return PRIZES[self.q_idx - 1] * 1000

    # ══════════════════════════════════════════════════════════════════════════
    # VẼ
    # ══════════════════════════════════════════════════════════════════════════
    def _draw(self):
        # Background gradient
        for y in range(SCREEN_HEIGHT):
            t = y / SCREEN_HEIGHT
            pygame.draw.line(screen, (int(t*15), int(t*20), int(30+t*60)),
                             (0,y), (SCREEN_WIDTH,y))
        screen.blit(self._glow, (SCREEN_WIDTH//2-500, SCREEN_HEIGHT//2-500))

        if   self.state == 'MENU':    self._draw_menu()
        elif self.state == 'PLAYING': self._draw_playing()
        elif self.state == 'END':     self._draw_end()
        pygame.display.flip()

    # ── Màn menu ──────────────────────────────────────────────────────────────
    def _draw_menu(self):
        cx = SCREEN_WIDTH // 2
        t1 = F_TITLE.render("AI LÀ", True, GOLD)
        t2 = F_TITLE.render("TRIỆU PHÚ", True, GOLD)
        screen.blit(t1, t1.get_rect(center=(cx, 230)))
        screen.blit(t2, t2.get_rect(center=(cx, 315)))
        pygame.draw.line(screen, GOLD, (cx-230,380),(cx+230,380), 2)

        self.btn_start.draw(screen)
        self.btn_exit_menu.draw(screen)

        tip = F_TINY.render("Nhấn ESC để thoát bất kỳ lúc nào", True, GRAY)
        screen.blit(tip, tip.get_rect(center=(cx, 620)))

    # ── Màn chơi ──────────────────────────────────────────────────────────────
    def _draw_playing(self):
        self._draw_ladder()
        elapsed = (pygame.time.get_ticks() - self.start_time) // 1000
        remaining = max(0, self.time_limit - elapsed)

        timer_text = F_MEDIUM.render(f"TIME: {remaining}", True, RED)
        screen.blit(timer_text, (650, 120))

        # Ô câu hỏi
        qx, qy, qw, qh = 60, 460, 970, 105
        draw_hex(screen, NAVY_BLUE, qx, qy, qw, qh, border=GOLD, bw=3)
        pygame.draw.line(screen, GOLD, (0,   qy+qh//2), (qx,      qy+qh//2), 2)
        pygame.draw.line(screen, GOLD, (qx+qw,qy+qh//2),(1060,qy+qh//2),2)
        draw_wrapped(screen, self.questions[self.q_idx]['q'],
                     F_MEDIUM, WHITE, qx, qy, qw, qh)

        # Đáp án
        opts = self.questions[self.q_idx]['o']
        for i, b in enumerate(self.btn_ans):
            if i in self.removed:
                b.label  = ''
                b.color  = GRAY
                b.active = False
            else:
                b.label  = f"{'ABCD'[i]}: {opts[i]}"
                b.active = True
            b.draw(screen)

        # Quyền trợ giúp & nút dừng
        for b in self.btn_life: b.draw(screen)
        self.btn_stop.draw(screen)

        # Thông tin câu & tiền
        money = PRIZES[self.q_idx]*1000 if self.q_idx < 15 else PRIZES[14]*1000
        info  = F_TINY.render(
            f"Câu {self.q_idx+1}/15   |   Giải thưởng: {money:,} VNĐ", True, GOLD)
        screen.blit(info, info.get_rect(center=(SCREEN_WIDTH//2, 590)))

        # Gợi ý gọi điện
        if self.hint_call:
            ht = F_SMALL.render(self.hint_call, True, GOLD)
            screen.blit(ht, (70, 420))

        # Biểu đồ khán giả
        if self.hint_aud:
            bx, by, bw, bh = 70, 195, 55, 140
            c = self.questions[self.q_idx]['a']
            for i, pct in enumerate(self.hint_aud):
                bar_h = int(pct/100 * bh)
                col   = GREEN if i == c else LIGHT_BLUE
                pygame.draw.rect(screen, col,
                                 (bx+i*75, by+bh-bar_h, bw, bar_h))
                pygame.draw.rect(screen, GOLD,
                                 (bx+i*75, by+bh-bar_h, bw, bar_h), 1)
                lbl_s = F_TINY.render(f"{'ABCD'[i]}", True, WHITE)
                pct_s = F_TINY.render(f"{pct}%", True, WHITE)
                screen.blit(lbl_s, lbl_s.get_rect(centerx=bx+i*75+bw//2, y=by+bh+4))
                screen.blit(pct_s, pct_s.get_rect(centerx=bx+i*75+bw//2, y=by+bh+20))

    def _draw_ladder(self):
        x, y0, w, h, gap = 1065, 28, 290, 39, 52
        milestones = [4, 9, 14]
        for i in range(14, -1, -1):
            row_y = y0 + (14-i)*gap
            if i == self.q_idx:
                c, tc, bc = ORANGE,    BLACK, WHITE
            elif i in milestones:
                c, tc, bc = PURPLE,    GOLD,  GOLD
            else:
                c, tc, bc = NAVY_BLUE, WHITE, GOLD
            draw_hex(screen, c, x, row_y, w, h, border=bc)
            star  = "★ " if i in milestones else "   "
            label = f"{star}{i+1:>2}:  {PRIZES[i]*1000:>12,} VNĐ"
            t = F_TINY.render(label, True, tc)
            screen.blit(t, t.get_rect(center=(x+w//2, row_y+h//2)))

    # ── Màn kết thúc ──────────────────────────────────────────────────────────
    def _draw_end(self):
        cx  = SCREEN_WIDTH // 2
        won = (self.q_idx == 15)

        msg = "XIN CHÚC MỪNG! BẠN ĐÃ THẮNG!" if won else "CUỘC CHƠI KẾT THÚC"
        col = GOLD if won else RED
        t   = F_TITLE.render(msg, True, col)
        screen.blit(t, t.get_rect(center=(cx, 280)))

        money = self._prize()
        if won:
            mt = F_LARGE.render(f"Tiền thưởng: {money:,} VNĐ", True, WHITE)
        elif money > 0:
            mt = F_LARGE.render(f"Mốc an toàn: {money:,} VNĐ", True, GOLD)
        else:
            mt = F_LARGE.render("Bạn về tay không...", True, GRAY)
        screen.blit(mt, mt.get_rect(center=(cx, 375)))

        stat = F_SMALL.render(f"Đã trả lời đúng {self.q_idx}/15 câu", True, WHITE)
        screen.blit(stat, stat.get_rect(center=(cx, 440)))

        pygame.draw.line(screen, GOLD, (cx-260,490),(cx+260,490), 2)

        self.btn_again.draw(screen)      # y=530
        self.btn_exit_end.draw(screen)   # y=618 — không chồng lên nhau


if __name__ == "__main__":
    Game().run()
