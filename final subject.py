import pygame
from collections import deque
import csv
import time
import random
import json

pygame.init()

# ===================== 基础配置 =====================
DIFFICULTIES = {
    "简单": {"size": 9, "color": (76, 175, 80)},
    "中等": {"size": 13, "color": (255, 152, 0)},
    "困难": {"size": 17, "color": (244, 67, 54)},
}

current_difficulty = "简单"
GRID_SIZE = DIFFICULTIES[current_difficulty]["size"]
ROWS = GRID_SIZE
COLS = GRID_SIZE

# 窗口初始尺寸，可自由缩放
SCREEN_W = 900
SCREEN_H = 820
INFO_BAR_H = 110

screen = pygame.display.set_mode(
    (SCREEN_W, SCREEN_H),
    pygame.RESIZABLE
)
pygame.display.set_caption("随机迷宫闯关小游戏")

# 配色
COLOR_BG = (245, 247, 250)
COLOR_PANEL = (255, 255, 255)
COLOR_WALL = (45, 55, 72)
COLOR_PATH = (226, 232, 240)
COLOR_PLAYER = (37, 99, 235)
COLOR_END = (220, 60, 60)
COLOR_BFS_PATH = (250, 204, 21)
COLOR_TEXT = (30, 41, 59)
COLOR_SUBTEXT = (100, 116, 139)
COLOR_BLUE = (37, 99, 235)
COLOR_BORDER = (203, 213, 225)

font = pygame.font.SysFont("Microsoft YaHei", 22)
title_font = pygame.font.SysFont("Microsoft YaHei", 44, bold=True)
big_font = pygame.font.SysFont("Microsoft YaHei", 34, bold=True)
message_font = pygame.font.SysFont("Microsoft YaHei", 20)
menu_font = pygame.font.SysFont("Microsoft YaHei", 23)
small_font = pygame.font.SysFont("Microsoft YaHei", 18)

START_POS = (1, 1)
END_POS = (ROWS - 2, COLS - 2)

# ===================== 音效 =====================
try:
    pygame.mixer.init()
    win_sound = pygame.mixer.Sound("win.wav")
except Exception as e:
    print(f"音效加载失败，将静音运行：{e}")
    win_sound = None

# ===================== 游戏状态 =====================
game_state = "MENU"
menu_index = 0
difficulty_index = 0

MAZE = []
player_r, player_c = START_POS
show_solve_path = False
solve_path = []
game_start_time = 0
step_count = 0
win_flag = False
used_bfs_flag = False
final_duration = 0
maze_seed = 0

message = ""
message_until = 0


def show_message(text, duration=2.0):
    global message, message_until
    message = text
    message_until = time.time() + duration


