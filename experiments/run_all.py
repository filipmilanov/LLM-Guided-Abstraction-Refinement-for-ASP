from __future__ import annotations

import argparse
import csv
import time
from pathlib import Path

from heuristics import llm
from heuristics.baselines import RANKINGS
from heuristics.core import find_answer_sets, omit_atoms, parse_program_file, refine_abstraction
from heuristics.prompts import STRATEGIES

ROOT_DIR = Path(__file__).resolve().parent.parent
BENCHMARKS_DIR = ROOT_DIR / "benchmarks"
RESULTS_CSV = ROOT_DIR / "results" / "runs.csv"

COLUMNS = [
    "program", "class", "size", "difficulty", "atoms",
    "ranking", "policy", "strategy", "model", "temperature", "seed",
    "valid", "llm_fallbacks", "start_budget", "iterations", "converged",
    "initial_spurious", "final_spurious", "omitted", "omitted_frac",
    "solve_time_s", "loop_time_s", "llm_time_s",
    "prompt_tokens", "completion_tokens", "error",
]
RUN_KEY_COLUMNS = ["program", "ranking", "policy", "strategy", "model", "temperature", "seed"]


def build_run_grid(benchmarks: list[dict], random_seed_count: int, llm_seed_count: int,
                   strategies: list[str]) -> list[dict]:
    run_grid = []
    for benchmark in benchmarks:
        def add_run(ranking, policy, strategy, seed):
            run_grid.append({"program": benchmark, "ranking": ranking, "policy": policy,
                             "strategy": strategy, "seed": seed})
        add_run("none", "none", "", 0)
        for seed in range(random_seed_count):
            add_run("random", "baseline", "", seed)
        for ranking in ("frequency", "dependency"):
            add_run(ranking, "baseline", "", 0)
        for strategy in strategies:
            for seed in range(llm_seed_count):
                for ranking in ("random", "frequency", "dependency"):
                    add_run(ranking, "llm", strategy, seed)
                add_run("llm", "baseline", strategy, seed)
                add_run("llm", "llm", strategy, seed)
    return run_grid


def execute_run(run_spec: dict, model: str, temperature: float) -> dict:
    benchmark = run_spec["program"]
    program = parse_program_file(str(BENCHMARKS_DIR / benchmark["file"]))
    atom_count = len(program.atoms)
    row = {"valid": True, "llm_fallbacks": 0, "prompt_tokens": 0,
           "completion_tokens": 0, "llm_time_s": 0.0}

    loop_start_time = time.perf_counter()
    if run_spec["ranking"] == "none":
        find_answer_sets(program)
        row.update(start_budget=0, iterations=0, converged=True,
                   initial_spurious=0, final_spurious=0, omitted=0,
                   omitted_frac=0.0, solve_time_s=time.perf_counter() - loop_start_time,
                   loop_time_s=time.perf_counter() - loop_start_time)
        return row

    strategy = run_spec["strategy"] or "initial"
    seed = run_spec["seed"]
    if run_spec["ranking"] == "llm":
        proposal = llm.propose_ranking(program, seed, strategy=strategy)
        ranking = proposal.ranking
        row["valid"] = proposal.is_valid
        row["prompt_tokens"] += proposal.prompt_tokens
        row["completion_tokens"] += proposal.completion_tokens
        row["llm_time_s"] += proposal.seconds
    else:
        ranking = RANKINGS[run_spec["ranking"]](program, seed)

    llm_policy = None
    if run_spec["policy"] == "llm":
        llm_policy = llm.LLMRestorePolicy(seed, strategy=strategy)
    start_budget = atom_count // 2
    result = (refine_abstraction(program, ranking, start_budget, llm_policy) if llm_policy
              else refine_abstraction(program, ranking, start_budget))
    loop_time = time.perf_counter() - loop_start_time

    if llm_policy:
        row["llm_fallbacks"] = llm_policy.fallbacks
        row["valid"] = row["valid"] and llm_policy.fallbacks == 0
        row["prompt_tokens"] += llm_policy.prompt_tokens
        row["completion_tokens"] += llm_policy.completion_tokens
        row["llm_time_s"] += llm_policy.seconds

    final_omitted = result.report.omitted
    solve_start_time = time.perf_counter()
    find_answer_sets(omit_atoms(program, final_omitted))
    row.update(
        start_budget=start_budget, iterations=result.iterations,
        converged=result.converged, initial_spurious=result.history[0][1],
        final_spurious=len(result.report.spurious_answer_sets),
        omitted=len(final_omitted),
        omitted_frac=round(len(final_omitted) / atom_count, 4),
        solve_time_s=time.perf_counter() - solve_start_time, loop_time_s=loop_time)
    return row


