# import the pygame module, so you can use it
import pygame
import numpy as np
import pygame_gui
import pygame.font
from pygame_gui.elements import (
    UIHorizontalSlider,
    UIDropDownMenu,
)
from constants import *
from game_logic import NumberTile, Tile
from utils import render_for_saving, render_to_string, load_game_board
from itertools import chain, product
from typing import Set, Tuple
import json
from generate_graph import generate_graph_from, render_graph, write_graph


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
    return get_all_x(game_board, DOOR)


def get_all_keys(game_board):
    return get_all_x(game_board, KEY)


def get_all_x(game_board, tile):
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


def generate_sprite_group(game_board, tilesize):
    tiles = (
        Tile(col * tilesize, row * tilesize, game_board[row][col])
        for row, col in product(range(game_board.shape[1]), range(game_board.shape[0]))
    )
    sprite_group = pygame.sprite.OrderedUpdates(tiles)
    return sprite_group


def generate_key_door_sprites(keys, doors, key_door_mapping, tilesize):
    def tile_type(k, d):
        return KEY if key_door_connected(k, d, key_door_mapping) else FLOOR

    tiles = (
        Tile(col * tilesize, row * tilesize, tile_type(key, door))
        for (row, door), (col, key) in product(enumerate(doors), enumerate(keys))
    )

    sprite_group = pygame.sprite.OrderedUpdates(tiles)
    return sprite_group


def generate_game_axis_sprites(game_board, tilesize, font):
    offset = tilesize
    y_axis = (
        NumberTile(0, row * tilesize + offset, row, font)
        for row in range(game_board.shape[1])
    )

    x_axis = (
        NumberTile(col * tilesize + offset, 0, col, font)
        for col in range(game_board.shape[0])
    )

    sprite_group = pygame.sprite.OrderedUpdates(chain(x_axis, y_axis))

    return sprite_group


def generate_key_door_axis(keys, doors, tilesize, font):
    offset = tilesize
    y_axis = (
        NumberTile(offset, row * tilesize + offset, door, font)
        for row, door in enumerate(doors)
    )

    x_axis = (
        NumberTile(col * tilesize + offset * 2, 0, key, font)
        for col, key in enumerate(keys)
    )

    sprite_group = pygame.sprite.OrderedUpdates(chain(x_axis, y_axis))

    return sprite_group


def generate_and_or_sprites(door_logic, tilesize, font):
    offset = tilesize
    tiles = (
        NumberTile(0, i * tilesize + offset, "ALL" if and_step else "ANY", font)
        for i, and_step in enumerate(door_logic.values())
    )

    sprite_group = pygame.sprite.OrderedUpdates(tiles)
    return sprite_group


