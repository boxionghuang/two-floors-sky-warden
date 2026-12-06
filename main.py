"""Two Floors — window, camera, drawing and input. No rules live here."""

import asyncio
import math
import os

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

import pygame

from rules import DT, Game, load_data

CFG = load_data()
W = CFG["window"]["width"]
H = CFG["window"]["height"]

SKY = (63, 78, 135)
SKY_LOW = (163, 181, 221)
GROUND = (86, 122, 66)
GROUND_TOP = (120, 168, 84)
DIRT = (96, 72, 52)
COIN = (246, 200, 70)
PLAYER = (70, 120, 214)
ENEMY = (196, 72, 64)
TEXT = (250, 250, 252)
DIM = (226, 232, 240)

BANNER = {"time": 0.0, "level": 0}
MUSIC = {"on": True, "sound": None, "toast": 0.0}
INPUT = {"left": False, "right": False, "jump": False}
DEBUG = {"focus": True, "last": "-"}
MOUSE = {"down": False, "x": 0}
SCREEN = {"started": False, "paused": False}


def camera_x(game):
    target = game.player["x"] + game.player["w"] / 2 - W / 2
    return max(0, min(game.level_w - W, target))


def draw_sky(screen):
    for y in range(0, H, 8):
        t = y / H
        colour = (int(SKY[0] + (SKY_LOW[0] - SKY[0]) * t),
                  int(SKY[1] + (SKY_LOW[1] - SKY[1]) * t),
                  int(SKY[2] + (SKY_LOW[2] - SKY[2]) * t))
        pygame.draw.rect(screen, colour, (0, y, W, 8))


def draw_ground(screen, game, cam):
    for bx in range(140, 3200, 420):
        x = bx - cam
        if -90 < x < W + 90:
            pygame.draw.ellipse(screen, (64, 102, 70), (x, 606, 84, 36))
            pygame.draw.ellipse(screen, (74, 118, 80), (x + 18, 598, 52, 40))
    for p in game.platforms:
        if p["y"] > 650:
            pygame.draw.rect(screen, (44, 50, 62), (p["x"] - cam, 640, p["w"], p["y"] - 640))
    for p in game.platforms:
        rect = pygame.Rect(p["x"] - cam, p["y"], p["w"], p["h"])
        if rect.right < -20 or rect.left > W + 20:
            continue
        pygame.draw.rect(screen, DIRT, rect)
        pygame.draw.rect(screen, GROUND, (rect.x, rect.y, rect.w, min(14, rect.h)))
        pygame.draw.rect(screen, GROUND_TOP, (rect.x, rect.y, rect.w, 4))
        for bx in range(rect.x + 24, rect.right, 48):
            pygame.draw.line(screen, (70, 100, 56), (bx, rect.y + 4), (bx, rect.y + 14), 2)


