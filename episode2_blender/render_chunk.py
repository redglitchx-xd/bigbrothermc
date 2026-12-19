"""Render one recoverable silent H.264 frame-range chunk from the master blend."""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

import bpy

FPS = 60
TOTAL_FRAMES = 12600
SEGMENT_FRAMES = 60
WIDTH, HEIGHT = 1080, 1920


def run_ffmpeg(command, context: str):
    try:
        subprocess.run(command, check=True, capture_output=True, text=True)
    except subprocess.CalledProcessError as exc:
        raise SystemExit(f"{context} failed:\n{exc.stderr[-3000:]}") from exc


def verify_chunk(ffprobe: str, path: Path, expected_frames: int, width: int, height: int):
    result = subprocess.run(
        [ffprobe,"-v","error","-count_frames","-show_streams","-show_format","-of","json",str(path)],
        check=True,capture_output=True,text=True,
    )
    data = json.loads(result.stdout)
    videos = [stream for stream in data.get("streams",[]) if stream.get("codec_type")=="video"]
    audios = [stream for stream in data.get("streams",[]) if stream.get("codec_type")=="audio"]
    if len(videos)!=1 or audios:
        raise SystemExit(f"Chunk must contain one silent video stream; found {len(videos)} video and {len(audios)} audio streams.")
    video = videos[0]
    frames = int(video.get("nb_read_frames",-1))
    errors = []
    if video.get("codec_name")!="h264": errors.append(f"codec={video.get('codec_name')}")
    if (video.get("width"),video.get("height"))!=(width,height): errors.append(f"dimensions={video.get('width')}x{video.get('height')}, expected={width}x{height}")
    if video.get("pix_fmt")!="yuv420p": errors.append(f"pixel_format={video.get('pix_fmt')}")
    if video.get("avg_frame_rate")!="60/1": errors.append(f"frame_rate={video.get('avg_frame_rate')}")
    if frames!=expected_frames: errors.append(f"decoded_frames={frames}, expected={expected_frames}")
    if errors:
        raise SystemExit("Chunk technical verification failed: "+", ".join(errors))
    return frames


def frame_numbers(sequence_dir: Path):
    files = list(sequence_dir.glob("frame_*.png"))
    try:
        return sorted((int(file.stem.rsplit("_",1)[1]),file) for file in files)
    except (IndexError,ValueError) as exc:
        raise SystemExit(f"Unexpected Blender PNG sequence name in {sequence_dir}") from exc


