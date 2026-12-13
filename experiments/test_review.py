import numpy as np
import pytest
from experiment import run, Config, make, screen
from review import checkpoint, objective


def test_checkpoint(tmp_path):
    original = run(Config())
    restored = run(Config(), checkpoint=checkpoint(tmp_path/'local.db'))
    assert original['commits'] == restored['commits'] > 0
    assert original['logloss'] == restored['logloss']


def test_split():
    train, _, _, test = make(0, records=200)
    assert all(len(x)==160 for x,y in train)
    assert all(len(x)==40 for x,y in test)


def test_mad():
    vectors = np.arange(8.).reshape(-1,1)
    assert set(screen(vectors,mad=1)) < set(screen(vectors,mad=2))


def test_objective():
    assert objective(dict(logloss=2,completion=.5)) == .75


def test_faults():
    with pytest.raises(ValueError):
        run(Config(),faulty=9)
    assert run(Config(),faulty=1)['bad_received'] < run(Config(),faulty=3)['bad_received']
