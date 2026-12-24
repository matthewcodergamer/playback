import sherpa_onnx as so, soundfile as sf, numpy as np, glob, sys, os
T='m/sherpa-onnx-ced-small-audio-tagging-2024-04-19/'
tg=so.AudioTagging(so.AudioTaggingConfig(model=so.AudioTaggingModelConfig(ced=T+'model.int8.onnx',num_threads=2),labels=T+'class_labels_indices.csv',top_k=5))
W='m/sherpa-onnx-whisper-small.en/small.en-'
rc=so.OfflineRecognizer.from_whisper(encoder=W+'encoder.int8.onnx',decoder=W+'decoder.int8.onnx',tokens=W+'tokens.txt',num_threads=2)
import scipy.signal as ss
for f in sorted(glob.glob('src/*.wav')):
    if 'YouCut' in f: continue
    x,sr=sf.read(f,dtype='float32'); m=ss.resample_poly(x.mean(1),1,3); g=min(40,.12/max(np.sqrt((m**2).mean()),1e-6)); m=np.clip(m*g,-1,1); print('=====',os.path.basename(f),'gain %.1f'%g)
    v=so.VadModelConfig(); v.silero_vad.model='m/vad.onnx'; v.sample_rate=16000; v.silero_vad.threshold=.4; V=so.VoiceActivityDetector(v,buffer_size_in_seconds=300)
    for i in range(0,len(m)-512,512): V.accept_waveform(m[i:i+512])
    V.flush()
    while not V.empty():
        s=V.front; a=np.array(s.samples,np.float32); st=rc.create_stream(); st.accept_waveform(16000,np.r_[np.zeros(4000,np.float32),a,np.zeros(8000,np.float32)]); rc.decode_stream(st); print('  say %.2f-%.2f'%(s.start/16000,(s.start+len(a))/16000),st.result.text.strip()); V.pop()
    for t in np.arange(0,len(m)/16000-2,2.):
        st=tg.create_stream(); st.accept_waveform(16000,m[int(t*16000):int((t+2)*16000)]); r=tg.compute(st); print('  %5.1f %5.1f dB '%(t,20*np.log10(np.sqrt((x[int(t*sr):int((t+2)*sr)]**2).mean())+1e-9)),', '.join('%s %.2f'%(e.name,e.prob) for e in r if e.prob>.06))
