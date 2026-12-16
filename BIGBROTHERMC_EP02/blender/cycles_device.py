"""Explicit Cycles GPU selection with no silent CPU fallback."""

GPU_BACKENDS={'OPTIX','CUDA'}


def enable_cycles_gpu(bpy,backend='OPTIX'):
    backend=str(backend).upper()
    if backend not in GPU_BACKENDS:
        raise SystemExit('Set EP02_CYCLES_BACKEND to OPTIX or CUDA; CPU fallback is disabled.')
    addon=bpy.context.preferences.addons.get('cycles')
    if addon is None:
        raise SystemExit('Blender Cycles preferences are unavailable.')
    prefs=addon.preferences
    try:
        prefs.compute_device_type=backend
        prefs.get_devices()
    except Exception as exc:
        raise SystemExit(f'Could not initialize Cycles {backend}: {exc}') from exc
    devices=list(prefs.devices)
    selected=[device for device in devices if device.type==backend]
    if not selected:
        found=', '.join(f'{device.name} ({device.type})' for device in devices) or 'none'
        raise SystemExit(f'No {backend} GPU detected; found: {found}. Refusing CPU fallback.')
    for device in devices:
        device.use=(device.type==backend)
    for scene in bpy.data.scenes:
        scene.cycles.device='GPU'
    return [{'name':device.name,'type':device.type} for device in selected]
