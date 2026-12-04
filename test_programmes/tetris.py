import curses
from curses import wrapper
import random
import time

# Board dimensions (standard 10x20 playfield)
BOARD_W = 10
BOARD_H = 20

# All 7 classic Tetromino shapes and their color IDs
SHAPES = {
    "I": ([[1, 1, 1, 1]], 1),
    "O": ([[1, 1], [1, 1]], 2),
    "T": ([[0, 1, 0], [1, 1, 1]], 3),
    "S": ([[0, 1, 1], [1, 1, 0]], 4),
    "Z": ([[1, 1, 0], [0, 1, 1]], 5),
    "J": ([[1, 0, 0], [1, 1, 1]], 6),
    "L": ([[0, 0, 1], [1, 1, 1]], 7),
}


def rotate_cw(matrix):
  return [list(row) for row in zip(*matrix[::-1])]


def valid_pos(board, shape, offset_y, offset_x):
  for r, row in enumerate(shape):
    for c, cell in enumerate(row):
      if cell:
        ny, nx = offset_y + r, offset_x + c
        if nx < 0 or nx >= BOARD_W or ny >= BOARD_H:
          return False
        if ny >= 0 and board[ny][nx] != 0:
          return False
  return True


def new_bag():
  bag = list(SHAPES.keys())
  random.shuffle(bag)
  return bag


