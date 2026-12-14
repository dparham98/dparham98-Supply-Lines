"""Hand-finished plate surfaces, in bind space, with an unobtrusive grain."""
from atelier import *

def weather(m,amount):
    tree=m.node_tree
    link=tree.links.new
    def node(name,px,py):
        n=tree.nodes.new('ShaderNode'+name)
        n.location=(px,py)
        return n
    p=tree.nodes.get('Principled BSDF')
    point=node('Attribute',-1560,865)
    point.attribute_name='Forging'
    for n in tree.nodes:
        if n.type=='TEX_NOISE':link(point.outputs['Vector'],n.inputs[0])
    base=np.array(m.diffuse_color[:3])
    prev=None
    for j,(size,slope,pivot) in enumerate([(12,.26,.47),(168,.19,.398),(630,.74,.232)]):
        x=-1310+300*j
        grain=node('TexNoise',x,770)
        grain.label=['Forging','Tarnish','Pitting'][j]
        grain.inputs['Scale'].default_value=size
        grain.inputs['Detail'].default_value=6 if j==0 else 3
        grain.inputs['Roughness'].default_value=.7
        link(point.outputs['Vector'],grain.inputs[0])
        n=node('ValToRGB',x,1040)
        ramp=n.color_ramp
        ramp.interpolation='EASE'
        ramp.elements[0].position=pivot-(.24 if j==0 else .07)
        ramp.elements[1].position=pivot+(.28 if j==0 else .088)
        ramp.elements[0].color=(*(1-np.array([.91,.97,1.0])*amount*slope),1)
        ramp.elements[1].color=(1,1,1,1)
        link(grain.outputs[0],n.inputs[0])
        blend=node('MixRGB',x,1300)
        blend.blend_type='MULTIPLY'
        blend.inputs[0].default_value=1
        if prev is None:blend.inputs[1].default_value=(*base,1)
        else:link(prev,blend.inputs[1])
        link(n.outputs[0],blend.inputs[2])
        prev=blend.outputs[0]
    link(prev,p.inputs['Base Color'])
    if m in (iv,blue,gold,silver):
        p.inputs['Coat Weight'].default_value=.18 if m in (blue,iv) else .08
        p.inputs['Coat Roughness'].default_value=.29
        # Very shallow irregularities in the reflection break up long highlights.
        hammer=node('Bump',-430,-370)
        hammer.inputs['Strength'].default_value=.19
        hammer.inputs['Distance'].default_value=.00048
        link(next(n for n in tree.nodes if n.label=='Forging').outputs[0],hammer.inputs['Height'])
        fine=p.inputs['Normal'].links[0].from_node
        link(hammer.outputs[0],fine.inputs['Normal'])
    if m==weave:
        for j,ang in enumerate((.79,-.79)):
            mapping=node('Mapping',-1400,-100-j*430)
            mapping.inputs['Rotation'].default_value[1]=ang
            link(point.outputs['Vector'],mapping.inputs['Vector'])
            wave=node('TexWave',-1180,-100-j*430)
            link(mapping.outputs[0],wave.inputs[0])
            wave.inputs['Scale'].default_value=184
            wave.inputs['Distortion'].default_value=.94
            wave.inputs['Detail Scale'].default_value=19
            if j==0:pat=wave
        n=node('Math',-910,-450)
        n.operation='MULTIPLY'
        link(pat.outputs[0],n.inputs[0])
        link(wave.outputs[0],n.inputs[1])
        stitch=node('Bump',-634,-420)
        stitch.inputs['Strength'].default_value=.56
        stitch.inputs['Distance'].default_value=.00029
        link(n.outputs[0],stitch.inputs['Height'])
        link(stitch.outputs[0],p.inputs['Normal'].links[0].from_node.inputs['Normal'])

def bind():
    for obj in rig.children:
        if obj.type!='MESH' or not any(c.name[:2] in ('01','02','04') for c in obj.users_collection):continue
        mesh=obj.data
        attr=mesh.attributes.get('Forging') or mesh.attributes.new('Forging','FLOAT_VECTOR','POINT')
        co=np.empty(len(mesh.vertices)*3,dtype='f')
        mesh.vertices.foreach_get('co',co)
        attr.data.foreach_set('vector',co)
    for m in [iv,silver,pale,steel,blue,gold,darkgold,weave,black]:
        weather(m,1.07 if m in (iv,gold,silver) else .77)


charcoal=mat('Blackened nickel',(.046,.042,.041),.66,.34,.248,680)

def accessories():
    if charcoal.name.endswith('.001'):
        old=bpy.data.materials['Blackened nickel']
        old.user_remap(charcoal)
        bpy.data.materials.remove(old)
        charcoal.name='Blackened nickel'
    weather(charcoal,.68)
    # Use the harness palette across the legacy low-poly accessories.
    for o in rig.children:
        if o.type!='MESH' or o.name not in ('Rifle','Sword'):continue
        for slot in o.material_slots:
            name=slot.name
            if name in ('Enamel • old','Warm_Visor'):slot.material=blue
            elif name in ('Heraldic_Brass','Rifle_Muzzle_Rim'):slot.material=gold
            elif name=='Ivory_Armor':slot.material=silver
            elif name in ('Flexible_Undersuit','Rifle_Grip','Rifle_Recess'):slot.material=black
            elif name in ('Rifle_Parkerized','Rifle_Burnished_Steel','Recessed_Steel'):
                slot.material=steel if name!='Rifle_Parkerized' else charcoal
        bevel=o.modifiers.get('Rolled edges') or o.modifiers.new('Rolled edges','BEVEL')
        bevel.width=.0034
        bevel.segments=4
        bevel.limit_method='ANGLE'
        bevel.angle_limit=.42
        bevel.harden_normals=True
        bevel.use_clamp_overlap=False
        if not o.modifiers.get('Plate normals'):o.modifiers.new('Plate normals','WEIGHTED_NORMAL')

