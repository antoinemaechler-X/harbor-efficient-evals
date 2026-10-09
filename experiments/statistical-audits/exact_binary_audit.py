"""Classical exact finite-population intervals for binary stratified audits.

This is a baseline, not a new statistical method. Within each stratum the audit
coins must have the same probability. Conditional on the number audited, the
audited set is a uniform sample without replacement. Strata must be defined
before revealing audit labels. No optional stopping guarantee is claimed.
"""
from functools import lru_cache
from math import comb
import numpy as np


@lru_cache(maxsize=None)
def hypergeometric_interval(population, sampled, successes, alpha=0.05):
    """Invert two hypergeometric tails; return bounds on population successes."""
    N, n, k = population, sampled, successes
    if not (0 <= k <= n <= N) or not 0 < alpha < 1:
        raise ValueError('Require 0 <= successes <= sampled <= population.')
    if n == 0:
        return 0, N
    denominator = comb(N, n)

    def tail(K, upper):
        lo, hi = max(0, n-(N-K)), min(n, K)
        lo, hi = (max(lo, k), hi) if upper else (lo, min(hi, k))
        return sum(comb(K, x)*comb(N-K, n-x) for x in range(lo, hi+1))/denominator

    # Upper-tail probability increases with the unknown number of successes.
    lo, hi = k, N-n+k
    while lo < hi:
        mid = (lo+hi)//2
        if tail(mid, True) >= alpha/2:
            hi = mid
        else:
            lo = mid+1
    lower = lo
    # Lower-tail probability decreases with the unknown number of successes.
    lo, hi = k, N-n+k
    while lo < hi:
        mid = (lo+hi+1)//2
        if tail(mid, False) >= alpha/2:
            lo = mid
        else:
            hi = mid-1
    return lower, lo


def stratified_interval(strata, observed_labels, alpha=0.05):
    """Bonferroni-combine exact stratum bounds; missing labels are NaN.

    Caller must ensure equal independent audit probabilities within each
    stratum. Unequal probabilities require a different sampling calculation.
    """
    strata = np.asarray(strata)
    labels = np.atleast_2d(np.asarray(observed_labels, dtype=float))
    if strata.ndim != 1 or labels.shape[1:] != strata.shape or not len(strata):
        raise ValueError('Strata must match the label columns.')
    seen = labels[~np.isnan(labels)]
    if not np.all((seen == 0) | (seen == 1)):
        raise ValueError('Exact hypergeometric inversion requires binary labels.')
    groups = np.unique(strata)
    lower = np.zeros(len(labels)); upper = np.zeros(len(labels))
    for group in groups:
        block = labels[:, strata == group]
        N = block.shape[1]
        counts = np.sum(~np.isnan(block), axis=1)
        successes = np.nansum(block, axis=1).astype(int)
        bounds = np.array([hypergeometric_interval(N, int(n), int(k), alpha/len(groups))
                           for n, k in zip(counts, successes)])
        lower += bounds[:, 0]
        upper += bounds[:, 1]
    return lower/len(strata), upper/len(strata)
