"""Rendering detail for the Ubermech close-up, without new game surfaces."""
from pathlib import Path
import bpy
from mathutils import Vector
import head
import mech
import studio


def lighting(scene,center):
    # The bundled CC0 city gives the metals and glass a real outdoor reflection.
    world=scene.world.node_tree
    folder=Path(bpy.utils.system_resource('DATAFILES',path='studiolights/world'))
    env=world.nodes.new('ShaderNodeTexEnvironment')
    env.image=bpy.data.images.load(str(folder/'city.exr'), check_existing=True)
    background=world.nodes['Background']
    world.links.new(env.outputs[0],background.inputs[0])
    background.inputs[1].default_value=.49
    for ob in scene.objects:
        if ob.type!='LIGHT':
            continue
        if ob.name.startswith('Key'):
            ob.location=(-3.2,-3.0,7.5)
            ob.data.color=(.65,.82,1)
            ob.data.size=2.3
            ob.data.energy=395
        elif ob.name.startswith('Rim'):
            ob.location=(2.75,1.4,6.1)
            ob.data.color=(1,.53,.27)
            ob.data.size=1.9
            ob.data.energy=520
        elif ob.name.startswith('Fill'):
            ob.location=(3.2,-4.3,5.2)
            ob.data.color=(.83,.89,1)
            ob.data.shape='RECTANGLE'
            ob.data.size=.85
            ob.data.size_y=3.5
            ob.data.energy=126
        else:
            ob.data.energy=85
        studio.aim(ob,center)
    scene.view_settings.look='AgX - High Contrast'
    scene.view_settings.exposure=-.16


def covers(arm):
    # Thin optical windows. Use Fresnel reflection over the visible iris so
    # the eye remains legible at icon size without refractive sampling noise.
    mat=bpy.data.materials.new('Coated silica')
    mat.use_nodes=True
    tree=mat.node_tree
    glass=tree.nodes.new('ShaderNodeBsdfTransparent')
    glass.inputs[0].default_value=(.91,.94,.97,1)
    fresnel=tree.nodes.new('ShaderNodeFresnel')
    fresnel.inputs[0].default_value=1.66
    mirror=tree.nodes.new('ShaderNodeBsdfAnisotropic')
    mirror.inputs['Roughness'].default_value=.032
    mix=tree.nodes.new('ShaderNodeMixShader')
    for i,node in enumerate([fresnel,glass,mirror]):
        tree.links.new(node.outputs[0],mix.inputs[i])
    tree.links.new(mix.outputs[0],tree.nodes['Material Output'].inputs[0])
    for name,c,axis,profile in [
        ('Optic | cover',(-129,-325,451),(-.245,-.966,.047),
         [(54,97),(51,101),(46,104),(36,108),(23,111),(10,112.5),(.01,113)]),
        ('Gaze | crystal',(115,head.skin(115,445,28),445),(.22,-.975,.012),
         [(18,5),(16,8),(12,10),(8,11),(.01,12)])]:
        ob=head.turned(name,Vector(c),Vector(axis).normalized(),profile,mat,64)
        ref=bpy.data.objects['Optic | hot center']
        ob.parent=arm
        ob.parent_type='BONE'
        ob.parent_bone='Head'
        ob.matrix_parent_inverse=ref.matrix_parent_inverse.copy()
    bpy.data.objects['Gaze | catchlight'].hide_render=True
    eye=mech.material('warning').copy()
    inp=eye.node_tree.nodes['Principled BSDF'].inputs
    inp['Emission Strength'].default_value=.8
    inp['Emission Color'].default_value=(.61,.3,.088,1)
    bpy.data.objects['Gaze | iris'].data.materials[0]=eye
    red=mech.material('glow_red').copy()
    red.name='Ruby optic'
    inputs=red.node_tree.nodes['Principled BSDF'].inputs
    inputs['Base Color'].default_value=(.32,.004,.001,1)
    inputs['Emission Color'].default_value=(1,.004,.001,1)
    inputs['Emission Strength'].default_value=1.7
    bpy.data.objects['Optic | collector'].data.materials[0]=red
    inner=red.copy()
    inner.name='Radial falloff'
    bpy.data.objects['Optic | iris'].data.materials[0]=inner
    tree=inner.node_tree
    coord=tree.nodes.new('ShaderNodeTexCoord')
    length=tree.nodes.new('ShaderNodeVectorMath')
    length.operation='DISTANCE'
    length.inputs[1].default_value=Vector((-.129,-.325,4.721))+Vector((-.245,-.966,.047)).normalized()*.088
    tree.links.new(coord.outputs['Object'],length.inputs[0])
    scale=tree.nodes.new('ShaderNodeMath')
    scale.operation='MULTIPLY'
    scale.inputs[1].default_value=32
    tree.links.new(length.outputs['Value'],scale.inputs[0])
    ramp=tree.nodes.new('ShaderNodeValToRGB')
    fall=ramp.color_ramp
    fall.elements[0].position=.30
    fall.elements[0].color=(1,.06,.003,1)
    fall.elements[1].position=.85
    fall.elements[1].color=(.009,.0001,0,1)
    fall.elements.new(.54).color=(.34,.002,.0001,1)
    tree.links.new(scale.outputs[0],ramp.inputs['Fac'])
    inputs=tree.nodes['Principled BSDF'].inputs
    tree.links.new(ramp.outputs[0],inputs['Emission Color'])
    inputs['Emission Strength'].default_value=5
    core=mech.material('glow_core').copy()
    core.name='Focus spot'
    inputs=core.node_tree.nodes['Principled BSDF'].inputs
    inputs['Emission Strength'].default_value=23
    inputs['Emission Color'].default_value=(1,.068,.008,1)
    bpy.data.objects['Optic | hot center'].data.materials[0]=core


