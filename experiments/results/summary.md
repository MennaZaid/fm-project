# Report results (part40)

1. One pass from a random start: cut 64 -> 7, best prefix = 18 of 40 moves (pass_trace.png)
2. Cut after each pass of one run: 64 -> 7
3. 20 random balanced starts: best 5, median 6.0, worst 7; mean time per start 1.7 ms, total 0.03 s
4. Hypergraph FM: 5 cut nets.  Graph FM on the clique expansion: 10 cut edges, which is 5 cut nets of the real netlist.
   The graph model charges a k-pin net up to floor(k/2)*ceil(k/2) times, so it prefers to keep big nets whole even when cutting one big net would save several small ones.
5. Pass time, gain buckets vs plain scan (one pass from a random start):
   | cells | pins | buckets (s) | scan (s) |
   |---|---|---|---|
   | 250 | 1324 | 0.004 | 0.008 |
   | 500 | 2603 | 0.009 | 0.033 |
   | 1000 | 5220 | 0.023 | 0.108 |
   | 2000 | 10343 | 0.039 | 0.390 |
   | 4000 | 20657 | 0.089 | 1.503 |

Alternatives: hypergraph cut (time in s)
| method | part40 | gen100 | gen200 | gen500 | gen1000 |
|---|---|---|---|---|---|
| FM (multi-start) | 5 (0.16) | 2 (0.48) | 2 (1.07) | 5 (3.47) | 22 (7.84) |
| FM (1 start) | 5 (0.00) | 9 (0.00) | 9 (0.01) | 13 (0.03) | 26 (0.11) |
| KL on clique graph | 5 (0.00) | 17 (0.00) | 8 (0.01) | 32 (0.12) | skipped |
| Spectral | 30 (0.22) | 19 (0.02) | 25 (0.02) | 19 (0.14) | 25 (0.56) |
| Spectral + FM | 6 (0.02) | 6 (0.02) | 3 (0.03) | 4 (0.15) | 9 (0.56) |
| Simulated annealing | 6 (0.01) | 2 (0.01) | 4 (0.03) | 11 (0.09) | 48 (0.18) |