def load_completed_run_keys() -> set[tuple]:
    if not RESULTS_CSV.exists():
        return set()
    with open(RESULTS_CSV, newline="") as results_file:
        return {tuple(row[column] for column in RUN_KEY_COLUMNS)
                for row in csv.DictReader(results_file)}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--programs", nargs="*", help="benchmark names, e.g. coloring-05")
    parser.add_argument("--strategies", nargs="*", default=list(STRATEGIES),
                        choices=STRATEGIES)
    parser.add_argument("--seeds-random", type=int, default=20)
    parser.add_argument("--seeds-llm", type=int, default=3)
    parser.add_argument("--temperature", type=float, default=0.7,
                        help="LLM sampling temperature (at 0 all seeds give the same answer)")
    parser.add_argument("--model", default=llm.DEFAULT_MODEL)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)

    llm.MODEL, llm.TEMPERATURE = args.model, args.temperature
    with open(BENCHMARKS_DIR / "index.csv", newline="") as index_file:
        benchmarks = list(csv.DictReader(index_file))
    if args.programs:
        benchmarks = [benchmark for benchmark in benchmarks
                      if benchmark["file"].removesuffix(".lp") in args.programs]

    run_grid = build_run_grid(benchmarks, args.seeds_random, args.seeds_llm, args.strategies)
    completed_keys = load_completed_run_keys()

    def run_key(run_spec):
        return (run_spec["program"]["file"].removesuffix(".lp"), run_spec["ranking"],
                run_spec["policy"], run_spec["strategy"], args.model,
                str(args.temperature), str(run_spec["seed"]))

    pending_runs = [run_spec for run_spec in run_grid if run_key(run_spec) not in completed_keys]
    print(f"{len(run_grid)} runs in the grid, {len(run_grid) - len(pending_runs)} already done, "
          f"{len(pending_runs)} to do")
    if args.dry_run or not pending_runs:
        return 0

    RESULTS_CSV.parent.mkdir(exist_ok=True)
    is_new_file = not RESULTS_CSV.exists()
    start_time = time.time()
    with open(RESULTS_CSV, "a", newline="") as results_file:
        writer = csv.DictWriter(results_file, fieldnames=COLUMNS)
        if is_new_file:
            writer.writeheader()
        for run_number, run_spec in enumerate(pending_runs, 1):
            benchmark = run_spec["program"]
            row = {"program": benchmark["file"].removesuffix(".lp"),
                   "class": benchmark["class"],
                   "size": benchmark["size"], "difficulty": benchmark["difficulty"],
                   "atoms": benchmark["atoms"], "ranking": run_spec["ranking"],
                   "policy": run_spec["policy"], "strategy": run_spec["strategy"],
                   "model": args.model, "temperature": args.temperature,
                   "seed": run_spec["seed"], "error": ""}
            try:
                row.update(execute_run(run_spec, args.model, args.temperature))
            except Exception as error:
                row.update(valid=False, error=f"{type(error).__name__}: {error}")
            writer.writerow(row)
            results_file.flush()
            elapsed_seconds = time.time() - start_time
            remaining_seconds = elapsed_seconds / run_number * (len(pending_runs) - run_number)
            print(f"[{run_number}/{len(pending_runs)}] {row['program']} "
                  f"{row['ranking']}/{row['policy']}"
                  f"/{row['strategy'] or '-'}/s{row['seed']}  "
                  f"it={row.get('iterations', '-')} spur={row.get('final_spurious', '-')}  "
                  f"elapsed {elapsed_seconds / 60:.1f}m eta {remaining_seconds / 60:.1f}m",
                  flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
