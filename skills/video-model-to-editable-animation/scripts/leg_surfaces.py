"""Background Blender pass for left/right lower-leg clothing and shoe intersections.
Reads automatically detected or explicitly named meshes using evaluated vertices and dominant weights. No scene save.
"""
import argparse,sys,json
from pathlib import Path
import bpy,numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
from mathutils.bvhtree import BVHTree

def parse():
 a=argparse.ArgumentParser()
 a.add_argument('--mesh',action='append',default=[],metavar='ACTOR=OBJECT')
 a.add_argument('--samples',type=int,default=2)
 a.add_argument('--first',type=int);a.add_argument('--last',type=int)
 a.add_argument('--out',type=Path,required=True)
 return a.parse_args(sys.argv[sys.argv.index('--')+1:])

def partition(obj):
 mesh=obj.data
 groups=[g.name for g in obj.vertex_groups]
 side={}
 for i,s in enumerate(['L','R']):
  full=['Left','Right'][i]
  for b in ['shin.'+s,'foot.'+s,'toe.'+s,full+'LowerLeg',full+'Foot',full+' Leg']:side[b]=i
 def label(v):
  weight,g=max(((g.weight,g.group) for g in v.groups),default=(0,-1))
  return side.get(groups[g],-1) if weight>0 else -1
 lr=np.fromiter((label(v) for v in mesh.vertices),np.int8)
 mesh.calc_loop_triangles()
 tri=np.empty(3*len(mesh.loop_triangles),'i')
 mesh.loop_triangles.foreach_get('vertices',tri)
 tri=tri.reshape(-1,3)
 sides=[]
 for i in range(2):
  mask=lr==i;ids=np.flatnonzero(mask);faces=tri[mask[tri].all(1)]
  if len(faces):
   key=np.empty(len(lr),'i');key[ids]=np.arange(len(ids))
   sides.append((ids,key[faces]))
  else:sides.append(([],np.empty((0,3),'i')))
 if not any(len(t) for _,t in sides):return None
 return (len(lr),len(mesh.polygons)),sides

def soup(obj,cache,parts):
 topology,sides=cache
 mesh=obj.data
 if topology!=(len(mesh.vertices),len(mesh.polygons)):raise ValueError('Dynamic topology on '+obj.name)
 x=np.empty(len(mesh.vertices)*3,'f');mesh.vertices.foreach_get('co',x);x=x.reshape(-1,3)
 m=np.array(obj.matrix_world)
 for i,(ids,faces) in enumerate(sides):
  if not len(faces):continue
  pts=x[ids]@m[:3,:3].T+m[:3,3]
  if not np.isfinite(pts).all():raise ValueError('Invalid mesh coordinates')
  parts[i].append((pts,faces))

def tree(v,tri,lo,hi):
 # Both triangles must intersect the shared axis-aligned bounding box.
 out=np.any(np.all((v[tri]<lo),axis=1)|np.all((v[tri]>hi),axis=1),axis=1)
 tri=tri[~out]
 if not len(tri):return None
 ix,mapping=np.unique(tri.ravel(),return_inverse=True)
 return BVHTree.FromPolygons(v[ix].tolist(),mapping.reshape(-1,3).tolist(),all_triangles=True),tri
def compare(s,a,b):
 if not a or not b:raise ValueError('Incomplete left/right surface mapping')
 for v,tri in a:
  for w,t in b:
   lo=np.maximum(v.min(0),w.min(0));hi=np.minimum(v.max(0),w.max(0))
   if np.any(lo>hi):continue
   l,r=tree(v,tri,lo,hi),tree(w,t,lo,hi)
   if l is None or r is None:continue
   hit=l[0].overlap(r[0])
   if not hit:continue
   ids=np.array(hit,'i')
   near=False if s.camera else None
   if s.camera:
    for cloud,fac in [(v,l[1][ids[:,0]]),(w,r[1][ids[:,1]])]:
     for p in cloud[np.unique(fac)]:
      q=world_to_camera_view(s,s.camera,Vector(p))
      if q.z>0 and -.025<=q.x<=1.025 and -.04<=q.y<=1.04:
       near=True;break
     if near:break
   return dict(first_pair_triangles=len(hit),near_frame=near)

def run():
 args=parse();s=bpy.context.scene;cast={};cache={};records={};excluded=[]
 first=s.frame_start if args.first is None else args.first
 last=s.frame_end if args.last is None else args.last
 if args.samples<1 or last<first:raise ValueError('Check frame range')
 # Default to the whole cast. A list of named meshes overrides discovery.
 actors=[o for o in s.objects if o.type=='ARMATURE']
 expected=[o.get('Cast',o.name) for o in actors]
 if len(expected)!=len(set(expected)):raise ValueError('Duplicate actor names')
 automatic=not args.mesh
 if automatic:
  accepted={'shin.L','shin.R','foot.L','foot.R','toe.L','toe.R','LeftLowerLeg','RightLowerLeg','LeftFoot','RightFoot','Left Leg','Right Leg'}
  for o in s.objects:
   if o.type!='MESH' or o.hide_render or o.hide_get() or not o.visible_camera:continue
   bind=o.find_armature()
   if not bind or not (accepted & set(o.vertex_groups.keys())):continue
   names={g.index for g in o.vertex_groups if g.name in accepted}
   if not any(w.group in names and w.weight>.001 for v in o.data.vertices for w in v.groups):continue
   args.mesh.append(bind.get('Cast',bind.name)+'='+o.name)
 if not args.mesh:raise ValueError('No active lower-leg meshes found. Map weighted meshes explicitly or provide the actual rigid geometry.')
 print('Surface input',args.mesh,flush=True)
 for item in args.mesh:
  n,key=item.split('=',1);o=s.objects[key]
  if o.type!='MESH':raise ValueError(key+' must be a mesh')
  for m in o.modifiers:
   m.show_viewport=m.show_render
   if m.type=='SUBSURF':m.levels=m.render_levels
  cast.setdefault(n,[]).append(o)
  records[n]={}
 times=np.arange(first*args.samples,last*args.samples+1)/args.samples
 for j,time in enumerate(times):
  s.frame_set(int(np.floor(time)),subframe=float(time%1));graph=bpy.context.evaluated_depsgraph_get()
  for name,objects in cast.items():
   parts=[[],[]]
   for o in objects:
    obj=o.evaluated_get(graph)
    if o.name not in cache:cache[o.name]=partition(obj)
    if cache[o.name] is None:
     if not automatic:raise ValueError('No weighted lower-leg geometry on '+o.name)
     if j==0:excluded.append(o.name)
     continue
    soup(obj,cache[o.name],parts)
   event=compare(s,*parts)
   if event:
    records[name][str(time)]=event
    print('Inspect',time,name,event,flush=True)
  if j%25==0:print('Checked',time,flush=True)
 missing=[n for n in expected if n not in records]
 status='needs review' if missing or not s.camera or any(records.values()) else 'no automatic surface flags'
 result={'status':status,'no_complete_lower_triangles':excluded,'automatic':automatic,'other_rigs':missing,'source':Path(bpy.data.filepath).name,'meshes':args.mesh,'range':[first,last],'samples_each':len(times),'per_frame':args.samples,'surface_review':records}
 args.out.parent.mkdir(exist_ok=True,parents=True)
 args.out.write_text(json.dumps(result,indent=2))
 print({k:len(v) for k,v in records.items()},flush=True)
if __name__=='__main__':run()
