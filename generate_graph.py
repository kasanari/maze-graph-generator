from collections import deque
from itertools import chain, product
import networkx as nx
from constants import *
from utils import load_from_string
import matplotlib.pyplot as plt
import json


def render_graph(graph: nx.Graph, width=500, height=500):
    node_colors = []
    for node in graph.nodes():
        node_colors.append(color_mappings_normalized[graph.nodes[node]["tile"]])

    dpi = 100
    pos = nx.nx_pydot.graphviz_layout(graph, prog="dot")
    pos = {int(key): value for key, value in pos.items()}

    and_edges = [
        edge for edge in graph.edges() if graph.edges[edge]["edge_type"] == "AND"
    ]
    or_edges = [
        edge for edge in graph.edges() if graph.edges[edge]["edge_type"] == "OR"
    ]

    fig = plt.figure(figsize=(width // dpi, height // dpi), dpi=dpi)

    nx.draw_networkx_nodes(
        graph, pos=pos, node_color=node_colors, edgecolors="black", node_size=100
    )
    nx.draw_networkx_edges(
        graph, edgelist=and_edges, pos=pos, edge_color="black", style="dashed"
    )
    nx.draw_networkx_edges(graph, edgelist=or_edges, pos=pos, edge_color="black")
    # nx.draw_networkx_labels(graph, pos=pos, font_size=8)

    plt.axis("off")
    plt.tight_layout()
    # plt.show()

    fig.canvas.draw()

    data = fig.canvas.tostring_rgb()
    return data


def show_graph(graph: nx.Graph):
    render_graph(graph)
    plt.show()


def get_surrounding_tiles(game_board, tile_x, tile_y):

    coordinates = [
        (tile_x - 1, tile_y),
        (tile_x + 1, tile_y),
        (tile_x, tile_y - 1),
        (tile_x, tile_y + 1),
    ]

    surrounding_tiles = [
        (coordinate, game_board[coordinate[0]][coordinate[1]])
        for coordinate in coordinates
        if coordinate[0] >= 0
        and coordinate[0] < game_board.shape[0]
        and coordinate[1] >= 0
        and coordinate[1] < game_board.shape[1]
    ]

    return surrounding_tiles


def generate_graph(game_board):

    graph = nx.Graph()
    for (row, col) in product(range(game_board.shape[0]), range(game_board.shape[1])):

        tile = int(game_board[row][col])

        if tile == WALL:
            continue

        surrounding_tiles = get_surrounding_tiles(game_board, row, col)
        graph.add_node((row, col), tile=tile)
        for neighbour, tile_type in surrounding_tiles:
            if tile_type != WALL:
                graph.add_edge((row, col), neighbour, edge_type="OR")

    second_graph = nx.Graph()
    for i, (n, d) in enumerate(graph.nodes(data=True)):
        second_graph.add_node(i, coordinates=n, **d)

    for e in graph.edges():
        first_id = [
            n
            for n in second_graph.nodes()
            if second_graph.nodes[n]["coordinates"] == e[0]
        ][0]
        second_id = [
            n
            for n in second_graph.nodes()
            if second_graph.nodes[n]["coordinates"] == e[1]
        ][0]
        second_graph.add_edge(first_id, second_id, edge_type="OR")

    return second_graph


def generate_digraph(game_board, mappings, door_logic):
    graph = generate_graph(game_board)
    graph = connect_keys_and_doors(graph, mappings, door_logic)

    digraph = nx.DiGraph()

    entrypoint = list((n for n, d in graph.nodes(data=True) if d["tile"] == ATTACKER))[
        0
    ]

    for n in graph.nodes():
        digraph.add_node(n, **graph.nodes[n])

    discovered_nodes = set([entrypoint])
    targets = deque([entrypoint])

    while len(targets) > 0:
        child = targets.pop()

        neighbors = set(list(graph.neighbors(child)))

        new_neighbors = neighbors - discovered_nodes

        discovered_nodes |= new_neighbors

        for n in new_neighbors:
            targets.appendleft(n)
            digraph.add_edge(child, n, edge_type=graph.edges[child, n]["and_edge"])

    return digraph


def generate_digraph_alt(game_board, mappings, door_logic):
    graph = generate_graph(game_board)
    # graph = connect_keys_and_doors(graph, mappings, door_logic)

    digraph = nx.DiGraph()

    entrypoints = list((n for n, d in graph.nodes(data=True) if d["tile"] == ATTACKER))

    if len(entrypoints) == 0:
        return digraph
    else:
        entrypoint = entrypoints[0]

    for n in graph.nodes():
        digraph.add_node(n, **graph.nodes[n])

    discovered_nodes = set([entrypoint])
    discovered_edges = set()
    targets = deque([entrypoint])

    def reverse_edge_exists(edges, edge):
        return (edge[1], edge[0]) in edges

    while len(targets) > 0:
        child = targets.pop()

        neighbors = set(list(graph.neighbors(child)))
        edges = {(child, n) for n in neighbors}

        new_edges = edges - discovered_edges
        new_neighbors = neighbors - discovered_nodes

        discovered_edges |= new_edges
        discovered_nodes |= new_neighbors

        for e in new_edges:
            if not reverse_edge_exists(discovered_edges, e):
                digraph.add_edges_from([e], edge_type=graph.edges[e]["edge_type"])

        for n in new_neighbors:
            targets.appendleft(n)

    return digraph


def connect_keys_and_doors(graph, mappings, logic):

    for key, door in mappings:
        key_node = list(
            (n for n, d in graph.nodes(data=True) if d["coordinates"] == key)
        )[0]
        door_node = list(
            (n for n, d in graph.nodes(data=True) if d["coordinates"] == door)
        )[0]
        graph.add_edge(key_node, door_node, edge_type="AND" if logic[door] else "OR")

    return graph


def add_intermediary_steps(digraph: nx.DiGraph, node_index: int):
    doors = [n for n, d in digraph.nodes(data=True) if d["tile"] == DOOR]

    intermediary_steps = node_index
    for door in doors:

        predecessor_steps = [
            s for s in digraph.predecessors(door) if digraph.nodes[s]["tile"] != KEY
        ]
        predecessor_keys = [
            s for s in digraph.predecessors(door) if digraph.nodes[s]["tile"] == KEY
        ]

        if len(predecessor_steps) > 0:
            digraph.add_node(intermediary_steps, tile=DOOR_REACH)  # Reached door
            digraph.add_edge(intermediary_steps, door, edge_type="AND")

        for tile in predecessor_steps:
            digraph.remove_edge(tile, door)
            assert tile in digraph.nodes and intermediary_steps in digraph.nodes
            digraph.add_edge(tile, intermediary_steps, edge_type="OR")

        intermediary_steps += 1

        #  Keys
        if len(predecessor_keys) > 0:
            digraph.add_node(intermediary_steps, tile=KEY_GET)  # Has key(s)
            digraph.add_edge(intermediary_steps, door, edge_type="AND")

        for key in predecessor_keys:
            edge_type = digraph.edges[key, door]["edge_type"]
            digraph.remove_edge(key, door)
            assert key in digraph.nodes and intermediary_steps in digraph.nodes
            digraph.add_edge(key, intermediary_steps, edge_type=edge_type)

        intermediary_steps += 1

    return digraph, intermediary_steps


def num_floor_children(graph, node):
    return len([n for n in graph.successors(node) if graph.nodes[n]["tile"] == FLOOR])


def num_floor_parents(graph, node):
    return len([n for n in graph.predecessors(node) if graph.nodes[n]["tile"] == FLOOR])


def num_non_floor_children(graph, node):
    return len([n for n in graph.successors(node) if graph.nodes[n]["tile"] != FLOOR])


def has_only_floors_as_children(digraph: nx.DiGraph, node: int):
    return num_floor_children(digraph, node) == digraph.out_degree(node)


def has_a_floor_as_parent(digraph: nx.DiGraph, node: int):
    return num_floor_parents(digraph, node) > 0


def is_squashed(digraph: nx.DiGraph, node: int):
    return (
        num_floor_children(digraph, node) == 0 and num_floor_parents(digraph, node) == 0
    )


def squash_floors(digraph: nx.DiGraph, node_index: int):
    floors = [n for n, d in digraph.nodes(data=True) if d["tile"] == FLOOR]

    starting_points = {n for n in floors if num_floor_parents(digraph, n) == 0}
    end_points = {n for n in floors if num_non_floor_children(digraph, n) != 0}

    # filter out floors that are already squashed
    end_points = {n for n in end_points if not is_squashed(digraph, n)}
    starting_points = {n for n in starting_points if not is_squashed(digraph, n)}

    visited_nodes = set()
    clusters = []

    for floor in starting_points:

        cluster = set()

        targets = deque([floor])

        while len(targets) > 0:
            node = targets.pop()
            visited_nodes.add(node)
            cluster.add(node)
            for n in digraph.successors(node):
                if n not in visited_nodes and digraph.nodes[n]["tile"] == FLOOR:
                    targets.appendleft(n)

        clusters.append(cluster)

    new_step = node_index
    for cluster in clusters:
        cluster_end_points = end_points.intersection(cluster)
        cluster_starting_points = starting_points.intersection(cluster)
        children = [
            [child for child in digraph.successors(end_point)]
            for end_point in cluster_end_points
        ]
        parents = [
            [parent for parent in digraph.predecessors(start_point)]
            for start_point in cluster_starting_points
        ]

        assert new_step not in digraph.nodes
        digraph.add_node(new_step, tile=FLOOR)
        for child in chain(*children):
            digraph.add_edge(new_step, child, edge_type="OR")
        for parent in chain(*parents):
            digraph.add_edge(parent, new_step, edge_type="AND")

        for node in cluster:
            digraph.remove_node(node)

        new_step += 1

        pass

    return digraph


def generate_graph_from(game_board, key_door_mapping, door_logic):
    digraph = generate_digraph_alt(game_board, key_door_mapping, door_logic)
    digraph = connect_keys_and_doors(digraph, key_door_mapping, door_logic)
    digraph, index = add_intermediary_steps(digraph, len(digraph))
    # digraph = squash_floors(digraph, index)
    return digraph


def main():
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

    graph = generate_graph(game_board)
    # graph = connect_keys_and_doors(graph, key_door_mapping, door_logic)
    draw_graph(graph)

    digraph = generate_digraph_alt(game_board, key_door_mapping, door_logic)
    digraph = connect_keys_and_doors(digraph, key_door_mapping, door_logic)
    digraph, index = add_intermediary_steps(digraph, len(digraph))
    draw_graph(digraph)
    digraph = squash_floors(digraph, index)

    draw_graph(digraph)

    # img = pygame.image.fromstring(draw_graph(digraph), [500, 500], "RGB")
    pass


if __name__ == "__main__":
    main()
