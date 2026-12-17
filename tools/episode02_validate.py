#!/usr/bin/env python3
"""Read-only Blender 5.0.1 validation and review renders for existing Episode 02 files.

Run from Blender's bpy-enabled Python. All project files are copied to an isolated
scratch tree by the workflow. This script never saves a .blend file.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import traceback
from pathlib import Path

EXPECTED = [
    "BIGBROTHERMC_EP02/previews/master/episode-02-master-WIP.blend",
    "BIGBROTHERMC_EP02/previews/scene-01/scene-01.blend",
    "BIGBROTHERMC_EP02/previews/scene-02/scene-02.blend",
    "BIGBROTHERMC_EP02/previews/scene-03-05/scene-03-05.blend",
    "BIGBROTHERMC_EP02/previews/scene-06-08/scene-06-08.blend",
    "BIGBROTHERMC_EP02/previews/walk-test/walk-test.blend",
]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def safe_name(text: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", text).strip("_.") or "unnamed"


def socket_value(node, name):
    try:
        value = node.inputs[name].default_value
        if hasattr(value, "__len__"):
            return [round(float(v), 6) for v in value]
        return round(float(value), 6)
    except Exception:
        return None


def inspect_scene(scene, bpy, root: Path) -> dict:
    objects = list(scene.objects)
    cameras = [o.name for o in objects if o.type == "CAMERA"]
    named_cameras = [n for n in cameras if any(w in n.lower() for w in ("steve", "pov", "first"))]
    armatures = [o.name for o in objects if o.type == "ARMATURE"]
    named_chars = [o.name for o in objects if any(w in o.name.lower() for w in ("steve", "herobrine", "hero"))]
    hand_arm = [o.name for o in objects if any(w in o.name.lower() for w in ("hand", "arm", "forearm", "wrist"))]
    eye_objects = [o.name for o in objects if "eye" in o.name.lower()]
    lights = []
    for obj in objects:
        if obj.type == "LIGHT":
            lights.append({"name": obj.name, "type": obj.data.type,
                           "energy": round(float(obj.data.energy), 4),
                           "color": [round(float(v), 4) for v in obj.data.color]})
    anim_objects = []
    for obj in objects:
        ad = obj.animation_data
        if ad and (ad.action or ad.nla_tracks):
            anim_objects.append({"name": obj.name,
                                 "action": ad.action.name if ad.action else None,
                                 "nla_tracks": len(ad.nla_tracks)})
    mats = {}
    for mat in bpy.data.materials:
        if mat.name not in mats:
            principled = []
            if mat.node_tree:
                for node in mat.node_tree.nodes:
                    if node.type == "BSDF_PRINCIPLED":
                        principled.append({
                            "base_color": socket_value(node, "Base Color"),
                            "emission_color": socket_value(node, "Emission Color"),
                            "emission_strength": socket_value(node, "Emission Strength"),
                            "roughness": socket_value(node, "Roughness"),
                        })
            mats[mat.name] = {"diffuse_color": [round(float(v), 5) for v in mat.diffuse_color],
                              "principled": principled,
                              "eye_named": "eye" in mat.name.lower()}
    images = []
    missing = []
    for image in bpy.data.images:
        packed = bool(image.packed_file or getattr(image, "packed_files", []))
        path = image.filepath
        resolved = ""
        exists = None
        if path and not path.startswith(("<", "//")):
            try:
                resolved = bpy.path.abspath(path, start=str(root))
                exists = Path(resolved).exists()
            except Exception:
                exists = False
        elif path.startswith("//"):
            try:
                resolved = bpy.path.abspath(path)
                exists = Path(resolved).exists()
            except Exception:
                exists = False
        if not packed and exists is False:
            missing.append({"image": image.name, "filepath": path, "resolved": resolved})
        images.append({"name": image.name, "filepath": path, "resolved": resolved,
                       "packed": packed, "exists": exists,
                       "size": list(image.size) if image.size else None})
    libraries = []
    for lib in bpy.data.libraries:
        resolved = bpy.path.abspath(lib.filepath)
        libraries.append({"filepath": lib.filepath, "resolved": resolved,
                          "exists": Path(resolved).exists()})
        if not Path(resolved).exists():
            missing.append({"library": lib.filepath, "resolved": resolved})
    fcurves = 0
    for action in bpy.data.actions:
        for layer in getattr(action, "layers", []):
            for strip in getattr(layer, "strips", []):
                try:
                    bag = strip.channelbag(action.slots[0])
                    fcurves += len(bag.fcurves) if bag else 0
                except Exception:
                    pass
        fcurves += len(getattr(action, "fcurves", []))
    return {
        "name": scene.name,
        "camera": scene.camera.name if scene.camera else None,
        "camera_objects": cameras,
        "steve_pov_camera_candidates": named_cameras,
        "frame_start": int(scene.frame_start), "frame_end": int(scene.frame_end),
        "fps": int(scene.render.fps), "fps_base": float(scene.render.fps_base),
        "resolution": [int(scene.render.resolution_x), int(scene.render.resolution_y)],
        "render_engine": scene.render.engine,
        "objects_total": len(objects),
        "object_type_counts": {t: sum(o.type == t for o in objects)
                                for t in sorted({o.type for o in objects})},
        "character_named_objects": named_chars,
        "armature_objects": armatures,
        "arm_hand_named_objects": hand_arm,
        "eye_named_objects": eye_objects,
        "lights": lights,
        "animation_objects": anim_objects,
        "actions": [{"name": a.name, "slots": len(a.slots),
                     "legacy_fcurves": len(getattr(a, "fcurves", []))}
                    for a in bpy.data.actions],
        "animation_fcurve_count": fcurves,
        "materials": mats,
        "images": images,
        "linked_libraries": libraries,
        "missing_assets": missing,
    }


def open_project(path: Path, root: Path, bpy) -> dict:
    before = sha256(path)
    entry = {"path": str(path.relative_to(root)), "sha256_before": before,
             "sha256_after": None, "open_status": "failed", "error": None,
             "blender_version": bpy.app.version_string, "scenes": []}
    try:
        result = bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False)
        if "FINISHED" not in result:
            raise RuntimeError(f"open_mainfile returned {result}")
        entry["open_status"] = "opened"
        entry["scene_count"] = len(bpy.data.scenes)
        entry["object_count"] = len(bpy.data.objects)
        entry["collection_count"] = len(bpy.data.collections)
        entry["materials_count"] = len(bpy.data.materials)
        entry["images_count"] = len(bpy.data.images)
        entry["actions_count"] = len(bpy.data.actions)
        entry["scenes"] = [inspect_scene(s, bpy, root) for s in bpy.data.scenes]
        entry["master_vse"] = []
        for scene in bpy.data.scenes:
            seq = scene.sequence_editor
            if seq:
                entry["master_vse"].append({
                    "scene": scene.name,
                    "use_sequencer": bool(scene.render.use_sequencer),
                    "strips": [{"name": st.name, "type": st.type,
                                "start": int(st.frame_final_start),
                                "end": int(st.frame_final_end),
                                "source_scene": st.scene.name if st.type == "SCENE" and st.scene else None}
                               for st in seq.strips],
                })
    except Exception as exc:
        entry["error"] = f"{type(exc).__name__}: {exc}"
        entry["traceback"] = traceback.format_exc(limit=8)
    finally:
        entry["sha256_after"] = sha256(path)
        entry["input_hash_preserved"] = entry["sha256_before"] == entry["sha256_after"]
    return entry


def prepare_overlays(project: Path) -> None:
    blender_dir = project / "BIGBROTHERMC_EP02" / "blender"
    sys.path.insert(0, str(blender_dir))
    try:
        from dialogue import CAPTIONS, CUES
        from title_graphics import create_title_assets, subtitle_asset
        create_title_assets()
        for cue in CUES:
            subtitle_asset(cue[4])
        for caption in CAPTIONS.values():
            subtitle_asset(caption)
        print("Generated review-only VSE overlay assets in the isolated copy.", flush=True)
    except Exception as exc:
        print(f"Overlay preparation warning: {type(exc).__name__}: {exc}", flush=True)


def set_preview_quality(scene, width: int, height: int, samples: int) -> None:
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.color_depth = "8"
    if scene.render.engine == "CYCLES":
        scene.cycles.samples = samples
        scene.cycles.use_denoising = True


def render_master_stills(master_path: Path, root: Path, output: Path, bpy) -> dict:
    """Render five camera/VSE stills from the already-built master, without saving it."""
    outcome = {"status": "not_started", "shots": [], "error": None}
    try:
        res = bpy.ops.wm.open_mainfile(filepath=str(master_path), load_ui=False)
        if "FINISHED" not in res:
            raise RuntimeError(f"master reopen returned {res}")
        master = bpy.data.scenes.get("Episode 02 - Master WIP") or bpy.context.scene
        if not master or not master.sequence_editor:
            raise RuntimeError("Master VSE scene is absent")
        strips = sorted((st for st in master.sequence_editor.strips if st.type == "SCENE"),
                        key=lambda st: st.frame_final_start)
        if len(strips) < 4:
            raise RuntimeError(f"Expected at least four scene strips; found {len(strips)}")
        # Positions are anchored to the established four-part master edit. They are
        # stills from the existing VSE, not rebuilt scenes or generated placeholders.
        choices = [
            ("snowy_forest", strips[0], 0.28),
            ("herobrine_walk", strips[0], 0.62),
            ("frozen_lake", strips[1], 0.42),
            ("shelter_interior", strips[-1], 0.36),
            ("shelter_entrance", strips[-1], 0.91),
        ]
        master.render.use_sequencer = True
        set_preview_quality(master, 540, 960, 32)
        for label, strip, fraction in choices:
            start, end = int(strip.frame_final_start), int(strip.frame_final_end)
            frame = max(start, min(end - 1, start + int((end - start) * fraction)))
            master.frame_set(frame)
            target = output / "stills" / f"{label}_f{frame:05d}.png"
            target.parent.mkdir(parents=True, exist_ok=True)
            master.render.filepath = str(target)
            bpy.ops.render.render(write_still=True, scene=master.name)
            if not target.exists() or target.stat().st_size < 1000:
                raise RuntimeError(f"Render did not produce a usable PNG for {label}")
            outcome["shots"].append({"label": label, "frame": frame,
                                     "scene_strip": strip.name,
                                     "scene": strip.scene.name if strip.scene else None,
                                     "filepath": str(target), "bytes": target.stat().st_size,
                                     "sha256": sha256(target), "samples": 32,
                                     "resolution": [540, 960]})
            print(f"STILL_OK {label} frame={frame} file={target} bytes={target.stat().st_size}", flush=True)
        outcome["status"] = "complete"
    except Exception as exc:
        outcome["status"] = "partial_or_failed"
        outcome["error"] = f"{type(exc).__name__}: {exc}"
        outcome["traceback"] = traceback.format_exc(limit=12)
        print(f"STILL_ERROR {outcome['error']}", flush=True)
    return outcome


def render_motion(master_path: Path, output: Path, bpy, frames: int = 180) -> dict:
    """Render three seconds from the existing master VSE to PNGs for FFmpeg."""
    result = {"status": "not_started", "frames_requested": frames,
              "fps": 60, "resolution": [270, 480], "error": None}
    try:
        res = bpy.ops.wm.open_mainfile(filepath=str(master_path), load_ui=False)
        if "FINISHED" not in res:
            raise RuntimeError(f"master motion reopen returned {res}")
        master = bpy.data.scenes.get("Episode 02 - Master WIP") or bpy.context.scene
        if not master or not master.sequence_editor:
            raise RuntimeError("Master VSE scene is absent")
        if int(master.render.fps) != 60 or float(master.render.fps_base) != 1.0:
            raise RuntimeError(f"Expected native 60 fps master, got {master.render.fps}/{master.render.fps_base}")
        master.render.use_sequencer = True
        set_preview_quality(master, 270, 480, 8)
        master.render.fps = 60
        master.render.fps_base = 1.0
        strips = sorted((st for st in master.sequence_editor.strips if st.type == "SCENE"),
                        key=lambda st: st.frame_final_start)
        if len(strips) < 2:
            raise RuntimeError("Need at least two VSE scene strips to include a scene transition")
        transition = int(strips[0].frame_final_end)
        first_frame = max(int(strips[0].frame_final_start), transition - frames // 2)
        last_frame = first_frame + frames - 1
        if last_frame > int(master.frame_end):
            last_frame = int(master.frame_end)
            first_frame = last_frame - frames + 1
        result.update(frame_start=first_frame, frame_end=last_frame,
                      transition_frame=transition, scene_strip_count=len(strips))
        frames_dir = output / "motion_frames"
        frames_dir.mkdir(parents=True, exist_ok=True)
        sample_records = []
        sample_frames = sorted(set([first_frame, first_frame + frames // 4,
                                    first_frame + frames // 2, first_frame + 3 * frames // 4,
                                    last_frame]))
        for frame in range(first_frame, last_frame + 1):
            master.frame_set(frame)
            master.render.filepath = str(frames_dir / "frame_")
            bpy.ops.render.render(write_still=True, scene=master.name)
            rendered_frame = frames_dir / f"frame_{frame:04d}.png"
            normalized_frame = frames_dir / f"frame_{frame - first_frame + 1:04d}.png"
            if rendered_frame.exists() and rendered_frame != normalized_frame:
                rendered_frame.replace(normalized_frame)
            if frame in sample_frames:
                active = next((st for st in strips if st.frame_final_start <= frame < st.frame_final_end), None)
                data = {"frame": frame, "active_scene": active.scene.name if active and active.scene else None}
                if active and active.scene:
                    scene = active.scene
                    cam = scene.camera
                    if cam:
                        bpy.context.view_layer.update()
                        matrix = cam.matrix_world
                        loc, rot, _scale = matrix.decompose()
                        data["camera"] = {"name": cam.name,
                                           "location": [round(float(v), 5) for v in loc],
                                           "rotation_euler": [round(float(v), 5) for v in rot.to_euler()]}
                    limbs = [o for o in scene.objects if any(x in o.name.lower() for x in ("hand", "arm", "forearm", "wrist"))]
                    data["arm_hand_objects"] = [{"name": o.name,
                                                  "location": [round(float(v), 5) for v in o.matrix_world.translation]}
                                                 for o in limbs[:20]]
                sample_records.append(data)
            if frame in (first_frame, transition, last_frame):
                print(f"MOTION_FRAME_OK {frame} active_scene=" + str(sample_records[-1].get("active_scene") if sample_records else ""), flush=True)
        result.update(status="rendered_frames", frames_dir=str(frames_dir),
                      sampled_scene_camera_and_hand_transforms=sample_records)
        print("MOTION_TRANSITION " + json.dumps({"start": first_frame, "boundary": transition,
              "end": last_frame, "scenes": [x.get("active_scene") for x in sample_records]}, ensure_ascii=False), flush=True)
    except Exception as exc:
        result["status"] = "failed"
        result["error"] = f"{type(exc).__name__}: {exc}"
        result["traceback"] = traceback.format_exc(limit=12)
        print(f"MOTION_ERROR {result['error']}", flush=True)
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, required=True, help="isolated checkout copy")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--motion-frames", type=int, default=180)
    args = parser.parse_args()
    import bpy

    source = args.source.resolve()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    if tuple(bpy.app.version[:3]) != (5, 0, 1):
        raise SystemExit(f"Expected Blender 5.0.1 bpy, got {bpy.app.version_string}")
    print(f"BLENDER_VERSION {bpy.app.version_string}", flush=True)
    prepare_overlays(source)

    report = {"schema": "bigbrothermc-episode02-validation-v1",
              "blender_version": bpy.app.version_string,
              "source_commit": os.environ.get("EP02_SOURCE_SHA", "unknown"),
              "projects": [], "visual_stills": {}, "motion_test": {},
              "status": "incomplete"}
    paths = []
    for rel in EXPECTED:
        project = source / rel
        if not project.is_file():
            report["projects"].append({"path": rel, "open_status": "missing", "error": "file not found"})
            continue
        paths.append(project)

    master = source / EXPECTED[0]
    # Master first, then the independent scene files, as requested.
    ordered = [master] + [source / p for p in EXPECTED[1:]]
    for project in ordered:
        if project not in paths:
            continue
        result = open_project(project, source, bpy)
        report["projects"].append(result)
        print(f"OPEN_{result['open_status'].upper()} {result['path']} sha256={result['sha256_before']} unchanged={result['input_hash_preserved']}", flush=True)
        if result.get("error"):
            print(f"OPEN_ERROR {result['path']}: {result['error']}", flush=True)

    if master.is_file():
        report["visual_stills"] = render_master_stills(master, source, output, bpy)
        report["motion_test"] = render_motion(master, output, bpy, args.motion_frames)

    report["status"] = "passed" if (len(report["projects"]) == len(EXPECTED)
                                      and all(p.get("open_status") == "opened" and p.get("input_hash_preserved") for p in report["projects"])
                                      and report["visual_stills"].get("status") == "complete"
                                      and report["motion_test"].get("status") == "rendered_frames") else "partial_or_failed"
    report_path = output / "episode02-validation.json"
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (output / "episode02-validation.txt").write_text(
        f"Episode 02 validation: {report['status']}\nBlender: {bpy.app.version_string}\n"
        + "\n".join(f"{p['path']}: {p.get('open_status')} (hash unchanged: {p.get('input_hash_preserved', 'n/a')})" for p in report['projects'])
        + "\n", encoding="utf-8")
    print("VALIDATION_REPORT " + json.dumps({"status": report["status"], "path": str(report_path),
          "projects": [{"path": p["path"], "open_status": p.get("open_status"),
                        "sha256": p.get("sha256_before"), "unchanged": p.get("input_hash_preserved")}
                       for p in report["projects"]],
          "stills": report["visual_stills"].get("status"),
          "motion": report["motion_test"].get("status")}, ensure_ascii=False), flush=True)
    return 0 if report["status"] == "passed" else 2


if __name__ == "__main__":
    raise SystemExit(main())
