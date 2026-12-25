
import pygame
import random
import json
import os

# ==================================================
# 1. НАСТРОЙКИ ИГРЫ
# ==================================================

pygame.init()

WIDTH = 520
HEIGHT = 850
FPS = 60

ROWS = 8
COLS = 8

CELL = 48
GAP = 5

BOARD_X = (WIDTH - (COLS * (CELL + GAP) - GAP)) // 2
BOARD_Y = 145

# Цвета интерфейса
BG = (238, 240, 243)
WHITE = (255, 255, 255)
BLACK = (40, 44, 52)
GRAY = (180, 185, 192)
GRID = (215, 219, 225)
RED = (220, 75, 75)
GREEN = (65, 165, 110)

# Цвета игровых блоков
BLOCK_COLORS = [
    (95, 125, 220),
    (225, 95, 115),
    (75, 175, 145),
    (235, 175, 75),
    (155, 110, 210),
    (75, 165, 210),
    (220, 125, 80),
    (125, 185, 95)
]

# Создание окна
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Block Blast")

clock = pygame.time.Clock()

# Шрифты
font_big = pygame.font.SysFont("arial", 38, bold=True)
font_title = pygame.font.SysFont("arial", 25, bold=True)
font = pygame.font.SysFont("arial", 19)
font_small = pygame.font.SysFont("arial", 15)

SAVE_FILE = "block_blast_save.json"


# ==================================================
# 2. ФОРМЫ ФИГУР
# ==================================================

SHAPES = [
    [(0, 0)],

    [(0, 0), (1, 0)],

    [(0, 0), (1, 0), (2, 0)],

    [(0, 0), (1, 0), (2, 0), (3, 0)],

    [(0, 0), (0, 1)],

    [(0, 0), (0, 1), (0, 2)],

    [(0, 0), (0, 1), (0, 2), (0, 3)],

    [(0, 0), (1, 0), (0, 1), (1, 1)],

    [(0, 0), (1, 0), (2, 0),
     (0, 1), (1, 1), (2, 1)],

    [(0, 0), (1, 0), (2, 0),
     (1, 1)],

    [(1, 0), (0, 1), (1, 1), (2, 1)],

    [(0, 0), (0, 1), (1, 1), (2, 1)],

    [(0, 0), (1, 0), (1, 1), (2, 1)],

    [(1, 0), (2, 0), (0, 1), (1, 1)],

    [(0, 0), (0, 1), (0, 2), (1, 2)],

    [(1, 0), (1, 1), (0, 2), (1, 2)],

    [(0, 0), (1, 0), (2, 0),
     (2, 1), (2, 2)]
]


# ==================================================
# 3. ИГРОВЫЕ ПЕРЕМЕННЫЕ
# ==================================================

board = [
    [None for _ in range(COLS)]
    for _ in range(ROWS)
]

score = 0
best = 0

pieces = []

selected = None
dragging = False

game_over = False

particles = []

message = ""
message_timer = 0


# ==================================================
# 4. СОХРАНЕНИЕ РЕКОРДА
# ==================================================

def load_best():
    if os.path.exists(SAVE_FILE):
        try:
            with open(SAVE_FILE, "r", encoding="utf-8") as file:
                data = json.load(file)
                return data.get("best", 0)
        except (OSError, ValueError):
            return 0

    return 0


def save_best():
    try:
        with open(SAVE_FILE, "w", encoding="utf-8") as file:
            json.dump({"best": best}, file)
    except OSError:
        pass


best = load_best()


# ==================================================
# 5. СОЗДАНИЕ ФИГУР
# ==================================================

def create_piece():
    return {
        "shape": random.choice(SHAPES)[:],
        "color": random.choice(BLOCK_COLORS)
    }


def generate_pieces():
    return [
        create_piece(),
        create_piece(),
        create_piece()
    ]


# ==================================================
# 6. ПРОВЕРКА РАЗМЕЩЕНИЯ
# ==================================================

def can_place(shape, x, y):

    for dx, dy in shape:

        bx = x + dx
        by = y + dy

        if bx < 0 or bx >= COLS:
            return False

        if by < 0 or by >= ROWS:
            return False

        if board[by][bx] is not None:
            return False

    return True


# ==================================================
# 7. УСТАНОВКА ФИГУРЫ
# ==================================================

