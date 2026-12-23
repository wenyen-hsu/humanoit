
import bpy, sys, math, json
from mathutils import Vector
src, outdir = sys.argv[sys.argv.index('--')+1:][:2]
names={'Tour tee':'tee','Ink plaid skirt':'skirt'}
info={}
for name,key in names.items():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=src)
    ob=bpy.data.objects[name]
    for o in list(bpy.data.objects):
        if o is not ob: bpy.data.objects.remove(o)
    for mod in list(ob.modifiers): ob.modifiers.remove(mod)
    ob.parent=None
    pts=[ob.matrix_world@Vector(c) for c in ob.bound_box]
    lo=Vector((min(p[i] for p in pts) for i in range(3))); hi=Vector((max(p[i] for p in pts) for i in range(3)))
    info[key]={'verts':len(ob.data.vertices),'imgs':sorted({(n.image.size[0]) for s in ob.material_slots for n in s.material.node_tree.nodes if n.type=='TEX_IMAGE' and n.image}),'mats':[s.material.name for s in ob.material_slots],'size':[round(x,3) for x in (hi-lo)]}
    bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active=ob
    bpy.ops.export_scene.gltf(filepath=outdir+'/'+key+'.glb',use_selection=True,export_skins=False,export_animations=False,export_morph=False)
    sc=bpy.context.scene
    eng=[i.identifier for i in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items]
    sc.render.engine=[e for e in eng if 'EEVEE' in e][0]
    w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True
    w.node_tree.nodes['Background'].inputs[0].default_value=(1,1,1,1); w.node_tree.nodes['Background'].inputs[1].default_value=1.2
    cam=bpy.data.objects.new('cam',bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera=cam
    cam.data.type='ORTHO'; cam.data.ortho_scale=max(hi.x-lo.x,hi.z-lo.z)*1.25
    c=(lo+hi)/2
    sc.render.resolution_x=sc.render.resolution_y=1024
    for v,dy,rz in (('front',-3,0),('back',3,180)):
        cam.location=c+Vector((0,dy,0)); cam.rotation_euler=(math.radians(90),0,math.radians(rz))
        sc.render.filepath=outdir+'/'+key+'-'+v+'.png'; bpy.ops.render.render(write_still=True)
json.dump(info,open(outdir+'/extract-info.json','w'))
