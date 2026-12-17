import pandas as pd

pd.set_option("display.width", 260)
pd.set_option("display.max_rows", 500)
pd.set_option("display.max_columns", 40)

d = pd.read_csv("results/scaling_summary.csv")
for metric in ["write_latency_ms", "read_latency_ms", "storage_amplification"]:
    s = d[d.metric == metric]
    print("=" * 30, metric)
    for sweep in ["block_size", "node_count"]:
        sub = s[s.sweep == sweep]
        piv = sub.pivot_table(index=["block_size_mib", "node_count"], columns="method", values="mean")
        piv = piv.dropna(how="all", axis=1)
        print("--", sweep)
        print(piv.round(4))
        cols = [c for c in piv.columns if c]
        ad = "Tree-shaped Adaptive-EC"
        for c in cols:
            if c == ad:
                continue
            diff = (piv[ad] - piv[c]).abs()
            print(f"   max|Adaptive-{c}| = {diff.max():.6f}   ratio_max = {(piv[ad]/piv[c]).max():.6f}")
