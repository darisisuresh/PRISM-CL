"""Additional matched synthetic runs. Execute in experiments/."""
import csv
import hashlib
import tempfile
from pathlib import Path
import numpy as np
from experiment import Config, run
from recovery import Ledger


def checkpoint(path):
    def persist(t, w, ids, updates, output, quorum):
        identity = hashlib.sha256(w.tobytes()).hexdigest()
        db = Ledger(path)
        db.begin(t, identity)
        for site, update in zip(ids, updates):
            db.accept(t, int(site), update.tolist(), identity)
        db.commit(t, output.tolist(), quorum)
        db.db.close()
        reopened = Ledger(path)
        restored = reopened.recover(t)
        reopened.db.close()
        if restored != output.tolist():
            raise RuntimeError("checkpoint mismatch")
        return np.array(restored)
    return persist


def objective(row):
    return (min(row['logloss'], 1) + 1-row['completion']) / 2


def evaluate():
    rows = []
    for seed in range(20):
        for shift in [1, 3]:
            for k in [1, 1.5, 2]:
                rows.append((f'mad{k}_shift{shift}', seed,
                             run(Config(seed, heterogeneity=shift), mad=k)))
        for key, values in dict(records=[200,800], faulty=[1,3],
                                rate=[.115,.46], bound=[.1,.4]).items():
            for value in values:
                rows.append((f'{key}{value}', seed, run(Config(seed), **{key:value})))
        with tempfile.TemporaryDirectory() as folder:
            actual = run(Config(seed), checkpoint=checkpoint(Path(folder)/'run.db'))
            for key in ['commits','auroc','logloss','bytes_sent']:
                assert actual[key] == next(r for c,s,r in rows if s==seed and c=='mad1.5_shift1')[key], (key, seed)
    fields = 'auroc completion recall fpr logloss commits'.split()
    with open('review.csv','w',newline='') as f:
        writer = csv.writer(f,lineterminator='\n')
        writer.writerow(['case','seed',*fields])
        for case, seed, row in rows:
            writer.writerow([case,seed,*[round(row[k],10) for k in fields]])
    for case in dict.fromkeys(x[0] for x in rows):
        print(case, np.mean([[r[k] for k in fields] for c,s,r in rows if c==case],0).round(5))
    print('Recovered commits',sum(r['commits'] for c,s,r in rows if c=='mad1.5_shift1'))
    with open('results_v4.csv') as f:
        sweep = [r for r in csv.DictReader(f) if r['suite']=='quorum']
    def score(q, train):
        return np.mean([objective({k:float(r[k]) for k in ('completion','logloss')})
                        for r in sweep if int(r['quorum'])==q and (int(r['seed'])<10)==train])
    best = min(range(3,9),key=lambda q:score(q,True))
    print('selected, test, default test',best,score(best,False),score(4,False))


if __name__ == '__main__':
    evaluate()
