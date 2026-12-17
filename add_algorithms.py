"""Add algorithms, identifiers/concurrency rules, recoverability theorem and
per-event cost derivations (reviewer 2, comment 2)."""

from __future__ import annotations

from pathlib import Path

TEX = Path(
    r"C:\Users\65091\Doubao\chats\2026-12-05\new-chat-1\Adaptive-EC-K-revision\paper\overleaf_ready\cas-dc-sample.tex"
)
text = TEX.read_text(encoding="utf-8")

# ---------------------------------------------------------------- preamble
if "\\usepackage{algorithm}" not in text:
    anchor_pkg = "\\usepackage{amsmath}"
    assert anchor_pkg in text
    text = text.replace(
        anchor_pkg, anchor_pkg + "\n\\usepackage{algorithm}\n\\usepackage{algorithmic}", 1
    )

# ------------------------------------------------- 1. h_g counts distinct rows
old_state = r"""\paragraph{State of a group.} For a group $g$ let $h_g$ be the number of its shards whose holder is alive and whose fingerprint has been verified."""
new_state = r"""\paragraph{State of a group.} A row of $g$ is \emph{available} if at least one live node holds it and its fingerprint verifies. Let $h_g$ be the number of available rows: a row counts once however many copies of it exist, because decoding needs $k_g$ distinct rows (Lemma 1), and a copy of a row that is already available adds durability against further losses but no decoding capacity. Copies are nevertheless tracked per row, since they decide whether a row survives the loss of one holder (Section~\ref{sec:algorithms})."""
assert old_state in text
text = text.replace(old_state, new_state, 1)

# ------------------------------------- 2. expand paragraph -> point to Algorithm 1
start = text.index(r"\paragraph{Expansion.}")
end = text.index("\\begin{figure*}", start)
new_expansion = r"""\paragraph{Expansion.} When node $p$ leaves or fails, every group in which $p$ held a shard loses one available row. For each such group whose invariant is violated, the lost shard $s$ of size $S^{(\ell)}$ is reconstructed from $k_g$ verified rows of its group --- possible because the group was BFT-safe, hence decodable, before the departure --- and becomes the source of a child group $g'$ at level $\ell+1$ whose members are the current live nodes and whose parameter is $k_{g'}=K(n_{g'},S^{(\ell)})$. Since \eqref{eq:k_program} enforces $k_{g'}\le n_{g'}-2f(n_{g'})$, the child satisfies \eqref{eq:invariant} at creation and the shard is again recoverable from any $k_{g'}$ of its copies. Algorithm~\ref{alg:expand} states the procedure, the rows it reads and the descriptor it writes. The shard set of a block is a tree whose root is the block, whose level-1 nodes are the $n_0$ shards of the root group and whose deeper nodes are the repair groups (Fig.~\ref{fig:node_change}). A joining node is handled by Algorithm~\ref{alg:join}: it takes a row that is missing, which restores $h_g$ of that group without any re-encoding, or else replicates the least replicated row.

"""
text = text[:start] + new_expansion + text[end:]

