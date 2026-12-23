import sys; sys.path.insert(0,'/tmp/h'); from rend import *
a=np.load('/tmp/h/w/axes.npz'); B,O=a['B'],a['O']; fn=sys.argv[1] if len(sys.argv)>1 else '/tmp/h/w/room_a.out'
def ortho(right,down,fwd,c,W,H,px,D=400):   # rows of the camera in room axes, centre c, px per unit
    Rr=np.array([right,down,fwd],float)@B; ctr=O+B.T@np.array(c,float); C=ctr-D*(np.array(fwd,float)@B); return np.r_[Rr.ravel(),-Rr@C,px*D,W/2,H/2,0].astype(np.float32)
def crop(fn,out,cond):
    v,e=model(fn); q=(v[:,:3]-O)@B.T; k=cond(q); v=v[k]; F=open(out,'wb'); np.array([len(v),0],np.int32).tofile(F); v.astype(np.float32).tofile(F); F.close(); return e
if __name__=='__main__':
    e=crop(fn,'/tmp/h/w/cut.out',lambda q:(q[:,2]<12)); px=20; W,H=1440,560
    v,_=model(fn); ex=np.array([1.9,1.9,1.9,.02,.02,.02],np.float32)
    def grid(im,x0,y0,px,yup):
        im=im.copy(); H,W=im.shape[:2]
        for g in range(-60,80,5):
            u=int((g-x0)*px); 
            if 0<=u<W: cv2.line(im,(u,0),(u,H),(90,90,90),1); cv2.putText(im,str(g),(u+2,12),0,.4,(255,255,0),1)
            q=int((y0-g)*px) if yup else int((g-y0)*px)
            if 0<=q<H: cv2.line(im,(0,q),(W,q),(90,90,90),1); cv2.putText(im,str(g),(2,q-2),0,.4,(255,255,0),1)
        return im
    front=look(render('/tmp/h/w/cut.out',[ortho((1,0,0),(0,-1,0),(0,0,-1),(16,-1,0),W,H,px)],W,H)[0],ex,(40,0,60)); front=grid(front,16-W/2/px,-1+H/2/px,px,True)
    crop(fn,'/tmp/h/w/cut2.out',lambda q:(q[:,1]<6)&(q[:,2]<14)); top=look(render('/tmp/h/w/cut2.out',[ortho((1,0,0),(0,0,1),(0,-1,0),(16,0,5),W,460,px)],W,460)[0],ex,(40,0,60)); top=grid(top,16-W/2/px,5-460/2/px,px,False)
    cv2.imwrite('/tmp/h/elev.jpg',np.vstack([front,top])[...,::-1],[1,90])
