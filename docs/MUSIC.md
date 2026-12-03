# Music

Each faction has its music, which plays through the match for the faction you play; spectating, it is the West
start's. The Cyborgs have a playlist of three tracks: the theme came on 2026-12-02, and two more tracks, which the owner
asked to play as a playlist, on 2026-12-03. The Knights have none yet, so a Knights match is quiet. The Music slider in
the main menu and the pause menu sets its volume (docs/SETTINGS.md).

## The Cyborgs' playlist

`assets/audio/music/cyborgs_playlist.tres` (an `AudioStreamPlaylist`) plays these in order, then starts again:

| # | Track | File | Song | Length | Loop start | Level |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Theme | `cyborgs_theme.ogg` | 120 BPM, 2-bar intro, 16-bar loop twice | 136 s | 72 s | −10.7 LUFS |
| 2 | Theme 2 | `cyborgs_theme_2.ogg` | 144 BPM, 4-bar intro, 32-bar loop twice | 226.7 s | 120 s | −11.1 LUFS |
| 3 | Main to Assault | `cyborgs_main_to_assault.ogg` | 120 BPM, 2-bar intro, 40-bar loop once: the theme, then an assault section | 168 s | 8 s | −10.7 LUFS |

- Each track plays once, its intro and then its loop, and the next starts at the end of the file.
- The track that ends keeps going from its loop start and fades out over 1.5 s under the next one's intro, so a change
  never cuts off. Every track's import settings loop it (`loop=true`, `loop_offset`) for that reason.
- The order keeps the theme from playing twice running: Main to Assault begins with the theme, so it comes last, and
  its assault section hands back to the calm theme.
- All three are 48 kHz stereo Ogg Vorbis, peaking at −1.1 dBFS. The narrator's mono clips play at about −14 to −19 LUFS,
  and the Voice bus raises them about 4.5 dB more.
- **Levels:** the first theme export, played 9 dB down and then at full level, was still much quieter than the voices
  on play-test (2026-12-02). The theme is the owner's louder export raised a further 5 dB through a limiter. The two
  later tracks went through the same limiter to match it: Main to Assault +5.5 dB, and Theme 2 +8 dB. Theme 2 stops
  0.4 LU short of the others rather than flatten its drums further.
- **Loop seams:** the last 60 ms of each file crossfade into the 60 ms just before its loop start, so the jump back is
  click-free. The fade is equal-gain, since both sides are the same music a pass apart. For the theme, a recording of
  Godot's own playback across the jump matches a recording of the song running from its first pass into its second.

## Source and re-export

`assets/audio/music/source/` is kept out of Godot's import (`.gdignore`):
- `cyborgs_theme.ultrabox.json`: the theme as the owner first wrote it. The game's file comes from a louder export
  the owner made later that day; save that version of the song here when it next changes.
- `cyborgs_theme_2.beepbox.json` ("EXTENDED CYB THEME 2") and `cyborgs_main_to_assault.ultrabox.json` ("Supply Lines
  - Cyborgs Main to Assault"): the songs the other two tracks were exported from.
- `loop_crossfade.py`: the crossfade step.

To change a track or add one:
1. Export the song from UltraBox: **File → Export Song**, Enable Intro on, Loop Count 2, Enable Outro off, .wav. Main
   to Assault was exported with Loop Count 1; its 40-bar loop is long enough to play once.
2. Raise it through a limiter to about −11 LUFS, with the ceiling at −1.5 dBFS so the encoded file stays under full
   scale. The theme took 5 dB (`level_in=1.778`):
   `ffmpeg -i export.wav -af "alimiter=level_in=1.778:limit=0.841:attack=5:release=80:level=false:latency=true" limited.wav`.
   `latency=true` keeps the timing, so the loop point stays on the beat.
3. Bake the crossfade (Python 3, standard library only): `python loop_crossfade.py limited.wav looped.wav <loop start>`.
   The loop start is in seconds: the intro plus one pass of the loop when exported with Loop Count 2, or the intro alone
   with Loop Count 1. A bar lasts beats per bar × 60 / BPM seconds.
4. Encode it: `ffmpeg -i looped.wav -c:a libvorbis -q:a 6 <name>.ogg`. In its `.import`, set `loop=true` and
   `loop_offset` to the loop start, and add a new track to `cyborgs_playlist.tres` (or a faction's own playlist).

## Where it plays

- The `Music` node, an `AudioStreamPlayer` (`scripts/ui/faction_music.gd`), is saved in `scenes/ui/skirmish_hud.tscn`
  on the Music bus. It plays at the files' own level, which is as loud as they can go; the Music slider turns it down.
- Its `themes` are keyed by the menu's faction ids. Each value can be one stream or a playlist; add a faction's there.
- It starts once the match has set each side's faction, and plays on through the pause menu.
- Restart starts it from the first track again. The main menu plays no music.

## Checks

`tests/audio_settings_test.gd` (headless) covers:
- a Cyborg match plays the playlist on the Music bus, in order, looping, with a fade between tracks;
- each track's file, length and loop start;
- a Knights match plays none;
- the narrator is on the Voice bus.