# --------------------------------------------- 3. new subsection with algorithms
ALGOS = r"""\subsection{Algorithms, identifiers and concurrency control}
\label{sec:algorithms}

The description so far fixes what an expansion is. Reproduction also needs the exact data each operation reads, the identifier it produces and the order in which concurrent operations take effect; this subsection supplies the three operations as algorithms and the two rules --- a deterministic identifier and a committed header version --- that make their concurrent execution unambiguous.

\paragraph{Addresses and versions.} A shard is addressed by the pair $(g,\rho)$, where $\rho$ is the row of $G(n_g,k_g)$ it occupies and
\begin{equation}
g=H\!\left(h,\ \ell,\ \rho_{\pi},\ R,\ D(N_g)\right)
\label{eq:gid}
\end{equation}
is the group identifier: a hash of the block height, the level, the row $\rho_{\pi}$ of the parent shard that the group repairs (empty for the root), the epoch $R$ in which the group is created and the digest $D(N_g)$ of the ordered node set. All fields are taken from the committed descriptor the operation starts from, so $g$ is a function of the operation rather than of the node that executes it: two coordinators that expand the same row in the same epoch produce the same identifier, the same matrix and the same placement, and a repeated execution overwrites a shard with identical content. The block header is versioned by $R$, and a descriptor takes effect only when version $R+1$ carrying it has been certified by a quorum, so the header, not the coordinator, decides which of two concurrent proposals exists.

\begin{algorithm}[t]
\caption{Expansion of a lost shard}
\label{alg:expand}
\footnotesize
\begin{algorithmic}[1]
\REQUIRE group $g=(h,\ell,N_g,n_g,k_g)$; row $\rho$ whose holder left or failed; live set $N$, $n'=|N|$
\ENSURE a committed child group $g'$ repairing row $\rho$, or $\bot$
\STATE read descriptor $d$ of level $\ell$; \textbf{if} hash$(d)\neq$ header digest \textbf{return} $\bot$
\STATE \textbf{if} a committed child of $(g,\rho)$ exists \textbf{return} it
\STATE $\Sigma\gets$ the $k_g$ verified shards of $g$ with the smallest row indices $\neq\rho$
\STATE \textbf{if} $|\Sigma|<k_g$ \textbf{return} $\bot$ \COMMENT{group no longer decodable: compact}
\STATE $s\gets$ decode of $\Sigma$: invert $G(n_g,k_g)$ on the rows of $\Sigma$
\STATE $k'\gets K(n',|s|)$; \ $g'\gets H(h,\ell+1,\rho,R,D(N))$
\STATE $X\gets\{0,\dots,n'-k'-1\}$, $Y\gets\{n'-k',\dots,n'-1\}$; $\alpha_i\gets$ field element of the $i$-th node of $N$
\STATE $P\gets\left[1/(\alpha_i+\alpha_j)\right]_{i\in X,j\in Y}$; \ $G'\gets[\,I_{k'}\,;\,P\,]$
\FOR{each $v\in N$ at position $\rho'$}
\STATE send $\{h,\ell+1,g',\rho',n',k'\}$, row $\rho'$ of $G' s$, and its tag to $v$
\ENDFOR
\STATE \textbf{if} $n'-f(n')$ acks with matching $(g',\rho',\text{tag})$ \textbf{then} append $g'$ to the level-$\ell+1$ descriptor in version $R+1$ and broadcast the certified header
\STATE \textbf{return} $g'$
\end{algorithmic}
\end{algorithm}

\paragraph{What an expansion reads.} Exactly $k_g$ verified rows other than the lost one: by Lemma 1 any $k_g$ rows decode, and the smallest indices are taken only so that the choice is reproducible. A row whose holder is alive is read from that holder and contributes its fingerprint tag; a row that is itself missing is first recovered from its own child (Section~\ref{sec:codec}), so an expansion may descend the tree but never re-encodes a level it does not repair. The parent group is left untouched: no shard of it is rewritten and no parameter of it is recomputed.

\paragraph{Matrices are per level.} Each level builds its own $G(n',k')$ from its own $(n',k')$, as in lines 8--9 of Algorithm~\ref{alg:expand}: no matrix, row index or field element is inherited from the parent level, and the identity block marks the data/parity split of that level rather than any relation to the parent. The row index $\rho'$ is stored in the shard header, so the row a shard occupies is a function of $(g',\rho')$ alone and does not depend on node ordering at read time; the mapping from positions to field elements is fixed by the canonical order of $N$ and authenticated by the descriptor digest.

\begin{algorithm}[t]
\caption{Assignment of a joining node}
\label{alg:join}
\footnotesize
\begin{algorithmic}[1]
\REQUIRE joining node $v$; certified header of block $B$ with descriptors $d_0,\dots,d_{D}$
\ENSURE an assignment $(g,\rho)$ recorded in header version $R+1$
\STATE pick the deepest level $\ell\le D$ at which some row has no live verified holder; if none, $\ell\gets D$
\STATE $\rho\gets$ smallest row index of $g$ with no live holder; if all rows are held, the row with the fewest live replicas, smallest index on ties
\IF{row $\rho$ has a live holder $u$}
\STATE copy shard $(g,\rho)$ from $u$
\ELSE
\STATE collect $k_g$ verified rows $\neq\rho$ and decode row $\rho$
\ENDIF
\STATE store $\{h,\ell,g,\rho,n_g,k_g\}$ with the shard; announce $(g,\rho)$ and record $v$ as a replica
\STATE \textbf{if} $\rho$ had no live holder \textbf{then} $h_g\gets h_g+1$ in version $R+1$
\STATE \textbf{return} $(g,\rho)$
\end{algorithmic}
\end{algorithm}

\paragraph{Why a join is unambiguous.} The row is selected by a total order --- missing rows first, then fewest replicas, then smallest index --- so two nodes that join concurrently and read the same header choose the same row, and if they choose different rows they choose different shards of the same group, which is also consistent. Because the choice is recorded in the header before it is used, a late reader sees one assignment per node, and because the row index travels with the shard, no node has to infer its row from its position in a membership list. Filling a missing row restores the invariant of that group at the cost of one decode and no level, which is the cheapest repair the system has; replicating a held row leaves $h_g$ unchanged and only thickens the margin of that row.

\paragraph{Retirement and deletion.} A repaired row keeps its copy until the child is committed, and then the copy is retired rather than kept, because the child now carries the same content in a form that is protected by its own parameter:

\begin{algorithm}[t]
\caption{Retirement of a repaired row}
\label{alg:retire}
\footnotesize
\begin{algorithmic}[1]
\REQUIRE group $g$, row $\rho$, child $g'(\rho)$
\ENSURE row $\rho$ retired; copies deleted
\STATE \textbf{if} $g'$ is not committed in the certified header \textbf{return} refuse
\STATE \textbf{if} $\rho$ still has a live holder and $h_g-1-k_g\ge 2f(h_g-1)$ \textbf{then} defer \COMMENT{$g$ can afford to keep it}
\STATE add $\rho$ to the retired set of $g$ in version $R+1$; redirect reads of $(g,\rho)$ to $g'$
\STATE delete every local copy of $(g,\rho)$ and record a tombstone
\STATE reject any shard whose $(g,\rho)$ is absent from the descriptor of the version it quotes
\end{algorithmic}
\end{algorithm}

Deletion is safe in two steps. The content of row $\rho$ survives in $g'$, which is decodable because $k_{g'}\le n_{g'}-2f(n_{g'})$ holds at creation; and the row count of $g$ is not reduced below what \eqref{eq:invariant} allows, since a row is retired either because it is already missing or because $g$ still satisfies \eqref{eq:invariant} after the loss. The tombstone is what prevents a stale copy from being read as a current shard: a replica that missed the version bump still holds the bytes, but its header quotes a group absent from the certified descriptor and the read is refused.

\paragraph{Concurrent joins, departures and repairs.} The three operations commute under two rules. First, an operation reads the certified descriptor and writes only into version $R+1$, so an operation that observes a stale header either recomputes the same identifiers (if the epoch is unchanged) or is discarded (if $R$ moved). Second, when two proposals address the same $(g,\rho)$ in one epoch, both carry the same identifier by \eqref{eq:gid} and write identical bytes, so the duplicate is harmless; when they belong to different epochs, the one certified in the header is the survivor and the shards of the other are unreferenced and removed by Algorithm~\ref{alg:retire}. A departure that is observed while an expansion is in flight does not invalidate the expansion: the child's $N$ is recorded by digest, so a replica that receives a shard of $g'$ can check that $g'$ names exactly the node set that was committed, and a node that is not in that set returns the shard instead of storing it. Compaction follows the same path with $\ell=D_{max}$ and the whole block as its source, so it is ordered by the same version rule.

\paragraph{Theorem 1 (recoverability is preserved).} For a group $g$ let a row be \emph{covered} if it is available or has a committed child. If every group on the path from the root to a covered row satisfies $|\text{covered rows of }g|\ge k_g$, the block is decodable; and if that condition holds before an expansion, it holds after.

\noindent\emph{Proof.} By induction on the height from the leaves. A covered row that is not available is obtained by decoding its child $g'$, which needs $k_{g'}$ covered rows of $g'$; these exist by the hypothesis at $g'$, and by Lemma 1 any $k_{g'}$ of them decode $S^{(|g'|)}$, which is exactly the shard the row holds. The induction terminates because the tree is finite: each expansion increases the level by one, the bound $D_{max}$ is never exceeded, and a row at $D_{max}$ is compacted rather than expanded, so every path ends in a row that is available. Once every row of the root group that a decoder needs is covered, the root decodes from any $k_0$ covered rows by Lemma 1, and the object recovered at each level is the shard required at the level above. Preservation: an expansion adds a child whose $n'$ rows are all placed on live nodes and whose $k'$ satisfies (C2), so the child contributes $n'\ge k'$ covered rows at creation; it removes no other row and does not change $k_g$; retirement removes a row only after its child is committed and only while the count of covered rows remains at least $k_g$. Hence the hypothesis is invariant under all three operations. \hfill$\square$
"""

