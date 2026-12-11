from __future__ import annotations
import random
from collections import deque
from typing import Callable
from .core import Program
from .llm import llm_omission, llm_ranking


def occurrence_counts(program: Program) -> dict[str, int]:
    counts = {atom: 0 for atom in program.atoms}
    for rule in program.rules:
        for atom in rule.atoms:
            counts[atom] += 1
    return counts


def constraint_distance(program: Program) -> dict[str, int]:
    rules_deriving: dict[str, list] = {}
    for rule in program.rules:
        if rule.head is not None:
            rules_deriving.setdefault(rule.head, []).append(rule)

    distance: dict[str, int] = {}
    queue: deque[str] = deque()
    for rule in program.rules:
        if rule.is_constraint:
            for atom in rule.positive_body | rule.negative_body:
                if atom not in distance:
                    distance[atom] = 0
                    queue.append(atom)

    while queue:
        atom = queue.popleft()
        for rule in rules_deriving.get(atom, []):
            for body_atom in rule.positive_body | rule.negative_body:
                if body_atom not in distance:
                    distance[body_atom] = distance[atom] + 1
                    queue.append(body_atom)
    return distance


def random_ranking(program: Program, seed: int = 0) -> list[str]:
    atoms = sorted(program.atoms)
    return random.Random(seed).sample(atoms, len(atoms))


def frequency_ranking(program: Program, seed: int = 0) -> list[str]:
    counts = occurrence_counts(program)
    return sorted(program.atoms, key=lambda atom: (counts[atom], atom))


def dependency_ranking(program: Program, seed: int = 0) -> list[str]:
    distance = constraint_distance(program)
    counts = occurrence_counts(program)
    unreachable_distance = len(program.rules) + 1

    def sort_key(atom: str) -> tuple[int, int, str]:
        return (-distance.get(atom, unreachable_distance), counts[atom], atom)

    return sorted(program.atoms, key=sort_key)


def _budgeted_omission(ranking_function: Callable[[Program, int], list[str]]):
    def omission(program: Program, budget: int, seed: int = 0) -> frozenset[str]:
        return frozenset(ranking_function(program, seed)[:max(0, budget)])
    omission.__doc__ = ranking_function.__doc__
    return omission


random_omission = _budgeted_omission(random_ranking)
frequency_omission = _budgeted_omission(frequency_ranking)
dependency_omission = _budgeted_omission(dependency_ranking)


Heuristic = Callable[[Program, int, int], "frozenset[str]"]

HEURISTICS: dict[str, Heuristic] = {
    "random": random_omission,
    "frequency": frequency_omission,
    "dependency": dependency_omission,
    "llm": llm_omission,
}

Ranking = Callable[[Program, int], "list[str]"]

RANKINGS: dict[str, Ranking] = {
    "random": random_ranking,
    "frequency": frequency_ranking,
    "dependency": dependency_ranking,
    "llm": llm_ranking,
}

DESCRIPTIONS: dict[str, str] = {
    "random": "uniform random selection (null baseline)",
    "frequency": "fewest rule occurrences first (syntactic)",
    "dependency": "furthest from constraints first (structural)",
    "llm": "ranking proposed by a local LLM (Ollama)",
}
