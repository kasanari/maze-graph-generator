# import the pygame module, so you can use it
import pygame
import random
import numpy as np
import pygame_gui
import pygame.font
from pygame_gui.elements import (
    UIHorizontalSlider,
    UIDropDownMenu,
    UILabel,
    UIPanel,
    UISelectionList,
)
from constants import *
from utils import render_for_saving, render_to_string
from itertools import product
from typing import Dict, List, Set, Tuple
import json
# define a main function


def count_tiles(game_board, tile):
    count = 0
    for x in range(game_board.shape[0]):
        for y in range(game_board.shape[1]):
            if game_board[x][y] == tile:
                count += 1
    return count

def count_keys(game_board):
    return count_tiles(game_board, KEY)

def count_doors(game_board):
    return count_tiles(game_board, DOOR)

def get_all_doors(game_board):
    return get_all_X(game_board, DOOR)

def get_all_keys(game_board):
    return get_all_X(game_board, KEY)

def get_all_X(game_board, tile):
    tiles = []
    for row, col in product(range(game_board.shape[0]), range(game_board.shape[1])):
        if game_board[row][col] == tile:
            tiles.append((row, col))
    return tiles

def key_door_connected(key, door, key_door_mapping):
    return (key, door) in key_door_mapping

def get_all_keys_from_mapping(key_door_mappings):
    return {key: i for i, (key, _) in enumerate(key_door_mappings)}

def get_all_doors_from_mapping(key_door_mappings):
    return {door: i for i, (_, door) in enumerate(key_door_mappings)}

def get_all_door_for_key(key, key_door_mappings):
    return [door for (_key, door) in key_door_mappings if _key == key]

def get_all_keys_for_door(door, key_door_mappings):
    return [key for (key, _door) in key_door_mappings if _door == door]

def remove_key(key, key_door_mappings):
    return {(_key, door) for (_key, door) in key_door_mappings if _key != key}

def remove_door(door, key_door_mappings):
    return {(key, _door) for (key, _door) in key_door_mappings if _door != door}

