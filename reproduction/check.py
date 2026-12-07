import numpy as np,json
from pathlib import Path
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

base=Path(__file__).resolve().parents[1]/'results'
ref=json.loads((base/'extended_results.json').read_text())['convergence']
for k,v in convergence.items():assert abs(ref[k]['max_abs_mV']-v['max_abs_mV'])<1e-6
for r in truth:
 assert r['qnext']==int(any(r[k] for k in ['oc','ov','ot']) or (r['qprev'] and not r['reset']))
print(len(truth),'logic combinations',100*(1-convergence['pi_20ns']['max_abs_mV']/convergence['fixed_20ns']['max_abs_mV']))
for name in ['binary','results']:
 for k,v in json.loads((base/(name+'.json')).read_text()).items():
  if isinstance(v,dict) and 'confusion' in v:
   m=np.array(v['confusion']);assert np.isclose(m.trace()/m.sum(),v['accuracy']);print(name,k,m.trace(),m.sum())
