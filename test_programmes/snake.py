import curses
from curses import wrapper
import time

FRAMES = {
    "idle": ["  O  ", " /|\\ ", "  |  ", " / \\ "],
    "run_1": ["  O  ", " /|\\ ", "  |  ", " / > "],
    "run_2": ["  O  ", " /|\\ ", "  |  ", " < \\ "],
    "jump": [" \\O/ ", "  |  ", "  |  ", " / \\ "],
    "dance_1": [" \\O  ", "  |\\ ", "  |  ", " / > "],
    "dance_2": ["  O/ ", " /|  ", "  |  ", " < \\ "],
}


def draw_sprite(stdscr, y, x, lines, color=0):
  max_y, max_x = stdscr.getmaxyx()
  for i, line in enumerate(lines):
    row = int(y) + i
    if 0 <= row < max_y:
      for j, ch in enumerate(line):
        col = int(x) + j
        if 0 <= col < max_x - 1 and ch != " ":
          try:
            stdscr.addch(row, col, ch, color)
          except curses.error:
            pass


def main(stdscr):
  curses.curs_set(0)
  stdscr.nodelay(True)
  stdscr.keypad(True)

  curses.start_color()
  curses.use_default_colors()
  curses.init_pair(1, curses.COLOR_YELLOW, -1)
  curses.init_pair(2, curses.COLOR_GREEN, -1)
  curses.init_pair(3, curses.COLOR_RED, -1)
  curses.init_pair(4, curses.COLOR_CYAN, -1)

  YELLOW = curses.color_pair(1) | curses.A_BOLD
  GREEN = curses.color_pair(2) | curses.A_BOLD
  RED = curses.color_pair(3) | curses.A_BOLD
  CYAN = curses.color_pair(4) | curses.A_BOLD

  max_y, max_x = stdscr.getmaxyx()
  ground_y = max_y - 4

  # Player state
  px, py = 6.0, float(ground_y - 4)
  vel_y = 0.0
  is_jumping = False
  is_dancing = False
  won_level = False
  game_over = False
  score = 0
  coins = 0
  step = 0

  # --- EXTENDED WORLD (340 columns long) ---
  flag_x = 340

  # [?] Blocks spread across 4 distinct zones
  blocks = [
      # Zone 1: Classic starter row
      {"x": 22, "y": ground_y - 10, "hit": False},
      {"x": 26, "y": ground_y - 10, "hit": False},
      {"x": 30, "y": ground_y - 10, "hit": False},
      {"x": 26, "y": ground_y - 16, "hit": False},  # High bonus block
      # Zone 2: Mid-level clusters
      {"x": 85, "y": ground_y - 11, "hit": False},
      {"x": 89, "y": ground_y - 11, "hit": False},
      {"x": 128, "y": ground_y - 12, "hit": False},
      {"x": 132, "y": ground_y - 12, "hit": False},
      {"x": 136, "y": ground_y - 12, "hit": False},
      # Zone 3: High-altitude blocks
      {"x": 195, "y": ground_y - 11, "hit": False},
      {"x": 203, "y": ground_y - 15, "hit": False},
      {"x": 211, "y": ground_y - 11, "hit": False},
      # Zone 4: Final stretch
      {"x": 275, "y": ground_y - 11, "hit": False},
      {"x": 279, "y": ground_y - 11, "hit": False},
      {"x": 310, "y": ground_y - 13, "hit": False},
  ]

  # Floating coin arcs & trails
  floating_coins = [
      # Arc over first pipe
      {"x": 45, "y": ground_y - 8, "taken": False},
      {"x": 48, "y": ground_y - 10, "taken": False},
      {"x": 51, "y": ground_y - 8, "taken": False},
      # Trail above stair pipes
      {"x": 108, "y": ground_y - 9, "taken": False},
      {"x": 116, "y": ground_y - 11, "taken": False},
      {"x": 124, "y": ground_y - 13, "taken": False},
      # High sky bonus coins
      {"x": 165, "y": ground_y - 14, "taken": False},
      {"x": 169, "y": ground_y - 14, "taken": False},
      {"x": 173, "y": ground_y - 14, "taken": False},
      # Late-level coin wave
      {"x": 245, "y": ground_y - 9, "taken": False},
      {"x": 249, "y": ground_y - 11, "taken": False},
      {"x": 253, "y": ground_y - 11, "taken": False},
      {"x": 257, "y": ground_y - 9, "taken": False},
      # Victory sprint coins
      {"x": 295, "y": ground_y - 8, "taken": False},
      {"x": 299, "y": ground_y - 8, "taken": False},
      {"x": 303, "y": ground_y - 8, "taken": False},
  ]

  # Walk-through / jump-on pipes (including stair-step sections)
  pipes = [
      {"x": 46, "h": 4},
      {"x": 68, "h": 6},
      # Ascending pipe staircase
      {"x": 106, "h": 3},
      {"x": 114, "h": 5},
      {"x": 122, "h": 7},
      # Mid-stage pipes
      {"x": 158, "h": 5},
      {"x": 182, "h": 7},
      # Twin tall pipes
      {"x": 228, "h": 6},
      {"x": 262, "h": 6},
      # Final pipe before flag
      {"x": 322, "h": 5},
  ]

  # Enemies with individual patrol zones so they stay spaced out
  enemies = [
      {"x": 38.0, "min_x": 25, "max_x": 60, "dir": -1, "alive": True},
      {"x": 80.0, "min_x": 65, "max_x": 102, "dir": -1, "alive": True},
      {"x": 145.0, "min_x": 125, "max_x": 175, "dir": -1, "alive": True},
      {"x": 195.0, "min_x": 175, "max_x": 220, "dir": 1, "alive": True},
      {"x": 245.0, "min_x": 225, "max_x": 270, "dir": -1, "alive": True},
      {"x": 290.0, "min_x": 265, "max_x": 318, "dir": -1, "alive": True},
      {"x": 310.0, "min_x": 280, "max_x": 332, "dir": 1, "alive": True},
  ]

  while True:
    key = stdscr.getch()
    if key == ord("q"):
      break

    if game_over or won_level:
      if key == ord("r"):
        return main(stdscr)
    else:
      if key == curses.KEY_LEFT:
        px = max(1.0, px - 2.0)
        is_dancing = False
      elif key == curses.KEY_RIGHT:
        px = min(float(flag_x + 2), px + 2.0)
        is_dancing = False
      elif key == ord(" ") and not is_jumping:
        is_jumping = True
        is_dancing = False
        vel_y = -2.8
      elif key == ord("d"):
        is_dancing = not is_dancing

      # Gravity & Vertical Movement
      py += vel_y
      vel_y += 0.28

      if py < 1.0:
        py = 1.0
        vel_y = 0.2

      # Hit [?] blocks from below
      for b in blocks:
        if (px + 4 > b["x"] and px < b["x"] + 3) and (
            b["y"] <= py <= b["y"] + 2 and vel_y < 0
        ):
          vel_y = 0.5
          if not b["hit"]:
            b["hit"] = True
            coins += 1
            score += 200

      # Land on top of pipes
      on_platform = False
      for pipe in pipes:
        pipe_top = ground_y - pipe["h"]
        if (px + 4 > pipe["x"] and px < pipe["x"] + 5) and (
            pipe_top - 4 <= py <= pipe_top - 2 and vel_y >= 0
        ):
          py = float(pipe_top - 4)
          vel_y = 0.0
          is_jumping = False
          on_platform = True

      # Land on ground
      if not on_platform and py >= ground_y - 4:
        py = float(ground_y - 4)
        vel_y = 0.0
        is_jumping = False

      # Collect floating coins
      for c in floating_coins:
        if (
            not c["taken"]
            and abs((px + 2) - c["x"]) <= 2
            and abs((py + 2) - c["y"]) <= 2
        ):
          c["taken"] = True
          coins += 1
          score += 100

      # Enemy movement & stomping
      for e in enemies:
        if not e["alive"]:
          continue
        e["x"] += e["dir"] * 0.45
        if e["x"] <= e["min_x"] or e["x"] >= e["max_x"]:
          e["dir"] *= -1

        if abs((px + 2) - (e["x"] + 1)) <= 2 and abs((py + 3) - ground_y) <= 2:
          if vel_y > 0 and py + 4 <= ground_y:
            e["alive"] = False
            vel_y = -1.8
            score += 300
          else:
            game_over = True

      # Flagpole Victory
      if px + 3 >= flag_x:
        won_level = True
        py = float(ground_y - 4)
        score += 1000

    cam_x = max(0, int(px) - max_x // 3)
    step += 1

    if won_level or is_dancing:
      frame = (
          FRAMES["dance_1"] if (step // 4) % 2 == 0 else FRAMES["dance_2"]
      )
    elif is_jumping:
      frame = FRAMES["jump"]
    elif not game_over and key in (curses.KEY_LEFT, curses.KEY_RIGHT):
      frame = FRAMES["run_1"] if (step // 2) % 2 == 0 else FRAMES["run_2"]
    else:
      frame = FRAMES["idle"]

    stdscr.clear()

    # Added progress percentage to the HUD
    progress = min(100, int((px / flag_x) * 100))
    hud = (
        f" MARIO STICKMAN | SCORE: {score:05d} | COINS: {coins:02d} |"
        f" DIST: {progress}% | [Arrows] Run [Space] Jump [D] Dance [Q] Quit"
    )
    stdscr.addstr(0, 1, hud[: max_x - 2], curses.A_BOLD)

    stdscr.addstr(ground_y, 0, "#" * (max_x - 1), GREEN)
    stdscr.addstr(ground_y + 1, 0, "=" * (max_x - 1), GREEN)

    for b in blocks:
      label = "[ ]" if b["hit"] else "[?]"
      color = curses.A_DIM if b["hit"] else YELLOW
      draw_sprite(stdscr, b["y"], b["x"] - cam_x, [label], color)

    for c in floating_coins:
      if not c["taken"]:
        draw_sprite(stdscr, c["y"], c["x"] - cam_x, ["(O)"], YELLOW)

    for pipe in pipes:
      pipe_art = ["[===]"] + [" | | " for _ in range(pipe["h"] - 1)]
      draw_sprite(stdscr, ground_y - pipe["h"], pipe["x"] - cam_x, pipe_art, GREEN)

    for e in enemies:
      if e["alive"]:
        walk = ["(o_o)", " / \\ "] if (step // 4) % 2 == 0 else ["(o_o)", " \\ / "]
        draw_sprite(stdscr, ground_y - 2, e["x"] - cam_x, walk, RED)

    flag_art = ["|>>>", "|   ", "|   ", "|   ", "|   ", "|   ", "|   ", "### "]
    draw_sprite(stdscr, ground_y - 8, flag_x - cam_x, flag_art, RED)

    draw_sprite(stdscr, py, px - cam_x, frame, CYAN)

    if game_over:
      stdscr.addstr(
          max_y // 2,
          max_x // 2 - 14,
          " GAME OVER! Press [R] to Retry ",
          RED | curses.A_REVERSE,
      )
    elif won_level:
      stdscr.addstr(
          max_y // 2,
          max_x // 2 - 18,
          " COURSE CLEAR! VICTORY DANCE! [R] Replay ",
          YELLOW | curses.A_REVERSE,
      )

    stdscr.refresh()
    time.sleep(0.05)


wrapper(main)