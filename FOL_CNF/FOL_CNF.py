
import re

# ---------------- TOKENIZER ----------------

def tokenize(s):
    s = s.replace("∀", "forall")
    s = s.replace("∃", "exists")
    s = s.replace("¬", "~")
    s = s.replace("∧", "&")
    s = s.replace("∨", "|")
    s = s.replace("→", "->")
    s = s.replace("↔", "<->")

    return re.findall(
        r'<->|->|forall|exists|[A-Za-z_]\w*|[~&|(),.]',
        s
    )


# ---------------- PARSER ----------------

class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0

    def peek(self):
        if self.pos < len(self.tokens):
            return self.tokens[self.pos]
        return None

    def eat(self, expected=None):
        token = self.peek()

        if token is None:
            raise ValueError("Unexpected end of input")

        if expected and token != expected:
            raise ValueError("Expected " + expected)

        self.pos += 1
        return token

    def parse(self):
        return self.iff()

    def iff(self):
        node = self.imp()

        while self.peek() == "<->":
            self.eat("<->")
            right = self.imp()
            node = ("iff", node, right)

        return node

    def imp(self):
        node = self.or_expr()

        if self.peek() == "->":
            self.eat("->")
            right = self.imp()
            node = ("imp", node, right)

        return node

    def or_expr(self):
        node = self.and_expr()

        while self.peek() == "|":
            self.eat("|")
            node = ("or", node, self.and_expr())

        return node

    def and_expr(self):
        node = self.unary()

        while self.peek() == "&":
            self.eat("&")
            node = ("and", node, self.unary())

        return node

    def unary(self):
        token = self.peek()

        if token == "~":
            self.eat("~")
            return ("not", self.unary())

        if token in ("forall", "exists"):
            quantifier = self.eat()
            variable = self.eat()

            if self.peek() == ".":
                self.eat(".")

            return ("quant", quantifier,
                    variable, self.unary())

        if token == "(":
            self.eat("(")
            node = self.iff()
            self.eat(")")
            return node

        return self.atom()

    def term(self):
        name = self.eat()

        if self.peek() == "(":
            self.eat("(")
            args = [self.term()]

            while self.peek() == ",":
                self.eat(",")
                args.append(self.term())

            self.eat(")")
            return (name, args)

        return (name, [])

    def atom(self):
        predicate = self.eat()
        args = []

        if self.peek() == "(":
            self.eat("(")
            args.append(self.term())

            while self.peek() == ",":
                self.eat(",")
                args.append(self.term())

            self.eat(")")

        return ("atom", predicate, args)


# ---------------- ELIMINATE IMPLICATIONS ----------------

def eliminate(node):
    kind = node[0]

    if kind == "imp":
        a = eliminate(node[1])
        b = eliminate(node[2])

        return ("or", ("not", a), b)

    if kind == "iff":
        a = eliminate(node[1])
        b = eliminate(node[2])

        return (
            "and",
            ("or", ("not", a), b),
            ("or", ("not", b), a)
        )

    if kind in ("and", "or"):
        return (kind,
                eliminate(node[1]),
                eliminate(node[2]))

    if kind in ("not",):
        return ("not", eliminate(node[1]))

    if kind == "quant":
        return ("quant", node[1], node[2],
                eliminate(node[3]))

    return node


# ---------------- MOVE NEGATIONS INWARD ----------------

def nnf(node, neg=False):
    kind = node[0]

    if kind == "not":
        return nnf(node[1], not neg)

    if kind == "and":
        op = "or" if neg else "and"

        return (op,
                nnf(node[1], neg),
                nnf(node[2], neg))

    if kind == "or":
        op = "and" if neg else "or"

        return (op,
                nnf(node[1], neg),
                nnf(node[2], neg))

    if kind == "quant":
        quantifier = node[1]

        if neg:
            quantifier = (
                "exists" if quantifier == "forall"
                else "forall"
            )

        return ("quant", quantifier,
                node[2], nnf(node[3], neg))

    if kind == "atom":
        if neg:
            return ("not", node)

        return node

    return node


# ---------------- STANDARDIZE VARIABLES ----------------

counter = 0

