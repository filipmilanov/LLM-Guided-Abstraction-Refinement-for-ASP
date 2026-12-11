# ASP Omission-Based Abstraction

Bachelor thesis project. I try to decide which atoms to leave out of an Answer
Set Programming (ASP) program so the abstraction stays precise (few or no
*spurious* answer sets). I compare simple heuristics (random, frequency,
dependency) with a local LLM with prompt strategies (initial, example and COT) that picks the atoms.

## Milestones

| | Milestone                                                   | Status      |
|---|-------------------------------------------------------------|-------------|
| M1 | Environment and ASP basics                                  | Done        |
| M2 | Omission abstraction, spurious check, refinement loop       | Done        |
| M3 | Baseline heuristics (random, frequency, dependency)         | Done        |
| M4 | LLM heuristic (via Ollama)                                  | Done        |
| M5 | Prompt strategies (initial, example, CoT)                   | Done        |
| M6 | Benchmark suite (15 programs)                               | Done        |
| M7 | Experiments (Run all programs with all configs) (1020 runs) | In Progress |
| M8 | Write-up                                                    | To do       |

## Requirements

- macOS, Python 3.11 (3.9+ might work, I only tried 3.11)
- `clingo` (Python package, plus the CLI if you want to run the examples)
- Python packages: `clingo`, `httpx`, `pandas`, `numpy`
- [Ollama](https://ollama.com) with the model `qwen2.5-coder:7b-instruct-q4_K_M`
  (about 4.7 GB). Only needed for new LLM calls, not if `cache/` is there.

```sh
brew install python clingo ollama
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
ollama serve                                       # separate terminal
ollama pull qwen2.5-coder:7b-instruct-q4_K_M
```

## How to run it

Always from the project folder with the venv on (`source .venv/bin/activate`).

**1. Try one program** (omit 3 atoms with a heuristic and see if it's faithful):

```sh
python -m heuristics.run examples/03-coloring.lp -H frequency -b 3
```

`FAITHFUL` means no spurious answer sets. Otherwise it prints how many.
Use `-H random|frequency|dependency|llm`, `--compare` to see all of them in
one table, `--refine` to run the refinement loop.

**2. Make the benchmarks** (they are already in the repo):

The 15 benchmark programs are the ones that I used for my experiments.
index.csv is a documentation of the programs.
If you want to add new programs, put them in `benchmarks/` and run:

```sh
python -m experiments.run_all
```
This will check the difference between the new programs and the old ones, and run the new ones. It will also update `index.csv` with the new programs.

**3. Run the whole experiment** (every heuristic x strategy x seed on all 15 programs):

```sh
python -m experiments.run_all
```

It writes one row per run to `results/runs.csv`. It skips runs that are
already there, so you can stop and continue. LLM answers are cached in
`cache/`, so a re-run does not call the model again. Add `--dry-run` to only
see how many runs are left.

## Layout

```
examples/      small ASP programs to play with (Learning ASP and clingo - not relevat for the experiments)
benchmarks/    The 15 benchmark programs
heuristics/    core logic, baselines, LLM client, prompts, CLI
experiments/   run_all.py (the runs)
results/       runs.csv,
cache/         saved LLM answers
```

Timings in `runs.csv` change on every run, everything else should stay the same
when using the cache.

## Reproducibility

`cache/` and `resutls/` folders are pushed in order for you to be able to reproduce the results without calling the LLM again. The cache contains the LLM answers that were used in the experiments. If you want to run the experiments yourself, you can delete the `cache/` folder and the program will call the LLM again, but the answers may differ slightly due to the nature of LLMs. The `results/` folder contains the output of the experiments. You can use the `results/runs.csv` file to see the raw data of each run.

## Tools
- **Claude**
  - **Brainstorming:** Mostly early design questions. For example, whether I could
    use a local LLM (Ollama + qwen2.5-coder:7b) instead of a paid API key. That is the setup
    I ended up using.
  - **Python rewrite and style:** I wrote the first versions of the Python scripts myself (syntax errors and later in time bugs). I then used an AI to rewrite and clean them up (structure, naming, error
    handling). I reviewed the rewritten code and tested it. 
  - **Results:** After I found something interesting in the results, I asked AI to help me visualize it.
- **[RAWGraphs](https://rawgraphs.io/)** 
  - I analyzed the results table (`results/runs.csv`) myself and made charts from it with the tool.

## Results and how I got them
The best approach in my experiments is **`llm+baseline` with the `initial` prompt**.
  - The LLM ranks the atoms once, the top half of the ranking is omitted, and then the
  baseline policy (`restore_least_omittable` in `heuristics/core.py`) puts back one
  atom per step (the one the LLM ranked least safe to omit) until there are no
  spurious answer sets left.
    - Table with results: why llm+baseline is better than dependancy:
    - |program|class|size|difficulty|atoms|ranking|policy|strategy|model|temperature|seed|valid|llm_fallbacks|start_budget|iterations|converged|initial_spurious|final_spurious|omitted|omitted_frac|solve_time_s|loop_time_s|llm_time_s|prompt_tokens|completion_tokens|error|
      |---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
      |coloring-10|coloring|10|large|30|llm|baseline|initial|qwen2.5-coder:7b-instruct-q4_K_M|0.7|0|True|0|15|0|True|0|0|15|0.5|0.0006877079722471535|6.93619854201097|6.879944958|887|143||
      |coloring-10|coloring|10|large|30|dependency|baseline||qwen2.5-coder:7b-instruct-q4_K_M|0.7|0|True|0|15|12|True|472|0|3|0.1|0.003634417022112757|8.087144582998008|0.0|0|0||
      |coloring-10|coloring|10|large|30|llm|baseline|initial|qwen2.5-coder:7b-instruct-q4_K_M|0.7|1|True|0|15|0|True|0|0|15|0.5|0.0006059170118533075|6.436976584023796|6.397336625|887|130||
      |coloring-10|coloring|10|large|30|dependency|baseline||qwen2.5-coder:7b-instruct-q4_K_M|0.7|0|True|0|15|12|True|472|0|3|0.1|0.003634417022112757|8.087144582998008|0.0|0|0||
      |coloring-10|coloring|10|large|30|llm|baseline|initial|qwen2.5-coder:7b-instruct-q4_K_M|0.7|2|True|0|15|0|True|0|0|15|0.5|0.0005995000246912241|6.342506667017005|6.302338916|887|127||
      |coloring-10|coloring|10|large|30|dependency|baseline||qwen2.5-coder:7b-instruct-q4_K_M|0.7|0|True|0|15|12|True|472|0|3|0.1|0.003634417022112757|8.087144582998008|0.0|0|0||
      |reachability-10|reachability|10|medium|28|llm|baseline|initial|qwen2.5-coder:7b-instruct-q4_K_M|0.7|0|True|0|14|0|True|0|0|14|0.5|0.0008171669906005263|5.19621595798526|5.161387792|571|118||
      |reachability-10|reachability|10|medium|28|dependency|baseline||qwen2.5-coder:7b-instruct-q4_K_M|0.7|0|True|0|14|1|True|10|0|13|0.4643|0.0003943339688703418|0.013900833029765636|0.0|0|0||
      |reachability-10|reachability|10|medium|28|llm|baseline|initial|qwen2.5-coder:7b-instruct-q4_K_M|0.7|1|True|0|14|0|True|0|0|14|0.5|0.000826000003144145|5.193109749990981|5.159082833|571|118||
      |reachability-10|reachability|10|medium|28|dependency|baseline||qwen2.5-coder:7b-instruct-q4_K_M|0.7|0|True|0|14|1|True|10|0|13|0.4643|0.0003943339688703418|0.013900833029765636|0.0|0|0||
      |reachability-10|reachability|10|medium|28|llm|baseline|initial|qwen2.5-coder:7b-instruct-q4_K_M|0.7|2|True|0|14|0|True|0|0|14|0.5|0.0008118330151773989|5.319906999997329|5.282106125|571|123||
      |reachability-10|reachability|10|medium|28|dependency|baseline||qwen2.5-coder:7b-instruct-q4_K_M|0.7|0|True|0|14|1|True|10|0|13|0.4643|0.0003943339688703418|0.013900833029765636|0.0|0|0||
      |support-03|support|3|small|12|llm|baseline|initial|qwen2.5-coder:7b-instruct-q4_K_M|0.7|0|True|0|6|0|True|0|0|6|0.5|0.00045245804358273745|2.6111397499917075|2.586138833|388|52||
      |support-03|support|3|small|12|dependency|baseline||qwen2.5-coder:7b-instruct-q4_K_M|0.7|0|True|0|6|3|True|6|0|3|0.25|0.00013233302161097527|0.0051275420119054615|0.0|0|0||
      |support-03|support|3|small|12|llm|baseline|initial|qwen2.5-coder:7b-instruct-q4_K_M|0.7|1|True|0|6|0|True|0|0|6|0.5|0.0004563330439850688|2.614983332983684|2.590599834|388|52||
      |support-03|support|3|small|12|dependency|baseline||qwen2.5-coder:7b-instruct-q4_K_M|0.7|0|True|0|6|3|True|6|0|3|0.25|0.00013233302161097527|0.0051275420119054615|0.0|0|0||
      |support-03|support|3|small|12|llm|baseline|initial|qwen2.5-coder:7b-instruct-q4_K_M|0.7|2|True|0|6|0|True|0|0|6|0.5|0.00036754203028976917|2.6893710829899646|2.666318291|388|55||
      |support-03|support|3|small|12|dependency|baseline||qwen2.5-coder:7b-instruct-q4_K_M|0.7|0|True|0|6|3|True|6|0|3|0.25|0.00013233302161097527|0.0051275420119054615|0.0|0|0||
      |support-06|support|6|medium|24|llm|baseline|initial|qwen2.5-coder:7b-instruct-q4_K_M|0.7|0|True|0|12|0|True|0|0|12|0.5|0.0005167500348761678|4.885064375004731|4.864248291|541|112||
      |support-06|support|6|medium|24|dependency|baseline||qwen2.5-coder:7b-instruct-q4_K_M|0.7|0|True|0|12|6|True|64|0|6|0.25|0.0003052500542253256|0.08463508397107944|0.0|0|0||
      |support-06|support|6|medium|24|llm|baseline|initial|qwen2.5-coder:7b-instruct-q4_K_M|0.7|1|True|0|12|0|True|0|0|12|0.5|0.0006124579813331366|4.515096082992386|4.484665708|541|99||
      |support-06|support|6|medium|24|dependency|baseline||qwen2.5-coder:7b-instruct-q4_K_M|0.7|0|True|0|12|6|True|64|0|6|0.25|0.0003052500542253256|0.08463508397107944|0.0|0|0||
      |support-06|support|6|medium|24|llm|baseline|initial|qwen2.5-coder:7b-instruct-q4_K_M|0.7|2|True|0|12|0|True|0|0|12|0.5|0.0005389579455368221|4.525102291023359|4.493612667|541|100||
      |support-06|support|6|medium|24|dependency|baseline||qwen2.5-coder:7b-instruct-q4_K_M|0.7|0|True|0|12|6|True|64|0|6|0.25|0.0003052500542253256|0.08463508397107944|0.0|0|0||
      |support-10|support|10|large|40|llm|baseline|initial|qwen2.5-coder:7b-instruct-q4_K_M|0.7|0|True|0|20|0|True|0|0|20|0.5|0.0005720410263165832|7.250436666014139|7.219476625|760|168||
      |support-10|support|10|large|40|dependency|baseline||qwen2.5-coder:7b-instruct-q4_K_M|0.7|0|True|0|20|10|True|1221|0|10|0.25|0.0015277910279110074|2.6159224589937367|0.0|0|0||
      |support-10|support|10|large|40|llm|baseline|initial|qwen2.5-coder:7b-instruct-q4_K_M|0.7|1|True|0|20|0|True|0|0|20|0.5|0.0011965419980697334|8.634032167028636|8.535210167|760|214||
      |support-10|support|10|large|40|dependency|baseline||qwen2.5-coder:7b-instruct-q4_K_M|0.7|0|True|0|20|10|True|1221|0|10|0.25|0.0015277910279110074|2.6159224589937367|0.0|0|0||
      |support-10|support|10|large|40|llm|baseline|initial|qwen2.5-coder:7b-instruct-q4_K_M|0.7|2|True|0|20|0|True|0|0|20|0.5|0.0005670419777743518|6.954386500001419|6.922280833|760|158||
      |support-10|support|10|large|40|dependency|baseline||qwen2.5-coder:7b-invalid|0.7|0|True|0|20|10|True|1221|0|10|0.25|0.0015277910279110074|2.6159224589937367|0.0|0|0||

What I take from this:
- The LLM works best for **ranking** atoms, not for deciding what to restore. When the
  LLM also picks the restore steps (`+llm` policies), its answers are often unusable
  and the loop has to fall back to the baseline.
- The simple `initial` prompt did better than `example` and `CoT`.
- The gain over the dependency heuristic is real but moderate
- Dependency+baseline is almost as good, deterministic and needs no model.

### How I developed this project
1. **Learning ASP and clingo**
  - I read the `guide.pdf` from my supervisor.
  - In parallel, I worked through the programs in `examples/`.
  - I removed atoms from the examples by hand to see how to omit atoms and still pass the clingo check.
2. **Choosing the heuristics**
  - As agreed with my supervisor, I wanted 3 heuristics for omitting atoms.
  - Online research on the most common ones turned up little. A few articles mentioned **frequency** and **dependency**.
  - I added **random** as a third heuristic and baseline. If another heuristic or the LLM can't beat random, it isn't worth using.
3. **Implementation**
  - `run.py`: I started here so I could test each heuristic on its own.
  - `core.py`: while implementing, I saw I needed one shared script. It parses the programs and holds the general omission rules, the refinement loop and the spurious check. All heuristics and the LLM use it.
  - Random and frequency were straightforward. For dependency, I had to find a way to determine the depth of a dependency.
4. **LLM heuristic**
  - Loading the Ollama model and configuring it was easy, because I had some experience with it.
  - A poor prompt could make the results look spurious, so I researched prompt strategies. I ended up with 3: `initial`, `example` and `CoT`.
5. **Running the experiments**
  - `run_all.py` runs all heuristics and the LLM on all benchmarks and saves the results to a CSV file.
  - I added a cache for the LLM answers, so re-running the experiments doesn't call the model again.