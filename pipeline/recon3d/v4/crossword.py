# crossword.py: the open puzzle book on the table: the filmed corner of the grid, carried on by the half turn that such grids have
import numpy as np,cv2
G=["#.#..##.##.##","##.##.#....##",".............","######.##.#..","##..#..#.####","##.##.##..#.#",".#...#...#.#.","#.#..##.##.##","####.#..#..##","..#.##.######",".............","##....#.##.##","##.##.##..#.#"]
def sheet():
    S=110; I=np.full((int(4.75*S),int(4.1*S),3),(.70,.775,.83),np.float32); I[int(2.3*S):]=(.52,.585,.635); r=np.random.default_rng(3); c=int(.147*S); x0,y0=int(.86*S),int(.12*S)
    cv2.rectangle(I,(x0-2,y0-2),(x0+13*c+1,y0+13*c+1),(.2,.22,.24),1,cv2.LINE_AA)
    for j,row in enumerate(G):
        for i,ch in enumerate(row):
            p=(x0+i*c,y0+j*c); cv2.rectangle(I,p,(p[0]+c,p[1]+c),(.42,.47,.5),1)
            if ch=='#': cv2.rectangle(I,(p[0]+1,p[1]+1),(p[0]+c-1,p[1]+c-1),(.13,.15,.17),-1)
    for x,w,y,y1 in ((int(.12*S),int(.6*S),.14,2.1),(int(2.95*S),int(.9*S),.14,2.1),(int(.2*S),int(1.6*S),2.6,4.5),(int(2.2*S),int(1.6*S),2.6,4.5)):     # columns of small print
        for yy in np.arange(y,y1,.075):
            u=0
            while u<w-6: n=int(r.integers(4,14)); cv2.line(I,(x+u,int(yy*S)),(x+min(u+n,w),int(yy*S)),(.40,.44,.48) if y<2 else (.36,.41,.45),1); u+=n+int(r.integers(2,5))
    v=np.abs(np.arange(I.shape[0])/S-2.3); I*=(1-.38*np.exp(-(v/.10)**2)-.10*np.exp(-(v/.5)**2))[:,None,None]; return cv2.GaussianBlur(I,(0,0),.7),S
def page(P):
    I,S=sheet(); e1=np.array([3.1,-1.9])/3.636; e2=np.array([.525,.851]); d=P[:,[0,2]]-[38.0,39.1]; M=np.linalg.inv(np.c_[e1,e2]); q=(d@M.T).astype(np.float32); r=(len(q)+999)//1000; mx=np.zeros(r*1000,np.float32); my=mx.copy(); mx[:len(q)]=q[:,0]*S-.5; my[:len(q)]=q[:,1]*S-.5; return cv2.remap(I,mx.reshape(r,1000),my.reshape(r,1000),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE).reshape(-1,3)[:len(q)]
