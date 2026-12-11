from __future__ import annotations

import json

from .core import Program, parse_program

STRATEGIES = ("initial", "example", "cot")

_OMISSION_EXPLANATION = """Quick background on how we abstract a program. We pick a set A of atoms
and leave them out:
  - rules whose head is in A are dropped,
  - constraints that mention any atom of A are dropped,
  - in every other rule we just strip the A atoms from the body, and the head
    turns into a free choice {head}.
The catch is that the smaller program can end up with answer sets the original
never had. We call those "spurious" answer sets."""

RANKING_SYSTEM = f"""I'm working on simplifying ground, propositional Answer Set Programs
(clingo syntax) and could use your help.

{_OMISSION_EXPLANATION} What I'm after is an abstraction that
drops as many atoms as possible while adding few or, ideally, no spurious answer sets.

Could you rank all the atoms for me? Put first the ones I can leave out with the
least loss of precision, and last the ones the program really depends on."""

RESTORE_SYSTEM = f"""I'm refining an abstraction of a ground Answer Set Program (clingo syntax)
and could use your help.

{_OMISSION_EXPLANATION}
Below I list the spurious answer sets I'm currently getting, written over the atoms
that are still in the program. To get rid of them, I want to put some of the
omitted atoms back.

Which omitted atoms should I restore? List the most important one first, and keep
the list as short as you can. Please only pick atoms that are actually in the
omitted set."""

_CHAIN_OF_THOUGHT_SUFFIX = (
    "\n\nBefore you answer, think it through step by step in the "
    "\"reasoning\" field: which rules depend on which atoms, and what "
    "changes if an atom is left out. Then give your answer.")


_STRING_LIST_SCHEMA = {"type": "array", "items": {"type": "string"}}
RANKING_SCHEMA = {"type": "object", "properties": {"ranking": _STRING_LIST_SCHEMA},
                  "required": ["ranking"]}
RESTORE_SCHEMA = {"type": "object", "properties": {"restore": _STRING_LIST_SCHEMA},
                  "required": ["restore"]}


def _add_reasoning_field(schema: dict) -> dict:
    properties = {"reasoning": {"type": "string"}, **schema["properties"]}
    return {"type": "object", "properties": properties,
            "required": ["reasoning", *schema["required"]]}


_RANKING_EXAMPLES = [
    ("p :- not q.\nq :- not p.\nr :- not s.\ns :- not r.\n"
     "x :- p, r.\ny :- q.\nz :- s, not x.",
     ["y", "q", "p", "z", "s", "r", "x"]),
    ("p :- not q.\nq :- not p.\na :- p.\nb :- q.\n:- b.",
     ["a", "p", "q", "b"]),
    ("p :- not q.\nq :- not p.\na :- b.\nb :- a.\na :- p.",
     ["q", "p", "a", "b"]),
]

_RESTORE_EXAMPLES = [
    ("p :- not q.\nq :- not p.\na :- p.\nb :- q.\n:- b.",
     ["b"], [["q"]], ["b"]),
    ("p :- not q.\nq :- not p.\na :- b.\nb :- a.\na :- p.",
     ["p"], [[], ["a", "b", "q"]], ["p"]),
]


def _normalized_text(source: str) -> str:
    return parse_program(source).to_text()


def _pick_examples(examples: list, program: Program, count: int = 2) -> list:
    target_text = program.to_text()
    return [example for example in examples
            if _normalized_text(example[0]) != target_text][:count]


def _ranking_user_message(program_text: str, atoms: list[str]) -> str:
    return (f"Here's the program:\n{program_text}\n\n"
            f"It has {len(atoms)} atoms: {', '.join(atoms)}\n\n"
            'Please reply with JSON {"ranking": [...]} that lists every atom exactly '
            "once, starting with the one that's safest to leave out.")


def _restore_user_message(program_text: str, omitted: list[str],
                          spurious_answer_sets: list[list[str]], max_shown: int = 3) -> str:
    shown_answer_sets = sorted(spurious_answer_sets)[:max_shown]
    answer_sets_text = "\n".join("  {" + ", ".join(answer_set) + "}"
                                 for answer_set in shown_answer_sets)
    if len(spurious_answer_sets) > max_shown:
        answer_sets_text += f"\n  ... and {len(spurious_answer_sets) - max_shown} more"
    return (f"Here's the original program:\n{program_text}\n\n"
            f"I left out these atoms (A): {', '.join(omitted)}\n\n"
            f"The abstraction has {len(spurious_answer_sets)} spurious answer set(s):\n"
            f"{answer_sets_text}\n\n"
            'Please reply with JSON {"restore": [...]} listing the omitted atoms '
            "you'd put back.")


def _validate_strategy(strategy: str) -> None:
    if strategy not in STRATEGIES:
        raise ValueError(f"unknown strategy {strategy!r}; choose from {STRATEGIES}")


def ranking_request(program: Program, strategy: str) -> tuple[list[dict], dict]:
    _validate_strategy(strategy)
    system_prompt = RANKING_SYSTEM + (_CHAIN_OF_THOUGHT_SUFFIX if strategy == "cot" else "")
    schema = RANKING_SCHEMA
    messages = [{"role": "system", "content": system_prompt}]
    if strategy == "example":
        for source, ranking in _pick_examples(_RANKING_EXAMPLES, program):
            example_text = _normalized_text(source)
            example_atoms = sorted(parse_program(source).atoms)
            messages += [
                {"role": "user", "content": _ranking_user_message(example_text, example_atoms)},
                {"role": "assistant", "content": json.dumps({"ranking": ranking})}]
    elif strategy == "cot":
        schema = _add_reasoning_field(RANKING_SCHEMA)
    messages.append({"role": "user",
                     "content": _ranking_user_message(program.to_text(),
                                                      sorted(program.atoms))})
    return messages, schema


def restore_request(program: Program, omitted: frozenset[str],
                    spurious_answer_sets: list[frozenset[str]],
                    strategy: str) -> tuple[list[dict], dict]:
    _validate_strategy(strategy)
    system_prompt = RESTORE_SYSTEM + (_CHAIN_OF_THOUGHT_SUFFIX if strategy == "cot" else "")
    schema = RESTORE_SCHEMA
    messages = [{"role": "system", "content": system_prompt}]
    if strategy == "example":
        for source, example_omitted, example_spurious, atoms_to_restore in _pick_examples(
                _RESTORE_EXAMPLES, program):
            messages += [
                {"role": "user", "content": _restore_user_message(
                    _normalized_text(source), example_omitted, example_spurious)},
                {"role": "assistant", "content": json.dumps({"restore": atoms_to_restore})}]
    elif strategy == "cot":
        schema = _add_reasoning_field(RESTORE_SCHEMA)
    messages.append({"role": "user", "content": _restore_user_message(
        program.to_text(), sorted(omitted),
        sorted(sorted(answer_set) for answer_set in spurious_answer_sets))})
    return messages, schema
