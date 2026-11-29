"""Architectural metalwork for the Chapterhouse roof. All coordinates are in Blender metres."""
from chapter_range_control import decorate_station
from chapter_dragons import decorate_dragon_roof


def decorate_roof(rf, api):
    """Add the enamel roof fields and armored range-control booth."""
    v = api.V
    slope = 1.82 / 2.48

    def shell(front, back, material):
        rf.add_frustum_shell([tuple(p) for p in front], [tuple(p) for p in back], material)

    def rod(a, b, r, material, r_end=None, facets=6):
        rf.add_cyl(a, b, r, r if r_end is None else r_end, seg=facets, mat=material)

    def roof_z(x):
        return 4.90 - slope * abs(x)

    # Broad, unequal courses of seamed enamel. The graphite piping drops out at playing scale
    # while the changing surface normals give each course a separate catch light.
    bays = [-2.156, -1.39, -.46, .73, 1.68, 2.405]
    for side in (-1, 1):
        for ix, (outer, inner, material) in enumerate(((2.43, 1.84, "Midnight_Enamel"),
                                                       (1.825, .88, "team_color"),
                                                       (.866, .055, "Midnight_Enamel"))):
            for front, back in zip(bays, bays[1:]):
                gap = .013
                front, back = front + gap, back - gap
                # Chamfer the broad enamel leaves at their eaves, quiet at the ridge.
                cut = .052 if ix < 2 else .026
                outline = [(outer-cut, front), (inner, front), (inner, back),
                           (outer-cut, back), (outer, back-cut), (outer, front+cut)]
                low = [v((side*x, y, roof_z(x)+.012)) for x, y in outline]
                high = [v((side*x, y, roof_z(x)+.028+.021*(x-inner)/(outer-inner))) for x,y in outline]
                shell(low, high, material)
        # The slimmer forward/aft fields show the three dimensional joint and enamel edging.
        for y in bays[1:-1]:
            rod((side*.09,y,roof_z(.09)+.046),(side*2.41,y,roof_z(2.41)+.059),
                .017, "Graphite", facets=5)
        rod((side*2.43,bays[0],roof_z(2.43)+.064),(side*2.43,bays[-1],roof_z(2.43)+.064),
            .023,"Champagne",facets=6)

    decorate_station(rf,api)
    decorate_dragon_roof(rf,api)
