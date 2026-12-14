from pathlib import Path
import pandas as pd,numpy as np
from scipy.stats import t
import json
root=Path('results')
p=root/'interaction_check'
files=sorted(p.glob('rep_*.csv'))
assert len(files)==100,len(files)
x=pd.concat(map(pd.read_csv,files),ignore_index=True)
assert x.groupby(['replication','model']).size().eq(4).all() and x.n.eq(612).all()
assert set(x.replication)==set(range(1,101)) and len(x)==2800 and np.isfinite(x.Brier).all() and x.Brier.between(0,1).all()
b=x.groupby(['replication','model']).Brier.mean().unstack()
ref=pd.read_csv('reference/revision/paired.csv',index_col=0)
error=(b-ref.loc[b.index,b.columns]).abs().max().max()
assert error<1e-10
out=root/'revision'
out.mkdir(exist_ok=True)
d=b.LIQ_Brier-b.Interaction
m=d.mean();hw=t.ppf(.975,99)*d.sem()
print('Simulation',len(files),'max reproduction error',error)
print(b.mean(),m,[m-hw,m+hw])
x.to_csv(out/'full_simulation_scores.csv',index=False)
s=pd.read_csv(root/'revised_design/scores.csv')
g=pd.read_csv(root/'revised_design/gate.csv').iloc[0]
e=pd.read_csv(root/'revised_design/events.csv')
sel=s[s.model.isin(['Cox_raw','LIQ_Brier','CoxResidual_raw'])]
assert len(sel)==12 and sel.n.eq(len(e)).all() and np.isfinite(sel.Brier).all()
assert e.followup.eq(30).all()
checks=pd.read_csv(root/'revised_design/tables/T08_runtime_checks.csv')
assert checks['pass'].all()
print('Historical runtime checks',len(checks))
print('Historical',len(e),e.y30.mean(),sel.groupby('model').Brier.mean(),g.to_dict())
r=dict(n=len(e),rate=float(e.y30.mean()),hist=sel.groupby('model').Brier.mean().to_dict(),gate=g.to_dict(),sim=b.mean().to_dict(),diff=m,lo=m-hw,hi=m+hw)
(out/'full_summary.json').write_text(json.dumps(r,indent=2))
