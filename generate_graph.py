from collections import deque
from itertools import chain, product
from typing import Set
import networkx as nx
from constants import *
from utils import load_game_board
import matplotlib.pyplot as plt
import json
from agraphlib import GraphColors, EDGE_STYLES, STEP

DEBUG = False


def render_graph(graph: nx.Graph, width=500, height=500, filename=None):
    node_colors = []
    for node in graph.nodes():
        node_colors.append(color_mappings_normalized[graph.nodes[node]["tile"]])

    dpi = 100
    pos = nx.nx_pydot.graphviz_layout(graph, prog="dot")
    pos = {int(key): value for key, value in pos.items()}

    and_edges = [
        edge for edge in graph.edges() if graph.edges[edge]["edge_type"] == AND
    ]
    or_edges = [edge for edge in graph.edges() if graph.edges[edge]["edge_type"] == OR]

    fig = plt.figure(figsize=(width // dpi, height // dpi), dpi=dpi)

    nx.draw_networkx_nodes(
        graph,
        pos=pos,
        node_color=node_colors,
        edgecolors=GraphColors.EDGE.value,
        node_size=100,
    )
    nx.draw_networkx_edges(
        graph,
        edgelist=and_edges,
        pos=pos,
        edge_color=GraphColors.EDGE.value,
        style=EDGE_STYLES[STEP.AND],
    )
    nx.draw_networkx_edges(
        graph, edgelist=or_edges, pos=pos, edge_color=GraphColors.EDGE.value
    )

    labels = nx.get_node_attributes(graph, "ttc")

    if DEBUG:
        nx.draw_networkx_labels(graph, pos=pos, font_size=8)
    else:
        nx.draw_networkx_labels(graph, pos=pos, font_size=8, labels=labels)

    plt.axis("off")
    plt.tight_layout()
    # plt.show()

    if filename:
        plt.savefig(filename, dpi=dpi)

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
    for row, col in product(range(game_board.shape[0]), range(game_board.shape[1])):
        tile = int(game_board[row][col])

        if tile == WALL:
            continue

        surrounding_tiles = get_surrounding_tiles(game_board, row, col)
        graph.add_node(
            (row, col),
            tile=tile,
            ttc=0 if tile in (DOOR,) else 1,
            step_type=AND if tile == DOOR else OR,
        )
        for neighbour, tile_type in surrounding_tiles:
            if tile_type != WALL:
                graph.add_edge((row, col), neighbour, edge_type=OR)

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
        second_graph.add_edge(first_id, second_id, edge_type=OR)

    # for n in second_graph.nodes():
    #     if second_graph.degree(n) == 1 and second_graph.nodes[n]["tile"] == FLOOR:
    #         second_graph.nodes[n]["tile"] = DEAD_END

    return second_graph


def is_dead_end(graph: nx.Graph, node: int):
    return graph.degree(node) == 1 and graph.nodes[node]["tile"] == FLOOR


def generate_digraph(game_board, mappings, door_logic):
    graph = generate_graph(game_board)

    digraph = nx.DiGraph()

    try:
        entrypoints = list(
            (n for n, d in graph.nodes(data=True) if d["tile"] == ATTACKER)
        )[0]
    except IndexError:
        print("No entrypoints found")
        return None

    flags = list((n for n, d in graph.nodes(data=True) if d["tile"] == FLAG))
    keys = list((n for n, d in graph.nodes(data=True) if d["tile"] == KEY))
    dead_ends = list((n for n, d in graph.nodes(data=True) if is_dead_end(graph, n)))

    for tiles in [flags, keys, dead_ends]:
        simple_paths = nx.all_simple_paths(graph, entrypoints, tiles)

        for n in graph.nodes():
            digraph.add_node(n, **graph.nodes[n])

        for path in simple_paths:
            for i in range(len(path) - 1):
                if graph.nodes[path[i]]["tile"] == FLAG:
                    break
                digraph.add_edge(
                    path[i],
                    path[i + 1],
                    edge_type=AND
                    if graph.nodes[path[i + 1]]["tile"] == DEFENSE
                    else OR,
                )

    return digraph

    if len(entrypoints) == 0:
        return None
    else:
        entrypoint = entrypoints[0]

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

        pass

        for e in new_edges:
            if not reverse_edge_exists(discovered_edges, e):
                digraph.add_edges_from([e], edge_type=graph.edges[e]["edge_type"])

        for n in new_neighbors:
            targets.appendleft(n)

    #
    # discovered_nodes = set()
    # targets = deque([flag])
    # descendants = set()
    # while len(targets) > 0:
    #     node = targets.pop()

    #     parents = set(list(digraph.predecessors(node)))

    #     children = set(list(digraph.successors(node)))
    #     children -= descendants

    #     new_neighbors = parents - discovered_nodes

    #     discovered_nodes |= new_neighbors

    #     for n in new_neighbors:
    #         targets.appendleft(n)

    #     for c in children:
    #         digraph.remove_edge(node, c)

    #     descendants.add(node)

    return digraph


def connect_keys_and_doors(graph, mappings, logic):
    for key, door in mappings:
        key_node = list(
            (n for n, d in graph.nodes(data=True) if d["coordinates"] == key)
        )[0]
        door_node = list(
            (n for n, d in graph.nodes(data=True) if d["coordinates"] == door)
        )[0]
        graph.add_edge(key_node, door_node, edge_type=AND if logic[door] else OR)

    return graph


def add_intermediary_door_steps(digraph: nx.DiGraph, node_index: int):
    doors = [n for n, d in digraph.nodes(data=True) if d["tile"] == DOOR]

    intermediary_steps = node_index
    door_id = 0

    for door in doors:
        predecessor_steps = [
            s for s in digraph.predecessors(door) if digraph.nodes[s]["tile"] != KEY
        ]

        predecessor_keys = [
            s for s in digraph.predecessors(door) if digraph.nodes[s]["tile"] == KEY
        ]

        if len(predecessor_steps) > 0:
            digraph.add_node(
                intermediary_steps, tile=DOOR_REACH, ttc=1, asset_id=door, step_type=OR
            )  # Reached door
            digraph.add_edge(intermediary_steps, door, edge_type=AND)

        for tile in predecessor_steps:
            digraph.remove_edge(tile, door)
            assert tile in digraph.nodes and intermediary_steps in digraph.nodes
            digraph.add_edge(tile, intermediary_steps, edge_type=OR)

        intermediary_steps += 1

        #  Keys
        if len(predecessor_keys) > 0:
            digraph.add_node(
                intermediary_steps, tile=KEY_GET, ttc=0, step_type=OR, asset_id=door
            )  # Has key(s)
            digraph.add_edge(intermediary_steps, door, edge_type=AND)

        for key in predecessor_keys:
            edge_type = digraph.edges[key, door]["edge_type"]
            digraph.remove_edge(key, door)
            assert key in digraph.nodes and intermediary_steps in digraph.nodes
            digraph.add_edge(key, intermediary_steps, edge_type=edge_type)

        intermediary_steps += 1
        door_id += 1

    return digraph, intermediary_steps


def add_intermediary_defense_steps(digraph: nx.DiGraph, node_index: int):
    defenses = [n for n, d in digraph.nodes(data=True) if d["tile"] == DEFENSE]
    intermediary_steps = node_index
    for defense in defenses:
        digraph.add_node(
            intermediary_steps,
            tile=DEFENSE_ENABLE,
            asset_id=defense,
            step_type=DEFENSE_STEP,
            ttc=0,
        )
        digraph.add_edge(intermediary_steps, defense, edge_type=AND)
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


def is_branchpoint(digraph: nx.DiGraph, node: int):
    return num_floor_children(digraph, node) > 1


def is_mergepoint(digraph: nx.DiGraph, node: int):
    return num_floor_parents(digraph, node) > 1


def create_cluster(digraph: nx.DiGraph, start_node, end_nodes):
    visited_nodes = set()
    cluster = set()
    targets = deque([start_node])

    while len(targets) > 0:
        node = targets.pop()
        visited_nodes.add(node)
        cluster.add(node)
        for n in digraph.successors(node):
            cluster.add(n)
            if not (n in visited_nodes or n in end_nodes):
                targets.appendleft(n)

    return cluster


def generate_clusters(digraph: nx.DiGraph, start_nodes: Set[int], end_nodes: Set[int]):
    return [create_cluster(digraph, n, end_nodes) for n in start_nodes]


def combine_nodes(
    digraph: nx.DiGraph,
    starting_points: Set[int],
    end_points: Set[int],
    node_index: int,
):
    clusters = generate_clusters(digraph, starting_points, end_points)

    # Move edges from end and start points to a new node
    new_step = node_index
    new_nodes = set()
    new_edges = set()
    nodes_to_remove = set()
    for cluster in clusters:
        cluster_end_points = end_points.intersection(cluster)
        cluster_starting_points = starting_points.intersection(cluster)

        if not cluster_end_points or not cluster_starting_points or len(cluster) == 1:
            continue

        assert new_step not in digraph.nodes
        new_nodes.add((new_step, len(cluster)))
        nodes_to_remove.update(cluster)

        children = [
            list(digraph.successors(end_point)) for end_point in cluster_end_points
        ]

        for child in chain(*children):
            new_edges.add((new_step, child))

        parents = [
            list(digraph.predecessors(start_point))
            for start_point in cluster_starting_points
        ]

        for parent in chain(*parents):
            new_edges.add((parent, new_step))

        new_step += 1

    # Add new nodes and edges
    digraph.add_nodes_from(
        [(n, dict(ttc=ttc)) for n, ttc in new_nodes], tile=FLOOR, step_type=OR
    )
    digraph.add_edges_from(new_edges, edge_type=OR)

    # Remove old nodes
    for node in nodes_to_remove:
        digraph.remove_node(node)

    return new_step


def squash_floors(digraph: nx.DiGraph, node_index: int):
    floors = {n for n, d in digraph.nodes(data=True) if d["tile"] == FLOOR}

    # First pass
    starting_points = {n for n in floors if num_floor_parents(digraph, n) == 0}
    end_points = {
        n
        for n in floors
        if digraph.out_degree(n) == 0
        or num_non_floor_children(digraph, n) > 0
        or any(is_branchpoint(digraph, child) for child in digraph.successors(n))
    }

    # filter out floors that are already squashed
    already_squashed = {n for n in floors if n in starting_points and n in end_points}
    starting_points = starting_points - already_squashed
    end_points = end_points - already_squashed

    node_index = combine_nodes(digraph, starting_points, end_points, node_index)

    # Second pass
    # floors = {n for n, d in digraph.nodes(data=True) if d["tile"] == FLOOR}
    # starting_points = {n for n in floors if any(is_branchpoint(digraph, parent) for parent in digraph.predecessors(n))}
    # end_points = {n for n in floors if num_non_floor_children(digraph, n) > 0 or any(is_branchpoint(digraph, child) for child in digraph.successors(n)) or digraph.out_degree(n) == 0}

    # already_squashed = {n for n in floors if n in starting_points and n in end_points}
    # starting_points = starting_points - already_squashed
    # end_points = end_points - already_squashed

    # node_index = combine_nodes(digraph, starting_points, end_points, node_index)

    return digraph, node_index


def generate_graph_from(game_board, key_door_mapping, door_logic):
    digraph = generate_digraph(game_board, key_door_mapping, door_logic)
    if not digraph:
        return nx.DiGraph()
    digraph = connect_keys_and_doors(digraph, key_door_mapping, door_logic)
    digraph, index = add_intermediary_door_steps(digraph, len(digraph))
    digraph, index = add_intermediary_defense_steps(digraph, index)
    digraph, index = squash_floors(digraph, index)
    return digraph


def write_graph(graph, outfile):
    to_write = nx.node_link_data(graph)
    json.dump(to_write, outfile, indent=2)


def save_graph_img(graph, filename):
    render_graph(graph, width=300, height=300, filename=filename)
    plt.close()


def main():
    game_board, key_door_mapping, door_logic = load_game_board()

    graph = generate_graph(game_board)
    # graph = connect_keys_and_doors(graph, key_door_mapping, door_logic)
    show_graph(graph)

    digraph = generate_digraph(game_board, key_door_mapping, door_logic)
    digraph = connect_keys_and_doors(digraph, key_door_mapping, door_logic)
    digraph, index = add_intermediary_door_steps(digraph, len(digraph))
    digraph, index = add_intermediary_defense_steps(digraph, index)
    show_graph(digraph)

    digraph, index = squash_floors(digraph, index)

    show_graph(digraph)

    save_graph_img(digraph, filename="graph.pdf")

    with open("maze_graph.json", "w", encoding="utf8") as f:
        write_graph(digraph, f)

    # img = pygame.image.fromstring(draw_graph(digraph), [500, 500], "RGB")
    pass


if __name__ == "__main__":
    main()
