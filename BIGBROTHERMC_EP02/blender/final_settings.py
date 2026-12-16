"""Shared, explicit Episode 02 final render settings.

The GPU backend is configured separately and must be selected explicitly. These
functions never change resolution, frame rate, duration, samples, or denoising.
"""

FINAL_FRAME_START=1
FINAL_FRAME_END=12600
FINAL_FPS=60
FINAL_WIDTH=1080
FINAL_HEIGHT=1920
FINAL_PERCENTAGE=100
CYCLES_SAMPLES=32


def apply_final_picture_settings(bpy,master):
    if (master.frame_start,master.frame_end,master.render.fps)!=(FINAL_FRAME_START,FINAL_FRAME_END,FINAL_FPS):
        raise SystemExit('Unexpected master timeline; expected frames 1-12600 at 60 fps.')
    master.render.use_sequencer=True
    for scene in bpy.data.scenes:
        scene.render.resolution_x=FINAL_WIDTH
        scene.render.resolution_y=FINAL_HEIGHT
        scene.render.resolution_percentage=FINAL_PERCENTAGE
        if scene is not master:
            scene.render.engine='CYCLES'
            scene.cycles.samples=CYCLES_SAMPLES
            scene.cycles.use_denoising=True
    if not master.sequence_editor:
        raise SystemExit('Master has no VSE timeline.')
    for strip in master.sequence_editor.strips:
        if strip.type=='TEXT':
            strip.font_size*=3
        if strip.type=='IMAGE' and strip.channel in (3,6):
            strip.transform.scale_x*=3
            strip.transform.scale_y*=3


def apply_final_video_output(master,filepath):
    """Configure the same H.264/AAC mux settings for final or a benchmark slice."""
    image=master.render.image_settings
    image.media_type='VIDEO'
    image.file_format='FFMPEG'
    image.color_mode='RGB'
    ffmpeg=master.render.ffmpeg
    ffmpeg.format='MPEG4'
    ffmpeg.codec='H264'
    ffmpeg.constant_rate_factor='HIGH'
    ffmpeg.audio_codec='AAC'
    ffmpeg.audio_channels='STEREO'
    ffmpeg.audio_mixrate=48000
    ffmpeg.audio_bitrate=192
    ffmpeg.use_autosplit=False
    master.render.filepath=str(filepath)
