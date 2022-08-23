import numpy as np
from typing import List
from constants import *
import json

def render_to_string(game_size, game_board, ascii_mappings):
    render = ""
    wall_tile = ascii_mappings[WALL]
    render += " " + "".join([str(i) for i in range(game_size)]) + "\n"
    for row in range(game_size):
        render += str(row)
        for column in range(game_size):
            render += ascii_mappings[game_board[row][column]]
        render += f"\n"
    return render

def render_for_saving(game_size, game_board):
    render = ""
    for row in range(game_size):
        render += " ".join([str(game_board[row][column]) for column in range(game_size)])
        render += "\n"

    return render

def load_from_string(string: str):
    lines = [line.strip() for line in string.strip().split("\n")]
    lines = [line.split(" ") for line in lines]
    game_size = len(lines[0])
    game_board = np.zeros((game_size, game_size), dtype=int)
    for row, line in enumerate(lines):
        for col, char in enumerate(line):
            game_board[row][col] = int(char)
    return game_board


def load_game_board():
    with open("game_board.txt") as f:
        game_board = load_from_string(f.read())

    with open("logic.json") as f:
        logic = json.load(f)

        key_door_mapping = {
            (tuple(key), tuple(door)) for [key, door] in logic["mappings"]
        }
        door_logic = {
            tuple([int(i) for i in door.split(" ")]): logic["logic"][door]
            for door in logic["logic"]
        }
    
    return game_board, key_door_mapping, door_logic