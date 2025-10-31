# Zylox Quest
# By Huzaifa Zubair

import time
import os
import keyboard
import random
import pygame  # for music playback

# colors for menus, purple and reset for end of color
PURPLE = '\033[95m'
RESET = '\033[0m'

# grid size constant
GRID_SIZE = 20
MAX_HEALTH = 100  # max health player can get

# these are symbols we show on the screen for player, goal, bombs etc
playerSymbol = '👽'
goalSymbol = '🚀'
gridSymbol = "🟪"
heartSymbol = "💔"
enemySymbol = "💀"
bombSymbol = "💣"
potionSymbol = "🧪"  # this is health potion icon

# controls how fast player and enemies move, smaller is faster
PLAYER_MOVE_DELAY = 0.15
ENEMY_MOVE_DELAY = 0.5

highscore = 0  # global highscore for rounds survived
best_time = None  # global best time for fastest completion

# Debug visibility flags, default to showing everything
show_goal = True
show_enemies = True

def clear_screen():
    # clear console screen for Windows or Unix
    os.system('cls' if os.name == 'nt' else 'clear')

def print_menu():
    # print the start menu with some color and volume message
    clear_screen()
    print(f"{PURPLE}==== WELCOME TO ZYLOX QUEST ====\n{RESET}")
    print(f"{PURPLE}This game has music! Increase your volume.\n{RESET}")  # Volume reminder
    print(f"{PURPLE}1. Start Game{RESET}")
    print(f"{PURPLE}2. View Highscore{RESET}")
    print(f"{PURPLE}3. Quit\n{RESET}")
    print("Use keys 1-3 to select option.")  # tell user what to do

def print_end_menu(score):
    # menu after game ends, showing round reached
    clear_screen()
    print(f"{PURPLE}==== GAME OVER! You reached Round {score} ====\n{RESET}")
    print(f"{PURPLE}1. Play Again{RESET}")
    print(f"{PURPLE}2. View Highscore{RESET}")
    print(f"{PURPLE}3. Quit\n{RESET}")
    print("Use keys 1-3 to select option.")

def wait_for_menu_selection(options):
    # waits till user presses one of allowed keys
    while True:
        for key in options:
            if keyboard.is_pressed(key):
                time.sleep(0.3)  # small pause to avoid double input
                return key
        time.sleep(0.05)  # tiny delay to prevent CPU hog

def initialize_round(round_num):
    # set up everything for new round
    global playerHealth, player_x, player_y, enemies, bombs, potions, goalPositionX, goalPositionY

    playerHealth = 100  # start full health every round
    # player starts at center of grid, so no unfair corner
    player_x, player_y = GRID_SIZE // 2, GRID_SIZE // 2

    # pick random goal spot, but not where player is
    while True:
        goalPositionX = random.randint(0, GRID_SIZE - 1)
        goalPositionY = random.randint(0, GRID_SIZE - 1)
        if (goalPositionX, goalPositionY) != (player_x, player_y):
            break

    enemies = []
    bombs = []
    potions = []

    # difficulty scaling by round number, more enemies and bombs as you progress
    total_enemies = 5 + (round_num - 1) * 3
    enemies_near_goal = min(3 + round_num, total_enemies)
    total_bombs = 5 + (round_num - 1) * 2
    total_potions = 3 + (round_num - 1) * 2  # potions also increase

    def is_valid(pos):
        # make sure pos isnt taken by player, goal, or other items
        return (pos != (player_x, player_y) and
                pos != (goalPositionX, goalPositionY) and
                pos not in enemies and
                pos not in bombs and
                pos not in potions)

    # place enemies near goal first, so some pressure at the end point
    while len(enemies) < enemies_near_goal:
        x = random.randint(max(0, goalPositionX - 5), min(GRID_SIZE - 1, goalPositionX + 5))
        y = random.randint(max(0, goalPositionY - 5), min(GRID_SIZE - 1, goalPositionY + 5))
        if is_valid((x, y)):
            enemies.append((x, y))

    # place remaining enemies anywhere
    while len(enemies) < total_enemies:
        x = random.randint(0, GRID_SIZE - 1)
        y = random.randint(0, GRID_SIZE - 1)
        if is_valid((x, y)):
            enemies.append((x, y))

    # place bombs near goal area too
    while len(bombs) < total_bombs:
        x = random.randint(max(0, goalPositionX - 5), min(GRID_SIZE - 1, goalPositionX + 5))
        y = random.randint(max(0, goalPositionY - 5), min(GRID_SIZE - 1, goalPositionY + 5))
        if is_valid((x, y)):
            bombs.append((x, y))

    # put some potions randomly for player help
    while len(potions) < total_potions:
        x = random.randint(0, GRID_SIZE - 1)
        y = random.randint(0, GRID_SIZE - 1)
        if is_valid((x, y)):
            potions.append((x, y))

    # return all important game stuff to start the round
    return playerHealth, player_x, player_y, enemies, bombs, potions, goalPositionX, goalPositionY