def main():

    # initialize the pygame module
    pygame.init()

    # load and set the logo

    logo = pygame.image.load("kth32x32.png")
    pygame.display.set_icon(logo)
    pygame.display.set_caption("minimal program")

    tilesize = 32

    game_size = 5

    window_height = 600
    window_width = 800

    max_size = 10

    clock = pygame.time.Clock()

    game_board = np.ones((game_size, game_size), dtype=int) * WALL
    ttc_params = np.random.randint(0, game_size, game_size)

    # create a surface on screen that has the size of 240 x 180
    screen = pygame.display.set_mode((window_width, window_height))

    manager = pygame_gui.UIManager((window_width, window_height))

    ui_x = tilesize * (max_size + 2)


    ui_rect = pygame.Rect(ui_x, 0, window_width - ui_x, window_height)
    ui_panel = UIPanel(relative_rect=ui_rect, manager=manager, starting_layer_height=0)

    save_rect = pygame.Rect((0, 0), (3 * tilesize, tilesize))
    save_rect.bottomright = (-tilesize, -tilesize)
    save_button = pygame_gui.elements.UIButton(
        relative_rect=save_rect,
        text="Save",
        manager=manager,
        container=ui_panel,
        anchors={
            "left": "right",
            "right": "right",
            "top": "bottom",
            "bottom": "bottom",
        },
    )

    size_label = UILabel(
        relative_rect=pygame.Rect(
            (0, tilesize * (max_size + 2)), (tilesize * 2, tilesize)
        ),
        text=f"{game_size}x{game_size}",
        manager=manager,
        container=ui_panel,
    )
    size_slider = UIHorizontalSlider(
        relative_rect=pygame.Rect(
            (0, tilesize * (max_size + 3)), (max_size * tilesize, tilesize)
        ),
        start_value=game_size,
        value_range=(2, 10),
        manager=manager,
        click_increment=1,
        container=ui_panel,
    )

    tile_selector = UIDropDownMenu(
        object_strings.values(),
        starting_option="floor",
        relative_rect=pygame.Rect(
            (0, tilesize * (max_size - len(object_strings))),
            (3 * tilesize, tilesize),
        ),
        manager=manager,
        container=ui_panel,
    )

    background = pygame.Surface((window_width, window_height))
    background.fill(pygame.Color("#808080"))

    # define a variable to control the main loop
    running = True

    selected_tile = FLOOR

    font = pygame.font.SysFont("monospace", tilesize // 2)
    smallfont = pygame.font.SysFont("monospace", tilesize // 4)

    keys = []
    doors = []
    key_door_mapping: Set[Tuple[Tuple[int, int], Tuple[int, int]]] = set()
    door_logic = {}
    #door2key: Dict[Tuple[int, int], List[Tuple[int, int]]] = {}

    # main loop
    while running:
        screen.blit(background, (0, 0))

        for x in range(1, game_size + 1):
            number = font.render(str(x - 1), True, pygame.Color("black"))
            screen.blit(number, (x * tilesize, 0))

        for y in range(1, game_size + 1):
            number = font.render(str(y - 1), True, pygame.Color("black"))
            screen.blit(number, (0, y * tilesize))

        time_delta = clock.tick(60) / 1000.0

        game_surface = pygame.Surface((game_size*tilesize, game_size*tilesize))

        for row in range(game_size):
            for column in range(game_size):
                tile_type = game_board[row][column]
                color = color_mappings[tile_type]
                pygame.draw.rect(
                    game_surface,
                    color,
                    (
                        column * tilesize,
                        row * tilesize,
                        tilesize,
                        tilesize,
                    ),
                )

        game_rect = screen.blit(game_surface, (tilesize, tilesize))

        key_door_surface = pygame.Surface(((len(keys) + 2) * (tilesize), (len(doors) + 1) * (tilesize)))
        key_door_surface.fill(pygame.Color("#808088"))

        key_door_matrix = pygame.Surface((len(keys) * tilesize, len(doors) * tilesize))

        for i, key in enumerate(keys):
            keyname = smallfont.render(str(key), True, pygame.Color("white"))
            key_door_surface.blit(keyname, (tilesize * (i+2), tilesize//2))

        for i, door in enumerate(doors):
            keyname = smallfont.render(str(door), True, pygame.Color("white"))
            key_door_surface.blit(keyname, (tilesize, (tilesize * (i+1)) + tilesize//4))

        for i, (door, is_and) in enumerate(door_logic.items()):
            if is_and:
                keyname = smallfont.render("AND", True, pygame.Color("white"))
            else:
                keyname = smallfont.render("OR", True, pygame.Color("white"))
            key_door_surface.blit(keyname, (tilesize//2, tilesize * (i+1) + tilesize//4))

        for (row, door), (col, key) in product(enumerate(doors), enumerate(keys)):
            if key_door_connected(key, door, key_door_mapping):
                    pygame.draw.rect(
                        key_door_matrix,
                        pygame.Color("green"),
                        (
                            col * tilesize,
                            row * tilesize,
                            tilesize,
                            tilesize,
                        ),
                    )
            else:
                pygame.draw.rect(
                    key_door_matrix,
                    pygame.Color("red"),
                    (
                        col * tilesize,
                        row * tilesize,
                        tilesize,
                        tilesize,
                    ),
                )

        key_door_matrix_rect = key_door_surface.blit(key_door_matrix, (tilesize*2, tilesize))
        key_door_rect = screen.blit(key_door_surface, (0, (max_size+1)*tilesize))

        # event handling, gets all event from the event queue
        for event in pygame.event.get():
            # only do something if the event is of type QUIT
            if event.type == pygame.QUIT:
                # change the value to False, to exit the main loop
                running = False
            if event.type == pygame.MOUSEBUTTONDOWN:

                click_position = pygame.Rect(event.pos, (1, 1))

                if game_rect.contains(click_position):
                    relative_pos = click_position.move(-game_rect.x, -game_rect.y)
                    column = relative_pos.x // tilesize
                    row = relative_pos.y // tilesize
                    print(f"Clicked tile {(row, column)}")
                    tile_type = game_board[row][column]
                    if event.button == 1:
                        game_board[row][column] = selected_tile
                    if event.button == 3:
                        game_board[row][column] = 0

                    new_keys = get_all_keys(game_board)
                    new_doors = get_all_doors(game_board)

                    difference = set(keys) - set(new_keys)

                    for key in difference:
                        key_door_mapping = remove_key(key, key_door_mapping)

                    difference = set(doors) - set(new_doors)

                    for door in difference:
                        key_door_mapping = remove_door(door, key_door_mapping)
                        del door_logic[door]

                    added_doors = set(new_doors) - set(doors)
                    for door in added_doors:
                        door_logic[door] = False

                    keys = new_keys
                    doors = new_doors

                if key_door_rect.contains(click_position):
                    relative_pos = click_position.move(-key_door_rect.x, -key_door_rect.y)
                    
                    if relative_pos.x < tilesize:
                        row = relative_pos.y // tilesize - 1
                        print(f"Clicked door {door_logic}")
                        door_logic[doors[row]] = not door_logic[doors[row]]

                    
                    if key_door_matrix_rect.contains(relative_pos):
                        relative_pos = relative_pos.move(-key_door_matrix_rect.x, -key_door_matrix_rect.y)
                        column = relative_pos.x // tilesize
                        row = relative_pos.y // tilesize
                        key = keys[column]
                        door = doors[row]
                        print(f"Clicked key {key}, door {door}")
                        if event.button == 1:
                            if key_door_connected(key, door, key_door_mapping):
                                key_door_mapping.remove((key, door))
                            else:
                                key_door_mapping.add((key, door))


            if event.type == pygame_gui.UI_BUTTON_PRESSED:
                if event.ui_element == save_button:
                    with open("game_board.txt", "w") as f:
                        f.write(render_for_saving(game_size, game_board))
                    with open("game_board_ascii.txt", "w") as f:
                        f.write(render_to_string(game_size, game_board, ascii_mappings))
                    with open("logic.json", "w") as f:
                        json.dump({"mappings": list(key_door_mapping), "logic": {f"{key[0]} {key[1]}": value for key, value in door_logic.items()}}, f)

            if event.type == pygame_gui.UI_HORIZONTAL_SLIDER_MOVED:
                if event.ui_element == size_slider:
                    new_game_size = size_slider.get_current_value()
                    if new_game_size != game_size:
                        game_size = new_game_size
                        game_board = np.ones((game_size, game_size), dtype=int)
                        ttc_params = np.random.randint(0, game_size, game_size)
                        size_label.set_text(f"{game_size}x{game_size}")

            if event.type == pygame_gui.UI_DROP_DOWN_MENU_CHANGED:
                if event.ui_element == tile_selector:
                    print("Selected option:", event.text)
                    selected_tile = tile_string2int[event.text]

            manager.process_events(event)

        manager.update(time_delta)

        manager.draw_ui(screen)

        pygame.display.update()


# run the main function only if this module is executed as the main script
# (if you import this as a module then nothing is executed)
if __name__ == "__main__":
    # call the main function
    main()
