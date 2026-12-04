import curses
from curses import wrapper
import random
import time

SHIP_ART = [
    "  ^  ",
    " /|\\ ",
    "<=#=>",
]

ALIEN_FRAMES = [
    [" /M\\ ", " \\v/ "],
    [" \\M/ ", " /v\\ "],
]


def draw_sprite(stdscr, y, x, lines, color=0):
  max_y, max_x = stdscr.getmaxyx()
  for i, line in enumerate(lines):
    row = int(y) + i
    if 1 <= row < max_y - 1:
      for j, ch in enumerate(line):
        col = int(x) + j
        if 1 <= col < max_x - 2 and ch != " ":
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
  curses.init_pair(1, curses.COLOR_CYAN, -1)  # Player ship & lasers
  curses.init_pair(2, curses.COLOR_MAGENTA, -1)  # Aliens
  curses.init_pair(3, curses.COLOR_YELLOW, -1)  # Power-ups & explosions
  curses.init_pair(4, curses.COLOR_RED, -1)  # Enemy fire & low health

  CYAN = curses.color_pair(1) | curses.A_BOLD
  MAGENTA = curses.color_pair(2) | curses.A_BOLD
  YELLOW = curses.color_pair(3) | curses.A_BOLD
  RED = curses.color_pair(4) | curses.A_BOLD

  max_y, max_x = stdscr.getmaxyx()

  # Player state
  px = float(max_x // 2 - 2)
  py = float(max_y - 5)
  hp = 3
  score = 0
  wave = 1
  power_timer = 0
  shoot_cooldown = 0
  game_over = False
  step = 0

  # Background scrolling stars
  stars = [
      [random.randint(1, max_y - 2), random.randint(1, max_x - 2)]
      for _ in range(35)
  ]

  lasers = []
  enemy_lasers = []
  aliens = []
  powerups = []
  explosions = []

  def spawn_wave(wave_num):
    new_aliens = []
    cols = min(8, (max_x - 16) // 8)
    rows = min(4, 2 + (wave_num // 2))
    start_x = (max_x - (cols * 8)) // 2
    for r in range(rows):
      for c in range(cols):
        new_aliens.append({
            "x": float(start_x + c * 8),
            "y": float(3 + r * 3),
            "hp": 1 + (wave_num // 3),
        })
    return new_aliens

  aliens = spawn_wave(wave)
  fleet_dir = 1.0

  while True:
    key = stdscr.getch()
    if key == ord("q"):
      break

    if game_over:
      if key == ord("r"):
        return main(stdscr)
    else:
      # 1. Player Movement (Full 4-way movement in bottom half)
      if key == curses.KEY_LEFT:
        px = max(2.0, px - 3.0)
      elif key == curses.KEY_RIGHT:
        px = min(float(max_x - 7), px + 3.0)
      elif key == curses.KEY_UP:
        py = max(float(max_y // 2), py - 1.5)
      elif key == curses.KEY_DOWN:
        py = min(float(max_y - 4), py + 1.5)
      elif key == ord(" ") and shoot_cooldown <= 0:
        if power_timer > 0:
          # Triple spread shot!
          lasers.append([py - 1, px + 2, 0.0])
          lasers.append([py, px, -0.35])
          lasers.append([py, px + 4, 0.35])
          shoot_cooldown = 3
        else:
          lasers.append([py - 1, px + 2, 0.0])
          shoot_cooldown = 4

      if shoot_cooldown > 0:
        shoot_cooldown -= 1
      if power_timer > 0:
        power_timer -= 1

      # 2. Scroll Starfield
      for s in stars:
        s[0] += 1
        if s[0] >= max_y - 1:
          s[0] = 1
          s[1] = random.randint(1, max_x - 2)

      # 3. Update Player Lasers
      for l in lasers[:]:
        l[0] -= 1.2
        l[1] += l[2]
        if l[0] < 1 or l[1] < 1 or l[1] >= max_x - 2:
          lasers.remove(l)

      # 4. Update Enemy Lasers
      for el in enemy_lasers[:]:
        el[0] += 0.8
        if el[0] >= max_y - 1:
          enemy_lasers.remove(el)
        elif abs(el[0] - (py + 1)) <= 1.2 and abs(el[1] - (px + 2)) <= 2.2:
          enemy_lasers.remove(el)
          hp -= 1
          explosions.append([py, px, 4])
          if hp <= 0:
            game_over = True

      # 5. Move Alien Fleet
      hit_edge = False
      speed = (0.35 + wave * 0.08) * fleet_dir
      for a in aliens:
        a["x"] += speed
        if a["x"] <= 2 or a["x"] >= max_x - 8:
          hit_edge = True

      if hit_edge:
        fleet_dir *= -1
        for a in aliens:
          a["y"] += 1.0
          if a["y"] >= py - 1:
            game_over = True

      # Random alien firing
      if aliens and random.random() < min(0.25, 0.05 + wave * 0.02):
        shooter = random.choice(aliens)
        enemy_lasers.append([shooter["y"] + 2, shooter["x"] + 2])

      # 6. Laser vs Alien Collisions
      for l in lasers[:]:
        for a in aliens[:]:
          if abs(l[0] - (a["y"] + 0.5)) <= 1.2 and abs(l[1] - (a["x"] + 2)) <= 2.5:
            if l in lasers:
              lasers.remove(l)
            a["hp"] -= 1
            if a["hp"] <= 0:
              aliens.remove(a)
              score += 100
              explosions.append([a["y"], a["x"], 4])
              # 15% chance to drop a [P] rapid-spread power-up
              if random.random() < 0.15:
                powerups.append([a["y"], a["x"] + 1])
            break

      # 7. Update Power-ups
      for p in powerups[:]:
        p[0] += 0.45
        if p[0] >= max_y - 1:
          powerups.remove(p)
        elif abs(p[0] - (py + 1)) <= 1.5 and abs(p[1] - (px + 2)) <= 2.5:
          powerups.remove(p)
          power_timer = 160  # 8 seconds of triple lasers
          score += 250

      # Next Wave
      if not aliens:
        wave += 1
        aliens = spawn_wave(wave)

    step += 1
    stdscr.clear()

    # Draw Stars
    for s in stars:
      try:
        stdscr.addch(s[0], s[1], ".", curses.A_DIM)
      except curses.error:
        pass

    # HUD
    hearts = "<3 " * hp
    pwr = f" | TRIPLE-SHOT: {power_timer // 20}s" if power_timer > 0 else ""
    hud = (
        f" NEON STARFIGHTER | SCORE: {score:05d} | WAVE: {wave} |"
        f" HP: {hearts}{pwr} | [Arrows] Fly [Space] Shoot [Q] Quit"
    )
    stdscr.addstr(0, 1, hud[: max_x - 2], curses.A_BOLD)

    # Draw Power-ups
    for p in powerups:
      draw_sprite(stdscr, p[0], p[1], ["[P]"], YELLOW)

    # Draw Player Lasers
    for l in lasers:
      draw_sprite(stdscr, l[0], l[1], ["|"], CYAN)

    # Draw Enemy Lasers
    for el in enemy_lasers:
      draw_sprite(stdscr, el[0], el[1], ["*"], RED)

    # Draw Aliens
    alien_pose = ALIEN_FRAMES[(step // 5) % 2]
    for a in aliens:
      draw_sprite(stdscr, a["y"], a["x"], alien_pose, MAGENTA)

    # Draw Explosions
    for ex in explosions[:]:
      draw_sprite(stdscr, ex[0], ex[1], [" \\*/ ", " /*\\ "], YELLOW)
      ex[2] -= 1
      if ex[2] <= 0:
        explosions.remove(ex)

    # Draw Player Ship
    if not game_over:
      draw_sprite(stdscr, py, px, SHIP_ART, CYAN)
    else:
      stdscr.addstr(
          max_y // 2,
          max_x // 2 - 15,
          f" SHIP DESTROYED! SCORE: {score} [R] Retry ",
          RED | curses.A_REVERSE,
      )

    stdscr.refresh()
    time.sleep(0.05)


wrapper(main)