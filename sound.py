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
 ('s',[0,2.33,4.9,7.1,8.95,11.55,12.54],[1,6,15,21.3,39,48.95],1.04),
 ('h',[0,1.35,3.62,5.3,6.67,8.6,11,13.1,14.58],[12.1,18,24.25,27.35,32,35.1,42,50.27],.9)]:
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
with wave.open('voices/lesson.wav') as f:
    a=np.frombuffer(f.readframes(f.getnframes()),'<i2').astype(float)
    put(52.32,a*.72/max(abs(a)))
# Low, slowly changing wind and a quiet wood crackle behind the dialogue.
time=np.arange(60*r)/r
put(0,noise(len(time),250)*(.005+.003*np.sin(time*1.3))*np.minimum(1,(60-time)*3))
for t in rng.uniform(0,59.6,154):hit(t,695,.006,2)
hit(57.67,193,.19)
for t in [.32,3.35,38.2,48.42]:hit(t,118,.22)
for t in [8.5,26.7,47.42]:
    for i in range(6):hit(t+i*.036,140+60*i,.11,5)
for t in [45.87,46.27,46.72,47.05,47.42]:hit(t,370,.17,3)
for t in [10.46,11,11.54,*np.linspace(17.44,24.56,16),29.65,30.5,31.35,34.8,35.39,51.67,52.16,55.06,55.57,56.12,56.66]:
    hit(t,79,.12,33)
    put(t,noise(7800,6)*.038*np.hanning(7800))
for start,end in [(5,9),(28,60),(33,60),(38.2,39.15),(48.42,49.42)]:
    lava=start==33
    x=np.arange(round((end-start)*r))/r
    fade=np.clip(np.minimum(x,end-start-x)*6,0,1)
    put(start,noise(len(x),85 if lava else 6)*fade*(.055 if len(x)<2*r else .012))
    for t in np.arange(start,end-.1,.24):
        v=np.arange(5000)/r
        put(t,.035*np.sin(6.28*rng.uniform(90,210)*(1 if lava else 3)*v*(1+4*v))*np.exp(-v*32))
subprocess.run(['ffmpeg','-loglevel','error','-y','-f','f32le','-ar',str(r),'-i','-','-b:a','160k','mix.m4a'],input=np.clip(mix,-1,1).astype('f').tobytes(),check=True)
subprocess.run(['ffmpeg','-loglevel','error','-y','-f','f32le','-ar',str(r),'-i','-','-b:a','160k','mix.mp3'],input=np.clip(mix,-1,1).astype('f').tobytes(),check=True)