def surface():
    # Vary specularity on parts which use simpler PBR materials at RTS scale.
    for name in ['steel','graphite','plate','bone_shadow','edge','joint','black']:
        mat=bpy.data.materials[name]
        nodes=mat.node_tree.nodes
        link=mat.node_tree.links.new
        inputs=nodes.get('Principled BSDF').inputs
        coord=nodes.new('ShaderNodeTexCoord').outputs['Object']
        tex=nodes.new('ShaderNodeTexNoise')
        tex.inputs['Scale'].default_value=83
        tex.inputs['Detail'].default_value=6
        link(coord,tex.inputs['Vector'])
        bump=nodes.new('ShaderNodeBump')
        bump.inputs['Strength'].default_value=.42
        bump.inputs['Distance'].default_value=.0018
        link(tex.outputs['Fac'],bump.inputs['Height'])
        link(bump.outputs['Normal'],inputs['Normal'])
        coarse=nodes.new('ShaderNodeTexNoise')
        coarse.inputs['Scale'].default_value=14
        coarse.inputs['Detail'].default_value=4
        link(coord,coarse.inputs['Vector'])
        response=nodes.new('ShaderNodeMapRange')
        response.inputs['From Min'].default_value=.29
        response.inputs['From Max'].default_value=.71
        r=inputs['Roughness'].default_value
        response.inputs['To Min'].default_value=max(r-.2,.09)
        response.inputs['To Max'].default_value=r+.18
        link(coarse.outputs['Fac'],response.inputs[0])
        link(response.outputs[0],inputs['Roughness'])
        if name in ('plate','graphite','edge'):
            mix=nodes.new('ShaderNodeMixRGB')
            mix.blend_type='MULTIPLY'
            mix.inputs[0].default_value=.29
            link(inputs['Base Color'].links[0].from_socket,mix.inputs[1])
            ramp=nodes.new('ShaderNodeValToRGB')
            ramp.color_ramp.elements[0].position=.32
            ramp.color_ramp.elements[0].color=(.06,.04,.032,1)
            ramp.color_ramp.elements[1].position=.65
            ramp.color_ramp.elements[1].color=(1.4,1.35,1.31,1)
            link(coarse.outputs['Fac'],ramp.inputs[0])
            link(ramp.outputs[0],mix.inputs[2])
            link(mix.outputs[0],inputs['Base Color'])

def bloom(scene):
    scene.use_nodes=True
    tree=scene.node_tree
    glare=tree.nodes.new('CompositorNodeGlare')
    glare.glare_type='FOG_GLOW'
    glare.quality='HIGH'
    glare.inputs['Threshold'].default_value=2.3
    glare.inputs['Strength'].default_value=.72
    glare.inputs['Size'].default_value=.28
    tree.links.new(tree.nodes.get('Render Layers').outputs[0],glare.inputs[0])
    tree.links.new(glare.outputs[0],tree.nodes.get('Composite').inputs[0])

def yard_detail(place,pipe,heat):
    # Narrow lines and broken banks of work lights supply background scale.
    for j in (0,1):
        def cable(t):
            return (t,4,1.25+.079*j+.19*t-.36*(1-(t/1.55)**2))
        for i in range(24):
            pipe(cable(-1.5+i/8),cable(-1.5+(i+1)/8),.005,'black')
    for x,d,z in [(-1.03,4.7,1.11),(-.78,5.06,.93),(1.07,5.78,1.08)]:
        for h in (z-.09,z-.20):
            pipe((x,d,h),(x,d,h+.014),.118,'joint')
        for i in (-1,0,1):
            pipe((x+.095*i,d-.068,z-.19),(x+.095*i,d-.068,z-.07),.006,'steel')
        pipe((x,d-.1,z-.17),(x,d-.1,z-.158),.014,heat)
    for x in (.37,.69,.95,1.22):
        pipe((x,3.9,.905),(x,3.9,1.015),.009,'edge')
    pipe((.21,3.9,1.015),(1.32,3.9,1.015),.009,'edge')