def get_cell_size():
    """根据当前窗口大小计算格子尺寸，保证完整显示迷宫。"""
    available_w = SCREEN_W - 20
    available_h = SCREEN_H - INFO_BAR_H - 20
    return max(12, min(available_w // COLS, available_h // ROWS))


def set_difficulty(name):
    """切换难度。"""
    global current_difficulty, GRID_SIZE, ROWS, COLS
    global START_POS, END_POS

    current_difficulty = name
    GRID_SIZE = DIFFICULTIES[name]["size"]
    ROWS = GRID_SIZE
    COLS = GRID_SIZE
    START_POS = (1, 1)
    END_POS = (ROWS - 2, COLS - 2)


def generate_maze(rows, cols):
    """递归回溯生成随机迷宫，1 是墙，0 是通路。"""
    maze = [[1 for _ in range(cols)] for _ in range(rows)]

    def dfs(r, c):
        maze[r][c] = 0
        directions = [(-2, 0), (2, 0), (0, -2), (0, 2)]
        random.shuffle(directions)

        for dr, dc in directions:
            nr, nc = r + dr, c + dc
            if 1 <= nr < rows - 1 and 1 <= nc < cols - 1 and maze[nr][nc] == 1:
                maze[r + dr // 2][c + dc // 2] = 0
                dfs(nr, nc)

    dfs(1, 1)
    return maze


def reset_game():
    """生成新迷宫并重置一局。"""
    global MAZE, player_r, player_c, show_solve_path, solve_path
    global game_start_time, step_count, win_flag, used_bfs_flag
    global final_duration, maze_seed

    maze_seed = random.randint(0, 999999)
    random.seed(maze_seed)

    MAZE = generate_maze(ROWS, COLS)
    player_r, player_c = START_POS
    show_solve_path = False
    solve_path = []
    game_start_time = time.time()
    step_count = 0
    win_flag = False
    used_bfs_flag = False
    final_duration = 0


def bfs(maze, start, goal):
    """BFS 求网格最短路径。"""
    sr, sc = start
    gr, gc = goal
    visited = set()
    queue = deque([(sr, sc)])
    prev = {}
    visited.add((sr, sc))

    dirs = [(-1, 0), (1, 0), (0, -1), (0, 1)]
    found = False

    while queue:
        r, c = queue.popleft()
        if (r, c) == (gr, gc):
            found = True
            break

        for dr, dc in dirs:
            nr, nc = r + dr, c + dc
            if 0 <= nr < ROWS and 0 <= nc < COLS:
                if maze[nr][nc] == 0 and (nr, nc) not in visited:
                    visited.add((nr, nc))
                    prev[(nr, nc)] = (r, c)
                    queue.append((nr, nc))

    if not found:
        return []

    path = []
    cur = (gr, gc)
    while cur is not None:
        path.append(cur)
        cur = prev.get(cur, None)
    path.reverse()
    return path


def save_game():
    """保存当前对局到 savegame.json。"""
    elapsed = final_duration if win_flag else time.time() - game_start_time

    data = {
        "difficulty": current_difficulty,
        "maze_seed": maze_seed,
        "maze": MAZE,
        "player_r": player_r,
        "player_c": player_c,
        "step_count": step_count,
        "used_bfs_flag": used_bfs_flag,
        "elapsed_time": round(elapsed, 2),
        "show_solve_path": show_solve_path,
        "solve_path": solve_path,
        "saved_at": time.ctime()
    }

    try:
        with open("savegame.json", "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        show_message("存档成功：savegame.json")
    except Exception as e:
        show_message(f"存档失败：{e}")


def load_game():
    """读取 savegame.json 并恢复对局。"""
    global MAZE, player_r, player_c, step_count, used_bfs_flag
    global game_start_time, show_solve_path, solve_path, win_flag
    global final_duration, maze_seed, game_state

    try:
        with open("savegame.json", "r", encoding="utf-8") as f:
            data = json.load(f)

        saved_difficulty = data.get("difficulty", "简单")
        if saved_difficulty not in DIFFICULTIES:
            saved_difficulty = "简单"

        set_difficulty(saved_difficulty)

        if len(data["maze"]) != ROWS or len(data["maze"][0]) != COLS:
            show_message("存档尺寸与当前难度不一致")
            return

        MAZE = data["maze"]
        player_r = data["player_r"]
        player_c = data["player_c"]
        step_count = data["step_count"]
        used_bfs_flag = data["used_bfs_flag"]
        maze_seed = data["maze_seed"]

        elapsed = data.get("elapsed_time", 0)
        game_start_time = time.time() - elapsed

        show_solve_path = data.get("show_solve_path", False)
        solve_path = data.get("solve_path", [])

        win_flag = False
        final_duration = 0
        game_state = "PLAYING"
        show_message(f"读档成功：{saved_difficulty}难度")

    except FileNotFoundError:
        show_message("未找到存档文件 savegame.json")
    except Exception as e:
        show_message(f"读档失败：{e}")


def save_log(start_t, end_t, steps, used_bfs, seed):
    """保存通关记录到 game_log.csv。"""
    duration = round(end_t - start_t, 2)
    row = [
        time.ctime(start_t),
        time.ctime(end_t),
        duration,
        steps,
        used_bfs,
        seed,
        current_difficulty
    ]

    try:
        with open("game_log.csv", "r", encoding="utf-8") as f:
            pass
    except FileNotFoundError:
        with open("game_log.csv", "w", encoding="utf-8", newline="") as f:
            writer = csv.writer(f)
            writer.writerow([
                "start_time",
                "end_time",
                "cost_seconds",
                "step_count",
                "used_auto_solve",
                "maze_seed",
                "difficulty"
            ])

    with open("game_log.csv", "a", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(row)


def draw_rounded_rect(surface, rect, color, radius=14, border_color=None, border_width=0):
    """绘制圆角矩形。"""
    pygame.draw.rect(surface, color, rect, border_radius=radius)
    if border_color and border_width > 0:
        pygame.draw.rect(surface, border_color, rect, border_width, border_radius=radius)


def draw_menu():
    """绘制美化后的主菜单。"""
    screen.fill(COLOR_BG)

    pygame.draw.rect(screen, COLOR_BLUE, (0, 0, SCREEN_W, 8))

    title = title_font.render("随机迷宫闯关", True, COLOR_TEXT)
    screen.blit(title, (SCREEN_W // 2 - title.get_width() // 2, 48))

    subtitle = font.render("递归回溯生成迷宫 · BFS 最短路径 · 存档读档", True, COLOR_SUBTEXT)
    screen.blit(subtitle, (SCREEN_W // 2 - subtitle.get_width() // 2, 105))

    card_w = min(210, (SCREEN_W - 100) // 3)
    card_h = 120
    gap = 24
    total_w = card_w * 3 + gap * 2
    start_x = (SCREEN_W - total_w) // 2
    card_y = 165

    for i, (name, info) in enumerate(DIFFICULTIES.items()):
        x = start_x + i * (card_w + gap)
        rect = pygame.Rect(x, card_y, card_w, card_h)
        selected = (menu_index == i)

        draw_rounded_rect(
            screen,
            rect,
            COLOR_PANEL,
            16,
            COLOR_BLUE if selected else COLOR_BORDER,
            3 if selected else 1
        )

        name_text = big_font.render(name, True, info["color"])
        screen.blit(name_text, (x + card_w // 2 - name_text.get_width() // 2, card_y + 20))

        size_text = small_font.render(f"{info['size']} × {info['size']} 迷宫", True, COLOR_SUBTEXT)
        screen.blit(size_text, (x + card_w // 2 - size_text.get_width() // 2, card_y + 68))

        if selected:
            select_text = small_font.render("● 当前选择", True, COLOR_BLUE)
            screen.blit(select_text, (x + card_w // 2 - select_text.get_width() // 2, card_y + 94))

    panel_w = min(SCREEN_W - 140, 760)
    panel_rect = pygame.Rect((SCREEN_W - panel_w) // 2, 325, panel_w, 250)
    draw_rounded_rect(screen, panel_rect, COLOR_PANEL, 18, COLOR_BORDER, 1)

    panel_title = menu_font.render("操作说明", True, COLOR_TEXT)
    screen.blit(panel_title, (panel_rect.x + 28, panel_rect.y + 22))

    instructions = [
        "Enter：开始游戏",
        "↑ / ↓：切换难度，Enter 确认",
        "1 / 2 / 3：直接选择难度",
        "方向键：移动角色",
        "空格：BFS 自动寻路，显示最短路线",
        "S：保存对局    L：读取存档",
        "R：生成新迷宫    D：切换难度    Esc：返回菜单"
    ]

    for i, item in enumerate(instructions):
        text = menu_font.render(item, True, COLOR_SUBTEXT)
        screen.blit(text, (panel_rect.x + 34, panel_rect.y + 68 + i * 28))

    tip = small_font.render("BFS 会显示从当前位置到终点的最短路线，但不会自动移动角色。", True, COLOR_SUBTEXT)
    screen.blit(tip, (SCREEN_W // 2 - tip.get_width() // 2, SCREEN_H - 42))

    if time.time() < message_until:
        msg = message_font.render(message, True, COLOR_BLUE)
        screen.blit(msg, (SCREEN_W // 2 - msg.get_width() // 2, SCREEN_H - 78))


def draw_difficulty_menu():
    """游戏内难度选择页面。"""
    screen.fill(COLOR_BG)
    pygame.draw.rect(screen, COLOR_BLUE, (0, 0, SCREEN_W, 8))

    title = title_font.render("选择难度", True, COLOR_TEXT)
    screen.blit(title, (SCREEN_W // 2 - title.get_width() // 2, 70))

    card_w = min(240, (SCREEN_W - 100) // 3)
    card_h = 130
    gap = 28
    total_w = card_w * 3 + gap * 2
    start_x = (SCREEN_W - total_w) // 2
    card_y = 170

    for i, (name, info) in enumerate(DIFFICULTIES.items()):
        x = start_x + i * (card_w + gap)
        rect = pygame.Rect(x, card_y, card_w, card_h)
        selected = (difficulty_index == i)

        draw_rounded_rect(
            screen,
            rect,
            COLOR_PANEL,
            16,
            COLOR_BLUE if selected else COLOR_BORDER,
            3 if selected else 1
        )

        name_text = big_font.render(name, True, info["color"])
        screen.blit(name_text, (x + card_w // 2 - name_text.get_width() // 2, card_y + 24))

        size_text = font.render(f"{info['size']} × {info['size']}", True, COLOR_SUBTEXT)
        screen.blit(size_text, (x + card_w // 2 - size_text.get_width() // 2, card_y + 72))

    tips = [
        "↑ / ↓ 切换难度，Enter 确认",
        "1 / 2 / 3 直接选择",
        "Esc 返回游戏"
    ]
    for i, tip in enumerate(tips):
        text = menu_font.render(tip, True, COLOR_SUBTEXT)
        screen.blit(text, (SCREEN_W // 2 - text.get_width() // 2, 360 + i * 38))


def draw_game():
    """绘制自适应游戏画面。"""
    screen.fill(COLOR_BG)

    cell_size = get_cell_size()
    maze_w = COLS * cell_size
    maze_h = ROWS * cell_size
    offset_x = (SCREEN_W - maze_w) // 2
    offset_y = max(8, (SCREEN_H - INFO_BAR_H - maze_h) // 2)

    for r in range(ROWS):
        for c in range(COLS):
            x = offset_x + c * cell_size
            y = offset_y + r * cell_size
            color = COLOR_WALL if MAZE[r][c] == 1 else COLOR_PATH
            pygame.draw.rect(
                screen,
                color,
                (x, y, cell_size, cell_size),
                border_radius=max(2, cell_size // 8)
            )

    if show_solve_path:
        for r, c in solve_path:
            x = offset_x + c * cell_size
            y = offset_y + r * cell_size
            padding = max(2, cell_size // 8)
            pygame.draw.rect(
                screen,
                COLOR_BFS_PATH,
                (x + padding, y + padding, cell_size - padding * 2, cell_size - padding * 2),
                border_radius=max(2, cell_size // 10)
            )

    # 终点
    ex = offset_x + END_POS[1] * cell_size
    ey = offset_y + END_POS[0] * cell_size
    pygame.draw.circle(
        screen,
        COLOR_END,
        (ex + cell_size // 2, ey + cell_size // 2),
        max(4, cell_size // 2 - 5)
    )

    # 玩家
    px = offset_x + player_c * cell_size + cell_size // 2
    py = offset_y + player_r * cell_size + cell_size // 2
    pygame.draw.circle(
        screen,
        COLOR_PLAYER,
        (px, py),
        max(4, cell_size // 2 - 6)
    )

    if win_flag:
        current_time = final_duration
    else:
        current_time = round(time.time() - game_start_time, 2)

    # 底部信息面板
    panel_rect = pygame.Rect(0, SCREEN_H - INFO_BAR_H, SCREEN_W, INFO_BAR_H)
    pygame.draw.rect(screen, COLOR_PANEL, panel_rect)
    pygame.draw.line(
        screen,
        COLOR_BORDER,
        (0, SCREEN_H - INFO_BAR_H),
        (SCREEN_W, SCREEN_H - INFO_BAR_H),
        2
    )

    tip_text = (
        f"难度：{current_difficulty} | 步数：{step_count} | 用时：{current_time}s | 种子：{maze_seed}"
    )
    text_surf = font.render(tip_text, True, COLOR_TEXT)
    screen.blit(text_surf, (16, SCREEN_H - INFO_BAR_H + 14))

    key_text = "方向键移动 | 空格 BFS寻路 | S存档 | L读档 | R新迷宫 | D难度 | Esc菜单"
    key_surf = small_font.render(key_text, True, COLOR_SUBTEXT)
    screen.blit(key_surf, (16, SCREEN_H - INFO_BAR_H + 52))

    if time.time() < message_until:
        msg_surf = message_font.render(message, True, COLOR_BLUE)
        screen.blit(
            msg_surf,
            (SCREEN_W // 2 - msg_surf.get_width() // 2, SCREEN_H - INFO_BAR_H + 78)
        )

    if win_flag:
        win_surf = big_font.render("🎉 恭喜通关！按 R 或回车开始新迷宫", True, (180, 20, 20))
        screen.blit(
            win_surf,
            (SCREEN_W // 2 - win_surf.get_width() // 2, SCREEN_H // 2 - 20)
        )


# 初始化第一局
reset_game()
clock = pygame.time.Clock()
running = True

while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        if event.type == pygame.VIDEORESIZE:
            SCREEN_W = max(420, event.w)
            SCREEN_H = max(360, event.h)
            screen = pygame.display.set_mode(
                (SCREEN_W, SCREEN_H),
                pygame.RESIZABLE
            )

        if event.type == pygame.KEYDOWN:
            # 主菜单
            if game_state == "MENU":
                if event.key == pygame.K_UP:
                    menu_index = (menu_index - 1) % len(DIFFICULTIES)
                elif event.key == pygame.K_DOWN:
                    menu_index = (menu_index + 1) % len(DIFFICULTIES)
                elif event.key in (pygame.K_1, pygame.K_2, pygame.K_3):
                    menu_index = event.key - pygame.K_1
                elif event.key == pygame.K_RETURN:
                    name = list(DIFFICULTIES.keys())[menu_index]
                    set_difficulty(name)
                    reset_game()
                    game_state = "PLAYING"
                    show_message(f"已开始{name}难度")
                elif event.key == pygame.K_l:
                    load_game()
                elif event.key == pygame.K_r:
                    name = list(DIFFICULTIES.keys())[menu_index]
                    set_difficulty(name)
                    reset_game()
                    show_message("已生成新迷宫，按 Enter 开始")
                continue

            # 难度选择页
            if game_state == "DIFFICULTY":
                if event.key == pygame.K_UP:
                    difficulty_index = (difficulty_index - 1) % len(DIFFICULTIES)
                elif event.key == pygame.K_DOWN:
                    difficulty_index = (difficulty_index + 1) % len(DIFFICULTIES)
                elif event.key in (pygame.K_1, pygame.K_2, pygame.K_3):
                    difficulty_index = event.key - pygame.K_1
                elif event.key == pygame.K_RETURN:
                    name = list(DIFFICULTIES.keys())[difficulty_index]
                    set_difficulty(name)
                    reset_game()
                    game_state = "PLAYING"
                    show_message(f"已切换为{name}难度")
                elif event.key == pygame.K_ESCAPE:
                    game_state = "PLAYING"
                continue

            # 游戏中
            if game_state == "PLAYING":
                if event.key == pygame.K_ESCAPE:
                    game_state = "MENU"
                    continue

                if event.key == pygame.K_d:
                    difficulty_index = list(DIFFICULTIES.keys()).index(current_difficulty)
                    game_state = "DIFFICULTY"
                    continue

                if event.key == pygame.K_r:
                    reset_game()
                    show_message("已生成新迷宫")
                    continue

                if event.key == pygame.K_s:
                    save_game()
                    continue

                if event.key == pygame.K_l:
                    load_game()
                    continue

                if event.key == pygame.K_RETURN and win_flag:
                    reset_game()
                    show_message("开始新一局")
                    continue

                if win_flag:
                    continue

                dr, dc = 0, 0

                if event.key == pygame.K_UP:
                    dr = -1
                elif event.key == pygame.K_DOWN:
                    dr = 1
                elif event.key == pygame.K_LEFT:
                    dc = -1
                elif event.key == pygame.K_RIGHT:
                    dc = 1
                elif event.key == pygame.K_SPACE:
                    solve_path = bfs(MAZE, (player_r, player_c), END_POS)
                    show_solve_path = True
                    used_bfs_flag = True
                    show_message("黄色路线为 BFS 最短路径")
                    continue

                nr = player_r + dr
                nc = player_c + dc

                if 0 <= nr < ROWS and 0 <= nc < COLS and MAZE[nr][nc] == 0:
                    player_r, player_c = nr, nc
                    step_count += 1
                    show_solve_path = False

                if (player_r, player_c) == END_POS:
                    win_flag = True
                    end_t = time.time()
                    final_duration = round(end_t - game_start_time, 2)
                    save_log(game_start_time, end_t, step_count, used_bfs_flag, maze_seed)

                    if win_sound is not None:
                        win_sound.play()

    if game_state == "MENU":
        draw_menu()
    elif game_state == "DIFFICULTY":
        draw_difficulty_menu()
    else:
        draw_game()

    pygame.display.flip()
    clock.tick(30)

pygame.quit()
