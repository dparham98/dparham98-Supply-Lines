## Makes an export loop seamlessly from its end back to its loop start (the Cyborgs' theme: 72 s, its second pass;
## a third argument gives another track's): the last FADE seconds crossfade into the FADE seconds just before the loop
## start, which are what playback meets after the jump. The two are the same
## music a pass apart, so the fade is equal-gain (cos² + sin² = 1): an equal-power fade would add up to +3 dB mid-fade
## and clip a loud file.
import sys, wave, array, math
src, dst = sys.argv[1], sys.argv[2]
LOOP_START, FADE = (float(sys.argv[3]) if len(sys.argv) > 3 else 72.0), 0.06
w = wave.open(src, 'rb'); sr, ch, width, n = w.getframerate(), w.getnchannels(), w.getsampwidth(), w.getnframes()
assert width == 2
data = array.array('h', w.readframes(n)); w.close()
fade = int(FADE*sr); start = int(LOOP_START*sr)
for i in range(fade):
    t = (i+0.5)/fade
    keep, into = math.cos(t*math.pi/2)**2, math.sin(t*math.pi/2)**2
    for c in range(ch):
        end_idx = ((n-fade+i)*ch)+c
        pre_idx = ((start-fade+i)*ch)+c
        v = data[end_idx]*keep + data[pre_idx]*into
        data[end_idx] = max(-32768, min(32767, int(round(v))))
out = wave.open(dst, 'wb'); out.setnchannels(ch); out.setsampwidth(2); out.setframerate(sr); out.writeframes(data.tobytes()); out.close()
# The seam: the file's last frame against the frame just before the loop start (they should now nearly match).
last = [data[(n-1)*ch+c] for c in range(ch)]; before = [data[(start-1)*ch+c] for c in range(ch)]
print("frames", n, "sr", sr, "last", last, "frame before %.3f s" % LOOP_START, before)
