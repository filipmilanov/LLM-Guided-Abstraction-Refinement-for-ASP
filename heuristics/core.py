from __future__ import annotations
from dataclasses import dataclass, field
from typing import Callable, Iterable
import clingo
import clingo.ast as ast

@dataclass(frozen=True)
class Rule:
    head: str | None
    positive_body: frozenset[str] = field(default_factory=frozenset)
    negative_body: frozenset[str] = field(default_factory=frozenset)
    is_choice: bool = False

    @property
    def is_constraint(object) -> bool:
        return object.head is None

    @property
    def atoms(object) -> frozenset[str]:
        head_atoms = frozenset() if object.head is None else frozenset({object.head})
        return head_atoms | object.positive_body | object.negative_body

    def to_text(object) -> str:
        body_literals = (sorted(object.positive_body)
                         + [f"not {atom}" for atom in sorted(object.negative_body)])
        if object.head is None:
            head_text = ""
        elif object.is_choice:
            head_text = "{%s}" % object.head
        else:
            head_text = object.head
        if body_literals:
            return f"{head_text} :- {', '.join(body_literals)}."
        return f"{head_text}."


@dataclass(frozen=True)
class Program:
    rules: tuple[Rule, ...]

    @property
    def atoms(object) -> frozenset[str]:
        all_atoms: frozenset[str] = frozenset()
        for rule in object.rules:
            all_atoms |= rule.atoms
        return all_atoms

    def to_text(object) -> str:
        return "\n".join(rule.to_text() for rule in object.rules)


class ParseError(Exception): pass


def parse_program(source: str) -> Program:
    rules: list[Rule] = []

    def visit_statement(statement) -> None:
        if statement.ast_type in (ast.ASTType.Program, ast.ASTType.Comment):
            return
        if statement.ast_type != ast.ASTType.Rule:
            raise ParseError(f"unsupported statement: {statement}")

        head_node = statement.head
        is_choice = False
        if head_node.ast_type == ast.ASTType.Aggregate:
            if len(head_node.elements) != 1:
                raise ParseError(f"only single-atom choice heads: {statement}")
            is_choice = True
            head = str(head_node.elements[0].literal.atom)
        elif head_node.atom.ast_type == ast.ASTType.BooleanConstant:
            head = None
        else:
            head = str(head_node.atom)

        positive_body: list[str] = []
        negative_body: list[str] = []
        for literal in statement.body:
            if literal.ast_type != ast.ASTType.Literal:
                raise ParseError(f"unsupported body literal: {literal}")
            if literal.sign == 0:
                positive_body.append(str(literal.atom))
            elif literal.sign == 1:
                negative_body.append(str(literal.atom))
            else:
                raise ParseError(f"double negation not supported: {literal}")

        rules.append(Rule(head, frozenset(positive_body), frozenset(negative_body), is_choice))

    ast.parse_string(source, visit_statement)
    return Program(tuple(rules))


def parse_program_file(path: str) -> Program:
    with open(path) as program_file:
        return parse_program(program_file.read())


def omit_atoms(program: Program, omitted: Iterable[str]) -> Program:
    omitted_atoms = frozenset(omitted)
    kept_rules: list[Rule] = []
    for rule in program.rules:
        if rule.head is not None and rule.head in omitted_atoms:
            continue
        if not (rule.positive_body | rule.negative_body) & omitted_atoms:
            kept_rules.append(rule)
            continue
        if rule.is_constraint:
            continue
        kept_rules.append(Rule(rule.head,
                               rule.positive_body - omitted_atoms,
                               rule.negative_body - omitted_atoms,
                               is_choice=True))
    return Program(tuple(kept_rules))


def find_answer_sets(program: Program, max_answer_sets: int = 0) -> list[frozenset[str]]:
    control = clingo.Control([str(max_answer_sets)])
    control.add("base", [], program.to_text())
    control.ground([("base", [])])
    answer_sets: list[frozenset[str]] = []
    control.solve(on_model=lambda model: answer_sets.append(
        frozenset(str(symbol) for symbol in model.symbols(shown=True))))
    return answer_sets