def main():
    # initialize the pygame module
    pygame.init()

    # load and set the logo

    logo = pygame.image.load("kth32x32.png")
    pygame.display.set_icon(logo)
    pygame.display.set_caption("minimal program")

    tilesize = 32
    game_size = 5
    window_height = 720
    window_width = 1280
    max_size = 10
    toolbar_height = 2 * tilesize
    running = True
    selected_tile = FLOOR
    keys = []
    doors = []
    key_door_mapping: Set[Tuple[Tuple[int, int], Tuple[int, int]]] = set()
    door_logic = {}

    clock = pygame.time.Clock()

    # Text
    font = pygame.font.SysFont("fira code", tilesize // 2)
    smallfont = pygame.font.SysFont("monospace", tilesize // 4)

    game_board = np.ones((game_size, game_size), dtype=int) * WALL
    ttc_params = np.random.randint(0, game_size, game_size)

    # create a surface on screen that has the size of 240 x 180
    screen = pygame.display.set_mode((window_width, window_height))

    manager = pygame_gui.UIManager((window_width, window_height))

    ui_rect = pygame.Rect(0, 0, window_width, toolbar_height)
    # ui_panel = UIPanel(relative_rect=ui_rect, manager=manager, starting_layer_height=0)

    layout_x = 0
    layout_y = 0

    game_sprites = generate_sprite_group(game_board, tilesize)
    key_door_sprites = generate_key_door_sprites(
        keys, doors, key_door_mapping, tilesize
    )
    game_axis_sprites = generate_game_axis_sprites(game_board, tilesize, font)
    and_or_sprites = generate_and_or_sprites(door_logic, tilesize, font)
    key_door_axis = generate_key_door_axis(keys, doors, tilesize, smallfont)

    size_slider = UIHorizontalSlider(
        relative_rect=pygame.Rect(
            (tilesize, 0.5 * tilesize), (max_size * tilesize * 0.5, tilesize)
        ),
        start_value=game_size,
        value_range=(1, 10),
        manager=manager,
        click_increment=1,
        anchors={
            "left": "left",
            "right": "right",
            "top": "top",
            "bottom": "bottom",
        },
    )

    button_rect = pygame.Rect((tilesize, 0.5 * tilesize), (3 * tilesize, tilesize))
    # save_rect.bottomright = (-tilesize, -0.5 * tilesize)
    save_button = pygame_gui.elements.UIButton(
        relative_rect=button_rect,
        text="Save",
        manager=manager,
        anchors={
            "left": "left",
            "right": "right",
            "top": "top",
            "bottom": "bottom",
            "left_target": size_slider,
        },
    )

    load_button = pygame_gui.elements.UIButton(
        relative_rect=button_rect,
        text="Load",
        manager=manager,
        anchors={
            "left": "left",
            "right": "right",
            "top": "top",
            "bottom": "bottom",
            "left_target": save_button,
        },
    )

    graph_button = pygame_gui.elements.UIButton(
        relative_rect=button_rect,
        text="Graph",
        manager=manager,
        anchors={
            "left": "left",
            "right": "right",
            "top": "top",
            "bottom": "bottom",
            "left_target": load_button,
        },
    )

    tile_selector = UIDropDownMenu(
        object_strings.values(),
        starting_option="floor",
        relative_rect=pygame.Rect(
            (tilesize, 0.5 * tilesize),
            (3 * tilesize, tilesize),
        ),
        manager=manager,
        anchors={
            "left": "left",
            "right": "right",
            "top": "top",
            "bottom": "bottom",
            "left_target": graph_button,
        },
    )

    layout_y += toolbar_height

    # Background color
    background = pygame.Surface((window_width, window_height))
    background.fill(pygame.Color("#808080"))

    graph_height = 500
    graph_width = 500
    graph = pygame.Surface((graph_width, graph_height))
    draw_graph = False

    # door2key: Dict[Tuple[int, int], List[Tuple[int, int]]] = {}

    # main loop
    while running:
        screen.blit(background, (0, 0))

        layout_y = toolbar_height

        axis_surface = pygame.Surface(
            ((game_size + 1) * tilesize, (game_size + 1) * tilesize)
        )
        axis_surface.fill(pygame.Color("#808080"))

        game_axis_sprites.draw(axis_surface)
        screen.blit(axis_surface, (0, layout_y))

        time_delta = clock.tick(60) / 1000.0

        game_surface = pygame.Surface((game_size * tilesize, game_size * tilesize))

        game_sprites.draw(game_surface)

        layout_y += tilesize

        game_rect = screen.blit(game_surface, (tilesize, layout_y))

        layout_y += game_rect.height

        key_door_surface = pygame.Surface(
            ((len(keys) + 2) * (tilesize), (len(doors) + 1) * (tilesize))
        )
        key_door_surface.fill(pygame.Color("#808080"))

        key_door_matrix = pygame.Surface((len(keys) * tilesize, len(doors) * tilesize))

        if keys and doors:
            key_door_axis.draw(key_door_surface)
            and_or_sprites.draw(key_door_surface)

        if keys and doors:
            key_door_sprites.draw(key_door_matrix)
        key_door_matrix_rect = key_door_surface.blit(
            key_door_matrix, (tilesize * 2, tilesize)
        )
        key_door_rect = screen.blit(key_door_surface, (0, layout_y))

        if draw_graph:
            screen.blit(graph, (window_width - graph_width, toolbar_height))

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
                    game_sprites = generate_sprite_group(game_board, tilesize)
                    key_door_sprites = generate_key_door_sprites(
                        keys, doors, key_door_mapping, tilesize
                    )
                    and_or_sprites = generate_and_or_sprites(door_logic, tilesize, font)
                    key_door_axis = generate_key_door_axis(
                        keys, doors, tilesize, smallfont
                    )

                if key_door_rect.contains(click_position):
                    relative_pos = click_position.move(
                        -key_door_rect.x, -key_door_rect.y
                    )

                    if relative_pos.x < tilesize:
                        row = relative_pos.y // tilesize - 1
                        print(f"Clicked door {door_logic}")
                        door_logic[doors[row]] = not door_logic[doors[row]]

                    if key_door_matrix_rect.contains(relative_pos):
                        relative_pos = relative_pos.move(
                            -key_door_matrix_rect.x, -key_door_matrix_rect.y
                        )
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
                    key_door_sprites = generate_key_door_sprites(
                        keys, doors, key_door_mapping, tilesize
                    )
                    and_or_sprites = generate_and_or_sprites(door_logic, tilesize, font)
                    key_door_axis = generate_key_door_axis(
                        keys, doors, tilesize, smallfont
                    )

            if event.type == pygame_gui.UI_BUTTON_PRESSED:
                if event.ui_element == save_button:
                    with open("game_board.txt", "w") as f:
                        f.write(render_for_saving(game_size, game_board))
                    with open("game_board_ascii.txt", "w") as f:
                        f.write(render_to_string(game_size, game_board, ascii_mappings))
                    with open("logic.json", "w") as f:
                        json.dump(
                            {
                                "mappings": list(key_door_mapping),
                                "logic": {
                                    f"{key[0]} {key[1]}": value
                                    for key, value in door_logic.items()
                                },
                            },
                            f,
                        )

                if event.ui_element == load_button:
                    game_board, key_door_mapping, door_logic = load_game_board()
                    game_sprites = generate_sprite_group(game_board, tilesize)
                    key_door_sprites = generate_key_door_sprites(
                        keys, doors, key_door_mapping, tilesize
                    )
                    and_or_sprites = generate_and_or_sprites(door_logic, tilesize, font)
                    key_door_axis = generate_key_door_axis(
                        keys, doors, tilesize, smallfont
                    )

                if event.ui_element == graph_button:
                    draw_graph = True
                    digraph = generate_graph_from(
                        game_board, key_door_mapping, door_logic
                    )

                    with open("maze_graph.json", "w", encoding="utf8") as f:
                        write_graph(digraph, f)

                    graph_data = render_graph(
                        digraph, width=graph_width, height=graph_height
                    )
                    graph = pygame.image.fromstring(
                        graph_data, (graph_width, graph_height), "RGB"
                    )

            if event.type == pygame_gui.UI_HORIZONTAL_SLIDER_MOVED:
                if event.ui_element == size_slider:
                    new_game_size = size_slider.get_current_value()
                    if new_game_size != game_size:
                        new_game_board = np.ones(
                            (new_game_size, new_game_size), dtype=int
                        )
                        if new_game_size > game_size:
                            for row, col in product(range(game_size), range(game_size)):
                                new_game_board[row][col] = game_board[row][col]
                        else:
                            for row, col in product(
                                range(new_game_size), range(new_game_size)
                            ):
                                new_game_board[row][col] = game_board[row][col]
                        game_size = new_game_size
                        game_board = new_game_board
                        ttc_params = np.random.randint(0, game_size, game_size)
                        key_door_mapping = set()
                        keys = get_all_keys(game_board)
                        doors = get_all_doors(game_board)
                        door_logic = {door: False for door in doors}
                        draw_graph = False
                        game_axis_sprites = generate_game_axis_sprites(
                            game_board, tilesize, font
                        )
                        game_sprites = generate_sprite_group(game_board, tilesize)
                        # size_label.set_text(f"{game_size}x{game_size}")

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
