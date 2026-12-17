"""Offline masked behaviour cloning; no game-server inference."""
import argparse
import json
from pathlib import Path
import torch
from torch import nn
from torch.utils.data import DataLoader, TensorDataset

NUM = {'vx': 300, 'vy': 300, 'vz': 300, 'forward_velocity': 300, 'right_velocity': 300, 'ads_percent': 100, 'health': 100, 'on_ground': 1, 'recent_fire': 1, 'attack_pressed': 1}
CLASSES = ('stand', 'crouch', 'prone', 'smg', 'rifle', 'sniper', 'shotgun', 'pistol', 'lmg', 'grenade')
TARGETS = {'forward_velocity': 300, 'right_velocity': 300, 'pitch_rate': 360, 'yaw_rate': 360, 'ads_percent': 100, 'recent_fire': 1, 'attack_pressed': 1, 'on_ground': 1, 'weapon_switch': 1}
BINARY = {'recent_fire', 'attack_pressed', 'on_ground', 'weapon_switch'}

def encode(row):
    f, t = row['features'], row['targets']
    x = []
    for k, scale in NUM.items():
        v = f.get(k)
        x.extend([0 if v is None else v / scale, float(v is not None)])
    x.extend(float(f.get('stance') == c or f.get('weapon_class') == c) for c in CLASSES)
    x.append(row['dt_ms'] / 1000)
    y, mask = [], []
    for k, scale in TARGETS.items():
        v = t.get(k)
        y.append(0 if v is None else v / scale)
        mask.append(float(v is not None))
    return x, y, mask, CLASSES[:3].index(t['stance'])

def load(path):
    with path.open() as source:
        rows = [encode(json.loads(line)) for line in source if line.strip()]
    if not rows:
        raise ValueError(f'Empty dataset: {path}')
    x,y,m,s = zip(*rows)
    return TensorDataset(torch.tensor(x),torch.tensor(y),torch.tensor(m),torch.tensor(s))

def model():
    return nn.Sequential(nn.Linear(len(NUM)*2+len(CLASSES)+1,64),nn.ReLU(),nn.Linear(64,64),nn.ReLU(),nn.Linear(64,len(TARGETS)+3))

def loss(pred,y,mask,stance):
    terms=[]
    for i,k in enumerate(TARGETS):
        p=pred[:,i]
        v=nn.functional.binary_cross_entropy_with_logits(p,y[:,i],reduction='none') if k in BINARY else nn.functional.smooth_l1_loss(p,y[:,i],reduction='none')
        if mask[:,i].sum().item():
            terms.append((v*mask[:,i]).sum()/mask[:,i].sum())
    terms.append(nn.functional.cross_entropy(pred[:,len(TARGETS):],stance))
    return torch.stack(terms).mean()

@torch.no_grad()
def evaluate(net,data,device):
    net.eval(); sums=torch.zeros(len(TARGETS)); counts=torch.zeros_like(sums); correct=total=0; losses=0
    for x,y,m,s in DataLoader(data,batch_size=512):
        x,y,m,s=[v.to(device) for v in (x,y,m,s)]; p=net(x); losses+=loss(p,y,m,s).item()*len(x)
        for i,k in enumerate(TARGETS):
            err=((p[:,i]>=0).float()!=y[:,i]).float() if k in BINARY else (p[:,i]-y[:,i]).abs()*TARGETS[k]
            sums[i]+=(err*m[:,i]).sum().cpu(); counts[i]+=m[:,i].sum().cpu()
        correct+=(p[:,len(TARGETS):].argmax(1)==s).sum().item(); total+=len(x)
    return {'loss':losses/total,'stance_accuracy':correct/total,'targets':{k:{'count':int(counts[i]),'error_rate' if k in BINARY else 'mae':float(sums[i]/counts[i]) if counts[i] else None} for i,k in enumerate(TARGETS)}}

def train(dataset,output,epochs=20,device='cpu'):
    torch.manual_seed(42); dataset=Path(dataset); output=Path(output); output.mkdir(parents=True,exist_ok=True)
    report_path = dataset / "report.json"
    if report_path.exists() and json.loads(report_path.read_text(encoding="utf-8")).get("cohort", "human") != "human":
        raise ValueError("Training requires a human dataset, not baseline bot telemetry")
    tr,va,te=[load(dataset/(s+'.jsonl')) for s in ('train','validation','test')]
    net=model().to(device); opt=torch.optim.AdamW(net.parameters(),lr=.001); best=float('inf'); history=[]
    for epoch in range(epochs):
        net.train()
        for x,y,m,s in DataLoader(tr,batch_size=256,shuffle=True):
            x,y,m,s=[v.to(device) for v in (x,y,m,s)]; opt.zero_grad(); l=loss(net(x),y,m,s); l.backward(); opt.step()
        metrics=evaluate(net,va,device); history.append(metrics['loss']); print(epoch+1,metrics['loss'])
        if metrics['loss']<best:
            best=metrics['loss']; torch.save(net.state_dict(),output/'model.pt')
    net.load_state_dict(torch.load(output/'model.pt',map_location=device,weights_only=True))
    report={'validation':evaluate(net,va,device),'test':evaluate(net,te,device),'validation_history':history,'features':NUM,'categories':CLASSES,'targets':TARGETS,'seed':42}
    (output/'metrics.json').write_text(json.dumps(report,indent=2)); return report

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('dataset'); p.add_argument('output'); p.add_argument('--epochs',type=int,default=20); p.add_argument('--device',default='cpu',choices=['cpu','cuda']); a=p.parse_args()
    if a.epochs<1: p.error('epochs must be positive')
    train(a.dataset,a.output,a.epochs,a.device)
