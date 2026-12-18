"""Run in background Blender against the reopened file. Also accepts evaluated pose archives.
Coordinates use a consistent space per character. Distances scale to each rig. No scene writes.
"""
from pathlib import Path
import argparse,sys,json
import numpy as np

def norm(x):return np.linalg.norm(x,axis=-1)
def unit(x):return x/np.maximum(norm(x)[...,None],1e-10)
def dot(x,y):return (x*y).sum(-1)
def angle(a,b):return np.degrees(np.arccos(np.clip(dot(unit(a),unit(b)),-1,1)))
def rot(a):
 # Remove scale from bone frames before comparing their bend and twist.
 u,_,vt=np.linalg.svd(a[...,:3,:3])
 return u@vt
def tr(m):return np.swapaxes(m,-1,-2)
def twist(rel):
 # Rest-relative swing/twist decomposition about the shin's local long (+Y) axis.
 c=rel[...,0,0]+rel[...,2,2];s=rel[...,0,2]-rel[...,2,0]
 return np.where(np.hypot(c,s)<1e-7,180,np.abs(np.degrees(np.arctan2(s,c))))
def chain(names):
 for side in [('thigh.L','shin.L','foot.L','toe.L'),('LeftUpperLeg','LeftLowerLeg','LeftFoot'),('Left Leg',)]:
  other=tuple(k.replace('.L','.R').replace('Left','Right') for k in side)
  if set(side+other)<=set(names):return side,other
 raise ValueError('Map the actual left and right leg chains. No supported pair found.')
def groups(test,frames):
 rows=np.flatnonzero(test)
 if not len(rows):return []
 return [[float(frames[i[0]]),float(frames[i[-1]])] for i in np.split(rows,np.flatnonzero(np.diff(rows)>1)+1)]
def overlap(a,b,c,d):
 def orient(u,v,w):
  x,y=v-u,w-u
  return x[:,0]*y[:,1]-x[:,1]*y[:,0]
 return (orient(a,b,c)*orient(a,b,d)<0)&(orient(c,d,a)*orient(c,d,b)<0)
def distance(a,b,c,d):
 # Closest points on the finite segments, including parallel and end-on cases.
 u=b-a;v=d-c;w=a-c
 uu=np.maximum(dot(u,u),1e-12);vv=np.maximum(dot(v,v),1e-12);uv=dot(u,v)
 uw=dot(u,w);vw=dot(v,w);det=uu*vv-uv*uv
 i=np.clip((uv*vw-uw*vv)/np.maximum(det,1e-12),0,1)
 j=np.clip((vw+uv*i)/vv,0,1);i=np.clip((uv*j-uw)/uu,0,1)
 return norm(w+u*i[:,None]-v*j[:,None])
def inspect(poses,neutral,frames,*,tips=None,screen=None,marks=(),twist_limit=55,bend_limit=25):
 L,R=chain(poses)
 if len(frames)<1 or any(not np.isfinite(poses[b]).all() for b in L+R):raise ValueError('Missing or invalid pose sequence')
 points=[[poses[b][:,:3,3] for b in ch] for ch in (L,R)]
 rigid=len(L)==1
 if rigid:
  if tips is None:raise ValueError('R6 needs the evaluated lower block centers')
  for pts,ch in zip(points,(L,R)):pts.append(tips[ch[0]])
 a,b=points
 lateral=unit(a[0]-b[0])
 length=np.median(norm(a[1]-a[0]) if rigid else norm(a[1]-a[0])+norm(a[2]-a[1]))
 if not np.isfinite(length) or length<=1e-8 or norm(a[0]-b[0]).min()<1e-7:raise ValueError('Degenerate chain or missing lateral axis')
 features={};review={};alerts={};detail={}
 def flag(bucket,name,mask):
  v=groups(mask,frames)
  if v:bucket[name]=v
 if not rigid:
  flag(alerts,'knees_reversed',dot(a[1]-b[1],lateral)<-.005*length)
 end=1 if rigid else 2
 flag(review,'distal_order',dot(a[end]-b[end],lateral)<-.02*length)
 near=distance(a[end-1],a[end],b[end-1],b[end])/length
 flag(review,'lower_limbs_near',near<.08)
 features['closest_lower_axes_in_leg_lengths']=round(float(min(near)),5)
 if screen is not None:
  l,r=screen
  cross=np.any([overlap(x,y,z,w) for x,y in zip(l,l[1:]) for z,w in zip(r,r[1:])],axis=0)
  flag(review,'camera_overlap_only_test',cross)
 if not rigid:
  for ch,side,p in [(L,'L',a),(R,'R',b)]:
   knee=angle(p[1]-p[0],p[2]-p[1])
   shin,shoe=ch[1:3]
   local=tr(rot(poses[shin]))@rot(poses[shoe])
   rest=tr(rot(neutral[shin]))@rot(neutral[shoe])
   roll=twist(local@tr(rest))
   flag(alerts,'ankle_twist_'+side,roll>twist_limit)
   relchange=local[1:]@tr(local[:-1])
   degrees=np.degrees(np.arccos(np.clip((np.trace(relchange,axis1=1,axis2=2)-1)/2,-1,1)))
   flag(review,'ankle_jump_'+side,np.r_[False,degrees>35])
   features['peak_twist_'+side]=round(float(roll.max()),2)
   # Unmarked high reach. Evaluate the highest point, not the bent approach or return.
   # A flexed shoe can be intentional, so only the explicitly marked beats block approval.
   other=b if side=='L' else a
   seglen=norm(p[1]-p[0])+norm(p[2]-p[1])
   lift=(p[2]-p[0])[:,2]
   high=(norm(p[2]-p[0])>=.88*seglen)&(lift>=-.03*seglen)&((other[2]-p[0])[:,2] < -.42*seglen)
   peaks=np.zeros(len(frames),dtype=bool)
   indices=np.flatnonzero(high)
   if len(indices):
    for run in np.split(indices,np.flatnonzero(np.diff(indices)>1)+1):
     peaks[run[np.argmax(lift[run])]]=True
    if len(ch)>3 or tips is not None:
     axis=(p[3] if len(ch)>3 else tips[shoe])-p[2]
     flex=angle(p[2]-p[1],axis)
     flag(review,'check_raised_extension_'+side,peaks&((knee>bend_limit)|(flex>bend_limit)))
    else:flag(review,'missing_foot_tip_'+side,peaks)
   for who,side_id,first,last in marks:
    if side!=side_id:continue
    mask=(frames>=first)&(frames<=last)
    if not mask.any():raise ValueError('Marked extension falls outside the sampled time range')
    if len(ch)>3:foot=p[3]-p[2]
    elif tips is not None:foot=tips[shoe]-p[2]
    else:raise ValueError('Toe or calibrated foot tip required for an extension check')
    footAngle=angle(p[2]-p[1],foot)
    flag(alerts,'bent_extension_'+side,mask&((knee>bend_limit)|(footAngle>bend_limit)))
    for i in np.flatnonzero(mask):
     detail[str(frames[i])+' '+side]=dict(knee=round(float(knee[i]),2),shin_foot=round(float(footAngle[i]),2),twist=round(float(roll[i]),2))
 return dict(rig=('rigid' if rigid else 'articulated'),samples=len(frames),motion_sampled=len(frames)>1,flags=alerts,review=review,measurements=features,extensions=detail,projection_checked=screen is not None)
