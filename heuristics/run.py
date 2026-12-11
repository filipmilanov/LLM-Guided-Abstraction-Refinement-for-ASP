from __future__ import annotations
import argparse
import sys
from .baselines import DESCRIPTIONS, HEURISTICS, RANKINGS
from . import llm, prompts
from .core import evaluate_abstraction, parse_program_file, refine_abstraction


def _print_answer_sets(answer_sets, max_shown: int) -> None:
    for answer_set in sorted(sorted(atoms) for atoms in answer_sets)[:max_shown]:
        print(f"      {{{', '.join(answer_set)}}}" if answer_set else "      {} (empty)")
    if len(answer_sets) > max_shown:
        print(f"      ... and {len(answer_sets) - max_shown} more")


def _print_llm_proposal(program, seed) -> None:
    proposal = llm.propose_ranking(program, seed)
    status = ("valid" if proposal.is_valid
              else f"INVALID ({proposal.error}) -> omitting nothing")
    print(f"  llm proposal: {status}; attempts {proposal.attempts}, "
          f"{proposal.prompt_tokens}+{proposal.completion_tokens} tokens, "
          f"{proposal.seconds:.1f}s")
    if proposal.is_valid:
        print(f"  llm ranking: {' '.join(proposal.ranking)}")


def run_single_heuristic(path, heuristic_name, budget, seed, max_shown):
    program = parse_program_file(path)
    omitted = HEURISTICS[heuristic_name](program, budget, seed)
    report = evaluate_abstraction(program, omitted)

    print(f"heuristic: {heuristic_name}  -- {DESCRIPTIONS[heuristic_name]}")
    if heuristic_name == "llm":
        _print_llm_proposal(program, seed)
    print(report.summary())
    if report.spurious_answer_sets:
        print(f"  spurious answer sets ({len(report.spurious_answer_sets)}):")
        _print_answer_sets(report.spurious_answer_sets, max_shown)
    return report


def run_refinement(path, heuristic_name, start_budget, seed, max_iterations,
                   policy_name="baseline"):
    program = parse_program_file(path)
    ranking = RANKINGS[heuristic_name](program, seed)
    if start_budget is None:
        start_budget = len(program.atoms) // 2
    if policy_name == "llm":
        llm_policy = llm.LLMRestorePolicy(seed)
        result = refine_abstraction(program, ranking, start_budget, llm_policy, max_iterations)
    else:
        llm_policy = None
        result = refine_abstraction(program, ranking, start_budget,
                                    max_iterations=max_iterations)

    print(f"heuristic: {heuristic_name}  -- {DESCRIPTIONS[heuristic_name]}")
    if heuristic_name == "llm":
        _print_llm_proposal(program, seed)
    print(f"refinement from budget {start_budget}, restore policy: {policy_name}")
    for step, (omitted, spurious_count) in enumerate(result.history):
        print(f"  step {step}: omitted {len(omitted):>2}  "
              f"{' '.join(sorted(omitted)) or '(none)':<28} spurious {spurious_count}")
    verdict = "converged" if result.converged else "NOT converged"
    print(f"{verdict} after {result.iterations} refinement step(s)")
    if llm_policy is not None:
        print(f"  llm policy: {llm_policy.decisions} decision(s), "
              f"{llm_policy.fallbacks} fallback(s), "
              f"{llm_policy.prompt_tokens}+{llm_policy.completion_tokens} tokens, "
              f"{llm_policy.seconds:.1f}s")
    print(result.report.summary())
    return result


def run_comparison(path, budget, seed, max_shown, repeat=1):
    program = parse_program_file(path)
    print(f"{path}: {len(program.atoms)} atoms, {len(program.rules)} rules, "
          f"budget {budget}\n")
    print(f"{'heuristic':<12} {'omitted':<28} {'abstract':>9} {'spurious':>9}")
    print("-" * 62)
    reports = {}
    for heuristic_name in HEURISTICS:
        omitted = HEURISTICS[heuristic_name](program, budget, seed)
        report = evaluate_abstraction(program, omitted)
        reports[heuristic_name] = report
        verdict = ("0 (faithful)" if report.is_faithful
                   else str(len(report.spurious_answer_sets)))
        print(f"{heuristic_name:<12} {' '.join(sorted(omitted)):<28} "
              f"{len(report.abstract_answer_sets):>9} {verdict:>9}")

    if repeat > 1:
        spurious_counts = []
        for random_seed in range(repeat):
            omitted = HEURISTICS["random"](program, budget, random_seed)
            spurious_counts.append(
                len(evaluate_abstraction(program, omitted).spurious_answer_sets))
        faithful_runs = sum(1 for count in spurious_counts if count == 0)
        print(f"\nrandom over {repeat} seeds: "
              f"mean {sum(spurious_counts) / len(spurious_counts):.1f} "
              f"spurious, min {min(spurious_counts)}, max {max(spurious_counts)}, "
              f"faithful {faithful_runs}/{repeat} ({faithful_runs / repeat:.0%})")

    if max_shown:
        for heuristic_name, report in reports.items():
            if report.spurious_answer_sets:
                print(f"\nspurious under {heuristic_name} "
                      f"({len(report.spurious_answer_sets)}):")
                _print_answer_sets(report.spurious_answer_sets, max_shown)
    return reports


