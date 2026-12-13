"""Rebuild the music-free soundtrack with Python, numpy and FFmpeg."""
import wave, subprocess
import numpy as np
rng=np.random.default_rng(44)
r=44100
mix=np.zeros(60*r)
def put(t,a):
    i=round(t*r)
    mix[i:i+len(a)]+=a[:len(mix)-i]
for role,cuts,cues,speed in [
 ('s',[0,2.33,4.9,7.1,8.95,11.55,12.54],[1,6,15,21.3,41.6,53.58],1.04),
 ('h',[0,1.35,3.62,5.3,6.67,8.6,11,13.1,14.58],[12.1,18,24.25,27.35,32,36,46.1,55.05],.9)]:
    with wave.open('voices/'+role+'.wav') as f:
        a=np.frombuffer(f.readframes(f.getnframes()),'<i2').astype(float)
    for start,end,t in zip(cuts,cuts[1:],cues):
        b=a[int(r*start):int(r*end)]
        b=np.interp(np.arange(0,len(b),speed),np.arange(len(b)),b)
        b*=np.minimum(1,np.minimum(np.arange(len(b)),np.arange(len(b))[::-1])/400)
        put(t,b*.75/max(abs(b)))
def noise(n,w):return np.convolve(rng.normal(size=n),np.ones(w)/np.sqrt(w),'same')
def hit(t,f,v,w=12):
    x=np.arange(round(.32*r))/r
    put(t,v*np.exp(-x*22)*(.48*noise(len(x),w)+np.sin(6.283*f*x*(1-.9*x))))
with wave.open('voices/winter.wav') as f:
    a=np.frombuffer(f.readframes(f.getnframes()),'<i2').astype(float)
    line=np.concatenate([a[int(.1*r):int(.78*r)],a[int(1.04*r):]])
    put(57.14,line*.75/max(abs(line)))
hit(59.15,193,.19)
for t in [.32,3.35,40.6,53]:hit(t,118,.22)
for t in [8.5,26.7,52]:
    for i in range(6):hit(t+i*.036,140+60*i,.11,5)
for t in [50.45,50.85,51.3,51.63,52]:hit(t,370,.17,3)
for t in [10.46,11,11.54,*np.linspace(17.44,24.56,16),29.65,30.5,31.35,35.62,36.38,57.97,58.43]:hit(t,79,.14,33)
for start,end in [(5,9),(28,60),(33,60),(40.6,41.55),(53,54)]:
    lava=start==33
    x=np.arange(round((end-start)*r))/r
    fade=np.clip(np.minimum(x,end-start-x)*6,0,1)
    put(start,noise(len(x),85 if lava else 6)*fade*(.055 if len(x)<2*r else .012))
    for t in np.arange(start,end-.1,.24):
        v=np.arange(5000)/r
        put(t,.035*np.sin(6.28*rng.uniform(90,210)*(1 if lava else 3)*v*(1+4*v))*np.exp(-v*32))
subprocess.run(['ffmpeg','-loglevel','error','-y','-f','f32le','-ar',str(r),'-i','-','-b:a','160k','mix.m4a'],input=np.clip(mix,-1,1).astype('f').tobytes(),check=True)
subprocess.run(['ffmpeg','-loglevel','error','-y','-f','f32le','-ar',str(r),'-i','-','-b:a','160k','mix.mp3'],input=np.clip(mix,-1,1).astype('f').tobytes(),check=True)
