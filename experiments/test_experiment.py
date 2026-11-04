import numpy as np,pytest,subprocess,sys
from experiment import screen,prepare,metrics,Config,run
from recovery import Ledger

def test_screen_does_not_restore_rejected_update():
 a=np.array([[0.,0.],[.01,0.],[.02,0.],[10.,10.]])
 assert np.array_equal(screen(a),[0,1,2])

def test_three_survivors_abort_four_site_quorum():
 a=np.array([[0.,0.],[.01,0.],[.02,0.],[10.,10.]])
 keep=screen(a)
 assert len(keep)<4
 assert 3 not in keep

def test_constant_model_ties_are_chance():
 m=metrics(np.array([0,1,0,1]),np.array([.5,.5,.5,.5]))
 assert m['auroc']==.5 and m['auprc']==.5

def test_perfect_rank_metrics():
 m=metrics(np.array([0,0,1,1]),np.array([.1,.2,.8,.9]))
 assert m['auroc']==1 and m['auprc']==1 and m['sensitivity']==1

def test_quantization_error_bound():
 x=np.array([.01,-.02,.03]);q=prepare(x,True,True)
 assert np.max(np.abs(q-x))<=.2/32767/2+1e-15

def test_identical_seed_is_deterministic():
 a=run(Config(seed=3,limit=3));b=run(Config(seed=3,limit=3))
 a.pop('cpu_seconds');b.pop('cpu_seconds')
 for k in a:
  if isinstance(a[k],float) and np.isnan(a[k]) and np.isnan(b[k]):continue
  assert a[k]==b[k],k

def test_byte_budget_never_exceeded():
 r=run(Config(budget='bytes',limit=1000))
 assert r['bytes_sent']<=1000

def test_successful_round_budget():
 r=run(Config(budget='commits',limit=4))
 assert r['commits']==4 and r['budget_reached']

def populated(path):
 l=Ledger(path);l.begin(0,'model0')
 for h in range(4):l.accept(0,h,[h],'model0')
 return l

def test_replay_conflict_and_stale(tmp_path):
 l=populated(tmp_path/'l.db')
 assert not l.accept(0,0,[0],'model0')
 with pytest.raises(ValueError):l.accept(0,0,[99],'model0')
 with pytest.raises(ValueError):l.accept(0,5,[0],'old-model')
 with pytest.raises(ValueError):l.accept(0,5,[0],'model0',epoch=2)
 l.commit(0,[1.5])
 assert l.recover(0)==[1.5]
 with pytest.raises(ValueError):l.accept(0,5,[5],'model0')

@pytest.mark.parametrize('phase,committed',[('before_begin',False),('before_commit',False),('after_commit',True)])
def test_process_exit_atomicity(tmp_path,phase,committed):
 p=tmp_path/'l.db';l=populated(p);l.db.close()
 code="from recovery import Ledger;Ledger("+repr(str(p))+").commit(0,[1.5],crash="+repr(phase)+")"
 proc=subprocess.run([sys.executable,'-c',code],check=False)
 assert proc.returncode in (71,72,73)
 l=Ledger(p)
 assert (l.recover(0)==[1.5])==committed
 assert l.db.execute('select count(*) from updates').fetchone()[0]==4

def test_quorum_abort_no_publication(tmp_path):
 l=Ledger(tmp_path/'l.db');l.begin(0,'model0');l.accept(0,1,[1],'model0')
 with pytest.raises(ValueError):l.commit(0,[1.])
 assert l.recover(0) is None

def test_committed_output_is_immutable(tmp_path):
 l=populated(tmp_path/'l.db');l.commit(0,[1.5])
 assert l.commit(0,[1.5]) is False
 with pytest.raises(ValueError):l.commit(0,[9.])
 assert l.recover(0)==[1.5]

def test_dynamic_quantizer_preserves_large_range():
 from experiment import dynamic_quantize
 a=np.array([-.9,0.,1.7])
 b=dynamic_quantize(a)
 assert b.max()>.2 and b.min()<-.2
 assert np.max(np.abs(a-b))<=np.max(np.abs(a))/32767/2+1e-15
 assert np.array_equal(dynamic_quantize(np.zeros(3)),np.zeros(3))

def test_confusion_metrics_have_declared_denominators():
 from experiment import detection_metrics
 m=detection_metrics(3,2,7,8)
 assert m==dict(precision=.6,recall=.3,fpr=.2,fnr=.7)
 assert np.isnan(detection_metrics(0,0,0,10)['precision'])

def test_accepted_update_accounting():
 r=run(Config(method='FedAvg',scenario='nominal',limit=3))
 assert r['accepted_updates']==24 and r['updates_per_commit']==8

def test_time_budget_overrides_default_attempt_horizon():
 r=run(Config(method='FedAvg',budget='time',limit=4.75))
 assert r['attempts']>25 and r['attempts']<=300
 assert r['modeled_seconds']<=4.75