def ffconcat_path(path: Path) -> str:
    return str(path.resolve()).replace("\\","\\\\").replace("'","'\\''")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--blend", type=Path, required=True)
    parser.add_argument("--start", type=int, required=True)
    parser.add_argument("--end", type=int, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--samples", type=int, default=8)
    parser.add_argument("--resolution-percentage", type=int, default=100,
                        help="Blender output scale; 50 creates a 540x960 review proxy instead of 1080x1920.")
    parser.add_argument("--segment-frames", type=int, default=SEGMENT_FRAMES)
    parser.add_argument("--ffmpeg", default="ffmpeg")
    parser.add_argument("--ffprobe", default="ffprobe")
    parser.add_argument("--still", action="store_true")
    args = parser.parse_args()
    if not args.blend.is_file():
        raise SystemExit(f"Blend file not found: {args.blend}")
    if args.start < 1 or args.end < args.start or args.end > TOTAL_FRAMES:
        raise SystemExit(f"Invalid frame range; expected 1 <= start <= end <= {TOTAL_FRAMES}")
    if args.segment_frames < 1:
        raise SystemExit("--segment-frames must be a positive integer")
    if not 1 <= args.resolution_percentage <= 100:
        raise SystemExit("--resolution-percentage must be between 1 and 100")
    output_width = WIDTH * args.resolution_percentage // 100
    output_height = HEIGHT * args.resolution_percentage // 100
    if output_width < 2 or output_height < 2:
        raise SystemExit("Requested resolution scale is too small")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=str(args.blend.resolve()))
    scene = bpy.context.scene
    scene.render.resolution_x = WIDTH
    scene.render.resolution_y = HEIGHT
    scene.render.resolution_percentage = args.resolution_percentage
    scene.render.fps = FPS
    scene.render.fps_base = 1.0
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = args.samples
    scene.cycles.use_denoising = True
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 4
    scene.render.use_sequencer = False
    scene.render.film_transparent = False
    scene.render.use_file_extension = True

    if args.still:
        still_path = args.output.resolve().with_suffix(".png")
        scene.render.image_settings.file_format = "PNG"
        scene.render.image_settings.color_mode = "RGB"
        scene.render.filepath = str(still_path.with_suffix(""))
        scene.frame_set(args.start)
        started = time.monotonic()
        bpy.ops.render.render(write_still=True)
        elapsed = time.monotonic()-started
        if not still_path.is_file():
            raise SystemExit(f"Still render was not created: {still_path}")
        print(f"Rendered frame {args.start}: {still_path} (render_seconds={elapsed:.3f})",flush=True)
        return

    output = args.output.resolve()
    if output.suffix.lower()!=".mp4":
        output = output.with_suffix(".mp4")
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.use_file_extension = True
    segment_total = (args.end-args.start+args.segment_frames)//args.segment_frames
    # Keep disk use bounded: render at most one minute of PNG frames at a time,
    # encode it to a silent MP4 segment, then discard the temporary images.
    work_dir = Path(tempfile.mkdtemp(prefix=f".{output.stem}-frames-",dir=output.parent))
    segment_files = []
    started = time.monotonic()
    try:
        segment_index = 0
        for start_frame in range(args.start,args.end+1,args.segment_frames):
            end_frame = min(args.end,start_frame+args.segment_frames-1)
            expected = list(range(start_frame,end_frame+1))
            sequence_dir = work_dir/f"frames-{segment_index:03d}"
            sequence_dir.mkdir(parents=True,exist_ok=True)
            scene.frame_start = start_frame
            scene.frame_end = end_frame
            scene.render.filepath = str(sequence_dir/"frame_####")
            render_started = time.monotonic()
            bpy.ops.render.render(animation=True)
            render_elapsed = time.monotonic()-render_started
            rendered = frame_numbers(sequence_dir)
            numbers = [frame for frame,_ in rendered]
            if numbers!=expected:
                raise SystemExit(
                    f"PNG segment {segment_index+1}/{segment_total} is incomplete: "
                    f"expected frames {start_frame}-{end_frame}, found {numbers[:3]}..{numbers[-3:]} ({len(numbers)} frames)"
                )
            digit_width = len(rendered[0][1].stem.rsplit("_",1)[1])
            pattern = sequence_dir/f"frame_%0{digit_width}d.png"
            segment = work_dir/f"segment-{segment_index:03d}.mp4"
            encode_started = time.monotonic()
            run_ffmpeg(
                [args.ffmpeg,"-hide_banner","-loglevel","error","-y",
                 "-framerate",str(FPS),"-start_number",str(start_frame),"-i",str(pattern),
                 "-frames:v",str(len(expected)),"-c:v","libx264","-preset","fast","-crf","18",
                 "-pix_fmt","yuv420p","-r",str(FPS),"-g",str(FPS),"-keyint_min",str(FPS),
                 "-sc_threshold","0","-an","-movflags","+faststart",str(segment)],
                f"FFmpeg segment encode {segment_index+1}/{segment_total}",
            )
            encode_elapsed = time.monotonic()-encode_started
            if not segment.is_file() or segment.stat().st_size<1_000:
                raise SystemExit(f"Encoded segment is missing or invalid: {segment}")
            segment_files.append(segment)
            shutil.rmtree(sequence_dir,ignore_errors=True)
            print(
                f"CHUNK_SEGMENT {segment_index+1}/{segment_total} frames={start_frame}-{end_frame} "
                f"render_seconds={render_elapsed:.3f} encode_seconds={encode_elapsed:.3f}",
                flush=True,
            )
            segment_index += 1

        concat_file = work_dir/"concat.txt"
        concat_file.write_text("".join(f"file '{ffconcat_path(path)}'\n" for path in segment_files),encoding="utf-8")
        run_ffmpeg(
            [args.ffmpeg,"-hide_banner","-loglevel","error","-y","-f","concat","-safe","0",
             "-i",str(concat_file),"-c","copy","-movflags","+faststart",str(output)],
            "FFmpeg lossless segment concatenation",
        )
    finally:
        shutil.rmtree(work_dir,ignore_errors=True)

    expected_frames = args.end-args.start+1
    if not output.is_file() or output.stat().st_size<100_000:
        raise SystemExit(f"Render did not produce a plausible MP4: {output}")
    decoded_frames = verify_chunk(args.ffprobe,output,expected_frames,output_width,output_height)
    elapsed = time.monotonic()-started
    print(
        f"Chunk complete: {output} ({output.stat().st_size} bytes; frames={decoded_frames}; "
        f"resolution={output_width}x{output_height}; render_and_encode_seconds={elapsed:.3f}; silent H.264)",
        flush=True,
    )


if __name__ == "__main__":
    main()