def blender(args):
 import bpy
 from bpy_extras.object_utils import world_to_camera_view
 s=bpy.context.scene;start=s.frame_start if args.first is None else args.first;stop=s.frame_end if args.last is None else args.last
 if args.samples<1 or stop<start:raise ValueError('Check range and samples per frame')
 frames=np.arange(start*args.samples,stop*args.samples+1)/args.samples
 rigs={o.get('Cast',o.name):o for o in s.objects if o.type=='ARMATURE'}
 if len(rigs)!=len([o for o in s.objects if o.type=='ARMATURE']):raise ValueError('Duplicate actor names')
 if not rigs:raise ValueError('No armatures found')
 data={};report={};seen=set()
 for n,o in rigs.items():
  try:l,r=chain(o.data.bones.keys())
  except ValueError as ex:report[n]={'unmapped':str(ex)};continue
  order=l+r
  data[n]=[o,l,r,{k:np.array(o.data.bones[k].matrix_local) for k in order},{k:[] for k in order},{k:[] for k in order},[[],[]]]
 for f in frames:
  s.frame_set(int(np.floor(f)),subframe=float(f%1));graph=bpy.context.evaluated_depsgraph_get()
  for n,(rig,l,r,neutral,poses,tips,screen) in data.items():
   ob=rig.evaluated_get(graph)
   for j,ch in enumerate((l,r)):
    view=[]
    for k in ch:
     pb=ob.pose.bones[k];poses[k].append(np.array(ob.matrix_world@pb.matrix))
     tips[k].append(tuple(ob.matrix_world@pb.tail))
     if s.camera:
      view.append(tuple(world_to_camera_view(s,s.camera,ob.matrix_world@pb.head))[:2])
      if len(ch)==1:view.append(tuple(world_to_camera_view(s,s.camera,ob.matrix_world@pb.tail))[:2])
    if view:screen[j].append(view)
 for n,(rig,l,r,neutral,poses,tips,screen) in data.items():
  marks=[x for x in args.extend if x[0] in (n,rig.name)]
  seen.update(x[0] for x in marks)
  if marks and len(l)==1:raise ValueError('Cannot measure a knee on a rigid leg')
  report[n]=inspect({k:np.array(v) for k,v in poses.items()},neutral,frames,tips={k:np.array(v) for k,v in tips.items()},screen=np.array(screen).transpose(0,2,1,3) if s.camera else None,marks=marks,twist_limit=args.twist,bend_limit=args.bend)
 if any(x[0] not in seen for x in args.extend):raise ValueError('Unmapped extension actor')
 return report
def parse_mark(x):
 name,side,a,b=x.rsplit(':',3)
 if side not in ('L','R') or float(a)>float(b):raise ValueError('Use actor:L:first:last or actor:R:first:last')
 return name,side,float(a),float(b)
if __name__=='__main__':
 arg=argparse.ArgumentParser()
 arg.add_argument('--extend',type=parse_mark,action='append',default=[])
 arg.add_argument('--samples',type=int,default=2)
 arg.add_argument('--first',type=int);arg.add_argument('--last',type=int)
 arg.add_argument('--twist',type=float,default=55);arg.add_argument('--bend',type=float,default=25)
 arg.add_argument('--out',type=Path,required=True)
 a=arg.parse_args(sys.argv[sys.argv.index('--')+1:]);result=blender(a)
 status='needs review' if any(i.get('flags') or i.get('review') or i.get('unmapped') or not i.get('projection_checked') for i in result.values()) else 'no automatic flags'
 a.out.parent.mkdir(parents=True,exist_ok=True)
 a.out.write_text(json.dumps(dict(status=status,actors=result),indent=2))
 print(status,a.out)
