import sys, torch, torch.nn.functional as F, numpy as np, cv2, types, importlib.util
torch.set_num_threads(2); torch.set_grad_enabled(False)
pk=types.ModuleType('vsr'); pk.__path__=['/tmp/rife/w/vsrife']; sys.modules['vsr']=pk
import importlib; mod=importlib.import_module('vsr.IFNet_HDv3_v4_26'); W=importlib.import_module('vsr.warplayer')
src=open('/tmp/rife/w/vsrife/IFNet_HDv3_v4_26.py').read()
class Net(mod.IFNet): pass
code=src[src.index('    def forward(self, img0, img1, timestep'):].replace('return warped_img0 * mask + warped_img1 * (1 - mask)','return flow, mask'); ns={'torch':torch,'warp':W.warp}
import textwrap; exec(textwrap.dedent(code),ns); mod.IFNet.forward=ns['forward']
net=mod.IFNet(1.0); sd={k.replace('module.',''):v for k,v in torch.load('/tmp/rife/f.pkl',map_location='cpu',weights_only=True).items()}
print('missing',net.load_state_dict(sd,strict=False).missing_keys); net.eval()
_g={}
def grid(h,w):
    if (h,w) not in _g:
        div=torch.tensor([(w-1)/2,(h-1)/2]); a=torch.linspace(-1,1,w).view(1,1,1,w).expand(-1,-1,h,-1); b=torch.linspace(-1,1,h).view(1,1,h,1).expand(-1,-1,-1,w); _g[(h,w)]=(div,torch.cat([a,b],1))
    return _g[(h,w)]
def T(x): return torch.from_numpy(np.ascontiguousarray(x)).permute(2,0,1)[None].float()/255
def flows(a,b,t,scale=1.0):
    """a,b uint8 rgb same size -> flow(4), mask at their size"""
    h,w=a.shape[:2]; s=int(64/scale) if scale<1 else 64; ph,pw=(-h)%s,(-w)%s
    A=F.pad(T(a),(0,pw,0,ph),mode='replicate'); B=F.pad(T(b),(0,pw,0,ph),mode='replicate'); H_,W_=A.shape[2:]
    net.scale_list=[16/scale,8/scale,4/scale,2/scale,1/scale]; d,g=grid(H_,W_)
    fl,m=net(A,B,torch.full((1,1,H_,W_),float(t)),d,g,net.encode(A),net.encode(B)); return fl[0,:,:h,:w].numpy(),m[0,0,:h,:w].numpy()
def synth(A,B,a,b,t,scale=1.0):
    """hi-res A,B; flow estimated on lo-res a,b"""
    fl,m=flows(a,b,t,scale); H_,W_=A.shape[:2]; h,w=a.shape[:2]; k=W_/w
    U=lambda x: cv2.resize(x,(W_,H_),interpolation=cv2.INTER_LINEAR); gx,gy=np.meshgrid(np.arange(W_,dtype=np.float32),np.arange(H_,dtype=np.float32))
    wa=cv2.remap(A,gx+U(fl[0])*k,gy+U(fl[1])*k,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE); wb=cv2.remap(B,gx+U(fl[2])*k,gy+U(fl[3])*k,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
    mm=U(m)[...,None]; return np.clip(wa*mm+wb*(1-mm),0,255).astype(np.uint8)
