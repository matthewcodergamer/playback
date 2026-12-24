cd /tmp/g; cp w/cell.blend w/cell_keep.blend; python3 /home/claude/playback/pipeline/recon3d/blender/cell.py /tmp/g/w 2>&1 | grep -iE "error|parts"
python3 - <<'P'
import numpy as np,sys; sys.path.insert(0,'/tmp/g'); from ov2 import mesh
m=dict(np.load('/tmp/g/w/cell.npz',allow_pickle=True)); u=np.load('/tmp/g/w/uv.npy'); assert len(u)==len(m['uv']); m['uv']=u; np.savez('/tmp/g/w/cell.npz',**m); mesh(); print('kept the layout')
P
python3 frames2.py 2>/dev/null | tail -1 | cut -c1-80; python3 feed.py 2>/dev/null | ./atlas2 w/mesh.bin 4096 w/atlas.raw $(python3 flags.py) 2>&1 | tail -1; python3 desk.py 2>/dev/null | ./atlas2 w/mesh.bin 4096 w/desk.raw 2>&1 | tail -1; python3 desk.py 2 2>/dev/null | ./atlas2 w/mesh.bin 4096 w/desk2.raw 2>&1 | tail -1; python3 fit3.py 2>&1 | grep -E "sheet|rror"; python3 pack3.py mesh
