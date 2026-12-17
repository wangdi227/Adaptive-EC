"""Fix overfull equations introduced with the cost section."""

from pathlib import Path

TEX = Path(
    r"C:\Users\65091\Doubao\chats\2026-12-05\new-chat-1\Adaptive-EC-K-revision\paper\overleaf_ready\cas-dc-sample.tex"
)
text = TEX.read_text(encoding="utf-8")

old_comm = r"""\begin{equation}
\begin{aligned}
C^{\mathrm{leave}}_\ell&=\left(1+m_{\ell+1}\right)s_\ell, &
C^{\mathrm{fail}}_\ell&=\left(k_\ell+m_{\ell+1}\right)s_\ell=S^{(\ell)}\left(1+\frac{m_{\ell+1}}{k_\ell}\right),\\
C^{\mathrm{join}}_\ell&=\left(k_\ell+1\right)s_\ell\ \text{(missing row)}, &
C^{\mathrm{join}}_\ell&=2s_\ell\ \text{(replica)},
\end{aligned}
\label{eq:comm}
\end{equation}"""
new_comm = r"""\begin{equation}
\begin{aligned}
C^{\mathrm{leave}}_\ell&=\left(1+m_{\ell+1}\right)s_\ell,\\
C^{\mathrm{fail}}_\ell&=\left(k_\ell+m_{\ell+1}\right)s_\ell=S^{(\ell)}\!\left(1+\frac{m_{\ell+1}}{k_\ell}\right),
\end{aligned}
\label{eq:comm}
\end{equation}
a join moves $(k_\ell+1)s_\ell$ when it fills a missing row and $2s_\ell$ when it replicates one,"""
assert old_comm in text
text = text.replace(old_comm, new_comm, 1)

# the sentence after the equation must still read correctly
text = text.replace(
    """a join moves $(k_\\ell+1)s_\\ell$ when it fills a missing row and $2s_\\ell$ when it replicates one,
where the leave case reads one shard from its holder and the failure case reads $k_\\ell$ shards, i.e. the whole object, before re-encoding one shard.""",
    """a join moves $(k_\\ell+1)s_\\ell$ when it fills a missing row and $2s_\\ell$ when it replicates one.
The leave case reads one shard from its holder and the failure case reads $k_\\ell$ shards, i.e. the whole object, before re-encoding one shard.""",
    1,
)

old_amort = r"""\begin{equation}
\pi_c=\prod_{\ell=1}^{D_{max}}\frac{n_\ell}{N\left(\lambda_\ell+1\right)},\qquad
\bar C=\frac{\left(1+m_1\right)S_B}{k_0}+\pi_c\left(1+m_0\right)S_B .
\label{eq:amort}
\end{equation}"""
new_amort = r"""\begin{equation}
\begin{aligned}
\pi_c&=\prod_{\ell=1}^{D_{max}}\frac{n_\ell}{N\left(\lambda_\ell+1\right)},\\
\bar C&=\frac{\left(1+m_1\right)S_B}{k_0}+\pi_c\left(1+m_0\right)S_B .
\end{aligned}
\label{eq:amort}
\end{equation}"""
assert old_amort in text
text = text.replace(old_amort, new_amort, 1)

text = text.replace(
    r"X&=\{0,1,\dots,n-k-1\},\qquad Y=\{n-k,\dots,n-1\},",
    r"X&=\{0,1,\dots,n-k-1\},\quad Y=\{n-k,\dots,n-1\},",
    1,
)

TEX.write_text(text, encoding="utf-8")
print("equations re-flowed")
