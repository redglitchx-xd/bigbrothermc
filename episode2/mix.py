"""Run from repository root. Cuts from the original two speakers, in seconds."""
import numpy as np, subprocess as sp, json, functools
from pathlib import Path
p=Path('episode2'); R=44100; N=158*R
mix=np.zeros((N,2),np.float32); cues=[]
@functools.lru_cache(None)
def audio(f):
 return np.frombuffer(sp.check_output(['ffmpeg','-loglevel','error','-i',str(f),'-ar',str(R),'-ac','1','-f','f32le','-']),'<f4')
def play(x,t,v,rate=1,pan=0):
 i=round(t*R);a=np.arange(0,len(x),rate)[:N-i];y=np.interp(a,np.arange(len(x)),x);y*=v/max(.001,np.max(abs(y)));k=min(320,len(y)//2);fade=np.linspace(0,1,k);y[:k]*=fade;y[-k:]*=fade[::-1];mix[i:i+len(y)]+=y[:,None]*np.sqrt([1-pan,1+pan])
def take(n,*rows):
 hero=n.startswith('h');x=audio(p/(n+'.wav'));rate=.90 if hero else 1.04
 for t,a,b,line in rows:
  play(x[int(a*R):int(b*R)],t,.68,rate,-.055 if hero else .02);cues.append([t,t+max(.94,(b-a)/rate+.14),int(hero),line])
take('steve1',(.26,0,1.29,'Just one more block!'),(4.24,1.38,3.8,'Okay... THIS is the last one.'),(10.15,3.85,5.58,'Ooh! One more!'),(19,5.61,7.31,"It's just a little snow!"),(25.68,7.36,8.51,'...Fair enough.'),(34.4,8.6,9.87,'Hey, big bro?'),(36.59,9.91,12.25,'Why does everyone run away when they see you?'),(41.11,12.3,14.88,'Yeah... total mystery.'))
take('hero1',(1.82,0,2.1,'You said that twelve blocks ago.'),(15.84,2.18,4.98,"We should head home. There's a storm coming."),(22.4,5.01,7.74,"I'd rather not have a frozen little brother."),(35.76,7.8,8.48,'Hmm?'),(39.63,8.51,9.64,'No idea.'))
take('steve2',(50.55,0,1.39,'WHAT? No!'),(54.84,1.42,3.32,"I'm a professional Minecrafter!"),(59.65,3.34,4.68,'That was DIFFERENT!'),(68,4.71,5.59,'Bro?'),(71.2,5.6,7.52,'Okay... very funny.'),(76,7.57,8.36,'Big bro?'))
take('hero2',(49.2,0,1.05,'You scared?'),(56.9,1.08,3.49,"You couldn't build a cobblestone generator."),(80,3.55,4.42,'Boo!'),(82.47,4.43,5.51,'Ha ha ha!'),(86.1,5.52,6.65,'Love you too.'))
take('steve3',(80.96,0,.87,'AAAAAH!'),(84.72,.88,2,'I HATE YOU!'),(95.16,2.01,3.18,"We're gonna die?!"),(99.25,3.19,4.34,'IN THIS?!'),(113.48,4.35,5.22,'Wow...'),(115,5.23,7,'A five-star hotel.'),(120.22,7.01,8.53,'Can I get a private room?'),(126.44,8.54,9.76,'Seriously?'))
take('hero3',(92.85,0,1.84,"We're not making it home tonight."),(96.58,1.88,2.64,'No.'),(97.55,2.66,4.04,"We're going camping."),(117.05,4.09,6.34,'Only the best for my little brother.'),(124.36,6.36,7.21,'There.'))
take('steve4',(132.17,0,1.53,'Hey... bro?'),(134.73,1.54,3.03,'Can we leave the torch on?'),(138.73,3.04,6.01,"I'm not! I just... like the light."),(144.13,6.1,7.5,'Goodnight, big bro.'))
take('hero4',(133.68,0,.92,'Yeah?'),(136.46,.94,2.92,"I thought you weren't scared of the dark."),(141.89,2.94,4.84,'Of course, little brother.'),(145.83,4.85,5.79,'Goodnight.'),(156.22,5.8,7.04,'You made a friend.'))
take('shock',(154.53,0,1.4,"BRO! WHO'S THAT?!"))
cues.sort()
for a,b in zip(cues,cues[1:]):a[1]=round(min(a[1],b[0]-.02),3)
(p/'lines.json').write_text(json.dumps(cues,indent=1))
def fx(t,name,v=.16,rate=1,pan=0):play(audio((Path('sounds') if '/' in name else p)/(name+'.ogg')),t,v,rate,pan)
for i,t in enumerate([.43,.78,1.13,7.38,7.73,8.08,11.97,12.32,12.67]):
 fx(t,'step/stone'+str(i%4+1));
 if i%3==2:fx(t,'dig/stone1');fx(t+.41,'random/pop',.115);fx(t+.74,'random/fizz',.07)
for t in range(0,29,4):fx(t,'liquid/water',.045,1,-.33);fx(t,'liquid/lava',.043,1,.4)
for a,b,d in [(27.5,34.3,.43),(42.4,49,.46),(51.4,54.5,.42),(60,67,.41),(73.4,75,.55),(88.9,92.6,.39),(150.4,153,.38)]:
 for i,t in enumerate(np.arange(a,b,d)):
  fx(t,'step/snow'+str(i%4+1),.125,.99+i%3*.04,(-1)**i*.22)
  if t<68:fx(t+.16,'step/snow'+str((i+1)%4+1),.065,.88,-.42)
# No zombie sample in the supplied pack. Layer a distant, wavering vocal drone under the cave ambience.
for t in [47,52.12]:
 fx(t,'cave3',.058,.92,-.56)
 u=np.arange(R*2)/R;phase=2*np.pi*np.cumsum(79+11*np.sin(4*u)+2*np.sin(76*u))/R
 groan=np.sin(np.pi*u/2)**2*sum(np.sin(n*phase)/n**.6 for n in [1,2,3,5,7,9]);play(groan,t,.105,.96,-.48)
for t in [81.5,81.64,87.9,88.3]:fx(t,'dig/gravel2',.23,.8)
for i in range(75):
 t=101.4+(i//3)*.324+(i%3)*.054
 fx(t,'dig/'+('gravel' if i<15 else 'stone')+str(i%2+1),.117 if i%3==0 else .053,.93+i%4*.05,.27*(-1)**(i//3))
 if i%3==0:fx(t+.19,'random/pop',.054)
for t in [110.1,110.6,111.1,111.6,112.1]:fx(t,'dig/wood1',.17)
fx(112.45,'close');fx(123.85,'dig/gravel1');fx(128.55,'dig/gravel4');fx(129,'random/pop',.09)
for t in range(110,152,3):fx(t,'fire_crackle1',.069)
# Three short decaying door resonances timed to the branch contacts.
u=np.arange(R//4)/R
for i,t in enumerate([153.24,153.59,153.97]):
 knock=(np.sin(2*np.pi*146*u)+.59*np.sin(2*np.pi*377*u)+.27*np.sin(2*np.pi*821*u))*np.exp(-27*u)
 play(knock,t,.39,.98+i*.03);fx(t,'wood1',.105,.9)
for t in [15,20,31,44,61,64,72,85,98,148]:fx(t,'wind'+str(t%2+1),.12 if t in [20,64] else .051)
rng=np.random.default_rng(42);points=[0,15,20,21,24,55,62,65,69,80,94,111,112.5,146,150,157,158]
for c in range(2):
 x=rng.standard_normal(N).cumsum();wind=(x-np.roll(x,91))/10;wind[:100]=0
 vol=np.interp(np.arange(N)/R,points,[.004,.008,.011,.065,.012,.014,.025,.083,.039,.014,.031,.022,.004,.004,.02,.019,0]);mix[:,c]+=vol*wind
mix[-R//2:]*=np.linspace(1,0,R//2)[:,None]
sp.run(['ffmpeg','-loglevel','error','-y','-f','f32le','-ar',str(R),'-ac','2','-i','-','-af','alimiter=limit=0.89:latency=1:level=0','-b:a','256k',str(p/'mix.m4a')],input=mix.tobytes(),check=True)
