
# Alpha-Beta Pruning Algorithm

pruned_branches = []


# Generate node labels: A, B, C, ..., Z, AA, AB...
def node_label(index):
    label = ""

    while index > 0:
        index -= 1
        label = chr(65 + index % 26) + label
        index //= 26

    return label


# Alpha-Beta Pruning
def alpha_beta(tree, depth, alpha, beta, path, node_index):

    # Leaf node
    if isinstance(tree, int):
        return tree, path + [str(tree)]

    # MAX node
    if depth % 2 == 0:

        value = float('-inf')
        best_path = []

        for i, child in enumerate(tree):

            child_index = node_index * 2 + i
            label = node_label(child_index)

            if isinstance(child, int):
                next_path = path
            else:
                next_path = path + [label]

            child_value, child_path = alpha_beta(
                child, depth + 1, alpha, beta,
                next_path, child_index
            )

            if child_value > value:
                value = child_value
                best_path = child_path

            alpha = max(alpha, value)

            # Pruning
            if alpha >= beta:

                for j in range(i + 1, len(tree)):
                    pruned_index = node_index * 2 + j
                    pruned_label = node_label(pruned_index)

                    pruned_branches.append(
                        (path + [pruned_label], tree[j])
                    )

                break

        return value, best_path

    # MIN node
    else:

        value = float('inf')
        best_path = []

        for i, child in enumerate(tree):

            child_index = node_index * 2 + i
            label = node_label(child_index)

            if isinstance(child, int):
                next_path = path
            else:
                next_path = path + [label]

            child_value, child_path = alpha_beta(
                child, depth + 1, alpha, beta,
                next_path, child_index
            )

            if child_value < value:
                value = child_value
                best_path = child_path

            beta = min(beta, value)

            # Pruning
            if alpha >= beta:

                for j in range(i + 1, len(tree)):
                    pruned_index = node_index * 2 + j
                    pruned_label = node_label(pruned_index)

                    pruned_branches.append(
                        (path + [pruned_label], tree[j])
                    )

                break

        return value, best_path


# ---------------- USER INPUT ----------------

tree_input = input("Enter game tree: ")

import ast

tree = ast.literal_eval(tree_input)

pruned_branches = []

root_value, best_path = alpha_beta(
    tree, 0,
    float('-inf'),
    float('inf'),
    ["A"],
    1
)


# ---------------- OUTPUT ----------------

print("\nRoot A is a MAX node.")

print("Value of root node:", root_value)

print("Best path from root:",
      " -> ".join(best_path))

print("\nPruned branches:")

if pruned_branches:

    for branch_path, subtree in pruned_branches:

        print("Path:",
              " -> ".join(branch_path),
              "Subtree:", subtree)

else:
    print("No branches pruned.")
