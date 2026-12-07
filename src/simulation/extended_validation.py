import numpy as np, json, time, random
from pathlib import Path
import torch
from torch import nn
from sklearn.metrics import confusion_matrix
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
P=Path(__file__).parent
np.random.seed(20261116);random.seed(20261116);torch.manual_seed(20261116);torch.set_num_threads(2)
VIN=12.; L=220e-9; C=470e-6; FS=500000.; Rl=.002; ESR=.002
# Independent fixed-step integration with true PWM period and controller update interval.
def buck(dt, mode='pi', duration=.0006):
 n=int(round(duration/dt));il=10.;vc=1.;duty=1/12; integ=0.; tlog=[]
 ctrl_steps=max(1,int(round(2e-6/dt)));stride=max(1,int(round(.2e-6/dt)))
 for k in range(n):
  t=k*dt;load=10. if t<1e-4 else 18.
  v=vc+ESR*(il-load)
  if k%ctrl_steps==0:
   e=1.-v
   if mode=='pi':
    integ=float(np.clip(integ+e*ctrl_steps*dt,-.00015,.00015))
    duty=float(np.clip(1/12+.11*e+280*integ,.01,.3))
  # Fractional switch-on overlap within each integration cell avoids PWM grid quantization.
  period_steps=int(round((1/FS)/dt)); phase=(k%period_steps)*dt
  on_fraction=max(0.,min(dt,duty/FS-phase))/dt
  di=(VIN*on_fraction-v-Rl*il)/L
  dc=(il-load)/C
  il+=di*dt;vc+=dc*dt
  if k%stride==0:tlog.append((t,v,il,duty))
 a=np.array(tlog);window=(a[:,0]>=.0001)&(a[:,0]<.0002)
 return a,{'max_abs_mV':float(np.max(np.abs(a[window,1]-1))*1000),'peak_i_A':float(np.max(a[:,2])),'last_mean_V':float(a[a[:,0]>=.0005,1].mean())}
convergence={}; traces={}
for dt in [40e-9,20e-9,10e-9]:
 for mode in ['fixed','pi']:
  a,r=buck(dt,mode);convergence[f'{mode}_{int(dt*1e9)}ns']=r
  if dt==20e-9:traces[mode]=a
# Hardware priority truth table exhaustive and sequential sequences
truth=[]
for ai in (0,1):
 for oc in (0,1):
  for ov in (0,1):
   for ot in (0,1):
    for reset in (0,1):
     for prev in (0,1):
      hw=oc|ov|ot
      q=1 if hw else (0 if reset else prev)
      pwm=1-q
      assert (hw and pwm==0) or not hw
      assert (not hw and not reset and q==prev) or hw or reset
      truth.append({'ai':ai,'oc':oc,'ov':ov,'ot':ot,'reset':reset,'qprev':prev,'qnext':q,'pwm':pwm})
# Two physically motivated logic timings: independent comparator path vs MCU polling, assumed delays (not measured)
delay_cases=[]
for comparator_ns,latch_ns,interlock_ns in [(50,20,30),(200,50,100),(500,100,200)]:
 delay_cases.append({'comparator_ns_assumed':comparator_ns,'latch_ns_assumed':latch_ns,'interlock_ns_assumed':interlock_ns,'total_ns_idealized':comparator_ns+latch_ns+interlock_ns})
# Synthetic window data; training and holdout independently seeded; NPU compatible small 1D CNN, CPU PyTorch only.
def data(n, seed, shift=False):
 rng=np.random.default_rng(seed); t=np.arange(100)/1000.;X=np.empty((n,3,100),dtype=np.float32);Y=np.empty(n,dtype=np.int64)
 for i in range(n):
  label=i%2;Y[i]=label
  ph1=rng.uniform(0,2*np.pi);ph2=rng.uniform(0,2*np.pi)
  v=1+(.006 if not label else .008)*np.sin(2*np.pi*70*t+ph1)+rng.normal(0,.004,100)
  cur=10+(.6 if not label else .9)*np.sin(2*np.pi*35*t+ph2)+rng.normal(0,.4,100)
  temp=40+(.5 if label else 0)+rng.normal(0,1.2,100)
  if shift:
   v+=rng.normal(0,.004,100);cur+=rng.normal(0,.8,100);temp+=rng.normal(0,2,100)
  X[i,0,:]=(v-1)/.02;X[i,1,:]=(cur-10)/2;X[i,2,:]=(temp-40)/4
 return torch.from_numpy(X),torch.from_numpy(Y)
