# the 4K frames that belong to the solved moments
import subprocess,numpy as np,os
S='/home/claude/src_extract/'; K=[int(k) for k in np.load('/tmp/c/cams.npz')['id']]
C=[('529a0a21-01_LUCIA_WINDOW_2/lucia_window_char_stationary_cam_look_right_4k_60fps_2.mp4',178,150),('c31b7b2a-01_LUCIA_WINDOW_3/lucia_window_char_stationary_cam_slight_lookup_center_to_up_4k_60fps.mp4',359,120),('01_LUCIA_WINDOW__4_/lucia_window_major_turn_mission_trigger_4k_60fps.mp4',540,150),('01_LUCIA_WINDOW__4_/lucia_post_mission_trigger_char_stop_cam_center_to_left_4k_60fps.mp4',719,150),('01_LUCIA_WINDOW__4_/lucia_post_mission_trigger_cam_left_walk_forward_stop_4k_60fps.mp4',899,120),('01_LUCIA_WINDOW__5_/lucia_after_turn_left_again_press_x_interact_talk_to_zoey_4k_60fps.mp4',1079,30)]
V='scale=in_color_matrix=bt709:out_color_matrix=bt601:in_range=tv:out_range=pc:flags=accurate_rnd+full_chroma_int,format=yuvj444p'
for f,o,n in C:
    ids=[k for k in K if o<=k<o+n]; sel='+'.join('eq(n,%d)'%(k-o) for k in ids); subprocess.run(['ffmpeg','-y','-v','error','-i',S+f,'-vf',"select='%s',%s"%(sel,V),'-vsync','0','-q:v','1','-qmin','1','/tmp/g/k4/t_%04d.jpg']); 
    for i,k in enumerate(ids):
        p='/tmp/g/k4/t_%04d.jpg'%(i+1)
        if os.path.exists(p): os.rename(p,'/tmp/g/k4/%04d.jpg'%k)
import glob,cv2
L=sorted(glob.glob('/tmp/g/k4/[0-9]*.jpg')); print(len(L)); A=np.memmap('/tmp/f/ea900.rgb',np.uint8,'r').reshape(-1,900,1600,3)
bad=[]
for p in L:
    k=int(os.path.basename(p)[:4]); a=cv2.resize(np.array(A[k])[...,::-1],(800,450),interpolation=cv2.INTER_AREA).astype(np.float32); b=cv2.resize(cv2.imread(p),(800,450),interpolation=cv2.INTER_AREA).astype(np.float32); d=np.abs(a-b)[:400].mean()
    if d>5: bad.append((k,round(float(d),1)))
print('off',bad)