def place_piece(piece, x, y):
    global score, best

    for dx, dy in piece["shape"]:
        board[y + dy][x + dx] = piece["color"]

    # Очки за установку блоков
    score += len(piece["shape"])

    # Проверяем заполненные линии
    clear_lines()

    # Обновляем рекорд
    if score > best:
        best = score
        save_best()


# ==================================================
# 8. ОЧИСТКА ЛИНИЙ
# ==================================================

def clear_lines():
    global score

    full_rows = []
    full_cols = []

    # Проверка горизонтальных линий
    for y in range(ROWS):
        if all(board[y][x] is not None for x in range(COLS)):
            full_rows.append(y)

    # Проверка вертикальных линий
    for x in range(COLS):
        if all(board[y][x] is not None for y in range(ROWS)):
            full_cols.append(x)

    if not full_rows and not full_cols:
        return

    # Собираем координаты всех клеток для удаления
    cleared = set()

    for y in full_rows:
        for x in range(COLS):
            cleared.add((x, y))

    for x in full_cols:
        for y in range(ROWS):
            cleared.add((x, y))

    # Удаляем блоки
    for x, y in cleared:

        color = board[y][x]

        if color is not None:
            spawn_particles(
                BOARD_X + x * (CELL + GAP) + CELL // 2,
                BOARD_Y + y * (CELL + GAP) + CELL // 2,
                color
            )

        board[y][x] = None

    # Начисляем очки
    lines = len(full_rows) + len(full_cols)

    score += lines * 10 + len(cleared) * 2


# ==================================================
# 9. ПРОВЕРКА ОСТАВШИХСЯ ХОДОВ
# ==================================================

def any_moves_available():

    for piece in pieces:

        if piece is None:
            continue

        for y in range(ROWS):
            for x in range(COLS):

                if can_place(piece["shape"], x, y):
                    return True

    return False


# ==================================================
# 10. ЧАСТИЦЫ
# ==================================================

def spawn_particles(x, y, color):

    for _ in range(7):

        particles.append({
            "x": float(x),
            "y": float(y),
            "vx": random.uniform(-150, 150),
            "vy": random.uniform(-150, 150),
            "life": random.uniform(0.3, 0.6),
            "color": color,
            "size": random.randint(3, 6)
        })


def update_particles(dt):

    for p in particles[:]:

        p["x"] += p["vx"] * dt
        p["y"] += p["vy"] * dt

        p["vy"] += 200 * dt

        p["life"] -= dt

        if p["life"] <= 0:
            particles.remove(p)


def draw_particles():

    for p in particles:

        pygame.draw.circle(
            screen,
            p["color"],
            (int(p["x"]), int(p["y"])),
            max(1, int(p["size"] * p["life"] / 0.6))
        )


# ==================================================
# 11. ОТРИСОВКА ТЕКСТА
# ==================================================

def draw_text(text, font_obj, color, x, y, center=True):

    image = font_obj.render(str(text), True, color)

    if center:
        rect = image.get_rect(center=(x, y))
    else:
        rect = image.get_rect(topleft=(x, y))

    screen.blit(image, rect)


# ==================================================
# 12. ОТРИСОВКА ОТДЕЛЬНОГО БЛОКА
# ==================================================

def draw_block(x, y, color, size=CELL):

    pygame.draw.rect(
        screen,
        color,
        (x, y, size, size)
    )


# ==================================================
# 13. ФОН И ИНТЕРФЕЙС
# ==================================================

def draw_background():

    screen.fill(BG)


def draw_header():

    draw_text(
        "BLOCK BLAST",
        font_big,
        BLACK,
        WIDTH // 2,
        45
    )

    draw_text(
        "SCORE",
        font_small,
        GRAY,
        120,
        90
    )

    draw_text(
        "BEST",
        font_small,
        GRAY,
        400,
        90
    )

    draw_text(
        score,
        font_title,
        BLACK,
        120,
        117
    )

    draw_text(
        best,
        font_title,
        BLACK,
        400,
        117
    )


# ==================================================
# 14. ИГРОВОЕ ПОЛЕ
# ==================================================

def draw_board():

    # Внешняя граница поля
    pygame.draw.rect(
        screen,
        GRAY,
        (
            BOARD_X - 2,
            BOARD_Y - 2,
            COLS * (CELL + GAP) - GAP + 4,
            ROWS * (CELL + GAP) - GAP + 4
        ),
        1
    )

    for y in range(ROWS):

        for x in range(COLS):

            px = BOARD_X + x * (CELL + GAP)
            py = BOARD_Y + y * (CELL + GAP)

            if board[y][x] is None:

                # Пустая клетка
                pygame.draw.rect(
                    screen,
                    WHITE,
                    (px, py, CELL, CELL)
                )

                pygame.draw.rect(
                    screen,
                    GRID,
                    (px, py, CELL, CELL),
                    1
                )

            else:

                # Установленный блок
                draw_block(
                    px,
                    py,
                    board[y][x]
                )