def draw_player(screen, game, cam):
    p = game.player
    if game.invuln and (game.invuln // 4) % 2 == 1:
        return
    bx, by = p["x"] - cam, p["y"]
    moving = abs(p["x"] - getattr(game, "_last_x", p["x"])) > 0.01
    game._last_x = p["x"]
    phase = math.sin(game.time * 12.0) if moving else 0.0
    lift_l = 4 * max(0.0, phase)
    lift_r = 4 * max(0.0, -phase)
    pygame.draw.rect(screen, (40, 50, 70), (bx + 4, by + 30 - lift_l, 8, 6), border_radius=2)
    pygame.draw.rect(screen, (40, 50, 70), (bx + 16, by + 30 - lift_r, 8, 6), border_radius=2)
    pygame.draw.rect(screen, PLAYER, (bx + 2, by + 10, 24, 22), border_radius=6)
    pygame.draw.circle(screen, (240, 206, 176), (bx + 14, by + 10), 9)
    pygame.draw.rect(screen, (198, 72, 62), (bx + 4, by + 1, 20, 6), border_radius=3)
    pygame.draw.circle(screen, (30, 30, 40), (bx + 11, by + 10), 2)
    pygame.draw.circle(screen, (30, 30, 40), (bx + 18, by + 10), 2)


def draw_world(screen, game, cam):
    for cx, cy, cw in ((120, 120, 150), (620, 90, 110), (1080, 150, 170),
                       (1620, 100, 130), (2180, 140, 160), (2700, 90, 120)):
        x = cx - cam * 0.35
        if -200 < x < W + 200:
            pygame.draw.ellipse(screen, (240, 246, 252), (x, cy, cw, 42))
            pygame.draw.ellipse(screen, (240, 246, 252), (x + cw * 0.2, cy - 18, cw * 0.55, 44))
            pygame.draw.ellipse(screen, (226, 236, 246), (x + cw * 0.55, cy + 8, cw * 0.4, 34))
    for hx, hw in ((260, 320), (1180, 380), (2140, 300), (2860, 360)):
        x = hx - cam * 0.65
        pygame.draw.polygon(screen, (84, 124, 96),
                            [(x, 640), (x + hw / 2, 592), (x + hw, 640)])

    draw_ground(screen, game, cam)

    for coin in game.coins:
        if coin["taken"]:
            continue
        x, y = coin["x"] - cam, coin["y"]
        if -20 < x < W + 20:
            spin = abs(math.sin(game.time * 4.0 + coin["x"] * 0.05))
            half = int(3 + 6 * spin)
            pygame.draw.ellipse(screen, COIN, (int(x) - half, int(y) - 9, half * 2, 18))
            pygame.draw.ellipse(screen, (255, 238, 168),
                                (int(x) - half // 2, int(y) - 6, max(2, half), 12))

    goal = game.world["goal"]
    gx = goal["x"] - cam
    if -60 < gx < W + 60:
        pygame.draw.rect(screen, (230, 230, 236), (gx, goal["y"], 5, goal["h"]))
        wave = 6 * math.sin(game.time * 3.0)
        pygame.draw.polygon(screen, (220, 90, 84),
                            [(gx + 5, goal["y"] + 6), (gx + 46, goal["y"] + 22 + wave),
                             (gx + 5, goal["y"] + 38)])

    for e in game.enemies:
        rect = pygame.Rect(e["x"] - cam, e["y"], e["w"], e["h"])
        if -40 < rect.x < W + 40:
            pygame.draw.rect(screen, ENEMY, rect, border_radius=6)
            pygame.draw.rect(screen, (120, 40, 36), (rect.x + 3, rect.bottom - 5, 8, 5))
            pygame.draw.rect(screen, (120, 40, 36), (rect.right - 11, rect.bottom - 5, 8, 5))
            pygame.draw.circle(screen, TEXT, (rect.x + 9, rect.y + 11), 4)
            pygame.draw.circle(screen, TEXT, (rect.x + 21, rect.y + 11), 4)
            pygame.draw.circle(screen, (30, 20, 20), (rect.x + 10, rect.y + 11), 2)
            pygame.draw.circle(screen, (30, 20, 20), (rect.x + 22, rect.y + 11), 2)
            pass

    for laser in game.lasers:
        lx = laser["x"] - cam
        pygame.draw.rect(screen, (255, 90, 80),
                         (lx - laser["w"] // 2, laser["y"], laser["w"], laser["h"]),
                         border_radius=3)
        pygame.draw.rect(screen, (255, 226, 170),
                         (lx - laser["w"] // 2 + 4, laser["y"] + 3, laser["w"] - 8, 4))

    draw_sky_warden(screen, game, cam)
    draw_player(screen, game, cam)


INK = (19, 23, 43)
PANEL = (32, 38, 66)
BORDER = (90, 103, 151)
MUTED = (181, 194, 230)
AMBER = (255, 208, 106)
LAVENDER = (187, 168, 255)

def draw_sky_warden(screen, game, cam):
    warden = game.sky_warden
    if warden is None:
        return
    if warden.target is not None:
        x = round(warden.target - cam)
        half = warden.config["spark_width"] // 2
        top = round(warden.y + 24)
        bottom = round(min((p["y"] for p in game.platforms
                            if p["y"] > top and p["x"] < warden.target + half
                            and p["x"] + p["w"] > warden.target - half), default=game.level_h))
        strip = pygame.Surface((half * 2, bottom - top), pygame.SRCALPHA)
        strip.fill((255, 186, 64, 66))
        screen.blit(strip, (x - half, top))
        for edge in (x - half, x + half):
            for y in range(top, bottom, 18):
                pygame.draw.line(screen, AMBER, (edge, y), (edge, min(y + 9, bottom)), 2)
        pygame.draw.line(screen, AMBER, (x - half - 7, bottom - 3), (x + half + 7, bottom - 3), 4)
        for y in range(top + 22, bottom - 18, 65):
            pygame.draw.lines(screen, AMBER, False, [(x-5, y), (x, y+6), (x+5, y)], 2)

    x, y = round(warden.x - cam), round(warden.y)
    flap = round(12 * math.sin(warden.age * DT * 15))
    for mirror in (-1, 1):
        wing = [(x + mirror * dx, y + dy) for dx, dy in
                ((10, 3), (34, -11 + flap), (49, 1 + flap),
                 (36, 6 + flap), (38, 13 + flap), (21, 12))]
        pygame.draw.polygon(screen, (104, 79, 175), wing)
        pygame.draw.lines(screen, (44, 32, 86), True, wing, 2)
    pygame.draw.ellipse(screen, (54, 40, 112), (x - 21, y - 20, 42, 43))
    pygame.draw.ellipse(screen, (146, 115, 225), (x - 17, y - 16, 34, 34))
    for dx in (-9, 9):
        pygame.draw.circle(screen, INK, (x + dx, y - 4), 7)
        pygame.draw.circle(screen, AMBER, (x + dx, y - 4), 4)
    pygame.draw.polygon(screen, (77, 53, 141), [(x-7, y+6), (x, y+13), (x+7, y+6)])

    if warden.spark is not None:
        spark = warden.spark
        sx, sy = round(spark.x - cam), round(spark.y)
        radius = spark.width // 2
        height = spark.height
        pygame.draw.polygon(screen, (247, 110, 58), [
            (sx, sy), (sx + radius, sy + height * 2 // 3),
            (sx, sy + height), (sx - radius, sy + height * 2 // 3)])
        pygame.draw.polygon(screen, AMBER, [(sx, sy+5), (sx+5, sy+height-9),
                                            (sx, sy+height-2), (sx-5, sy+height-9)])


def panel(screen, rect):
    pygame.draw.rect(screen, INK, rect, border_radius=14)
    pygame.draw.rect(screen, BORDER, rect, width=1, border_radius=14)


def centered(screen, font, value, color, x, y):
    img = font.render(value, True, color)
    screen.blit(img, img.get_rect(center=(x, y)))


def draw_hud(screen, game, fonts):
    font, small, _ = fonts
    panel(screen, pygame.Rect(12, 12, 456, 65))
    stats = (
        ("FLOOR", f"{game.level_index + 1}/{len(game.cfg['floors'])}", LAVENDER),
        ("TIME", format_time(game.time_left), AMBER if game.time_left <= 15 else TEXT),
        ("LIVES", str(game.lives), TEXT),
        ("COINS", str(game.collected), AMBER),
        ("SCORE", str(game.score), TEXT),
        ("STOMP LV", str(game.stomp_level), LAVENDER),
    )
    for index, (label, value, color) in enumerate(stats):
        x = 50 + 76 * index
        if index:
            pygame.draw.line(screen, PANEL, (x - 38, 24), (x - 38, 65), 2)
        centered(screen, small, label, MUTED, x, 32)
        centered(screen, font, value, color, x, 53)

    warden = game.sky_warden
    if warden is not None and (warden.warning or warden.spark is not None):
        panel(screen, pygame.Rect(112, 91, 256, 57))
        is_warning = bool(warden.warning)
        title = "SKY WARDEN LOCK-ON" if is_warning else "FALLING SPARK"
        centered(screen, font, title, AMBER, W // 2, 112)
        if is_warning:
            pygame.draw.rect(screen, PANEL, (128, 130, 224, 4), border_radius=2)
            width = round(224 * warden.warning / warden.warning_ticks)
            if width:
                pygame.draw.rect(screen, AMBER, (128, 130, width, 4), border_radius=2)
        else:
            centered(screen, small, "Stay out of its path", MUTED, W // 2, 133)

    panel(screen, pygame.Rect(12, 665, 456, 43))
    centered(screen, small, "A D / ARROWS  Move   •   SPACE  Jump   •   P  Pause",
             MUTED, W // 2, 687)


def draw_banner(screen, fonts):
    if BANNER["time"] <= 0:
        return
    font = fonts[0]
    fade = min(1.0, BANNER["time"] / 0.4)
    panel = pygame.Surface((330, 58), pygame.SRCALPHA)
    panel.fill((14, 18, 26, int(210 * fade)))
    screen.blit(panel, (W // 2 - 165, 157))
    pygame.draw.rect(screen, (246, 200, 70), (W // 2 - 165, 157, 330, 58), 2, border_radius=8)
    line = font.render("LEVEL %d   SPEED +8%%" % BANNER["level"], True, COIN)
    screen.blit(line, (W // 2 - line.get_width() // 2, 173))


def draw_end(screen, game, fonts):
    font, small, big = fonts
    mask = pygame.Surface((W, H), pygame.SRCALPHA)
    mask.fill((8, 10, 16, 185))
    screen.blit(mask, (0, 0))
    title = "LEVEL CLEAR" if game.won else "GAME OVER"
    colour = (128, 220, 150) if game.won else (232, 96, 88)
    img = big.render(title, True, colour)
    screen.blit(img, (W // 2 - img.get_width() // 2, H // 2 - 90))
    line = font.render("coins %d   score %d   LV %d" % (game.collected, game.score,
                                                       game.stomp_level), True, TEXT)
    screen.blit(line, (W // 2 - line.get_width() // 2, H // 2 - 24))
    again = small.render("press R to run again", True, DIM)
    screen.blit(again, (W // 2 - again.get_width() // 2, H // 2 + 16))


def draw_start(screen, fonts):
    font, small, big = fonts
    mask = pygame.Surface((W, H), pygame.SRCALPHA)
    mask.fill((8, 12, 30, 145))
    screen.blit(mask, (0, 0))
    panel(screen, pygame.Rect(34, 172, 412, 368))
    centered(screen, big, "TWO FLOORS", TEXT, W // 2, 230)
    centered(screen, font, "SKY WARDEN", LAVENDER, W // 2, 269)
    pygame.draw.line(screen, BORDER, (65, 294), (415, 294))
    centered(screen, font, "Reach both flags before time runs out.", TEXT, W // 2, 329)
    centered(screen, font, "Move outside the amber warning lane.", AMBER, W // 2, 360)
    centered(screen, small, "A D / ARROWS to move     SPACE to jump", MUTED, W // 2, 400)
    pygame.draw.rect(screen, LAVENDER, (97, 446, 286, 50), border_radius=10)
    centered(screen, font, "ENTER OR CLICK TO PLAY", INK, W // 2, 471)


def draw(screen, game, fonts):
    screen.fill(SKY)
    cam = int(camera_x(game))
    draw_sky(screen)
    draw_world(screen, game, cam)
    draw_hud(screen, game, fonts)
    draw_banner(screen, fonts)
    if game.over:
        draw_end(screen, game, fonts)
    elif not SCREEN["started"]:
        draw_start(screen, fonts)
    elif SCREEN["paused"]:
        mask = pygame.Surface((W, H), pygame.SRCALPHA)
        mask.fill((8, 10, 16, 150))
        screen.blit(mask, (0, 0))
        img = fonts[2].render("PAUSED", True, TEXT)
        screen.blit(img, (W // 2 - img.get_width() // 2, H // 2 - 40))
        hint = fonts[0].render("press P to resume", True, DIM)
        screen.blit(hint, (W // 2 - hint.get_width() // 2, H // 2 + 20))


def format_time(seconds):
    seconds = max(0, math.ceil(round(seconds, 6)))
    return "%d:%02d" % (seconds // 60, seconds % 60)


def start_music():
    path = os.path.join("sounds", "music.wav")
    if not os.path.exists(path):
        return
    try:
        sound = pygame.mixer.Sound(path)
        sound.set_volume(0.65)
        sound.play(loops=-1)
        MUSIC["sound"] = sound
    except pygame.error:
        MUSIC["sound"] = None


def toggle_music():
    if MUSIC["sound"] is None:
        return
    MUSIC["on"] = not MUSIC["on"]
    MUSIC["sound"].set_volume(0.65 if MUSIC["on"] else 0.0)
    MUSIC["toast"] = 1.2


def win_keys():
    """Read A/D, arrows and space straight from Windows, so pygame focus cannot lose them."""
    if os.name != "nt":
        return False, False, False
    try:
        import ctypes
        g = ctypes.windll.user32.GetAsyncKeyState
        left = bool(g(0x25) & 0x8000) or bool(g(0x41) & 0x8000)
        right = bool(g(0x27) & 0x8000) or bool(g(0x44) & 0x8000)
        jump = bool(g(0x20) & 0x8000) or bool(g(0x26) & 0x8000) or bool(g(0x57) & 0x8000)
        return left, right, jump
    except Exception:
        return False, False, False


def grab_focus():
    """On Windows the console can keep the focus; bring the game window forward."""
    if os.name != "nt":
        return
    try:
        import ctypes
        hwnd = pygame.display.get_wm_info()["window"]
        ctypes.windll.user32.ShowWindow(hwnd, 5)
        ctypes.windll.user32.SetForegroundWindow(hwnd)
    except Exception:
        pass


def make_fonts():
    return (pygame.font.Font(None, 25), pygame.font.Font(None, 19),
            pygame.font.Font(None, 58))


async def main():
    pygame.init()
    pygame.display.set_mode((W, H))
    pygame.display.set_caption("Two Floors | Sky Warden")
    grab_focus()
    pygame.display.flip()
    screen = pygame.display.get_surface()
    clock = pygame.time.Clock()
    fonts = make_fonts()
    game = Game(CFG)
    accumulator = 0.0
    running = True
    force_focus = 90
    def note(text):
        pass

    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                note("quit")
                running = False
            elif event.type == pygame.KEYDOWN:
                note("key down %s" % pygame.key.name(event.key))
                DEBUG["last"] = pygame.key.name(event.key)
                if event.key in (pygame.K_LEFT, pygame.K_a):
                    INPUT["left"] = True
                elif event.key in (pygame.K_RIGHT, pygame.K_d):
                    INPUT["right"] = True
                elif event.key in (pygame.K_SPACE, pygame.K_UP, pygame.K_w):
                    INPUT["jump"] = True
                if not SCREEN["started"]:
                    if event.key in (pygame.K_RETURN, pygame.K_SPACE):
                        SCREEN["started"] = True
                elif event.key == pygame.K_p and not game.over:
                    SCREEN["paused"] = not SCREEN["paused"]
                elif event.key == pygame.K_r and game.over:
                    game.reset()
                    BANNER["time"] = 0.0
                    BANNER["level"] = 0
                elif event.key in (pygame.K_SPACE, pygame.K_UP, pygame.K_w):
                    game.jump()
            elif event.type == pygame.KEYUP:
                note("key up %s" % pygame.key.name(event.key))
                if event.key in (pygame.K_LEFT, pygame.K_a):
                    INPUT["left"] = False
                elif event.key in (pygame.K_RIGHT, pygame.K_d):
                    INPUT["right"] = False
                elif event.key in (pygame.K_SPACE, pygame.K_UP, pygame.K_w):
                    INPUT["jump"] = False
            elif event.type == pygame.WINDOWFOCUSGAINED:
                DEBUG["focus"] = True
                note("focus gained")
            elif event.type == pygame.WINDOWFOCUSLOST:
                INPUT["left"] = INPUT["right"] = INPUT["jump"] = False
                MOUSE["down"] = False
                DEBUG["focus"] = False
                note("focus lost")
            elif event.type == pygame.MOUSEMOTION:
                MOUSE["x"] = event.pos[0]
            elif event.type == pygame.MOUSEBUTTONUP:
                MOUSE["down"] = False
            elif event.type == pygame.MOUSEBUTTONDOWN:
                grab_focus()
                MOUSE["down"] = True
                MOUSE["x"] = event.pos[0]
                if not SCREEN["started"]:
                    SCREEN["started"] = True
                elif game.over:
                    game.reset()
                    BANNER["time"] = 0.0
                    BANNER["level"] = 0

        if force_focus > 0:
            force_focus -= 1
            grab_focus()
        frame_seconds = clock.tick(120) / 1000.0
        running_now = SCREEN["started"] and not SCREEN["paused"] and not game.over
        if running_now:
            accumulator += frame_seconds
            if accumulator > 0.25:
                accumulator = 0.25
            while accumulator >= DT and not game.over:
                hold_left = MOUSE["down"] and MOUSE["x"] < W // 2
                hold_right = MOUSE["down"] and MOUSE["x"] >= W // 2
                os_left, os_right, os_jump = win_keys()
                game.set_input(INPUT["left"] or hold_left or os_left,
                               INPUT["right"] or hold_right or os_right)
                game.set_jump_held(INPUT["jump"] or os_jump)
                game.step()
                accumulator -= DT
        else:
            accumulator = 0.0

        if game.stomp_level > BANNER["level"]:
            BANNER["level"] = game.stomp_level
            BANNER["time"] = 1.8
        BANNER["time"] = max(0.0, BANNER["time"] - frame_seconds)
        MUSIC["toast"] = max(0.0, MUSIC["toast"] - frame_seconds)

        draw(screen, game, fonts)
        pygame.display.flip()
        await asyncio.sleep(0)

    pygame.quit()


if __name__ == "__main__":
    asyncio.run(main())