def main(stdscr):
  curses.curs_set(0)
  stdscr.nodelay(True)
  stdscr.keypad(True)

  # Initialize classic Tetromino colors
  curses.start_color()
  curses.use_default_colors()
  colors = [
      curses.COLOR_CYAN,  # 1: I
      curses.COLOR_YELLOW,  # 2: O
      curses.COLOR_MAGENTA,  # 3: T
      curses.COLOR_GREEN,  # 4: S
      curses.COLOR_RED,  # 5: Z
      curses.COLOR_BLUE,  # 6: J
      curses.COLOR_WHITE,  # 7: L
  ]
  for idx, col in enumerate(colors, start=1):
    curses.init_pair(idx, col, -1)

  board = [[0] * BOARD_W for _ in range(BOARD_H)]
  bag = new_bag()

  def pull_piece():
    nonlocal bag
    if not bag:
      bag = new_bag()
    key = bag.pop()
    shape, color_id = SHAPES[key]
    return [row[:] for row in shape], color_id

  curr_shape, curr_col = pull_piece()
  next_shape, next_col = pull_piece()
  py, px = 0, BOARD_W // 2 - len(curr_shape[0]) // 2

  score = 0
  lines_cleared = 0
  level = 1
  game_over = False
  last_drop = time.time()

  while True:
    max_y, max_x = stdscr.getmaxyx()
    if max_y < BOARD_H + 4 or max_x < BOARD_W * 2 + 24:
      stdscr.clear()
      stdscr.addstr(0, 0, "Please enlarge your terminal window to play Tetris!")
      stdscr.refresh()
      time.sleep(0.2)
      continue

    key = stdscr.getch()
    if key == ord("q"):
      break

    if game_over:
      if key == ord("r"):
        return main(stdscr)
    else:
      # Controls
      if key == curses.KEY_LEFT:
        if valid_pos(board, curr_shape, py, px - 1):
          px -= 1
      elif key == curses.KEY_RIGHT:
        if valid_pos(board, curr_shape, py, px + 1):
          px += 1
      elif key == curses.KEY_DOWN:
        if valid_pos(board, curr_shape, py + 1, px):
          py += 1
          score += 1
      elif key in (curses.KEY_UP, ord("x")):
        rotated = rotate_cw(curr_shape)
        # Try normal rotation, or simple wall-kicks left/right
        for kick in (0, -1, 1, -2, 2):
          if valid_pos(board, rotated, py, px + kick):
            curr_shape = rotated
            px += kick
            break
      elif key == ord(" "):
        # Hard drop!
        while valid_pos(board, curr_shape, py + 1, px):
          py += 1
          score += 2
        last_drop = 0  # Force immediate lock

      # Gravity drop timer (gets faster every level)
      drop_interval = max(0.08, 0.55 - (level - 1) * 0.05)
      if time.time() - last_drop >= drop_interval:
        last_drop = time.time()
        if valid_pos(board, curr_shape, py + 1, px):
          py += 1
        else:
          # Lock piece onto the board
          for r, row in enumerate(curr_shape):
            for c, cell in enumerate(row):
              if cell and py + r >= 0:
                board[py + r][px + c] = curr_col

          # Check & clear full rows
          new_board = [row for row in board if any(cell == 0 for cell in row)]
          cleared = BOARD_H - len(new_board)
          if cleared > 0:
            for _ in range(cleared):
              new_board.insert(0, [0] * BOARD_W)
            board = new_board
            lines_cleared += cleared
            level = 1 + lines_cleared // 10
            # Classic Nintendo scoring
            points = {1: 100, 2: 300, 3: 500, 4: 800}
            score += points.get(cleared, 800) * level

          # Spawn next piece
          curr_shape, curr_col = next_shape, next_col
          next_shape, next_col = pull_piece()
          py, px = 0, BOARD_W // 2 - len(curr_shape[0]) // 2
          if not valid_pos(board, curr_shape, py, px):
            game_over = True

    # Calculate Ghost Piece Y (where current piece will land)
    ghost_y = py
    while valid_pos(board, curr_shape, ghost_y + 1, px):
      ghost_y += 1

    # --- RENDER ---
    stdscr.clear()
    start_y = max(1, (max_y - BOARD_H - 2) // 2)
    start_x = max(2, (max_x - (BOARD_W * 2 + 22)) // 2)

    # Draw Playfield Border
    stdscr.addstr(
        start_y - 1, start_x, "+" + "--" * BOARD_W + "+", curses.A_BOLD
    )
    for r in range(BOARD_H):
      stdscr.addstr(start_y + r, start_x, "|", curses.A_BOLD)
      stdscr.addstr(
          start_y + r, start_x + 1 + BOARD_W * 2, "|", curses.A_BOLD
      )
      for c in range(BOARD_W):
        cell_val = board[r][c]
        if cell_val:
          stdscr.addstr(
              start_y + r,
              start_x + 1 + c * 2,
              "[]",
              curses.color_pair(cell_val) | curses.A_BOLD,
          )
        else:
          stdscr.addstr(start_y + r, start_x + 1 + c * 2, " .", curses.A_DIM)
    stdscr.addstr(
        start_y + BOARD_H, start_x, "+" + "--" * BOARD_W + "+", curses.A_BOLD
    )

    # Draw Ghost Piece
    if not game_over:
      for r, row in enumerate(curr_shape):
        for c, cell in enumerate(row):
          if cell and ghost_y + r >= 0:
            stdscr.addstr(
                start_y + ghost_y + r,
                start_x + 1 + (px + c) * 2,
                "::",
                curses.A_DIM,
            )

      # Draw Active Piece
      for r, row in enumerate(curr_shape):
        for c, cell in enumerate(row):
          if cell and py + r >= 0:
            stdscr.addstr(
                start_y + py + r,
                start_x + 1 + (px + c) * 2,
                "[]",
                curses.color_pair(curr_col) | curses.A_BOLD,
            )

    # Draw Side Panel (Next Piece, Score, Controls)
    panel_x = start_x + BOARD_W * 2 + 5
    stdscr.addstr(start_y, panel_x, "TETRIS", curses.A_BOLD | curses.A_UNDERLINE)
    stdscr.addstr(start_y + 2, panel_x, f"SCORE: {score:06d}", curses.A_BOLD)
    stdscr.addstr(start_y + 3, panel_x, f"LINES: {lines_cleared:03d}")
    stdscr.addstr(start_y + 4, panel_x, f"LEVEL: {level:02d}")

    stdscr.addstr(start_y + 6, panel_x, "NEXT:", curses.A_BOLD)
    for r, row in enumerate(next_shape):
      for c, cell in enumerate(row):
        if cell:
          stdscr.addstr(
              start_y + 8 + r,
              panel_x + c * 2,
              "[]",
              curses.color_pair(next_col) | curses.A_BOLD,
          )

    stdscr.addstr(start_y + 12, panel_x, "CONTROLS:", curses.A_BOLD)
    stdscr.addstr(start_y + 13, panel_x, "[Left/Right] Move")
    stdscr.addstr(start_y + 14, panel_x, "[Up / X]     Rotate")
    stdscr.addstr(start_y + 15, panel_x, "[Down]       Soft Drop")
    stdscr.addstr(start_y + 16, panel_x, "[Space]      Hard Drop")
    stdscr.addstr(start_y + 17, panel_x, "[Q]          Quit")

    if game_over:
      stdscr.addstr(
          start_y + BOARD_H // 2 - 1,
          start_x + 3,
          "   GAME OVER!   ",
          curses.color_pair(5) | curses.A_REVERSE | curses.A_BOLD,
      )
      stdscr.addstr(
          start_y + BOARD_H // 2,
          start_x + 3,
          " Press [R] Retry",
          curses.color_pair(5) | curses.A_REVERSE | curses.A_BOLD,
      )

    stdscr.refresh()
    time.sleep(0.03)


wrapper(main)