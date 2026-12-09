"""Makes the Grenadier read from the game camera (docs/GRENADIER_MODEL.md, "From the game camera").

  blender -b Grenadier.blend -P rts_identity.py [-- --save]

Without --save nothing is written, so it can be followed by export_looks.py in the same run to try a change.
It can be run again on a file it has already changed.
"""
import bpy, os, sys
sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "lib")))
import rts_identity as rts

# The Grenadier's mark is the skirt of her greatcoat, the widest thing on her from above, in the team colour
# ("Oxblood trim" is the material the game repaints), and a brass launcher that shows against the dark coat.
hem = rts.repaint("coat", {"Grenadier coat | charcoal wool", "Grenadier coat | bias cut", "Grenadier coat | pressed welt"},
                  "Oxblood trim", rts.height_band("coat", 0.0, 0.55))
gun = rts.repaint("grenade_launcher", {"Grenadier kit graphite enamel"}, "Grenadier kit antique brass")
# Brass this metallic mirrors the dark sky from above; less metallic, it stays warm and bright.
rts.set_surface("Grenadier kit antique brass", metallic=0.45, roughness=0.45)
print("RTS_IDENTITY grenadier: hem %.3f m2, launcher %.3f m2" % (hem, gun))
if "--save" in sys.argv:
    rts.save_in_place()
