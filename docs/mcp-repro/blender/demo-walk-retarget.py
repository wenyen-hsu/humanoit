# Retarget a Tripo 'walk' clip onto a Humanoit Game-ready skeleton and render it.
# WORK=/path/work FINAL=/path/humanoit.glb Blender -b --python demo-walk-retarget.py -- full inplace
# then: ffmpeg -framerate 24 -i fr/f%04d.png -c:v libx264 -pix_fmt yuv420p walk.mp4

import bpy, math, json, sys
from mathutils import Quaternion, Vector, Matrix
import os
W=os.environ.get('WORK','.')   # folder holding src.glb (a Tripo-rigged GLB with a 'walk' action); frames go to WORK/fr
FINAL=os.environ['FINAL']        # Humanoit Game-ready GLB (52 mixamorig bones)
args=sys.argv[sys.argv.index('--')+1:]
mode=args[0]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=W+'/src.glb')
src=next(o for o in bpy.data.objects if o.type=='ARMATURE'); src.name='SRC'
src_objs=set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=FINAL)
tgt=next(o for o in bpy.data.objects if o.type=='ARMATURE' and o is not src)
for o in list(src_objs):
    if o is not src: bpy.data.objects.remove(o)
for o in list(bpy.data.objects):
    if o.name.startswith('Icosphere'): bpy.data.objects.remove(o)
M={'Hips':'Pelvis','Spine':'Waist','Spine1':'Spine01','Spine2':'Spine02','Neck':'NeckTwist01','Head':'Head'}
for S,s in (('Left','L_'),('Right','R_')):
    M.update({S+'UpLeg':s+'Thigh',S+'Leg':s+'Calf',S+'Foot':s+'Foot',S+'ToeBase':s+'ToeBase',S+'Shoulder':s+'Clavicle',S+'Arm':s+'Upperarm',S+'ForeArm':s+'Forearm',S+'Hand':s+'Hand'})
M={'mixamorig'+k:v for k,v in M.items()}
tb={b.name:b for b in tgt.data.bones}; sb={b.name:b for b in src.data.bones}
missing=[k for k,v in M.items() if k not in tb or v not in sb]
print('MISSING',missing)
tq=tgt.matrix_world.to_quaternion(); sq=src.matrix_world.to_quaternion()
Rt={n:(tq@b.matrix_local.to_quaternion()) for n,b in tb.items()}
Rs={n:(sq@b.matrix_local.to_quaternion()) for n,b in sb.items()}
def whead(arm,b): return arm.matrix_world@b.head_local
# alignment A_b
A={}
order=[b.name for b in tgt.data.bones]  # parent-first
def mapped_child(n):
    for c in tb[n].children_recursive:
        if c.name in M: return c.name
    return None
for n in order:
    if n not in M: continue
    c=mapped_child(n)
    if c and n!='mixamorigHips' and 'Spine' not in n and 'Neck' not in n and 'Shoulder' not in n:
        dt=(whead(tgt,tb[c])-whead(tgt,tb[n])).normalized()
        ds=(whead(src,sb[M[c]])-whead(src,sb[M[n]])).normalized()
        A[n]=dt.rotation_difference(ds)
    else:
        p=tb[n].parent
        while p and p.name not in M: p=p.parent
        A[n]=A.get(p.name,Quaternion()) if (p and ('Hand' in n or 'ToeBase' in n)) else Quaternion()