class TinyCNN(nn.Module):
 def __init__(self):
  super().__init__();self.features=nn.Sequential(nn.Conv1d(3,16,5,padding=2),nn.ReLU(),nn.MaxPool1d(2),nn.Conv1d(16,32,3,padding=1),nn.ReLU(),nn.AdaptiveAvgPool1d(1));self.fc=nn.Sequential(nn.Flatten(),nn.Linear(32,16),nn.ReLU(),nn.Linear(16,2))
 def forward(self,x):return self.fc(self.features(x))
model=TinyCNN();Xtr,Ytr=data(800,20261116);Xte,Yte=data(200,20261117);Xood,Yood=data(200,20261118,True)
opt=torch.optim.Adam(model.parameters(),lr=.005);lossfn=nn.CrossEntropyLoss();hist=[]
for epoch in range(24):
 model.train();perm=torch.randperm(len(Xtr));losses=[]
 for ids in perm.split(64):
  opt.zero_grad();out=model(Xtr[ids]);loss=lossfn(out,Ytr[ids]);loss.backward();opt.step();losses.append(float(loss.detach()))
 hist.append(float(np.mean(losses)))
model.eval();metrics={}
with torch.no_grad():
 for name,X,Y in [('holdout',Xte,Yte),('noise_shift',Xood,Yood)]:
  logits=model(X);yp=logits.argmax(1).numpy();y=Y.numpy();cm=confusion_matrix(y,yp,labels=[0,1]);metrics[name]={'accuracy':float((yp==y).mean()),'TN_FP_FN_TP':cm.ravel().tolist()}
params=sum(p.numel() for p in model.parameters())
# count operations: conv1 100*16*3*5, conv2 50*32*16*3, fc 32*16+16*2
mac=100*16*3*5+50*32*16*3+32*16+16*2
# CPU timing only; warmup, timed forward batches=1
with torch.no_grad():
 for _ in range(40):model(Xte[:1])
 times=[]
 for _ in range(120):
  t0=time.perf_counter_ns();model(Xte[:1]);times.append((time.perf_counter_ns()-t0)/1e6)
metrics['cpu_inference_ms']={'median':float(np.median(times)),'p95':float(np.percentile(times,95)),'environment':'PyTorch CPU on execution container; NOT RT700/NPU'}
results={'convergence':convergence,'logic_exhaustive':{'tested':len(truth),'passed':len(truth),'definition':'all combinations AI,OC,OV,OT,RESET,Qprev'},'delay_assumptions_not_simulated':delay_cases,'cnn':{'architecture':'Conv1d(3,16,k5)-pool-Conv1d(16,32,k3)-GAP-Dense(16)-Dense(2)','training_epochs':24,'train_windows':800,'holdout_windows':200,'ood_windows':200,'parameters':params,'mac_per_window':mac,'train_loss_last':hist[-1],**metrics},'limitations':'Python ideal switched circuit, software Boolean verification, synthetic sensor data, PyTorch CPU; no LTspice transistor-level run, no NPU deployment, no measured physical trip delay'}
(P/'extended_results.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf8')
plt.rcParams['font.family']='DejaVu Sans'
fig,ax=plt.subplots(figsize=(9,4.5))
for name,a in traces.items():ax.plot(a[:,0]*1e6,a[:,1],label=name,lw=1)
ax.axvline(100,color='gray',ls='--');ax.set_xlim(80,300);ax.set_xlabel('Time (microseconds)');ax.set_ylabel('Output voltage (V)');ax.legend();ax.grid(alpha=.2);fig.tight_layout();fig.savefig(P/'buck_verified.png',dpi=180);plt.close(fig)
fig,ax=plt.subplots(figsize=(8,3.5));ax.plot(np.arange(1,len(hist)+1),hist);ax.set_xlabel('Epoch');ax.set_ylabel('Training cross-entropy');ax.grid(alpha=.2);fig.tight_layout();fig.savefig(P/'cnn_training.png',dpi=180);plt.close(fig)
print(json.dumps(results,ensure_ascii=False,indent=2))
