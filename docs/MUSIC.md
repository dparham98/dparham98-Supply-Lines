# Music

Each faction has a theme that loops through the match for the faction you play; spectating, it is the West start's.
The Cyborgs' theme came on 2026-12-02. The Knights have none yet, so a Knights match is quiet. The Music slider in
the main menu and the pause menu sets its volume (docs/SETTINGS.md).

## The Cyborgs' theme

- `assets/audio/music/cyborgs_theme.ogg`: 136 s, 48 kHz stereo Ogg Vorbis. It holds a 2-bar intro (8 s) and the
  16-bar loop (64 s) twice, at 120 BPM in 8/4.
- Its import settings loop it back to 72 s, the start of the second pass. So the intro plays once, and every repeat
  starts where the first pass's reverb and ringing notes carry into it, as they do in the song.
- The last 60 ms of the file crossfade into the 60 ms just before 72 s, so the jump back continues the waveform
  without a click. A recording of Godot's own playback across the jump showed no step bigger than an ordinary drum
  hit.

## Source and re-export

`assets/audio/music/source/` is kept out of Godot's import (`.gdignore`):
- `cyborgs_theme.ultrabox.json`: the UltraBox song as the owner wrote it.
- `loop_crossfade.py`: the crossfade step.

To change the theme:
1. Edit the song in UltraBox and export it: **File → Export Song**, Enable Intro on, Loop Count 2, Enable Outro off,
   .wav.
2. Bake the crossfade (Python 3, standard library only):
   `python loop_crossfade.py "Supply Lines - Cyborgs Theme.wav" looped.wav`. The script assumes the loop starts at
   72 s; change `LOOP_START` for a song with a different intro or loop length.
3. Encode it: `ffmpeg -i looped.wav -c:a libvorbis -q:a 6 cyborgs_theme.ogg`. Replace the file, and keep `loop=true`
   and `loop_offset` (the loop start, in seconds) in `cyborgs_theme.ogg.import`.

## Where it plays

- The `Music` node, an `AudioStreamPlayer` (`scripts/ui/faction_music.gd`), is saved in `scenes/ui/skirmish_hud.tscn`
  on the Music bus. It plays at the file's own level, since the file already peaks at 0 dB and cannot go louder; the
  Music slider turns it down. Its `themes` are keyed by the menu's faction ids; add a faction's theme there.
- It starts once the match has set each side's faction, and plays on through the pause menu.
- Restart starts it from the intro again. The main menu plays no music.

## Checks

`tests/audio_settings_test.gd` (headless) covers:
- a Cyborg match plays the theme on the Music bus, looping back to 72 s from its 136 s end;
- a Knights match plays none;
- the narrator is on the Voice bus.