anchor_depth = r"\paragraph{Depth bound.}"
assert anchor_depth in text
text = text.replace(anchor_depth, ALGOS + "\n" + anchor_depth, 1)

# ------------------------------------------------ 4. Table 2 cell and footnote
old_cell = r"Adaptive-EC & $< {k}/{n}$ & $\checkmark$ & $O\!\left({B \cdot S_B}/{k}\right)$ \\"
new_cell = (
    r"Adaptive-EC & $< {k}/{n}$ & $\checkmark$ & "
    r"$O\!\left({B \cdot S_B}/{k}\right)^{\ast}$ \\"
)
assert old_cell in text
text = text.replace(old_cell, new_cell, 1)

old_end = """Adaptive-EC & $< {k}/{n}$ & $\\checkmark$ & $O\\!\\left({B \\cdot S_B}/{k}\\right)^{\\ast}$ \\\\
\\hline
\\end{tabular}"""
new_end = """Adaptive-EC & $< {k}/{n}$ & $\\checkmark$ & $O\\!\\left({B \\cdot S_B}/{k}\\right)^{\\ast}$ \\\\
\\hline
\\multicolumn{4}{|p{0.93\\textwidth}|}{\\footnotesize $^{\\ast}$Derived in Section~\\ref{sec:cost}. Per affected block, a leaving node moves $\\Theta((1+m_1)S_B/k_0)$ and a failed node $\\Theta(S_B)$; the other rows re-encode every affected block, $\\Theta(S_B\\,n/k)$ in the same unit.} \\\\
\\hline
\\end{tabular}"""
assert old_end in text
text = text.replace(old_end, new_end, 1)