def standardize(node, env=None):
    global counter

    if env is None:
        env = {}

    kind = node[0]

    if kind == "quant":
        counter += 1

        old_var = node[2]
        new_var = old_var + "_" + str(counter)

        new_env = env.copy()
        new_env[old_var] = (new_var, [])

        return ("quant", node[1], new_var,
                standardize(node[3], new_env))

    if kind == "atom":
        args = [
            replace_term(arg, env)
            for arg in node[2]
        ]

        return ("atom", node[1], args)

    if kind == "not":
        return ("not", standardize(node[1], env))

    if kind in ("and", "or"):
        return (kind,
                standardize(node[1], env),
                standardize(node[2], env))

    return node


def replace_term(term, env):
    name, args = term

    if not args and name in env:
        return env[name]

    return (name, [
        replace_term(arg, env)
        for arg in args
    ])


# ---------------- SKOLEMIZATION ----------------

skolem_counter = 0

def skolemize(node, universals=None):
    global skolem_counter

    if universals is None:
        universals = []

    kind = node[0]

    if kind == "quant":
        quantifier = node[1]
        variable = node[2]
        child = node[3]

        if quantifier == "forall":
            return skolemize(
                child,
                universals + [variable]
            )

        skolem_counter += 1

        skolem_name = "Sk" + str(skolem_counter)

        if universals:
            skolem_term = (
                skolem_name,
                [(u, []) for u in universals]
            )
        else:
            skolem_term = (skolem_name, [])

        child = substitute_variable(
            child, variable, skolem_term
        )

        return skolemize(child, universals)

    if kind in ("and", "or"):
        return (kind,
                skolemize(node[1], universals),
                skolemize(node[2], universals))

    if kind == "not":
        return ("not", skolemize(node[1], universals))

    return node


def substitute_variable(node, variable, replacement):
    kind = node[0]

    if kind == "atom":
        args = [
            substitute_term(arg, variable, replacement)
            for arg in node[2]
        ]

        return ("atom", node[1], args)

    if kind == "not":
        return ("not",
                substitute_variable(
                    node[1], variable, replacement
                ))

    if kind in ("and", "or"):
        return (kind,
                substitute_variable(
                    node[1], variable, replacement
                ),
                substitute_variable(
                    node[2], variable, replacement
                ))

    if kind == "quant":
        if node[2] == variable:
            return node

        return ("quant", node[1], node[2],
                substitute_variable(
                    node[3], variable, replacement
                ))

    return node


def substitute_term(term, variable, replacement):
    name, args = term

    if not args and name == variable:
        return replacement

    return (name, [
        substitute_term(arg, variable, replacement)
        for arg in args
    ])


# ---------------- CONVERT TO CNF ----------------

def to_cnf(node):
    kind = node[0]

    if kind == "and":
        return to_cnf(node[1]) + to_cnf(node[2])

    if kind == "or":
        c1 = to_cnf(node[1])
        c2 = to_cnf(node[2])

        result = []

        for clause1 in c1:
            for clause2 in c2:
                result.append(clause1 + clause2)

        return result

    if kind == "not":
        return [[(False, node[1])]]

    if kind == "atom":
        return [[(True, node)]]

    return [[(True, node)]]


# ---------------- DISPLAY ----------------

def display_term(term):
    name, args = term

    if not args:
        return name

    return name + "(" + ",".join(
        display_term(arg) for arg in args
    ) + ")"


def display_literal(literal):
    sign, atom = literal

    result = atom[1] + "(" + ",".join(
        display_term(arg) for arg in atom[2]
    ) + ")"

    if not sign:
        result = "~" + result

    return result


def display_clause(clause):
    return " OR ".join(
        display_literal(lit) for lit in clause
    )


# ---------------- MAIN PROGRAM ----------------

def fol_to_cnf(statement):

    global counter, skolem_counter

    counter = 0
    skolem_counter = 0

    tokens = tokenize(statement)

    parser = Parser(tokens)

    formula = parser.parse()

    if parser.peek() is not None:
        raise ValueError("Invalid FOL statement")

    formula = eliminate(formula)

    formula = nnf(formula)

    formula = standardize(formula)

    formula = skolemize(formula)

    clauses = to_cnf(formula)

    print("\nFinal CNF Clauses:")

    for i, clause in enumerate(clauses, 1):
        print("C" + str(i) + ":",
              display_clause(clause))


# ---------------- USER INPUT ----------------

statement = input("Enter FOL statement: ")

fol_to_cnf(statement)
