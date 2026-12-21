import numpy as np
import pytest

faiss = pytest.importorskip("faiss")
from pipeline import ann


def test_indexes_agree_with_exact_search_when_they_search_everything():
    rng = np.random.default_rng(0)
    x = rng.normal(size=(2000, 32)).astype(np.float32)
    x /= np.linalg.norm(x, axis=1, keepdims=True)
    q = x[:20] + 0.1 * rng.normal(size=(20, 32)).astype(np.float32)
    exact = ann.build("flat", x).search(q, 10)[1]
    ivf = ann.build("ivf", x, nlist=16)
    ivf.nprobe = 16  # every list: exact
    assert ann.overlap(ivf.search(q, 10)[1], exact) == 1.0
    ivf.nprobe = 1
    assert ann.overlap(ivf.search(q, 10)[1], exact) < 1.0
    hnsw = ann.build("hnsw16", x)
    hnsw.hnsw.efSearch = 200
    assert ann.overlap(hnsw.search(q, 10)[1], exact) > 0.95


def test_sim_ratio_counts_missing_results_as_zero():
    exact = np.array([[1.0, 1.0]])
    assert ann.sim_ratio(np.array([[1.0, 0.5]]), np.array([[3, -1]]), exact) == 0.5
