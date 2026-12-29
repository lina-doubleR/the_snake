"""Игра «Изгиб Питона» — классическая «Змейка» на Pygame.

Управление: стрелки — повороты, Q/W — медленнее/быстрее, ESC — выход.
"""

from pathlib import Path
from random import choice

import pygame

# Константы для размеров поля и сетки:
SCREEN_WIDTH, SCREEN_HEIGHT = 640, 480
GRID_SIZE = 20
GRID_WIDTH = SCREEN_WIDTH // GRID_SIZE
GRID_HEIGHT = SCREEN_HEIGHT // GRID_SIZE
SCREEN_CENTER = (
    GRID_WIDTH // 2 * GRID_SIZE,
    GRID_HEIGHT // 2 * GRID_SIZE,
)
ALL_CELLS = {
    (x * GRID_SIZE, y * GRID_SIZE)
    for x in range(GRID_WIDTH)
    for y in range(GRID_HEIGHT)
}

# Направления движения:
UP = (0, -1)
DOWN = (0, 1)
LEFT = (-1, 0)
RIGHT = (1, 0)

# (нажатая клавиша, старое направление): новое направление.
TURNS = {
    (pygame.K_UP, LEFT): UP,
    (pygame.K_UP, RIGHT): UP,
    (pygame.K_DOWN, LEFT): DOWN,
    (pygame.K_DOWN, RIGHT): DOWN,
    (pygame.K_LEFT, UP): LEFT,
    (pygame.K_LEFT, DOWN): LEFT,
    (pygame.K_RIGHT, UP): RIGHT,
    (pygame.K_RIGHT, DOWN): RIGHT,
}

# Цвета:
BOARD_BACKGROUND_COLOR = (0, 0, 0)
BORDER_COLOR = (93, 216, 228)
APPLE_COLOR = (255, 0, 0)
SNAKE_COLOR = (0, 255, 0)

# Скорость движения змейки (кадров в секунду):
SPEED = 20
MIN_SPEED = 5
MAX_SPEED = 40
SPEED_STEP = 5
SPEED_KEYS = {pygame.K_q: -SPEED_STEP, pygame.K_w: SPEED_STEP}

# Короче этой длины змейка не может укусить себя:
MIN_BITE_LENGTH = 5

# Файл, в котором рекорд хранится между запусками:
RECORD_FILE = Path(__file__).with_name('record.txt')

pygame.init()
screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT), 0, 32)
clock = pygame.time.Clock()


class GameObject:
    """Базовый класс игрового объекта."""

    def __init__(self, body_color=None):
        """Задаёт позицию (центр поля) и цвет объекта."""
        self.position = SCREEN_CENTER
        self.body_color = body_color

    def draw(self):
        """Отрисовывает объект. Переопределяется в дочерних классах."""

    def draw_cell(self, position, color, border_color=BORDER_COLOR):
        """Закрашивает одну ячейку поля с рамкой."""
        rect = pygame.Rect(position, (GRID_SIZE, GRID_SIZE))
        pygame.draw.rect(screen, color, rect)
        pygame.draw.rect(screen, border_color, rect, 1)


class Apple(GameObject):
    """Яблоко, которое ест змейка."""

    def __init__(self, occupied_cells=(SCREEN_CENTER,),
                 body_color=APPLE_COLOR):
        """Задаёт цвет яблока и его начальную позицию."""
        super().__init__(body_color)
        self.randomize_position(occupied_cells)

    def randomize_position(self, occupied_cells=(SCREEN_CENTER,)):
        """Перемещает яблоко в случайную свободную ячейку."""
        free_cells = ALL_CELLS - set(occupied_cells)
        # Свободных ячеек нет, только если змейка заняла всё поле.
        if free_cells:
            self.position = choice(tuple(free_cells))

    def draw(self):
        """Отрисовывает яблоко."""
        self.draw_cell(self.position, self.body_color)


class Snake(GameObject):
    """Змейка: хранит свои сегменты и умеет двигаться."""

    def __init__(self, body_color=SNAKE_COLOR):
        """Создаёт змейку из одной головы в центре поля."""
        super().__init__(body_color)
        self.speed = SPEED
        self.reset()

    def reset(self):
        """Возвращает змейку в начальное состояние."""
        self.length = 1
        self.positions = [self.position]
        self.direction = RIGHT
        self.next_direction = None
        self.last = None

    def update_direction(self):
        """Применяет направление, выбранное игроком."""
        if self.next_direction:
            self.direction = self.next_direction
            self.next_direction = None

    def get_head_position(self):
        """Возвращает координаты головы."""
        return self.positions[0]

    def move(self):
        """Сдвигает змейку на одну ячейку, проходя сквозь стены."""
        head_x, head_y = self.get_head_position()
        step_x, step_y = self.direction
        self.positions.insert(0, (
            (head_x + step_x * GRID_SIZE) % SCREEN_WIDTH,
            (head_y + step_y * GRID_SIZE) % SCREEN_HEIGHT,
        ))
        self.last = (
            self.positions.pop()
            if len(self.positions) > self.length
            else None
        )

    def draw(self):
        """Отрисовывает новую голову и затирает след хвоста."""
        if self.last:
            self.draw_cell(
                self.last, BOARD_BACKGROUND_COLOR, BOARD_BACKGROUND_COLOR
            )
        self.draw_cell(self.get_head_position(), self.body_color)


def quit_game():
    """Закрывает окно и завершает программу."""
    pygame.quit()
    raise SystemExit


def handle_keys(game_object):
    """Обрабатывает нажатия клавиш и закрытие окна."""
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            quit_game()
        if event.type != pygame.KEYDOWN:
            continue
        if event.key == pygame.K_ESCAPE:
            quit_game()
        if event.key in SPEED_KEYS:
            new_speed = game_object.speed + SPEED_KEYS[event.key]
            game_object.speed = min(MAX_SPEED, max(MIN_SPEED, new_speed))
        game_object.next_direction = TURNS.get(
            (event.key, game_object.direction), game_object.next_direction
        )


def load_record():
    """Читает рекорд из файла. Если файла нет или он испорчен — 1."""
    try:
        return int(RECORD_FILE.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return 1


def save_record(record):
    """Сохраняет рекорд в файл."""
    try:
        RECORD_FILE.write_text(str(record), encoding='utf-8')
    except OSError:
        # Игра должна работать, даже если файл записать нельзя.
        pass


def show_caption(record, speed):
    """Показывает рекорд, скорость и управление в заголовке окна."""
    pygame.display.set_caption(
        f'Изгиб Питона | Рекорд: {record} | Скорость: {speed} '
        '(Q/W) | ESC — выход'
    )


def main():
    """Запускает основной игровой цикл."""
    snake = Snake()
    apple = Apple(snake.positions)
    record = load_record()
    screen.fill(BOARD_BACKGROUND_COLOR)

    while True:
        clock.tick(snake.speed)
        handle_keys(snake)
        snake.update_direction()
        snake.move()
        head = snake.get_head_position()

        if head == apple.position:
            snake.length += 1
            apple.randomize_position(snake.positions)
            if snake.length > record:
                record = snake.length
                save_record(record)
        elif (snake.length >= MIN_BITE_LENGTH
              and head in snake.positions[1:]):
            snake.reset()
            apple.randomize_position(snake.positions)
            screen.fill(BOARD_BACKGROUND_COLOR)

        snake.draw()
        apple.draw()
        show_caption(record, snake.speed)
        pygame.display.update()


if __name__ == '__main__':
    main()
