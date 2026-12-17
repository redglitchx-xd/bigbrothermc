import os, subprocess, imageio_ffmpeg
ff = imageio_ffmpeg.get_ffmpeg_exe()
src = "/home/user/bigbrothermc/episode02/renders/low/f%05d.png"
out = "/home/user/bigbrothermc/episode02/BIGBROTHERMC_Episode_02_270x480_60fps.mp4"
cmd = [ff, "-y", "-framerate", "60", "-start_number", "1", "-i", src,
       "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
       "-r", "60", "-movflags", "+faststart", out]
subprocess.run(cmd, check=True)
print("ENCODED", out, os.path.getsize(out))
