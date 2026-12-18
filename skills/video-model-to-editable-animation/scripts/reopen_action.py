"""Run inside Blender on a trusted local scene. Read only. Print one JSON object under OVERLAY_CHECK."""
import argparse, hashlib, json, math, sys
from pathlib import Path
import bpy

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--rig', help='Exact Blender armature object name')
    parser.add_argument('--loop',action='store_true',help='Expect the next frame after the playback range to repeat frame one')
    parser.add_argument('--samples',type=int,default=4,choices=[1,2,4,8])
    parser.add_argument('--bones',nargs='+',help='Restrict to these pose bones in this order')
    parser.add_argument('--compare',help='Optional NPZ with mat[frame,bone,4,4] in world space. Requires --bones.')
    parser.add_argument('--armed', action='store_true',help='Require at least one registered weapon contact')
    parser.add_argument('--grip', nargs=5, action='append', default=[],
                        metavar=('HAND', 'HANDLE', 'WIDTH', 'FIRST', 'LAST'),
                        help='Check a held interval using two independent marker objects')
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    scene=bpy.context.scene
    rigs=[o for o in scene.objects if o.type=='ARMATURE' and o.animation_data and o.animation_data.action]
    if args.rig:rigs=[r for r in rigs if r.name==args.rig]
    if len(rigs)!=1:raise ValueError('Name one active rig among '+str([x.name for x in scene.objects if x.type=='ARMATURE']))
    rig=rigs[0]
    keys=args.bones or [b.name for b in rig.pose.bones]
    if not keys or len(set(keys))!=len(keys):raise ValueError('Need distinct pose bones')
    start,end=scene.frame_start,scene.frame_end
    count=(end+int(args.loop)-start)*args.samples+1
    if count<2:raise ValueError('Empty or stationary playback range')
    action=rig.animation_data.action
    if args.loop and action.frame_range[1]<end+1:raise ValueError('Missing closing key after the playback range')
    holds=[]
    specs=args.grip
    if 'weapon_grips' in action:
        saved=json.loads(action['weapon_grips'])
        if not isinstance(saved,list) or not saved:
            raise ValueError('weapon_grips must describe at least one held interval')
        specs=saved+specs
    if args.armed and not specs:
        raise ValueError('Armed action has no registered weapon grips')
    if specs:
        if args.samples<2:raise ValueError('Sample weapon grips between keys')
        from importlib.util import module_from_spec,spec_from_file_location
        spec=spec_from_file_location('grip_check',Path(__file__).with_name('grip_check.py'))
        helper=module_from_spec(spec)
        spec.loader.exec_module(helper)
        holds=[helper.Hold(scene,row,start,end+int(args.loop),args.samples) for row in specs]
        if args.loop:
            for hold in holds:
                # A grip present at both ends of playback also spans the return
                # to the repeated pose, including the last interpolated interval.
                if hold.last==end and any(h.first==start and h.markers==hold.markers for h in holds):
                    hold.last=end+1
    expected=None
    sweep=None
    if args.compare:
        import numpy as np
        if not args.bones:raise ValueError('Supply the matrix bone order with --bones')
        with np.load(args.compare,allow_pickle=False) as data:
            expected=data['mat'].astype(float)
            if expected.shape!=((count-1)//args.samples+1,len(keys),4,4) or not np.isfinite(expected).all():raise ValueError('Unexpected reference matrices')
            if 'sweep' in data:
                raw=data['sweep']
                if raw.shape[1:]!=expected.shape[1:] or (len(raw)-1)%(len(expected)-1):
                    raise ValueError('Unexpected subframe archive')
                if len(raw)==count:sweep=raw.astype(float)
                elif len(raw)>count and (len(raw)-1)%(count-1)==0:sweep=raw[::(len(raw)-1)//(count-1)].astype(float)
                if sweep is not None and not np.isfinite(sweep).all():raise ValueError('Nonfinite subframe poses')
    first=None
    last=None
    turn=[0.,'',start]
    move=[0.,'',start]
    discrepancy=0.
    fractional=0.
    for tick in range(count):
        f=start+tick/args.samples
        scene.frame_set(math.floor(f),subframe=f%1)
        graph=bpy.context.evaluated_depsgraph_get()
        obj=rig.evaluated_get(graph)
        for hold in holds:hold.sample(graph,f)
        current=[obj.matrix_world@obj.pose.bones[key].matrix for key in keys]
        if first is None:first=current
        for j,m in enumerate(current):
            if not all(math.isfinite(x) for row in m for x in row) or abs(m.to_3x3().determinant())<1e-10:
                raise ValueError('Invalid transform at '+str((keys[j],f)))
            if last is not None:
                a,b=last[j],m
                gap=(b.translation-a.translation).length
                if gap>move[0]:move=[gap,keys[j],f]
                angle=math.degrees(a.to_quaternion().rotation_difference(b.to_quaternion()).angle)
                angle=min(angle,360.-angle)
                if angle>turn[0]:turn=[angle,keys[j],f]
        if expected is not None and tick%args.samples==0:
            discrepancy=max(discrepancy,float(np.abs(np.array(current)-expected[tick//args.samples]).max()))
        if sweep is not None:
            fractional=max(fractional,float(np.abs(np.array(current)-sweep[tick]).max()))
        last=current
    seam=max(abs(m[i][j]-n[i][j]) for m,n in zip(first,last) for i in range(4) for j in range(4))
    if args.loop and seam>1e-5:raise ValueError('Mismatched seam '+str(seam))
    if expected is not None and discrepancy>1e-5:raise ValueError('Saved matrices differ '+str(discrepancy))
    if sweep is not None and fractional>1e-5:raise ValueError('Saved subframe matrices differ '+str(fractional))
    if move[0]<1e-7 and turn[0]<1e-4:raise ValueError('No moving pose in range')
    path=Path(bpy.data.filepath)
    stats=dict(scene=path.name,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),rig=rig.name,action=action.name,
      fps=scene.render.fps/scene.render.fps_base,frames=[start,end],samples=count,bones=len(keys),samples_per_frame=args.samples,
      max_step_world_units=move,max_step_degrees=turn,loop_gap=seam if args.loop else None,
      matrix_difference=discrepancy if expected is not None else None,
      sweep_difference=fractional if sweep is not None else None)
    stats['weapon_grips']=[hold.report() for hold in holds] or None
    print('OVERLAY_CHECK '+json.dumps(stats),flush=True)
    if holds and any(not r['passed'] for r in stats['weapon_grips']):
        raise ValueError('Hand-to-handle contact or rotation failed. See OVERLAY_CHECK.')

if __name__=='__main__':main()
