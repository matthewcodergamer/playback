import numpy as np,cv2,sys
A=np.memmap('/tmp/g/a540.rgb',np.uint8,'r').reshape(-1,540,960,3)
def sheet(ts,out,cols=6,w=400):
    T=[]
    for t in ts:
        i=int(round((t-606)*30)); o=cv2.resize(np.array(A[i]),(w,int(w*9/16)),interpolation=cv2.INTER_AREA); cv2.putText(o,'%.2f'%t,(6,22),0,.6,(255,255,0),2); T.append(o)
    while len(T)%cols: T.append(T[0]*0)
    cv2.imwrite(out,np.vstack([np.hstack(T[i:i+cols]) for i in range(0,len(T),cols)])[...,::-1],[1,88])
if __name__=='__main__':
    sheet(np.arange(663.5,684.4,.5),'w1.jpg'); sheet([616,616.5,617,617.5,618,618.5,619,619.5,620,620.5,621,621.5,622,622.5,623,629,630,631,632,633,634,634.5,635,636,641,642,643,644,645,646,647,648,649,650,651,652,653,654,655,656,661,662],'w2.jpg')
