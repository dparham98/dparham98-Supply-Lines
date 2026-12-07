"""Makes the cyborg Scout read from the game camera (docs/SCOUT_MODEL.md, "From the game camera").

  blender -b ScoutCyborg.blend -P build/rts_identity.py [-- --save]

Without --save nothing is written, so it can be followed by export_scout_cyborg.py in the same run to try a change.
It can be run again on a file it has already changed.
"""
import bpy, os, sys
sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "lib")))
import rts_identity as rts

# The Scout's marks are her head and her legs. The helmet's dome, or the band of the bare head's goggles, is in the
# team colour, and so are the plates of her leg armour: two long strokes of colour that no other soldier has, on
# the part of a skater that moves most.
dome = rts.repaint("Head_Helmet", {"armor_steel"}, "team_color", rts.height_band("Head_Helmet", 0.45, 1.0))
band = rts.repaint("Head_Goggles", {"hair_band"}, "team_color")
legs = 0.0
for part in ("Leg_Armor_L", "Leg_Armor_R"):
    legs += rts.repaint(part, {"armor_steel_light", "armor_steel"}, "team_color")
# The armour only covers the front of the leg, so the suit's calves carry the colour for the view from behind.
for part in ("Leg_Suit_L", "Leg_Suit_R"):
    legs += rts.repaint(part, {"charcoal_suit"}, "team_color", rts.height_band(part, 0.0, 0.5))
print("RTS_IDENTITY scout: dome %.3f m2, band %.3f m2, legs %.3f m2" % (dome, band, legs))
if "--save" in sys.argv:
    rts.save_in_place()
