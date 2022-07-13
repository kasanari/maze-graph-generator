FLOOR = 0
WALL = 1
ATTACKER = 2
DOOR = 3
KEY = 4
FLAG = 5

KEY_GET = 6
DOOR_REACH = 7

object_strings = {
	FLOOR: "floor",
	WALL: "wall",
	ATTACKER: "attacker",
	DOOR: "door",
	KEY: "key",
	FLAG: "flag",
}

tile_string2int = {value:key for key, value in object_strings.items()}

ascii_mappings = {
	FLOOR: ".",
	WALL: "█",
	ATTACKER: "A",
	DOOR: "D",
	KEY: "K",
	FLAG: "F",
}

color_mappings = {
	FLOOR: (255, 255, 255),
	WALL: (0, 0, 0),
	ATTACKER:(255, 0, 0),
	DOOR: (139, 69, 19),
	KEY: (255, 255, 0),
	FLAG: (0, 255, 0),
	KEY_GET : (255, 255, 102),
	DOOR_REACH : (196, 164, 132),
}

color_mappings_normalized = {
	key : tuple(rgb_value / 255 for rgb_value in color)
	for key, color in color_mappings.items()
}
