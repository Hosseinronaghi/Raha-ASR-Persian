"""Token-and-Duration Transducer loss (Xu et al. 2023, arXiv 2304.06795), pure PyTorch (2026-11-15).

Same definition as NeMo's TDTLossNumba: from state (t, u) a token y[u] moves to (t + d, u + 1) for any duration d,
a blank moves to (t + d, u) for d > 0, and the utterance ends with a blank that lands exactly on t = T.
Token/blank log-probs come from a log-softmax over the label logits minus sigma (logit under-normalization);
duration log-probs from a log-softmax over the duration logits.

The alpha recursion runs over frames with all (utterance, label position) states at once; the d = 0 token moves inside
a frame are a linear recurrence over u, solved with logcumsumexp. It runs in float64 (cheap: B x U per frame).
tdt_joint_loss() computes the joiner per chunk of utterances (gradients taken per chunk at once), over each
utterance's allowed vocabulary only, so the full (B, T, U, V) logits are never held at once."""
import torch

NEG = -1.0e30


def tdt_loss(logits, dur_logits, labels, t_lens, u_lens, blank, durations, sigma=0.0):
    """logits (B, T, U+1, V), dur_logits (B, T, U+1, D), labels (B, U) int64, t_lens/u_lens (B,).
    Returns the per-utterance negative log-likelihood (B,) in float32."""
    B, T, U1, V = logits.shape
    U = U1 - 1
    durations = list(durations)
    assert durations[0] == 0 and durations[1] == 1 and durations == sorted(durations), durations
    lse = torch.logsumexp(logits.float(), dim=-1)  # (B, T, U+1)
    blk = (logits[..., blank].float() - lse - sigma).double()
    lab = labels.clamp(min=0)
    if U > 0:
        tok = (torch.gather(logits[:, :, :U, :], 3, lab[:, None, :, None].expand(B, T, U, 1)).squeeze(3).float()
               - lse[:, :, :U] - sigma).double()  # tok[b, t, u] = log P(y[u] | t, u)
    else:
        tok = blk.new_zeros(B, T, 0)
    dlp = torch.log_softmax(dur_logits.float(), dim=-1).double()  # (B, T, U+1, D)
    neg = blk.new_full((B, 1), NEG)
    alphas = []  # alphas[t]: (B, U+1)
    for t in range(T):
        parts = []
        if t == 0:
            start = blk.new_full((B, U1), NEG)
            start[:, 0] = 0.0
            parts.append(start)
        for i, d in enumerate(durations):
            if d == 0 or t - d < 0:
                continue
            a = alphas[t - d]
            parts.append(a + blk[:, t - d] + dlp[:, t - d, :, i])  # blank, stays at u
            if U > 0:  # token y[u-1] from (t - d, u - 1) to (t, u)
                parts.append(torch.cat([neg, a[:, :U] + tok[:, t - d] + dlp[:, t - d, :U, i]], 1))
        rest = torch.logsumexp(torch.stack(parts), 0) if len(parts) > 1 else parts[0]
        if U > 0:  # within-frame token moves (d = 0): alpha[u] = logaddexp(rest[u], alpha[u-1] + w[u])
            w = tok[:, t] + dlp[:, t, :U, 0]  # (B, U): weight of the move u -> u + 1 at frame t
            C = torch.cat([blk.new_zeros(B, 1), torch.cumsum(w, 1)], 1)  # C[u] = sum of w[0..u-1]
            alpha = C + torch.logcumsumexp(rest - C, 1)
        else:
            alpha = rest
        alphas.append(alpha)
    A = torch.stack(alphas, 1)  # (B, T, U+1)
    ub = u_lens.long()
    fin = []
    for i, d in enumerate(durations):
        if d == 0:
            continue
        tt = t_lens.long() - d
        ok = tt >= 0
        tc = tt.clamp(min=0)
        bi = torch.arange(B, device=A.device)
        v = A[bi, tc, ub] + blk[bi, tc, ub] + dlp[bi, tc, ub, i]
        fin.append(torch.where(ok, v, torch.full_like(v, NEG)))
    return (-torch.logsumexp(torch.stack(fin), 0)).float()
