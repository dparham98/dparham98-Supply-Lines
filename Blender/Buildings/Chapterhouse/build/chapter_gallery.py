"""The Chapterhouse drill arcade, martial equipment gallery, and oath window."""
from math import acos, cos, pi, sin
from mathutils import Vector


UP = Vector((0, 0, 1))


class Elevation:
    """Address wall details by their position across, above, and outside the wall."""

    def __init__(self, part, origin, across, outward):
        self.part = part
        self.origin = Vector(origin)
        self.across = Vector(across)
        self.outward = Vector(outward)

    def point(self, u, z, depth):
        return self.origin + u*self.across + z*UP + depth*self.outward

    def panel(self, polygon, back, front, material):
        self.part.add_extruded_poly_frame(polygon, self.origin, self.across, UP,
                                          self.outward, back, front, material)

    def strip(self, outer, inner, back, front, material):
        for i, a in enumerate(outer):
            j = (i+1) % len(outer)
            self.panel((a, outer[j], inner[j], inner[i]), back, front, material)

    def bar(self, a, b, depth, radius, material, sides=6):
        self.part.add_cyl(self.point(*a, depth), self.point(*b, depth), radius,
                          seg=sides, mat=material)

    def disc(self, u, z, radius, back, front, material, segments=24):
        self.part.add_cyl(self.point(u, z, back), self.point(u, z, front), radius,
                          seg=segments, mat=material)

    def shape_at(self, u, z, width, height, shape, back, front, material):
        self.panel([(u+x*width, z+y*height) for x,y in shape], back, front, material)


def decorate_rear_gable(rf, api):
    """Oak side inlays flank a stepped bank of ceramic-and-brass air louvres."""
    wall=Elevation(rf,(0,2.48,0),(1,0,0),(0,1,0))
    # The soffit and fascia bridge the gable over the oath window's arch.
    wall.panel([(-2.39,3.045),(2.39,3.045),(2.34,3.115),(-2.34,3.115)],
               -.075,.048,"Warm_Limestone")
    wall.panel([(-2.32,3.105),(2.32,3.105),(2.25,3.156),(-2.25,3.156)],
               .04,.061,"Pale_Stone")
    for s in (-1,1):
        # Each broad tapered board terminates against the original diagonal verge.
        # The narrow graphite joint catches light between the two oak tones.
        for i,(x0,x1) in enumerate(((1.077,1.31),(1.325,1.55),(1.565,1.79),(1.805,2.015))):
            def head(x):
                return 4.718-.733*x
            pts=[(s*x0,3.181),(s*x1,3.181),(s*x1,head(x1)),(s*x0,head(x0))]
            wall.panel(pts,.004,.036,"Bronze_Oak" if i%2==0 else "Smoked_Oak")
        wall.panel([(s*.99,3.18),(s*1.035,3.18),(s*1.035,3.932),(s*.99,3.964)],
                   .026,.052,"Champagne")
        wall.bar((s*.11,4.704),(s*2.06,3.272),.019,.021,"Warm_Limestone",8)
    # Projecting blades are little folded sections; the narrow opal light
    # underneath can be seen from the normal RTS camera above the eaves.
    for idx in (-2,-1,0,1,2):
        u=idx*.383
        half=.160
        top=4.47-.206*abs(idx)
        bottom=3.235
        pane=[(u-half,bottom),(u+half,bottom),(u+half,top-.057),
              (u+half-.052,top),(u-half+.052,top),(u-half,top-.057)]
        wall.panel(pane,.012,.060,"Recessed_Steel")
        inner=[(u+(x-u)*.82,bottom+.030+(z-bottom)*.938) for x,z in pane]
        wall.panel(inner,.060,.067,"Midnight_Enamel")
        wall.panel([(u-.104,top-.178),(u+.104,top-.178),
                    (u+.104,top-.129),(u-.104,top-.129)],.068,.074,"Opal_Glass")
        for blade in range(5-abs(idx)):
            z=bottom+.14+blade*.178
            back=[wall.point(u-half+.017,z+.022,.064),wall.point(u+half-.017,z+.022,.064),
                  wall.point(u+half-.017,z+.078,.064),wall.point(u-half+.017,z+.078,.064)]
            front=[wall.point(u-half+.032,z,.120),wall.point(u+half-.032,z,.120),
                   wall.point(u+half-.035,z+.046,.106),wall.point(u-half+.035,z+.046,.106)]
            rf.add_frustum_shell(back,front,"Champagne" if blade==0 else "Pale_Stone")