def is_satisfiable(program: Program) -> bool:
    return bool(find_answer_sets(program, max_answer_sets=1))

def is_spurious(
    program: Program,
    omitted: Iterable[str],
    abstract_answer_set: Iterable[str],
) -> bool:
    omitted_atoms = frozenset(omitted)
    answer_set = frozenset(abstract_answer_set)
    agreement_constraints = [
        Rule(None, frozenset(), frozenset({atom})) if atom in answer_set
        else Rule(None, frozenset({atom}), frozenset())
        for atom in sorted(program.atoms - omitted_atoms)
    ]
    return not is_satisfiable(Program(program.rules + tuple(agreement_constraints)))


@dataclass(frozen=True)
class AbstractionReport:
    omitted: frozenset[str]
    total_atoms: int
    abstract_answer_sets: list[frozenset[str]]
    spurious_answer_sets: list[frozenset[str]]

    @property
    def is_faithful(object) -> bool:
        return not object.spurious_answer_sets

    @property
    def compression(object) -> float:
        return len(object.omitted) / object.total_atoms if object.total_atoms else 0.0

    def summary(object) -> str:
        omitted_text = " ".join(sorted(object.omitted)) or "(none)"
        verdict = ("FAITHFUL" if object.is_faithful
                   else f"{len(object.spurious_answer_sets)} spurious")
        return (
            f"omitted {len(object.omitted)}/{object.total_atoms} atoms "
            f"({object.compression:.0%}): {omitted_text}\n"
            f"abstract answer sets: {len(object.abstract_answer_sets)}  ->  {verdict}"
        )


def evaluate_abstraction(program: Program, omitted: Iterable[str]) -> AbstractionReport:
    omitted_atoms = frozenset(omitted)
    abstract_answer_sets = find_answer_sets(omit_atoms(program, omitted_atoms))
    spurious_answer_sets = [answer_set for answer_set in abstract_answer_sets
                            if is_spurious(program, omitted_atoms, answer_set)]
    return AbstractionReport(omitted_atoms, len(program.atoms),
                             abstract_answer_sets, spurious_answer_sets)

RestorePolicy = Callable[
    [Program, frozenset, list, list], "list[str]"]


def restore_least_omittable(
    program: Program,
    omitted: frozenset[str],
    spurious_answer_sets: list[frozenset[str]],
    ranking: list[str],
) -> list[str]:
    return [atom for atom in reversed(ranking) if atom in omitted][:1]


@dataclass(frozen=True)
class RefinementResult:
    report: AbstractionReport
    iterations: int
    history: list[tuple[frozenset[str], int]]

    @property
    def converged(object) -> bool:
        return object.report.is_faithful


def refine_abstraction(
    program: Program,
    ranking: list[str],
    start_budget: int | None = None,
    policy: RestorePolicy = restore_least_omittable,
    max_iterations: int = 50,
) -> RefinementResult:
    if start_budget is None:
        start_budget = len(ranking) // 2
    omitted = frozenset(ranking[:max(0, start_budget)])
    history: list[tuple[frozenset[str], int]] = []
    iterations = 0
    while True:
        report = evaluate_abstraction(program, omitted)
        history.append((omitted, len(report.spurious_answer_sets)))
        if report.is_faithful or iterations >= max_iterations or not omitted:
            return RefinementResult(report, iterations, history)
        atoms_to_restore = [
            atom for atom in policy(program, omitted, report.spurious_answer_sets, ranking)
            if atom in omitted]
        if not atoms_to_restore:
            atoms_to_restore = restore_least_omittable(
                program, omitted, report.spurious_answer_sets, ranking)
        omitted = omitted - frozenset(atoms_to_restore)
        iterations += 1
