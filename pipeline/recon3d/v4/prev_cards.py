import sys; sys.path.insert(0,'/tmp/v4'); import json,numpy as np,cv2,shellfix,cards
SH=json.load(open('/tmp/v4/shell2.json')); im=shellfix.fix('win',SH['win']); o=cards.paint(im,SH['win']); a=np.clip(o*255*.8*2.2,0,255).astype(np.uint8)[...,::-1]; cv2.imwrite('/tmp/k/win2.jpg',a[90:400,560:])
SA=np.zeros((2,4096,4096,3),np.uint8); c=np.zeros((2,4096,4096),np.uint8); cards.cards(SA,c); cv2.imwrite('/tmp/k/cards.jpg',cv2.convertScaleAbs(SA[1,3880:,2024:3600,::-1],alpha=2.4))