def move_enemy_towards_player(enemy_x, enemy_y, player_x, player_y, enemies):
    # simple AI to move enemy closer to player, tries to herd or trap
    dx = player_x - enemy_x
    dy = player_y - enemy_y

    move_x = 0
    move_y = 0

    if abs(dx) > abs(dy):
        move_x = 1 if dx > 0 else -1
        # avoid moving onto player directly horizontally, try vertical instead
        if (enemy_x + move_x, enemy_y) == (player_x, player_y):
            move_y = 1 if dy > 0 else -1
            move_x = 0
    else:
        move_y = 1 if dy > 0 else -1
        # avoid moving directly vertically onto player, try horizontal
        if (enemy_x, enemy_y + move_y) == (player_x, player_y):
            move_x = 1 if dx > 0 else -1
            move_y = 0

    new_x = enemy_x + move_x
    new_y = enemy_y + move_y

    # check new pos is valid and not occupied by enemy already or out of bounds
    if (0 <= new_x < GRID_SIZE and 0 <= new_y < GRID_SIZE and
        (new_x, new_y) != (player_x, player_y) and
        (new_x, new_y) != (GRID_SIZE - 1, GRID_SIZE - 1) and
        (new_x, new_y) not in enemies):
        return (new_x, new_y)
    else:
        # can't move, so stay put
        return (enemy_x, enemy_y)

