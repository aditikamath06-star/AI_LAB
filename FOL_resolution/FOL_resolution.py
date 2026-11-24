
import re

# Parse an atom such as Human(x) or Mortal(Socrates)
def parse_atom(atom):
    atom = atom.strip()
    match = re.match(r'(\w+)\((.*?)\)', atom)

    predicate = match.group(1)
    arguments = [a.strip() for a in match.group(2).split(',')]

    return predicate, arguments


# Parse a literal such as ~Human(x)
def parse_literal(literal):
    literal = literal.strip()

    if literal.startswith('~') or literal.startswith('!'):
        sign = False
        literal = literal[1:].strip()
    else:
        sign = True

    predicate, arguments = parse_atom(literal)

    return (sign, predicate, arguments)


# Convert a premise into a clause
def convert_to_clause(premise):
    premise = premise.strip()

    if '->' in premise:
        left, right = premise.split('->')

        left = parse_literal(left)
        right = parse_literal(right)

        # A -> B becomes ~A OR B
        left = (not left[0], left[1], left[2])

        return [left, right]

    # Handle ordinary literals or disjunctions
    literals = premise.split('|')

    return [parse_literal(lit) for lit in literals]


# Check whether a term is a variable
def is_variable(term):
    return term[0].islower()


# Apply substitutions to a term
def apply_substitution(term, substitution):
    while term in substitution:
        term = substitution[term]

    return term


# Unification algorithm
def unify(args1, args2):
    substitution = {}

    for a, b in zip(args1, args2):
        a = apply_substitution(a, substitution)
        b = apply_substitution(b, substitution)

        if a == b:
            continue

        if is_variable(a):
            substitution[a] = b

        elif is_variable(b):
            substitution[b] = a

        else:
            return None

    return substitution


# Apply substitution to a literal
def substitute_literal(literal, substitution):
    sign, predicate, arguments = literal

    arguments = [
        apply_substitution(arg, substitution)
        for arg in arguments
    ]

    return (sign, predicate, arguments)


# Convert a clause into readable form
def display_clause(clause):
    if not clause:
        return "{}"

    result = []

    for sign, predicate, arguments in clause:
        atom = predicate + "(" + ",".join(arguments) + ")"

        if not sign:
            atom = "~" + atom

        result.append(atom)

    return " OR ".join(result)


# Rename variables to avoid conflicts
def rename_variables(clause, suffix):
    mapping = {}

    new_clause = []

    for sign, predicate, arguments in clause:
        new_arguments = []

        for arg in arguments:
            if is_variable(arg):
                if arg not in mapping:
                    mapping[arg] = arg + suffix

                new_arguments.append(mapping[arg])
            else:
                new_arguments.append(arg)

        new_clause.append((sign, predicate, new_arguments))

    return new_clause


# Remove duplicate literals
def remove_duplicates(clause):
    result = []

    for literal in clause:
        if literal not in result:
            result.append(literal)

    return result


# Standardize variables for comparing clauses
def canonical_clause(clause):
    mapping = {}
    result = []

    for sign, predicate, arguments in clause:
        new_arguments = []

        for arg in arguments:
            if is_variable(arg):
                if arg not in mapping:
                    mapping[arg] = "v" + str(len(mapping))

                new_arguments.append(mapping[arg])
            else:
                new_arguments.append(arg)

        result.append((sign, predicate, tuple(new_arguments)))

    return tuple(sorted(result))


# Resolution between two clauses
def resolve(c1, c2):
    c1 = rename_variables(c1, "_1")
    c2 = rename_variables(c2, "_2")

    resolvents = []

    for i, lit1 in enumerate(c1):
        for j, lit2 in enumerate(c2):

            sign1, pred1, args1 = lit1
            sign2, pred2, args2 = lit2

            # Predicates must match and signs must be opposite
            if pred1 == pred2 and sign1 != sign2:

                substitution = unify(args1, args2)

                if substitution is not None:

                    new_clause = c1[:i] + c1[i+1:]
                    new_clause += c2[:j] + c2[j+1:]

                    new_clause = [
                        substitute_literal(lit, substitution)
                        for lit in new_clause
                    ]

                    new_clause = remove_duplicates(new_clause)

                    resolvents.append(new_clause)

    return resolvents


# Main FOL resolution algorithm
def fol_resolution(premises, query):

    clauses = []

    print("\nInitial Clauses:")

    # Convert premises to clauses
    for premise in premises:
        clause = convert_to_clause(premise)
        clauses.append(clause)

        print("C" + str(len(clauses)) + ":",
              display_clause(clause))

    # Negate the query
    negated_query = parse_literal(query)

    negated_query = (
        not negated_query[0],
        negated_query[1],
        negated_query[2]
    )

    clauses.append([negated_query])

    print("C" + str(len(clauses)) + ":",
          display_clause([negated_query]),
          "(Negated Query)")

    # Store previously generated clauses
    known_clauses = {
        canonical_clause(clause)
        for clause in clauses
    }

    print("\nResolution Steps:")

    step = 1

    while True:

        new_clauses = []

        for i in range(len(clauses)):
            for j in range(i + 1, len(clauses)):

                resolvents = resolve(clauses[i], clauses[j])

                for resolvent in resolvents:

                    # Empty clause means contradiction
                    if len(resolvent) == 0:

                        print("Step", step, ":",
                              "C" + str(i + 1),
                              "and",
                              "C" + str(j + 1))

                        print("Resolvent: {}")
                        print("\nEmpty clause obtained.")
                        print("Contradiction found.")
                        print("Query is TRUE.")

                        return True

                    key = canonical_clause(resolvent)

                    if key not in known_clauses:

                        known_clauses.add(key)
                        new_clauses.append(resolvent)

                        print("Step", step, ":",
                              "C" + str(i + 1),
                              "and",
                              "C" + str(j + 1))

                        print("Resolvent:",
                              display_clause(resolvent))

                        step += 1

        # No more clauses can be generated
        if not new_clauses:
            print("\nNo contradiction found.")
            print("Query is FALSE (not entailed).")

            return False

        clauses.extend(new_clauses)


# ---------------- USER INPUT ----------------

n = int(input("Enter number of premises: "))

premises = []

for i in range(n):
    premise = input("Enter premise " + str(i + 1) + ": ")
    premises.append(premise)

query = input("Enter the query: ")

# Execute resolution
fol_resolution(premises, query)
