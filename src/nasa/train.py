import numpy as np, torch as t, scipy.io as sio, csv
from torch import nn
t.set_num_threads(1)
d=sio.loadmat('EOS_DataSet.mat'); a=np.stack([d['ESR'],d['C']],-1).transpose(1,0,2); time=d['aging_time'].ravel()
x=np.array([v[j-3:j].T for v in a for j in range(3,11)]);y=a[:,3:,1].flatten();g=np.arange(48)//8
pred=[]
for i in range(6):
 tr=g!=i;mu=x[tr].mean((0,2),keepdims=True);sd=x[tr].std((0,2),keepdims=True);X=t.FloatTensor((x-mu)/sd);m=y[tr].mean();s=y[tr].std();Y=t.FloatTensor((y-m)/s)
 t.manual_seed(42+i);model=nn.Sequential(nn.Conv1d(2,4,2),nn.ReLU(),nn.Flatten(),nn.Linear(8,1));opt=t.optim.Adam(model.parameters(),lr=.01)
 for epoch in range(350):
  loss=((model(X[tr]).flatten()-Y[tr])**2).mean();opt.zero_grad();loss.backward();opt.step()
 p=model(X[~tr]).detach().numpy().ravel()*s+m;pred.extend(p);t.save(dict(weights=model.state_dict(),mu=mu.tolist(),sd=sd.tolist(),m=float(m),s=float(s)),f'fold{i+1}.pt')
b=x[:,1,-1];pred=np.array(pred);err=pred-y
np.savetxt('pred.csv',np.c_[g+1,np.tile(time[3:],6),y,pred,b],delimiter=',',header='column,time,C,CNN,persistence',comments='')
for e in [err,b-y]:print(abs(e).mean(),np.sqrt((e**2).mean()),abs(e.reshape(6,8)).mean(1))
print(pred.reshape(6,8)[:,-1])
lin=[]
for i in range(6):
 tr=g!=i;Z=np.c_[np.ones(48),x.reshape(48,-1)];lin.extend(Z[~tr]@np.linalg.lstsq(Z[tr],y[tr],rcond=None)[0])
e=np.array(lin)-y;print(abs(e).mean(),np.sqrt((e**2).mean()))
np.savetxt('pred.csv',np.c_[g+1,np.tile(time[3:],6),y,pred,b,lin],delimiter=',',header='column,time,C,CNN,persistence,OLS',comments='')