def run_budget_sweep(path, seed):
    program = parse_program_file(path)
    atom_count = len(program.atoms)
    print(f"{path}: {atom_count} atoms, {len(program.rules)} rules")
    print("spurious answer sets by budget (* = faithful)\n")
    header = "".join(f"{budget:>5}" for budget in range(1, atom_count + 1))
    print(f"{'budget':<12}{header}")
    print("-" * (12 + 5 * atom_count))
    faithful_by_heuristic: dict[str, list[bool]] = {}
    for heuristic_name in HEURISTICS:
        cells, faithful_flags = [], []
        for budget in range(1, atom_count + 1):
            omitted = HEURISTICS[heuristic_name](program, budget, seed)
            report = evaluate_abstraction(program, omitted)
            faithful_flags.append(report.is_faithful)
            cells.append("   *" + " " if report.is_faithful
                         else f"{len(report.spurious_answer_sets):>5}")
        faithful_by_heuristic[heuristic_name] = faithful_flags
        print(f"{heuristic_name:<12}{''.join(cells)}")

    print("\nFaithful prefix (largest b with budgets 1..b all faithful):")
    for heuristic_name in HEURISTICS:
        faithful_prefix = 0
        for is_faithful in faithful_by_heuristic[heuristic_name]:
            if not is_faithful:
                break
            faithful_prefix += 1
        print(f"  {heuristic_name:<12} {faithful_prefix}/{atom_count} atoms "
              f"({faithful_prefix / atom_count:.0%})")

    print(
        "\nNote: faithfulness is not monotone in the omission set, and omitting\n"
        "*every* atom is always faithful (the abstraction collapses to the empty\n"
        "answer set, which every concrete answer set projects onto). So 'maximise\n"
        "atoms omitted subject to faithful' has a degenerate optimum -- compression\n"
        "alone is not a usable objective. The prefix above is reported instead, and\n"
        "a real objective needs a set of query atoms that must be preserved."
    )


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("program", help="path to a ground .lp file")
    parser.add_argument("-H", "--heuristic", choices=sorted(HEURISTICS), default="dependency")
    parser.add_argument("-b", "--budget", type=int, default=None,
                        help="number of atoms to omit (default 1; with --refine, "
                             "half the atoms)")
    parser.add_argument("-s", "--seed", type=int, default=0,
                        help="seed for the random heuristic (default 0)")
    parser.add_argument("--compare", action="store_true", help="run all three heuristics")
    parser.add_argument("--sweep", action="store_true",
                        help="run all heuristics at every budget")
    parser.add_argument("--refine", action="store_true",
                        help="run the refinement loop; -b is the starting budget "
                             "(default: half the atoms)")
    parser.add_argument("--policy", choices=["baseline", "llm"], default="baseline",
                        help="with --refine, who picks the atoms to restore (default baseline)")
    parser.add_argument("--max-iters", type=int, default=50,
                        help="with --refine, cap on refinement steps (default 50)")
    parser.add_argument("--model", default=None,
                        help=f"Ollama model for -H llm (default {llm.DEFAULT_MODEL})")
    parser.add_argument("--strategy", choices=prompts.STRATEGIES, default="initial",
                        help="prompt strategy for -H llm and --policy llm (default initial)")
    parser.add_argument("--show", type=int, default=5,
                        help="max spurious answer sets to print (default 5, 0 to hide)")
    parser.add_argument("--repeat", type=int, default=1,
                        help="with --compare, average the random heuristic over N seeds")
    args = parser.parse_args(argv)

    if args.model:
        llm.MODEL = args.model
    llm.STRATEGY = args.strategy

    if args.refine:
        run_refinement(args.program, args.heuristic, args.budget, args.seed, args.max_iters,
                       args.policy)
    elif args.sweep:
        run_budget_sweep(args.program, args.seed)
    elif args.compare:
        run_comparison(args.program, args.budget or 1, args.seed, args.show, args.repeat)
    else:
        run_single_heuristic(args.program, args.heuristic, args.budget or 1, args.seed,
                             args.show)
    return 0


if __name__ == "__main__":
    sys.exit(main())
