import numpy as np,pandas as pd,torch,json,sqlite3
from torch import nn
from sklearn.metrics import confusion_matrix
from pathlib import Path
p=Path(__file__).parent; rng=np.random.default_rng(20261206);torch.manual_seed(42);torch.set_num_threads(2)
# illustrative electrothermal model, not measured device parameters
X=[];Y=[];S=[];rows=[]
for split,n in [('train',1200),('val',400),('test',400)]:
 for j in range(n):
  y=j%4; a=rng.uniform(.15,1) if y&1 else 0; b=rng.uniform(.15,1) if y&2 else 0
  esr=.002*rng.uniform(.85,1.15)*(1+.55*a); c=470e-6*rng.uniform(.9,1.1)*(1-.21*a); l=220e-9*rng.uniform(.9,1.1); r=.003*rng.uniform(.8,1.2)*(1+.5*b); vin=rng.uniform(11,13); d=1/vin; di=(vin-1)*d/(l*5e5); ripple=di*(esr+1/(8*5e5*c)); t=np.arange(100)/1000; load=rng.uniform(8,20)+rng.uniform(0,1)*np.sin(2*np.pi*5*t); ambient=rng.uniform(20,35); theta=rng.uniform(8,12); tau=5; power=(load**2+di**2/12)*r*(1-d); temp=ambient+theta*power # equilibrium proxy, not thermal transient
  x=np.stack([np.full(100,ripple),load,np.full(100,di),temp,np.full(100,ambient)])
  X.append(x);Y.append(y);S.append(split);rows.append([len(Y)-1,split,y,a,b,esr,c,l,r,vin,ambient,theta,float(power.mean()),float(temp.mean()),ripple])
X=np.array(X,dtype='float32');Y=np.array(Y);S=np.array(S);noise=np.array([.0005,.1,.1,.3,.2])[None,:,None]; Z=X+rng.normal(size=X.shape)*noise; tr=S=='train';mu=Z[tr].mean((0,2),keepdims=True);sd=Z[tr].std((0,2),keepdims=True); z=torch.tensor((Z-mu)/sd,dtype=torch.float32); labels=torch.tensor(Y);model=nn.Sequential(nn.Conv1d(5,24,5,padding=2),nn.ReLU(),nn.Conv1d(24,24,3,padding=1),nn.ReLU(),nn.AdaptiveAvgPool1d(1),nn.Flatten(),nn.Linear(24,4));opt=torch.optim.Adam(model.parameters(),lr=.003);loss=nn.CrossEntropyLoss();best=1e9
for epoch in range(40):
 for ix in np.array_split(rng.permutation(np.where(tr)[0]),30):
  opt.zero_grad();v=loss(model(z[ix]),labels[ix]);v.backward();opt.step()
 with torch.no_grad(): v=loss(model(z[S=='val']),labels[S=='val']).item()
 if v<best:best=v;torch.save(model.state_dict(),p/'model.pt')
model.load_state_dict(torch.load(p/'model.pt',weights_only=True));m=S=='test';out={}
for name,mult in [('base',1),('noise_shift',4)]:
 zz=z[m] if mult==1 else torch.tensor((X[m]+rng.normal(size=X[m].shape)*noise*mult-mu)/sd,dtype=torch.float32)
 pred=model(zz).argmax(1).detach().numpy();out[name]={'accuracy':float((pred==Y[m]).mean()),'confusion':confusion_matrix(Y[m],pred,labels=[0,1,2,3]).tolist()}
df=pd.DataFrame(rows,columns='id split label cap_severity mos_severity esr_ohm c_f l_h rds_ohm vin ambient_c theta_k_w conduction_w temp_proxy_c ripple_v'.split());df.to_csv(p/'samples.csv',index=False);np.savez_compressed(p/'signals.npz',X=Z.astype('float32'),Y=Y,split=S,mean=mu,std=sd); 
with sqlite3.connect(p/'patterns.sqlite') as db:df.to_sql('samples',db,index=False,if_exists='replace')
(p/'results.json').write_text(json.dumps(out,indent=2));print(out)
