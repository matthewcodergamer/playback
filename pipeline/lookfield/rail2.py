# the walk runs on into the clip that follows it (same take), up to the end of the standing stretch at Zoey
import subprocess,json; from idles import *
p=subprocess.Popen(['ffmpeg','-loglevel','error','-i','rail.mp4','-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE)
e=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s','1600x900','-r','60','-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-preset','slow','-crf','23','-g','15','-bf','0','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart','walk_web.mp4'],stdin=subprocess.PIPE)
n=0
while True:
    b=p.stdout.read(1600*900*3)
    if len(b)<1600*900*3: break
    e.stdin.write(b); n+=1
for i in range(1138,1139+42): e.stdin.write(np.ascontiguousarray(synth(F(i,1),F(i+1,1),F(i,0),F(i+1,0),.5,.5)).tobytes()); e.stdin.write(np.ascontiguousarray(F(i+1,1)).tobytes()); n+=2
e.stdin.close(); e.wait(); print('frames',n)
