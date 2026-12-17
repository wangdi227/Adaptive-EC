import matplotlib
matplotlib.use("Agg")
import make_fig_matched as m

m.fig_latency("write_latency_ms", "Fig8(a).pdf", "Write latency (s)")
m.fig_latency("read_latency_ms", "Fig8(b).pdf", "Read latency (s)")
print("ok", m.OUT)
