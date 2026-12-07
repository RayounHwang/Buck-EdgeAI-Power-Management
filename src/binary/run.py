import numpy as np, pandas as pd, sqlite3, torch, json
from torch import nn
from pathlib import Path
from sklearn.metrics import confusion_matrix
p=Path(__file__).parent; torch.set_num_threads(2); torch.manual_seed(42)
rng=np.random.default_rng(42)
# 100 samples at 1 kHz, ripple feature from analytical high-frequency model, not direct ADC
rows=[]; X=[]; Y=[]; splits=[]
for split,n in [('train',800),('validation',200),('test',400),('shift',400)]:
 for j in range(n):
  y=j%2; s=rng.uniform(.15,1) if y else 0; esr=.002*rng.uniform(.85,1.15)*(1+.55*s); c=470e-6*rng.uniform(.9,1.1)*(1-.21*s); l=220e-9*rng.uniform(.9,1.1)
  t=np.arange(100)/1000; load=rng.uniform(8,20)+rng.uniform(0,2)*np.sin(2*np.pi*rng.uniform(2,20)*t+rng.uniform(0,6)); vin=rng.uniform(11,13); di=(vin-1)/vin/(l*500000); ripple=di*(esr+1/(8*500000*c)); noise=.002 if split=='shift' else .0005
  a=np.stack([ripple+rng.normal(0,noise,100),load+rng.normal(0,.1,100),np.full(100,di)+rng.normal(0,.1,100)],axis=0); X.append(a);Y.append(y);splits.append(split);rows.append((len(Y)-1,split,y,s,esr,c,l,vin,ripple,2,'analytic_synthetic'))
X=np.array(X,dtype=np.float32); Y=np.array(Y); splits=np.array(splits); tr=splits=='train'; mu=X[tr].mean((0,2),keepdims=True); sd=X[tr].std((0,2),keepdims=True); Z=torch.tensor((X-mu)/sd); labels=torch.tensor(Y); model=nn.Sequential(nn.Conv1d(3,16,5,padding=2),nn.ReLU(),nn.Conv1d(16,16,3,padding=1),nn.ReLU(),nn.AdaptiveAvgPool1d(1),nn.Flatten(),nn.Linear(16,2)); opt=torch.optim.Adam(model.parameters(),lr=.003); loss=nn.CrossEntropyLoss(); ids=np.where(tr)[0]; best=1e9
for epoch in range(30):
 for ix in np.array_split(rng.permutation(ids),20):
  opt.zero_grad(); v=loss(model(Z[ix]),labels[ix]);v.backward();opt.step()
 with torch.no_grad(): v=loss(model(Z[splits=='validation']),labels[splits=='validation']).item()
 if v<best: best=v;torch.save(model.state_dict(),p/'model.pt')
model.load_state_dict(torch.load(p/'model.pt',weights_only=True)); result={}
for split in ['test','shift']:
 m=splits==split; pred=model(Z[m]).argmax(1).detach().numpy(); result[split]={'accuracy':float((pred==Y[m]).mean()),'confusion':confusion_matrix(Y[m],pred).tolist()}
df=pd.DataFrame(rows,columns=['id','split','label','severity','esr_ohm','c_f','l_h','vin','ripple_v_pp_approx','period_us','origin']);df.to_csv(p/'samples.csv',index=False);np.savez_compressed(p/'signals.npz',X=X,Y=Y,split=splits,mean=mu,std=sd); 
with sqlite3.connect(p/'patterns.sqlite') as db:
 for name in ['sources','patterns','samples']:pd.read_csv(p/(name+'.csv')).to_sql(name,db,index=False,if_exists='replace')
(p/'results.json').write_text(json.dumps(result,indent=2));print(result)
