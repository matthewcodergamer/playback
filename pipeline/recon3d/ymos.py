import sys; sys.path.insert(0,'/tmp/h'); from yardlib import *
print(TW,TH); cv=np.zeros((TH,TW),np.float32); I=[];M=[]
for i in ids[::3]: a,m=view(int(i),True); I.append(cv2.resize(a,(TW//2,TH//2),interpolation=cv2.INTER_AREA));M.append(cv2.resize(m,(TW//2,TH//2))>250)
I=np.array(I);M=np.array(M); print('coverage',M.any(0).mean().round(2)); 
# brightness of each view against the common picture
g=np.ones((len(I),3)); 
for _ in range(6):
    S=np.where(M[...,None],I*g[:,None,None],np.nan); med=np.nanmedian(S,0); 
    for k in range(len(I)): o=M[k]&np.isfinite(med[...,0]); 
    g=np.array([np.nanmedian((med/np.maximum(I[k],1))[M[k]],0) if M[k].sum()>50 else g[k] for k in range(len(I))]); g/=g.mean(0)
print('gain range',g.min(0).round(2),g.max(0).round(2)); mos=np.nan_to_num(med,nan=0).clip(0,255).astype(np.uint8); cv2.imwrite('/tmp/h/mos.jpg',mos[...,::-1],[1,92]); np.savez('/tmp/h/w/ygain.npz',i=ids[::3],g=g)
cc=(M.sum(0)*255/len(M)).astype(np.uint8); cv2.imwrite('/tmp/h/moscov.jpg',cc)