def move_enemies(enemies, player_x, player_y):
    # only some enemies actively chase, increasing with progress
    active_enemies = enemies[:min(2 + player_x // 7, len(enemies))]

    for i in range(len(active_enemies)):
        enemies[i] = move_enemy_towards_player(*enemies[i], player_x, player_y, enemies)

def move_bombs(bombs, player_x, player_y, enemies):
    # bombs slowly inch towards player but no diagonals, just horizontal or vertical
    new_bombs = []
    for bomb_x, bomb_y in bombs:
        dx = player_x - bomb_x
        dy = player_y - bomb_y

        move_x = 0
        move_y = 0

        if abs(dx) > abs(dy):
            move_x = 1 if dx > 0 else -1
        elif dy != 0:
            move_y = 1 if dy > 0 else -1

        new_x = bomb_x + move_x
        new_y = bomb_y + move_y

        # make sure bombs dont collide with player, enemies, goal or other bombs
        if (0 <= new_x < GRID_SIZE and 0 <= new_y < GRID_SIZE and
            (new_x, new_y) != (player_x, player_y) and
            (new_x, new_y) not in bombs and
            (new_x, new_y) not in enemies and
            (new_x, new_y) != (GRID_SIZE - 1, GRID_SIZE - 1)):
            new_bombs.append((new_x, new_y))
        else:
            new_bombs.append((bomb_x, bomb_y))
    return new_bombs

def print_grid(player_x, player_y, enemies, bombs, potions, goalPositionX, goalPositionY, playerHealth):
    # here we add debug toggles for showing goal and enemies
    global show_goal, show_enemies

    for y in range(GRID_SIZE):
        for x in range(GRID_SIZE):
            pos = (x, y)
            if pos == (player_x, player_y):
                print(playerSymbol, end=" ")
            elif show_goal and pos == (goalPositionX, goalPositionY):
                print(goalSymbol, end=" ")
            elif show_enemies and pos in enemies:
                print(enemySymbol, end=" ")
            elif pos in bombs:
                print(bombSymbol, end=" ")
            elif pos in potions:
                print(potionSymbol, end=" ")
            else:
                print(gridSymbol, end=" ")
        print()
    hearts_to_show = playerHealth // 10
    health_display = heartSymbol * hearts_to_show
    print(f"\nHealth: {playerHealth} {health_display}")

def check_collision_with_bombs(player_x, player_y, bombs, playerHealth):
    # if player steps on bomb, lose health and remove bomb
    if (player_x, player_y) in bombs:
        playerHealth -= 15
        print("\n💣 Boom! You collided with a bomb and lost 15 health!")
        bombs = [bomb for bomb in bombs if bomb != (player_x, player_y)]
        time.sleep(1)
    return bombs, playerHealth

def check_collision_with_potions(player_x, player_y, potions, playerHealth):
    # if player picks potion, gain health up to max and remove potion
    if (player_x, player_y) in potions:
        playerHealth += 15
        if playerHealth > MAX_HEALTH:
            playerHealth = MAX_HEALTH
        print("\n🧪 You drank a health potion and gained 15 health!")
        potions = [p for p in potions if p != (player_x, player_y)]
        time.sleep(1)
    return potions, playerHealth

def check_collision_with_enemies(player_x, player_y, enemies, playerHealth, collision_detected):
    # if collide enemy, lose health, enemy disappears, but only once per collision
    if (player_x, player_y) in enemies and not collision_detected:
        playerHealth -= 15
        print("\n⚠️ ZAPP! You bumped into an enemy! Lost 15 health!")
        enemies = [enemy for enemy in enemies if enemy != (player_x, player_y)]
        time.sleep(1)
        collision_detected = True
    else:
        collision_detected = False
    return enemies, playerHealth, collision_detected

def pre_game_message():
    # show starting message with lag warning before first move
    clear_screen()
    print(f"{PURPLE}Welcome to Zylox Quest!{RESET}")
    print("Please press direction keys slowly (with a 2 second pause between moves) to avoid lag.\n")
    print("Press F1 anytime during game to toggle goal/enemy visibility (debug mode).\n")
    print("Press any direction key (W, A, S, D) to start...")
    while True:
        if any(keyboard.is_pressed(k) for k in ['w', 'a', 's', 'd']):
            time.sleep(0.3)
            break
        time.sleep(0.05)

def game_loop():
    global highscore, show_goal, show_enemies, best_time

    round_num = 1

    # initialize pygame mixer and start music
    pygame.mixer.init()
    pygame.mixer.music.load('Tetris Soundtrack.mp3')  # music file name
    pygame.mixer.music.play(-1)  # Loop music forever

    pre_game_message()

    while True:
        playerHealth, player_x, player_y, enemies, bombs, potions, goalPositionX, goalPositionY = initialize_round(round_num)
        collision_detected = False
        last_enemy_move_time = 0

        start_time = time.time()  # Start stopwatch timer here

        clear_screen()
        print(f"--- Round {round_num} ---")
        print_grid(player_x, player_y, enemies, bombs, potions, goalPositionX, goalPositionY, playerHealth)
        time.sleep(1)

        debug_message_timer = 0
        debug_message = ""

        while True:
            player_moved = False

            # Debug toggle key: press F1 to toggle visibility of goal/enemies
            if keyboard.is_pressed('f1'):
                show_goal = not show_goal
                show_enemies = not show_enemies
                debug_message = f"Debug Mode: Show Goal = {show_goal}, Show Enemies = {show_enemies}"
                debug_message_timer = time.time()
                time.sleep(0.3)  # debounce so it doesn't flip multiple times fast

            # handle player movement keys
            if keyboard.is_pressed('w') and player_y > 0:
                player_y -= 1
                player_moved = True
                clear_screen()
                print_grid(player_x, player_y, enemies, bombs, potions, goalPositionX, goalPositionY, playerHealth)
                time.sleep(PLAYER_MOVE_DELAY)
            elif keyboard.is_pressed('s') and player_y < GRID_SIZE - 1:
                player_y += 1
                player_moved = True
                clear_screen()
                print_grid(player_x, player_y, enemies, bombs, potions, goalPositionX, goalPositionY, playerHealth)
                time.sleep(PLAYER_MOVE_DELAY)
            elif keyboard.is_pressed('a') and player_x > 0:
                player_x -= 1
                player_moved = True
                clear_screen()
                print_grid(player_x, player_y, enemies, bombs, potions, goalPositionX, goalPositionY, playerHealth)
                time.sleep(PLAYER_MOVE_DELAY)
            elif keyboard.is_pressed('d') and player_x < GRID_SIZE - 1:
                player_x += 1
                player_moved = True
                clear_screen()
                print_grid(player_x, player_y, enemies, bombs, potions, goalPositionX, goalPositionY, playerHealth)
                time.sleep(PLAYER_MOVE_DELAY)

            if player_moved:
                bombs = move_bombs(bombs, player_x, player_y, enemies)

            current_time = time.time()
            if current_time - last_enemy_move_time > ENEMY_MOVE_DELAY:
                move_enemies(enemies, player_x, player_y)
                last_enemy_move_time = current_time

            bombs, playerHealth = check_collision_with_bombs(player_x, player_y, bombs, playerHealth)
            potions, playerHealth = check_collision_with_potions(player_x, player_y, potions, playerHealth)
            enemies, playerHealth, collision_detected = check_collision_with_enemies(player_x, player_y, enemies, playerHealth, collision_detected)

            # redraw grid if no move to show enemy/bomb movement
            if not player_moved:
                clear_screen()
                print_grid(player_x, player_y, enemies, bombs, potions, goalPositionX, goalPositionY, playerHealth)

            # show debug toggle message for 2 seconds after toggle
            if debug_message and time.time() - debug_message_timer < 2:
                print(f"\n{PURPLE}{debug_message}{RESET}")

            # check if player reached goal
            if (player_x, player_y) == (goalPositionX, goalPositionY):
                elapsed = time.time() - start_time
                print(f"\n🎉 You reached the goal for Round {round_num}! Time taken: {elapsed:.2f} seconds 🎉")
                time.sleep(2)
                # Update highscore and best time if better
                if round_num > highscore or (round_num == highscore and (best_time is None or elapsed < best_time)):
                    highscore = round_num
                    best_time = elapsed
                round_num += 1
                break

            if playerHealth <= 0:
                print("\nGame Over! You ran out of health.")
                time.sleep(2)
                break

            time.sleep(0.05)

        # end of round/game menu
        while True:
            print_end_menu(round_num - 1)
            choice = wait_for_menu_selection(['1', '2', '3'])
            if choice == '1':
                pre_game_message()
                break
            elif choice == '2':
                clear_screen()
                print(f"{PURPLE}==== HIGH SCORE ====")
                print(f"Highest Round Survived: {highscore}")
                if best_time is not None:
                    print(f"Fastest Completion Time: {best_time:.2f} seconds")
                print("\nPress any key to go back." + RESET)
                keyboard.read_event()
            elif choice == '3':
                pygame.mixer.music.stop()  # stop music on quit
                print("\nThanks for playing! This game was made by Huzaifa Zubair. Goodbye!")
                exit()

def main():
    pygame.mixer.init()  # Initialize mixer once here too, just to be safe
    pygame.mixer.music.load('Tetris Soundtrack.mp3')  # Load music file here for menu too
    pygame.mixer.music.play(-1)  # Loop music

    while True:
        print_menu()
        choice = wait_for_menu_selection(['1', '2', '3'])
        if choice == '1':
            game_loop()
        elif choice == '2':
            clear_screen()
            print(f"{PURPLE}==== HIGH SCORE ====")
            print(f"Highest Round Survived: {highscore}")
            if best_time is not None:
                print(f"Fastest Completion Time: {best_time:.2f} seconds")
            print("\nPress any key to go back." + RESET)
            keyboard.read_event()
        elif choice == '3':
            pygame.mixer.music.stop()
            print("\nThanks for playing! This game was made by Huzaifa Zubair. Goodbye!")
            break

if __name__ == "__main__":
    main()



