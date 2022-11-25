
import networkx as nx
import json
from generate_graph import show_graph, save_graph_img
graph_name = '2keys1door'

with open(graph_name + ".json", "r", encoding="utf8") as f:
	graph_data = json.load(f)

G = nx.node_link_graph(graph_data)

#show_graph(G)
save_graph_img(G, graph_name + ".pdf")
