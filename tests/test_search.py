import numpy as np

from pygmy_owl.search import rank_by_meaning


def test_closest_vectors_come_first():
    stored = [
        ("pizza", np.array([1.0, 0.1], dtype=np.float32)),
        ("python", np.array([0.0, 1.0], dtype=np.float32)),
        ("pasta", np.array([0.9, 0.3], dtype=np.float32)),
    ]
    query = np.array([1.0, 0.0], dtype=np.float32)

    ranked = rank_by_meaning(query, stored, limit=2)

    assert [bookmark_id for bookmark_id, _ in ranked] == ["pizza", "pasta"]
    assert ranked[0][1] > ranked[1][1]


def test_nothing_stored_means_nothing_found():
    assert rank_by_meaning(np.ones(2, dtype=np.float32), [], limit=5) == []
