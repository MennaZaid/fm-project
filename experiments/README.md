# Experiments

Code for the report items and the alternatives study. These scripts use numpy and
matplotlib; `run.py` itself uses only the standard library.

| File | What it is |
|---|---|
| `gen.py` | Clustered random netlist generator: `python experiments/gen.py N [SEED] > file.txt` |
| `alternatives.py` | Kernighan–Lin on the clique-expanded graph, spectral bisection (Fiedler vector by power iteration, optional FM refinement), simulated annealing |
| `report.py` | Runs everything and writes `results/` |

## Run

From the repository root:

```
python experiments/report.py PATH/TO/tests/fm/visible/part40.txt
```

Output in `experiments/results/`:

- `summary.md`: all numbers (report items 1–5 and the alternatives table)
- `pass_trace.png` / `.csv`: cut after every move of one pass on part40, with the kept prefix
- `pass_scaling.png`: pass time with gain buckets and with a plain scan, 250 to 4000 cells
- `alternatives.png`: cut and run time of every method against netlist size

Every method is scored by the hypergraph cut (`fm.cut_size`), so graph-based methods are
judged on the real metric.

## References

- B. W. Kernighan and S. Lin, "An efficient heuristic procedure for partitioning graphs," *Bell System Technical Journal*, 49(2), 1970.
- C. M. Fiduccia and R. M. Mattheyses, "A linear-time heuristic for improving network partitions," *Proc. 19th DAC*, 1982.
- A. Pothen, H. D. Simon and K.-P. Liou, "Partitioning sparse matrices with eigenvectors of graphs," *SIAM J. Matrix Anal. Appl.*, 11(3), 1990.
- S. Kirkpatrick, C. D. Gelatt and M. P. Vecchi, "Optimization by simulated annealing," *Science*, 220(4598), 1983.
- G. Karypis, R. Aggarwal, V. Kumar and S. Shekhar, "Multilevel hypergraph partitioning: applications in VLSI domain," *Proc. 34th DAC*, 1997.