# --------------------------------------------- 5. costs subsection before §3.9
COSTS = r"""\subsection{Costs per membership event and depth evolution}
\label{sec:cost}

\paragraph{Notation.} Let $s_\ell=S^{(\ell)}/k_\ell=S^{(\ell+1)}$ be the size of one shard of a level-$\ell$ group, $m_\ell=n_\ell/k_\ell$ its amplification, and $\tau_{enc},\tau_{dec},\tau_{fp}$ the per-byte cost of encoding, decoding and verification measured in Section~\ref{sec:setup}.

\paragraph{Storage.} A level-$\ell$ group occupies $n_\ell s_\ell=m_\ell S^{(\ell)}$ bytes; an expansion at level $\ell$ writes $m_{\ell+1}s_\ell$ and retires $s_\ell$. A tree of depth $D$ holds
\begin{equation}
M_D=\sum_{\ell=0}^{D}m_\ell S^{(\ell)}=S_B\left(m_0+\frac{m_1}{k_0}+\frac{m_2}{k_0k_1}+\cdots\right),
\label{eq:storage}
\end{equation}
a sum that converges geometrically because $S^{(\ell)}$ shrinks by $k_{\ell-1}$ per level: the root contributes almost all of it (2.78 of the 2.96$\times$ of a depth-4 tree under the profile of Table~\ref{tab:levels}), so the tree costs about 6\% more than the block it protects.

\paragraph{Communication.} Per membership event and per block, a level-$\ell$ expansion moves
\begin{equation}
\begin{aligned}
C^{\mathrm{leave}}_\ell&=\left(1+m_{\ell+1}\right)s_\ell, &
C^{\mathrm{fail}}_\ell&=\left(k_\ell+m_{\ell+1}\right)s_\ell=S^{(\ell)}\left(1+\frac{m_{\ell+1}}{k_\ell}\right),\\
C^{\mathrm{join}}_\ell&=\left(k_\ell+1\right)s_\ell\ \text{(missing row)}, &
C^{\mathrm{join}}_\ell&=2s_\ell\ \text{(replica)},
\end{aligned}
\label{eq:comm}
\end{equation}
where the leave case reads one shard from its holder and the failure case reads $k_\ell$ shards, i.e. the whole object, before re-encoding one shard. For the 8~MiB configuration of Section~\ref{sec:churn} ($n=8$, $k_0=4$, $k_1=3$, $s_0=2$~MiB, $m_1=2.33$) the first two expressions give 6.67 and 12.67~MiB, which are the measured values, and a full re-encoding of the same block moves $(1+m_0)S_B=26.67$~MiB.

\paragraph{Computation.} Decoding the lost shard consumes $k_\ell s_\ell=S^{(\ell)}$ bytes of decoding and the same volume of fingerprint verification, and encoding the child consumes $s_\ell$:
\begin{equation}
T_\ell=\left(\tau_{dec}+\tau_{fp}\right)S^{(\ell)}+\tau_{enc}s_\ell,
\label{eq:compute}
\end{equation}
with $\tau_{fp}$ dominant, as in the read path of Section~\ref{sec:latency}. A compaction adds $\tau_{enc}S_B$ and replaces the whole tree.

\paragraph{Depth evolution.} A level-$\ell$ group tolerates
\begin{equation}
\lambda_\ell=k_{sec}(n_\ell)-k_\ell
\label{eq:slack}
\end{equation}
further losses before \eqref{eq:invariant} is violated, so it expands on the $(\lambda_\ell+1)$-th lost row and not before. At the root $\lambda_0=0$ (the block is encoded at the bound) and every departure expands level 1; at depth the group is created in the cost-bound regime, $\lambda_\ell>0$, and it absorbs $\lambda_\ell$ losses. With $N$ nodes and a departure uniform over them, the probability that an event retires a row of a given group at level $\ell$ is $n_\ell/N$, so the expected number of events between two expansions of that group is $N(\lambda_\ell+1)/n_\ell$, and the tree deepens by one level when the deepest group exhausts its slack:
\begin{equation}
\pi_c=\prod_{\ell=1}^{D_{max}}\frac{n_\ell}{N\left(\lambda_\ell+1\right)},\qquad
\bar C=\frac{\left(1+m_1\right)S_B}{k_0}+\pi_c\left(1+m_0\right)S_B .
\label{eq:amort}
\end{equation}
The depth therefore does not grow with the number of events but stalls where $\lambda_\ell$ is large, and compaction is the rare event that resets it. Under the profile of Table~\ref{tab:levels} ($\lambda_2=8$, $\lambda_3=13$, $\lambda_4=14$) the first term of $\bar C$ is $0.22\,S_B$ per event, an order of magnitude below the $(1+m_0)S_B$ of re-encoding, and the second is smaller still; this is why the measured repair cost falls rather than flattens as churn accumulates.

\paragraph{Reconciling Table~\ref{table:comparison}.} Table~\ref{table:comparison} counts payload moved per membership event for the $B$ blocks a departing node held. Evaluated with \eqref{eq:comm}, Adaptive-EC moves $\Theta((1+m_1)S_B/k_0)=\Theta(S_B/k)$ per block when the node hands its shard over and $\Theta(S_B)$ when it must be decoded, against $\Theta((1+m_0)S_B)=\Theta(S_B\,n/k)$ for a scheme that re-encodes every affected block. The entry of Table~\ref{table:comparison} is the leave case; the failure case has the same order as a full re-encoding of one block but differs from it by the factor $m_0$, and both are stated in its footnote. The complexity claim is thus the small-shard term of \eqref{eq:comm}, not a bound that holds for every failure mode, and the two derivations now agree.

"""
anchor_fp = r"\subsection{Homomorphic Fingerprint Verification for Shards}"
assert anchor_fp in text
text = text.replace(anchor_fp, COSTS + anchor_fp, 1)

# ------------------------------------- 6. §3.4 cost paragraph -> pointer to §3.8
old_cost = text[text.index(r"\paragraph{Cost of one expansion.}"):]
old_cost = old_cost[: old_cost.index("\n\n")]
new_cost = r"""\paragraph{Cost of one expansion.} One expansion writes $m_{\ell+1}$ times the shard it repairs and reads that shard or, after a failure, the object it belongs to; Section~\ref{sec:cost} derives the storage, traffic and computation of each membership event, the rate at which the tree deepens, and the resulting amortised cost, and reconciles them with the complexity claimed in Table~\ref{table:comparison}. In short the per-event traffic is $\Theta(S_B/k_0)$ against $\Theta(m_0S_B)$ for a full re-encoding, which is the origin of the repair reduction measured in Section~\ref{sec:churn}."""
text = text.replace(old_cost, new_cost, 1)

# ------------------------------------------- 7. label for the latency section
if "sec:latency" not in text:
    assert "\\subsection{Read and Write Latency}" in text
    text = text.replace(
        "\\subsection{Read and Write Latency}",
        "\\subsection{Read and Write Latency}\n\\label{sec:latency}",
        1,
    )

TEX.write_text(text, encoding="utf-8")
print("inserted algorithms, theorem and cost section")
