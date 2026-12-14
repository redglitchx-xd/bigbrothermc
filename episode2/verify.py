import json, os, subprocess, sys
fps=int(os.environ['FPS']); width=int(os.environ['WIDTH'])
def probe(*args):
    return json.loads(subprocess.check_output(['ffprobe','-v','error','-of','json',*args,sys.argv[1]]))
v,a=probe('-show_streams')['streams']
assert v['codec_name']=='h264' and a['codec_name']=='aac' and a['channels']==2
assert (v['width'],v['height'])==(width,width*16//9)
assert v['r_frame_rate']==f'{fps}/1'
assert all(abs(float(s['duration'])-158)<.01 for s in [v,a])
frames=probe('-select_streams','v','-show_entries','frame=best_effort_timestamp_time')['frames']
assert len(frames)==158*fps
assert all(abs(float(f['best_effort_timestamp_time'])-i/fps)<.001 for i,f in enumerate(frames))
print('Verified',len(frames),'frames at',fps,'fps and 158 s stereo')