# ==================================================
# 15. РАЗМЕРЫ ФИГУР
# ==================================================

def piece_bounds(shape):

    width = max(x for x, y in shape) + 1
    height = max(y for x, y in shape) + 1

    return width, height


def get_piece_rect(index):

    return pygame.Rect(
        35 + index * 155,
        625,
        140,
        125
    )


# ==================================================
# 16. ОТРИСОВКА ФИГУР ВНИЗУ
# ==================================================

def draw_piece(piece, index):

    if piece is None:
        return

    if selected == index and dragging:
        return

    shape = piece["shape"]
    color = piece["color"]

    rect = get_piece_rect(index)

    width, height = piece_bounds(shape)

    size = 27
    spacing = 4

    total_w = width * (size + spacing) - spacing
    total_h = height * (size + spacing) - spacing

    start_x = rect.centerx - total_w // 2
    start_y = rect.centery - total_h // 2

    for dx, dy in shape:

        draw_block(
            start_x + dx * (size + spacing),
            start_y + dy * (size + spacing),
            color,
            size
        )


def draw_bottom():

    draw_text(
        "YOUR BLOCKS",
        font,
        BLACK,
        WIDTH // 2,
        585
    )

    for i in range(3):

        rect = get_piece_rect(i)

        pygame.draw.rect(
            screen,
            WHITE,
            rect
        )

        pygame.draw.rect(
            screen,
            GRID,
            rect,
            1
        )

        draw_piece(pieces[i], i)

    draw_text(
        "Drag blocks onto the board",
        font_small,
        GRAY,
        WIDTH // 2,
        775
    )


# ==================================================
# 17. ПЕРЕТАСКИВАНИЕ ФИГУРЫ
# ==================================================

def get_drop_position(mx, my, piece):

    width, height = piece_bounds(piece["shape"])

    total_w = width * (CELL + GAP) - GAP
    total_h = height * (CELL + GAP) - GAP

    start_x = mx - total_w // 2
    start_y = my - total_h // 2

    x = round((start_x - BOARD_X) / (CELL + GAP))
    y = round((start_y - BOARD_Y) / (CELL + GAP))

    return x, y


def draw_dragging_piece(mx, my):

    if selected is None:
        return

    piece = pieces[selected]

    if piece is None:
        return

    width, height = piece_bounds(piece["shape"])

    start_x = mx - width * CELL // 2
    start_y = my - height * CELL // 2

    for dx, dy in piece["shape"]:

        draw_block(
            start_x + dx * (CELL + GAP),
            start_y + dy * (CELL + GAP),
            piece["color"],
            CELL
        )


# ==================================================
# 18. ПРЕДПРОСМОТР РАЗМЕЩЕНИЯ
# ==================================================

def draw_ghost(mx, my):

    if selected is None:
        return

    piece = pieces[selected]

    if piece is None:
        return

    x, y = get_drop_position(mx, my, piece)

    if not can_place(piece["shape"], x, y):
        return

    # Показываем полупрозрачные клетки
    for dx, dy in piece["shape"]:

        px = BOARD_X + (x + dx) * (CELL + GAP)
        py = BOARD_Y + (y + dy) * (CELL + GAP)

        preview = pygame.Surface((CELL, CELL), pygame.SRCALPHA)
        preview.fill((*piece["color"], 100))

        screen.blit(preview, (px, py))


# ==================================================
# 19. СООБЩЕНИЯ И ОШИБКИ
# ==================================================

def show_message(text):
    global message, message_timer

    message = text
    message_timer = 1.5


def draw_message():

    if message_timer > 0:

        draw_text(
            message,
            font,
            RED,
            WIDTH // 2,
            555
        )


# ==================================================
# 20. КНОПКА ПЕРЕЗАПУСКА
# ==================================================

def draw_restart_button():

    rect = pygame.Rect(180, 800, 160, 35)

    pygame.draw.rect(
        screen,
        WHITE,
        rect
    )

    pygame.draw.rect(
        screen,
        GRAY,
        rect,
        1
    )

    draw_text(
        "RESTART",
        font,
        BLACK,
        rect.centerx,
        rect.centery
    )


