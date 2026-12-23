
import bpy, sys, math, json
from mathutils import Vector
game, outdir, outglb, prefix = sys.argv[sys.argv.index('--')+1:][:4]
RES=4096
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=game)
def bbox(o):
    dg=bpy.context.evaluated_depsgraph_get(); e=o.evaluated_get(dg)
    pts=[o.matrix_world@Vector(c) for c in e.bound_box]
    return Vector((min(p[i] for p in pts) for i in range(3))), Vector((max(p[i] for p in pts) for i in range(3)))
info={}
sc=bpy.context.scene
for name,key,rough in (('Tour tee','tee',None),('Ink plaid skirt','skirt',0.36)):
    ob=bpy.data.objects[name]
    before=set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=outdir+'/tripo-'+key+'.glb')
    new=[o for o in bpy.data.objects if o not in before and o.type=='MESH']
    extra=[o for o in bpy.data.objects if o not in before and o.type!='MESH']
    imgs=sorted({n.image.size[0] for o in new for s in o.material_slots for n in s.material.node_tree.nodes if n.type=='TEX_IMAGE' and n.image})
    bpy.ops.object.select_all(action='DESELECT')
    for o in new: o.select_set(True)
    bpy.context.view_layer.objects.active=new[0]
    if len(new)>1: bpy.ops.object.join()
    src=bpy.context.view_layer.objects.active
    bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM')
    bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
    tl,th=bbox(ob); sl,sh=bbox(src)
    ratio=[round((th-tl)[i]/(sh-sl)[i],4) for i in range(3)]
    k=(th-tl)[0]/(sh-sl)[0]; src.scale=(k,k,k); bpy.ops.object.transform_apply(scale=True)
    sl,sh=bbox(src); src.location=(tl+th)/2-(sl+sh)/2; bpy.ops.object.transform_apply(location=True)
    info[key]={'parts':len(new),'tripo_tex':imgs,'ratio':ratio}
    bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active=ob
    uvb=ob.data.uv_layers.new(name='bake'); ob.data.uv_layers.active=uvb
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(66),island_margin=0.003)
    bpy.ops.object.mode_set(mode='OBJECT')
    img=bpy.data.images.new(key+'_tripo_color',RES,RES,alpha=False)
    tn=[]
    for s in ob.material_slots:
        nt=s.material.node_tree
        n=nt.nodes.new('ShaderNodeTexImage'); n.image=img
        uvn=nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map='bake'; nt.links.new(uvn.outputs[0],n.inputs[0])
        for x in nt.nodes: x.select=False
        nt.nodes.active=n; n.select=True; tn.append((s.material,n))
    sc.render.engine='CYCLES'; sc.cycles.samples=4
    bk=sc.render.bake
    bk.use_selected_to_active=True; bk.cage_extrusion=0.012; bk.max_ray_distance=0.03; bk.margin=16
    bk.use_pass_direct=False; bk.use_pass_indirect=False; bk.use_pass_color=True
    src.select_set(True); ob.select_set(True); bpy.context.view_layer.objects.active=ob
    bpy.ops.object.bake(type='DIFFUSE')
    img.filepath_raw=outdir+'/'+key+'_tripo_color.png'; img.file_format='PNG'; img.save(); img.pack()
    for mat,n in tn:
        nt=mat.node_tree
        p=next(x for x in nt.nodes if x.type=='BSDF_PRINCIPLED')
        for l in list(p.inputs['Base Color'].links): nt.links.remove(l)
        p.inputs['Base Color'].default_value=(1,1,1,1)
        nt.links.new(n.outputs['Color'],p.inputs['Base Color'])
        if rough is not None:
            for inp in ('Roughness','Normal'):
                for l in list(p.inputs[inp].links): nt.links.remove(l)
            p.inputs['Roughness'].default_value=rough
    bpy.data.objects.remove(src)
    for o in extra:
        try: bpy.data.objects.remove(o)
        except Exception: pass
json.dump(info,open(outdir+'/after-info.json','w'))
bpy.ops.export_scene.gltf(filepath=outglb, export_format='GLB')

def turntable(prefix, n=72, res=(720,1280)):
    import math
    from mathutils import Vector
    for o in list(bpy.data.objects):
        if o.name.startswith('Icosphere'): bpy.data.objects.remove(o)
    sc=bpy.context.scene
    eng=[i.identifier for i in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items]
    sc.render.engine=[e for e in eng if 'EEVEE' in e][0]
    w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True
    w.node_tree.nodes['Background'].inputs[0].default_value=(0.80,0.82,0.86,1); w.node_tree.nodes['Background'].inputs[1].default_value=1.0
    piv=bpy.data.objects.new('piv',None); sc.collection.objects.link(piv); piv.location=(0,0,0.93)
    cam=bpy.data.objects.new('cam',bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera=cam; cam.data.lens=85
    cam.parent=piv; cam.location=(0,-5.6,0); cam.rotation_euler=(math.radians(90),0,0)
    sun=bpy.data.objects.new('sun',bpy.data.lights.new('sun','SUN')); sun.data.energy=3; sun.parent=piv; sun.rotation_euler=(math.radians(55),0,math.radians(25)); sc.collection.objects.link(sun)
    sc.render.resolution_x,sc.render.resolution_y=res
    for i in range(n):
        piv.rotation_euler=(0,0,2*math.pi*i/n)
        sc.render.filepath='%s%03d.png'%(prefix,i); bpy.ops.render.render(write_still=True)

turntable(prefix)
