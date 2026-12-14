import run
from run import *
D=pd.read_pickle(P/'results/diagnostics/cache/daily.pkl'); E=pd.read_pickle(P/'results/diagnostics/cache/test.pkl')
U=pd.read_csv(P/'universe/universe_100.csv').set_index('asset')
L=pd.DatetimeIndex(sorted(D.date.unique()));run.bounds=L.searchsorted(pd.to_datetime(['2019-12-31','2021-12-31','2023-12-31']),side='right')-1
D['sid']=L.get_indexer(D.date)
D['market']=D.groupby('date').lsi.transform('mean')
ar=[];sets=[[],[]]
for i,(a,g) in enumerate(D.groupby('asset')):
 c=np.log(g.close);mid=(np.log(g.high)+np.log(g.low))/2
 spread=2*np.sqrt(((c.shift()-mid.shift())*(c.shift()-mid)).clip(lower=0))
 for role in ['TRAIN','TEST']:
  m=g.role==role
  ar.append([a,U.loc[a,'instrument_type'],role,g.lsi[m].corr(spread[m],method='spearman'),g.lsi[m].corr(g.amihud[m],method='spearman'),g.lsi[m].corr(g.cs_spread[m],method='spearman')])
 x=g.lsi.to_numpy()
 for idx,(q,r,k) in enumerate([(.9,.6,3),(.85,.50,5)]):
  hi,lo=g.lsi[g.role=='TRAIN'].quantile([q,r]);last=-100
  for j in np.flatnonzero(x>hi):
   if j<=last+5:continue
   last=j
   if j+30>=len(x) or g.role.iloc[j]=='OUTSIDE' or g.role.iloc[j]!=g.role.iloc[j+30] or not np.isfinite(x[j+1:j+31]).all():continue
   h=np.flatnonzero(np.convolve((x[j+1:j+31]<=lo).astype(int),np.ones(k),'valid')==k)
   sets[idx].append([j,h[0]+k if len(h) else 30,int(bool(len(h))),i,x[j],g.market.iloc[j]])
pd.DataFrame(ar,columns=['asset','type','role','AR','Amihud','CS']).to_csv(R/'proxy.csv',index=False)
pd.DataFrame([fit(np.array(a)) for a in sets]).to_csv(R/'refit.csv',index=False)
F=pd.read_csv(P/'results/market/tasks/primary/tables/frozen_test_predictions.csv')
a=F[F.model=='LIQ_Brier'].sort_values(['event_id','horizon']).copy();b=F[F.model=='Cox_raw'].sort_values(['event_id','horizon']);a['gain']=(a.output-a.y)**2-(b.output.values-a.y)**2
a['type']=a.asset.map(U.instrument_type);a['cohort']=a.asset.map(U.cohort)
rows=[]
for col in ['type','regime','cohort']:
 for key,z in a.groupby(col):
  rows.append([col,key,len(z)//4,z[z.horizon==30].y.mean(),z.gain.mean()])
pd.DataFrame(rows,columns=['group','value','n','rate30','delta']).to_csv(R/'groups.csv',index=False)
dates=L[(L>=E.shock_date.min())&(L<=E.shock_date.max())];di=dates.get_indexer(E.shock_date);aa,ai=np.unique(E.asset,return_inverse=True)
delta=a.pivot(index='event_id',columns='horizon',values='gain').loc[E.event_id].values
rows=[]
for k in [30,45,60,90]:
 rng=np.random.default_rng(20261102);w=[]
 for _ in range(1999):
  starts=rng.integers(0,len(dates),int(np.ceil(len(dates)/k)));ix=((starts[:,None]+np.arange(k))%len(dates)).ravel()[:len(dates)]
  w.append(np.bincount(ix,minlength=len(dates))[di]*np.bincount(rng.integers(0,len(aa),len(aa)),minlength=len(aa))[ai])
 w=np.array(w);z=w@delta/w.sum(1)[:,None]
 for h,y in zip([*H,0],np.c_[z,z.mean(1)].T):rows.append([k,h,*np.quantile(y,[.025,.975])])
pd.DataFrame(rows,columns=['block','h','lo','hi']).to_csv(R/'blocks.csv',index=False)
for name in ['LIQ_Brier','Cox_raw']:
 z=F[F.model==name].pivot(index='event_id',columns='horizon',values='output').loc[E.event_id].values
 y=E[['y'+str(h) for h in H]].values
 update=z.copy()
 for day in np.unique(di):
  m=di+30<day
  if sum(m)<100 or min(y[m].sum(0).min(),(1-y[m]).sum(0).min())<5:continue
  t0=logit(z.clip(1e-6,1-1e-6))
  off=[brentq(lambda v:(expit(u+v)-v0).mean(),-40,40) for u,v0 in zip(t0[m].T,y[m].T)]
  update[di==day]=[isotonic_regression(row).x for row in expit(t0[di==day]+off)]
 print(name,((update-y)**2).mean(),np.any(update!=z,axis=1).sum())
