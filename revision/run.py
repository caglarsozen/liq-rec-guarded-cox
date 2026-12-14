from pathlib import Path
import numpy as np,pandas as pd
from scipy.special import expit,logit,ndtr
from scipy.optimize import minimize,brentq
from sklearn.isotonic import IsotonicRegression
from scipy.optimize import isotonic_regression
from sklearn.linear_model import LogisticRegression
from scipy.stats import t
P=Path(__file__).resolve().parents[1]
R=P/'results/revision'; R.mkdir(parents=True,exist_ok=True)
H=np.array([5,10,20,30])
def model(x,y,off=0):
 def f(b):
  z=x@b+off
  return np.logaddexp(0,z).sum()-y@z+.5*b@b,x.T@(expit(z)-y)+b
 return minimize(f,np.zeros(x.shape[1]),jac=True,method='BFGS',tol=1e-6).x
def fit(a,sim=False):
 s,d,v,i=a[:,:4].T;x=a[:,4:];tr=s<=1980 if sim else s<=bounds[0]
 c,g=(2520,3060) if sim else bounds[1:]
 cal=(s> (1980 if sim else bounds[0]))&(s<=c);guard=(s>c)&(s<=g);test=s>g
 y=((d[:,None]<=H)&(v[:,None]==1)).astype(float)
 def cox(m,n):
  X=x[m];D=d[m];V=v[m];u=X.mean(0);sd=X.std(0)+1e-8;X=(X-u)/sd
  B=(D[:,None]>=np.arange(1,31)).astype(float);cnt=np.bincount(D.astype(int),weights=V,minlength=31)[1:]
  def fun(b):
   w=np.exp(X@b);risk=B.T@w+1e-15
   return cnt@np.log(risk)-V@(X@b),X.T@(w*(B@(cnt/risk))-V)
  b=minimize(fun,np.zeros(X.shape[1]),jac=True).x
  return np.clip(1-np.exp(-np.exp(((x[n]-u)/sd)@b)[:,None]*np.cumsum(cnt/(B.T@np.exp(X@b)+1e-15))[H-1]),1e-6,1-1e-6)
 base=cox(tr,np.ones(len(s),bool));oof=np.zeros_like(base)
 for l,h in zip(*[np.quantile(s[tr],np.linspace(.4,1,7))[j:j+6] for j in [0,1]]):
  n=tr&(s>l)&(s<=h);oof[n]=cox(tr&(s+30<=l),n)
 m=oof[:,0]>0
 X=np.c_[np.ones(len(s)),(x-x[tr].mean(0))/(x[tr].std(0)+1e-8)]
 q=np.column_stack([expit(logit(base[:,j])+X@model(X[m],y[m,j],logit(oof[m,j]))) for j in range(4)])
 def project(a):return np.array([isotonic_regression(row).x for row in a])
 q=project(q)
 qc=project(np.column_stack([IsotonicRegression(out_of_bounds='clip').fit(q[cal,j],y[cal,j]).predict(q[:,j]) for j in range(4)]))
 dates=np.unique(s[guard]);mid=dates[len(dates)//2];p=guard&(s+30<mid);f=guard&(s>=mid)
 def loss(z,m):return ((z[m]-y[m])**2).mean()
 z=min([q,qc],key=lambda z:loss(z,p))
 ok=all(len(set(i[m&(yy==a)]))>=2 and len(set(s[m&(yy==a)]))>=3 and sum(m&(yy==a))>=5 for m in [p,f] for yy in y.T for a in [0,1]) and min(p.sum(),f.sum())>=40
 diff=((z[f]-y[f])**2-(base[f]-y[f])**2).mean(1);b=((s[f]-min(s[f]))//45).astype(int);G=len(set(b))
 se=np.linalg.norm(np.bincount(b,weights=diff-diff.mean()))*np.sqrt(G/max(G-1,1))/len(b)
 use=ok and G>1 and diff.mean()+se<0
 out=dict(N=test.sum(),rate=y[test,-1].mean(),cox=loss(base,test),raw=loss(q,test),support=int(ok),deploy=int(use),guarded=loss(z if use else base,test))
 if sim:
  ix,day=np.where(np.arange(3,31)<=d[tr,None]);day+=3
  def design(x,h):return np.c_[x,(h>10),x[:,1]*(h>10)]
  bh=model(design(X[tr][ix],day),((day==d[tr][ix])&(v[tr][ix]==1)).astype(float))
  a1=expit(design(X[test],np.full(test.sum(),3))@bh);a2=expit(design(X[test],np.full(test.sum(),11))@bh)
  hp=1-(1-a1[:,None])**(np.minimum(H,10)-2)*(1-a2[:,None])**np.maximum(H-10,0)
  out['interaction']=np.mean((hp-y[test])**2)
  out['logit']=np.mean((np.column_stack([expit(X[test]@model(X[tr],u[tr])) for u in y.T])-y[test])**2)
 return out
if __name__=='__main__':
 rows=[]
 for seed in range(100):
  r=np.random.default_rng(14122026+seed);M=r.normal(size=3631)
  for j in range(1,len(M)):M[j]=.9*M[j-1]+np.sqrt(.19)*M[j]
  s=np.repeat(np.arange(80,3600,5),6);i=np.arange(len(s))%6;x=r.normal(size=len(s));h=np.arange(1,31)
  hit=ndtr(.55*r.normal(size=3631)[s[:,None]+h]+np.sqrt(1-.55**2)*r.normal(size=(len(s),30)))<expit(logit(.045)+x[:,None]*np.where(h<=10,.9,-.9)+.75*M[s,None]+r.normal(0,.25,6)[i,None])
  hit[:,:2]=False;m=np.searchsorted([1980,2520,3060,3600],s)==np.searchsorted([1980,2520,3060,3600],s+30)
  rows.append(fit(np.c_[s,np.where(hit.any(1),hit.argmax(1)+1,30),hit.any(1),i,x,M[s]][m],True))
  pd.DataFrame(rows).to_csv(R/'simulation.csv',index_label='rep')