# ==================================================
# 21. ЭКРАН ПОРАЖЕНИЯ
# ==================================================

def draw_game_over():

    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    overlay.fill((238, 240, 243, 220))

    screen.blit(overlay, (0, 0))

    pygame.draw.rect(
        screen,
        WHITE,
        (65, 300, 390, 240)
    )

    pygame.draw.rect(
        screen,
        GRAY,
        (65, 300, 390, 240),
        1
    )

    draw_text(
        "GAME OVER",
        font_big,
        RED,
        WIDTH // 2,
        355
    )

    draw_text(
        "No more available moves",
        font_small,
        BLACK,
        WIDTH // 2,
        410
    )

    draw_text(
        "Your score:",
        font,
        BLACK,
        WIDTH // 2,
        450
    )

    draw_text(
        score,
        font_title,
        BLACK,
        WIDTH // 2,
        480
    )

    pygame.draw.rect(
        screen,
        GREEN,
        (145, 495, 230, 35)
    )

    draw_text(
        "PLAY AGAIN",
        font,
        WHITE,
        WIDTH // 2,
        512
    )


# ==================================================
# 22. ПЕРЕЗАПУСК ИГРЫ
# ==================================================

def restart():

    global board, score, pieces
    global selected, dragging, game_over
    global particles, message, message_timer

    board = [
        [None for _ in range(COLS)]
        for _ in range(ROWS)
    ]

    score = 0

    pieces = generate_pieces()

    selected = None
    dragging = False

    game_over = False

    particles.clear()

    message = ""
    message_timer = 0


# ==================================================
# 23. НАЖАТИЕ МЫШИ
# ==================================================

def handle_mouse_down(pos):

    global selected, dragging

    if game_over:

        if pygame.Rect(145, 495, 230, 35).collidepoint(pos):
            restart()

        return

    # Кнопка перезапуска
    if pygame.Rect(180, 800, 160, 35).collidepoint(pos):

        restart()
        return

    # Выбор одной из трёх фигур
    for i in range(3):

        if pieces[i] is not None:

            if get_piece_rect(i).collidepoint(pos):

                selected = i
                dragging = True

                break


# ==================================================
# 24. ОТПУСКАНИЕ МЫШИ
# ==================================================

def handle_mouse_up(pos):

    global selected, dragging, game_over, pieces

    if not dragging or selected is None:
        return

    mx, my = pos

    piece = pieces[selected]

    if piece is not None:

        x, y = get_drop_position(mx, my, piece)

        if can_place(piece["shape"], x, y):

            # Устанавливаем фигуру
            place_piece(piece, x, y)

            # Сразу создаём новую фигуру
            pieces[selected] = create_piece()

            # Проверяем, остались ли доступные ходы
            if not any_moves_available():
                game_over = True

        else:

            # При неправильном размещении фигура остаётся
            show_message("You cannot place the block here!")

    selected = None
    dragging = False


# ==================================================
# 25. ГЛАВНЫЙ ИГРОВОЙ ЦИКЛ
# ==================================================

restart()

running = True

while running:

    dt = min(clock.tick(FPS) / 1000, 0.05)

    mx, my = pygame.mouse.get_pos()

    # ----------------------------------------------
    # Обработка событий
    # ----------------------------------------------

    for event in pygame.event.get():

        if event.type == pygame.QUIT:
            running = False

        elif event.type == pygame.MOUSEBUTTONDOWN:

            if event.button == 1:
                handle_mouse_down(event.pos)

        elif event.type == pygame.MOUSEBUTTONUP:

            if event.button == 1:
                handle_mouse_up(event.pos)

        elif event.type == pygame.KEYDOWN:

            if event.key == pygame.K_ESCAPE:

                if dragging:
                    selected = None
                    dragging = False

            elif event.key == pygame.K_r:

                restart()

    # ----------------------------------------------
    # Обновление эффектов
    # ----------------------------------------------

    if not game_over:
        update_particles(dt)

    if message_timer > 0:
        message_timer -= dt

    # ----------------------------------------------
    # Отрисовка
    # ----------------------------------------------

    draw_background()

    draw_header()

    draw_board()

    if dragging:
        draw_ghost(mx, my)

    draw_bottom()

    if dragging:
        draw_dragging_piece(mx, my)

    draw_particles()

    draw_message()

    draw_restart_button()

    if game_over:
        draw_game_over()

    # Обновляем экран
    pygame.display.flip()




pygame.quit()
