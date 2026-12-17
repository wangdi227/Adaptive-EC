"""Move the level-profile table (tab:levels) and its numbers from Section 3
(design) into Section 4.3 (evaluation)."""

from __future__ import annotations

from pathlib import Path

TEX = Path(
    r"C:\Users\65091\Doubao\chats\2026-12-05\new-chat-1\Adaptive-EC-K-revision\paper\overleaf_ready\cas-dc-sample.tex"
)

text = TEX.read_text(encoding="utf-8")

# ---------------------------------------------------------------- 1. depth bound
old_depth = text[text.index(r"\paragraph{Depth bound.}"):]
old_depth = old_depth[: old_depth.index("\n\n")]
new_depth = r"""\paragraph{Depth bound.} Each expansion adds one level, and the size of the object handled at level $\ell$ is $S^{(\ell)}=\lceil S^{(\ell-1)}/k_{\ell}\rceil$. Since $\kappa$ grows with $S$ (Proposition 1), the parameters of consecutive levels move towards the cost-bound regime: the encoded object becomes small enough that the cost optimum rather than the security bound fixes $k_\ell$, and the per-level amplification $n_\ell/k_\ell$ therefore rises with depth. Because the object shrinks by a factor $k_\ell$ at every level, the growth is geometric in the number of levels and must be bounded. Adaptive-EC therefore caps the depth at a deployment parameter $D_{max}$; when a shard at level $D_{max}$ is lost, the block is compacted instead --- it is decoded and re-encoded as a new root group with $\left(n,K(n,S_B)\right)$. The bound converts an unbounded growth of layer redundancy into a single full re-encoding, and it is the only place where Adaptive-EC re-encodes a whole block. Section~\ref{sec:kselect} quantifies the profile for a concrete deployment and fixes $D_{max}$ from it."""
assert old_depth.count("D_{max}") >= 2
text = text.replace(old_depth, new_depth, 1)

# ------------------------------------------------------- 2. cost of one expansion
old_cost = r"""Because $S^{(\ell)}$ shrinks geometrically, the first expansion of a 100~MiB block over 50 nodes costs about $2.9\times5.56=16$~MiB instead of $278$~MiB, which is the origin of the repair reduction measured in Section~\ref{sec:churn}."""
new_cost = r"""Because $S^{(\ell)}$ shrinks by a factor $k_\ell$ at every level, one expansion costs a fraction $1/k_\ell$ of the block it belongs to, multiplied by the amplification $n_{\ell+1}/k_{\ell+1}$ of the new layer; the profile of Section~\ref{sec:kselect} puts this more than an order of magnitude below a full re-encoding, which is the origin of the repair reduction measured in Section~\ref{sec:churn}."""
assert old_cost in text
text = text.replace(old_cost, new_cost, 1)

# ------------------------------------------------------------- 3. cut the table
start = text.index(r"\begin{table*}[t]" + "\n" + r"\caption{Parameters of the encoding groups")
end = text.index(r"\end{table*}", start) + len(r"\end{table*}")
table_block = text[start:end]
text = text[:start] + text[end:]
# tidy the blank lines left behind
text = text.replace("\n\n\n\\paragraph{Cost of one expansion.}", "\n\n\\paragraph{Cost of one expansion.}")

# ------------------------------------------- 4. §4.3: drop the detailed numbers
old_ref = r"""Inside the tree the same effect appears without changing any weight: Table~\ref{tab:levels} shows that the object re-encoded at level 2 is 327~KiB, below $S^{*}(48)$, so $k_2=10$ against $k_{sec}(48)=18$, and deeper levels use $k=3$ and $k=2$."""
new_ref = r"""Inside the tree the same effect appears without changing any weight, as Table~\ref{tab:levels} shows."""
assert old_ref in text
text = text.replace(old_ref, new_ref, 1)

# ------------------------------- 5. §4.3: insert the profile paragraph + table
anchor = "\\begin{figure}\n\t\\centering\n\t\\includegraphics[width=.95\\columnwidth]{Fig6.pdf}"
assert anchor in text
profile = (
    "\n\n\\paragraph{The rule inside the tree.} "
    "Table~\\ref{tab:levels} follows one path of the tree for a deployment with $n_0=50$ and "
    "$S_B=100$~MiB, assuming that one shard is lost and one expansion is made at every level. "
    "The block is encoded at the bound ($k_0=18$) and the first repair group is still "
    "security-bound ($k_1=17$); from level 2 on the encoded object is 327~KiB, below "
    "$S^{*}(48)$, so the cost optimum governs and $k_2=10$, $k_3=3$, $k_4=2$ against "
    "$k_{sec}=18,17,16$. The per-level amplification rises from 2.78$\\times$ to 23$\\times$ "
    "without any change of weight: what moves $k_\\ell$ away from the bound is the object size "
    "alone. This is the quantitative form of the depth bound of Section~\\ref{sec:tree}, and it "
    "fixes $D_{max}=4$: at that depth the layer holds only 0.25~MiB, so a further level would add "
    "a factor of redundancy for a negligible saving in repair traffic. In the repair experiments "
    "of Section~\\ref{sec:churn} every expansion stops at level 1, so the bound is not reached "
    "there; it exists to keep the tree finite under repeated churn of the same shard."
    "\n\n" + table_block + "\n\n"
)
text = text.replace(anchor, profile + anchor, 1)

TEX.write_text(text, encoding="utf-8")
print("moved table, updated §3.4 and §4.3")