scale=whead(tgt,tb['mixamorigHips']).z/whead(src,sb['Pelvis']).z
hip_rest=whead(src,sb['Pelvis']).copy()
fps=24; bpy.context.scene.render.fps=fps
tgt.animation_data_create()
for pb in tgt.pose.bones: pb.rotation_mode='QUATERNION'
def bake(action_name, f0, n_frames, out_start, loops=1):
    src.animation_data.action=bpy.data.actions[action_name]
    # Blender 5 slotted actions
    try:
        ad=src.animation_data
        if ad.action.slots and not ad.action_slot: ad.action_slot=ad.action.slots[0]
    except Exception as e: print('slot',e)
    for L in range(loops):
        for i in range(n_frames):
            bpy.context.scene.frame_set(f0+i); bpy.context.view_layer.update()
            Q={}
            for n in order:
                b=tb[n]; pb=tgt.pose.bones[n]; p=b.parent
                if n in M:
                    spb=src.pose.bones[M[n]]
                    sw=(src.matrix_world@spb.matrix).to_quaternion()
                    D=sw@Rs[M[n]].inverted()
                    Qb=D@A[n]@Rt[n]
                    base=(Q[p.name]@Rt[p.name].inverted()@Rt[n]) if p else Rt[n]
                    pb.rotation_quaternion=base.inverted()@Qb
                    Q[n]=Qb
                else:
                    Q[n]=(Q[p.name]@Rt[p.name].inverted()@Rt[n]) if p else Rt[n]
                    pb.rotation_quaternion=Quaternion()
                fr=out_start+L*n_frames+i
                pb.keyframe_insert('rotation_quaternion',frame=fr)
            hp=tgt.pose.bones['mixamorigHips']
            d=((src.matrix_world@src.pose.bones['Pelvis'].matrix).translation-hip_rest)*scale
            if args[1]=='inplace': d.x=0; d.y=0
            dl=Rt['mixamorigHips'].inverted()@d
            s=tgt.matrix_world.to_scale().x
            hp.location=dl/s
            hp.keyframe_insert('location',frame=out_start+L*n_frames+i)
    return out_start+loops*n_frames
wr=bpy.data.actions['walk'].frame_range; vr=bpy.data.actions['wave_goodbye_01'].frame_range
nw=int(round(wr[1]-wr[0])); nv=int(round(vr[1]-vr[0]))
end=bake('walk',int(wr[0]),nw,1,loops=(5 if mode=='full' else 1))
print('FRAMES',end, nw, nv, 'scale',scale)
bpy.data.objects.remove(src)
sc=bpy.context.scene; sc.frame_start=1; sc.frame_end=end-1
# materials: hair alpha
for m in bpy.data.materials:
    nm=m.name.lower()
    if any(k in nm for k in ('hair','lash','brow')):
        try: m.surface_render_method='DITHERED'
        except Exception as e: print(e)
        m.use_backface_culling=False
eng=[i.identifier for i in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items]
sc.render.engine=[e for e in eng if 'EEVEE' in e][0]
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True
w.node_tree.nodes['Background'].inputs[0].default_value=(0.80,0.82,0.86,1); w.node_tree.nodes['Background'].inputs[1].default_value=1.0
piv=bpy.data.objects.new('piv',None); sc.collection.objects.link(piv); piv.location=(0,0,0.95)
cam=bpy.data.objects.new('cam',bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera=cam; cam.data.lens=70
cam.parent=piv; cam.location=(0,-6.2,0); cam.rotation_euler=(math.radians(90),0,0)
sun=bpy.data.objects.new('sun',bpy.data.lights.new('sun','SUN')); sun.data.energy=3; sun.rotation_euler=(math.radians(55),0,math.radians(25)); sc.collection.objects.link(sun)
bpy.ops.mesh.primitive_plane_add(size=30,location=(0,0,0))
g=bpy.context.object; gm=bpy.data.materials.new('ground'); gm.use_nodes=True
next(n for n in gm.node_tree.nodes if n.type=='BSDF_PRINCIPLED').inputs['Base Color'].default_value=(0.62,0.64,0.68,1); g.data.materials.append(gm)
piv.rotation_euler=(0,0,math.radians(20)); piv.keyframe_insert('rotation_euler',frame=1)
piv.rotation_euler=(0,0,math.radians(380)); piv.keyframe_insert('rotation_euler',frame=end)
try:
    for layer in piv.animation_data.action.layers:
        for strip in layer.strips:
            for cb in strip.channelbags:
                for fc in cb.fcurves:
                    for kp in fc.keyframe_points: kp.interpolation='LINEAR'
except Exception as e:
    print('interp',e)
    for fc in getattr(piv.animation_data.action,'fcurves',[]):
        for kp in fc.keyframe_points: kp.interpolation='LINEAR'
if mode=='test':
    sc.render.resolution_x,sc.render.resolution_y=(540,960)
    for f in [int(x) for x in args[2].split(',')]:
        sc.frame_set(f); sc.render.filepath=W+'/t%03d.png'%f; bpy.ops.render.render(write_still=True)
else:
    sc.render.resolution_x,sc.render.resolution_y=(1080,1920)
    sc.render.image_settings.file_format='PNG'
    sc.render.filepath=W+'/fr/f'
    bpy.ops.render.render(animation=True)
    bpy.ops.export_scene.gltf(filepath=W+'/animated.glb', export_format='GLB')
