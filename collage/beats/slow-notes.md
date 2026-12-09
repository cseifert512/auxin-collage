# Three slower songs for slow cinematic reels: tempo, sections, and passages that loop

These are for long camera moves round the Bower with few cuts. Everything below was measured; nothing was listened to (see the last section).

## Using a passage

In a recipe for garden.py or moving.py:

```
"song": "music/<song file>",
"beats_file": "beats/<slug>.json",
"song_start_beat": <start>,
"beats": <count>
```

- **Start beats** index the grid's `beats` list from 0.
- **Reel beats** count from 1 in `events`: song beat `b` is reel beat `b - start + 1`.
- **Every grid starts on a phrase start.** Bar numbers below count 4-beat groups from 1 (bar = beat // 4 + 1).

### How the joins were measured

Each loop's sound was built the way moving.py's `loop_sound` builds it, which is also garden.py with `"loop_audio": true`:

- the song from the start beat for the picture's length, rounded to whole frames at 30 fps;
- the last 12 ms crossfaded into the song just before the start beat;
- three plays end to end, measured at the second join.

Three measures:

- **Level:** 1 s before and after the join.
- **Spectral change across the join:** 0.5 s mel profiles either side, in dB. It is ranked against the same measure at every beat inside the loop ("rank 1 of 16" means the join is the biggest change in the loop). It is also compared with what the song itself does at the start beat ("song's own").
- **Clicks:** the largest sample step at the join. Where it is larger than elsewhere, I checked it against the song's own downbeat at that beat: it is the same attack, not a click. None of the passages below clicks.

A join is as good as a cut the song makes itself when its spectral change is no bigger than the song's own change at that beat and it ranks mid-table. "Before" and "after" (chroma / timbre / dB) compare the 4 beats leading into the start with the 4 leading into the end, and the 4 from the start with the 4 from the end. 0 chroma and about 0.1-0.3 timbre means near-identical.

### How the grids were checked

- **Steadiness:** a straight-line fit of onset peaks against beat number, with residuals per 32-beat block (drift).
- **Clicks against onsets:** a click track over the song, and the lag at which librosa's onset strength best lines up with the clicks, per 32 beats.
  - That lag is about +30 ms everywhere, including on the steady electronic Flume grids (+38 ms on The Difference). So it is the onset measure's own delay, not a grid error. What matters is that it stays put along the song.
  - The click tracks are in `C:\Users\CSEIF_~1\AppData\Local\Temp\claude\s\954805788904\scratchpad\songs\` (`sea-clicks.wav`, `ali-clicks.wav`, `aru-clicks.wav`).

---

## Seabird (Alessi Brothers)

`music/Seabird - Alessi Brothers.mp3`, grid `beats/seabird-alessi-brothers.json`

- **Tempo:** 63.021 bpm. A grid beat is 0.952 s, a 4-beat group 3.81 s. 198 beats over 188.9 s.
  - One grid beat is one cycle of the drum pattern: hi-hat and snare accents on the beat, kick on its quarter and half.
  - If you count it at 126 bpm, there are two of those beats in each grid beat.
  - For slow cuts, the grid beat is the one to use.
- **Grid:** a live band, so it drifts a little. Blocks of 32 beats sit from -6 to +9 ms off the steady grid, and 90% of strong beats are within 17 ms. The click lag moves from +10 to +34 ms over the song. That is about ±12 ms of drift: fine for cuts on the beat, not frame-exact.
- **Chords:** they change about every 2 beats, often just ahead of the beat (anticipations). There is no strict 8- or 16-beat chord cycle, so no stretch repeats exactly. The joins are good, not seamless.

| bars | beats | seconds | what happens |
|---|---|---|---|
| 1-2 | 0-4 | 0.8-5.6 | near silence, a count-in |
| 2-6 | 5-21 | 5.6-21.8 | band enters: electric piano and guitar with a shimmering tremolo, bass, drums; instrumental |
| 6-12 | 22-47 | 21.8-46.5 | verse 1, lead voice from beat 22; a gap at the end of bar 12 |
| 13-20 | 48-79 | 46.5-77.0 | verse continues |
| 21-24 | 80-95 | 77.0-92.2 | chorus: stacked harmony voices with vibrato |
| 25-32 | 96-127 | 92.2-122.7 | verse 2, lead voice |
| 33-40 | 128-159 | 122.7-153.2 | a lead line, probably guitar, with voices; fuller from bar 37 |
| 41-46 | 160-183 | 153.2-176.0 | chorus: harmony voices |
| 46-50 | 182-197 | 174-188.9 | fade-out (from -19 to -46 dB by beat 192) |

Voices run through nearly all of it. The only stretch with no voice is the intro, beats 5-21.

### Passages, 12-20 s

**Sea-1, the chorus (use this one first).**
- **Where:** start 160, 16 beats, song 153.16-168.40 s, bars 41-44. 457 frames = 15.23 s.
- **What happens:** the full band under the stacked chorus voices. The vocal phrase turns every 2 groups (reel 1, 9). Natural cuts: reel 1, 5, 9, 13.
- **The join:** level -14.6 / -13.4 dB. Spectral change 3.61 dB, rank 10 of 16 (median inside 4.30). That is ordinary for this loop, though larger than the song's own change at beat 160 (2.34).
  - before 0.208 / 1.25 / 2.0 dB; after 0.048 / 0.96 / 4.0 dB.

**Sea-2, verse 2.**
- **Where:** start 96, 16 beats, song 92.23-107.46 s, bars 25-28. 15.23 s.
- **What happens:** lead voice over the band. A 4-beat phrase each group.
- **The join:** level -14.0 / -14.2 dB (none). Spectral change 4.44 dB, rank 8 of 16; the song's own change at 96 is 3.31.
  - before 0.184 / 0.84 / 1.9 dB.

**Not recommended:** the instrumental intro (start 8, 16 beats, 8.45-23.68 s). The voice comes in at reel 15, and the join is the biggest change in the loop: 7.61 dB, with level falling from -12.9 to -17.6 dB.

### Longer passages, 24-30 s

**Sea-L1.**
- **Where:** start 84, 28 beats, song 80.81-107.46 s, bars 22-28. 800 frames = 26.67 s.
- **What happens:** the second half of the chorus, then verse 2 from reel 13 (song beat 96, 11.4 s in). A cut at reel 13 falls on that change.
- **The join:** level -14.0 / -11.5 dB. Spectral change 3.08 dB, rank 17 of 28: smaller than most beats inside, and smaller than the song's own change at 84 (4.81).
  - before 0.210 / 1.05 / 2.4 dB.
- This is the best join I found in Seabird.

**Sea-L2.**
- **Where:** start 32, 32 beats, song 31.30-61.77 s, bars 9-16. 914 frames = 30.47 s, half a second over 30.
- **What happens:** verse 1 from its second phrase. There is a gap at the end of bar 12 (reel 15-16), a natural breath for a cut.
- **The join:** level -12.1 / -14.2 dB. Spectral change 4.25 dB, rank 12 of 32, smaller than the song's own change at 32 (5.60).

---

## Alien Love Call (Turnstile, Blood Orange)

`music/Alien Love Call - Turnstile, Blood Orange.mp3`, grid `beats/alien-love-call-turnstile-blood-orange.json`

- **Tempo:** 63.000 bpm. A beat is 0.952 s, a bar 3.81 s. 185 beats over 176.1 s.
- **Grid:**
  - Tight to about beat 95 (91 s): strong beats within 4 ms, click lag steady at +22 to +26 ms.
  - After that the drums thin out and then stop. The grid is carried through: the music still lines up with it, but weakly (click lag +30 then +8 ms).
  - In the outro (beats 160-183) there is no beat to hit. Cut on the bar lines of the pulsing pad.
- **Chords:** they change on every bar line (strongly measured), alternating A and G sharp in the verses. So a loop of a whole number of 2-bar pairs (8, 16, 32 beats) starting on an A bar wraps in key.

| bars | beats | seconds | what happens |
|---|---|---|---|
| 1-7 | 0-27 | 0.3-26.9 | synth chords A / G sharp a bar each; a gliding synth lead every other bar (bars 3, 5, 7) |
| 8-12 | 28-47 | 26.9-46.0 | the chords lift: B, C sharp, G sharp, C sharp, G sharp |
| 13-24 | 48-95 | 46.0-91.7 | A / G sharp again, fuller and louder (about -12 dB on the downbeats) |
| 25-32 | 96-127 | 91.7-122.2 | continues with sparser drums; the bass slides down in bars 27-30; level dips at bar 32 |
| 33-36 | 128-143 | 122.2-137.4 | new texture: chopped bass pulses on the beats |
| 37-40 | 144-159 | 137.4-152.6 | a swelling noise wash, a build that falls away |
| 41-46 | 160-183 | 152.6-176.1 | outro: a gated, pulsing pad, no bass, no drums, flat at -23 dB; falling tones at the very end |

**Voices:** the spectrogram shows no clear sung line. The lead lines glide in steps the way synths do. A soft, breathy voice under the synths could not be ruled out.

### Passages, 12-20 s

**Ali-1, the late verse groove (use this one first).**
- **Where:** start 104, 16 beats, song 99.32-114.56 s, bars 27-30. 457 frames = 15.23 s.
- **What happens:** the A / G sharp chords a bar each, the bass sliding down through bars 27-28 and again 29-30, sparse drums. Natural cuts on every bar line: reel 1, 5, 9, 13.
- **The join:** level -9.6 / -6.6 dB. The 3 dB rise is the song's own loud downbeat.
  - Spectral change 5.04 dB, rank 8 of 16, smaller than the song's own change at 104 (6.03). As good as a bar line.
  - before 0.124 / 1.05 / 2.6 dB; after 0.061 / 0.80 / 1.6 dB.

**Ali-2, the opening.**
- **Where:** start 8, 16 beats, song 7.89-23.13 s, bars 3-6. 15.23 s.
- **What happens:** synth chords with the gliding lead on reel 1 and 9. The calmest stretch with a pulse.
- **The join:** level -10.7 / -8.1 dB (downbeat). Spectral change 6.75 dB, rank 5 of 16, smaller than the song's own change at 8 (7.02).
  - before 0.012 / 0.39 / 0.9 dB, which is very close.

**Ali-3, the outro, for pure atmosphere.**
- **Where:** start 160, 16 beats, song 152.65-167.89 s, bars 41-44. 15.23 s.
- **What happens:** the pulsing pad alone, no beat. Cut on bar lines (reel 1, 5, 9, 13).
- **The join:** level -19.1 / -18.3 dB (none). Spectral change 6.47 dB, rank 2 of 16 (max inside 6.74). Larger than the song's own change at 160 (4.71), but it lands inside a texture that never changes. A soft seam.

### Longer passages, 24-30 s

**Ali-L1.**
- **Where:** start 20, 32 beats, song 19.32-49.79 s, bars 6-13. 30.47 s, half a second over 30.
- **What happens:**
  - reel 1-8: the opening's last two bars;
  - **the chords lift on reel 9** (song beat 28, 7.6 s in) through B, C sharp, G sharp, C sharp, G sharp;
  - back to A on reel 29 (song beat 48).
  - The lift is a natural place for the camera to turn.
- **The join:** level -8.7 / -8.5 dB. Spectral change 7.31 dB, rank 10 of 32, smaller than the song's own change at 20 (8.33).
  - after 0.030 / 0.69 / 1.5 dB.

**Ali-L2.**
- **Where:** start 64, 28 beats, song 61.22-87.89 s, bars 17-23. 800 frames = 26.67 s, inside 24-30.
- **What happens:** the fuller A / G sharp stretch, with the drums at their steadiest.
  - Seven bars, so the loop ends on an A bar and starts on another. That keeps the key but repeats the chord once.
- **The join:** level -9.9 / -7.6 dB (downbeat). Spectral change 6.67 dB, rank 11 of 28, smaller than the song's own change at 64 (7.40).

---

## Aruarian Dance (Nujabes)

`music/Aruarian Dance - Nujabes.mp3`, grid `beats/aruarian-dance-nujabes.json`

- **Tempo:** 99.241 bpm, kick on 1 and snare on 2 and 4. A beat is 0.605 s, a bar 2.42 s. 412 beats over 250.5 s.
  - I dropped the finder's first two beats (0.55 and 1.15 s, in the intro) so that beat 0 is a phrase start. The chords and sections change on beats 0, 4, 8 … of this grid.
- **Grid:** tight from the drums' entry to the end (strong beats within 3 ms, click lag steady at +26 to +34 ms).
- **Structure:** a sample-based loop. The music repeats a 2-bar figure (8 beats, 4.84 s) almost exactly. A loop of any whole number of figures inside one texture joins seamlessly (chroma 0.000, timbre 0.1). The only events are changes of texture at 8-beat boundaries.

| bars | beats | seconds | what happens |
|---|---|---|---|
| 1-6 | 0-23 | 1.8-16.3 | intro: keys alone, no drums, moving chords |
| 7-48 | 24-191 | 16.3-117.8 | **drums and the loop enter on beat 24**; texture A: the loop with a high counter-line in the keys (1-3 kHz) |
| 49-54 | 192-215 | 117.8-132.4 | texture B: the high line drops out, the low end comes up (about 1 dB louder) |
| 55-66 | 216-263 | 132.4-161.4 | texture A; **rising sweeps in bars 59-60 and 65-66** (beats 232-239 and 256-263), lifts into the next section |
| 67-72 | 264-287 | 161.4-175.9 | B |
| 73-74 | 288-295 | 175.9-180.7 | A |
| 75-80 | 296-319 | 180.7-195.2 | B |
| 81-82 | 320-327 | 195.2-200.1 | A |
| 83-88 | 328-351 | 200.1-214.6 | B |
| 89-90 | 352-359 | 214.6-219.4 | A |
| 91-96 | 360-383 | 219.4-233.9 | B |
| 97-100 | 384-399 | 233.9-243.6 | A |
| 101 | 400- | 243.6- | stop, then a tail |

**Voices:** none seen; it is instrumental. **Natural cuts:** every 8 beats (each figure), and the texture changes listed above.

### Passages, 12-20 s

**Aru-1, the A loop (use this one first).**
- **Where:** start 96, 32 beats, song 59.80-79.15 s, bars 25-32. 580 frames = 19.33 s.
- **What happens:** the loop with its high counter-line, four figures. Natural cuts on reel 1, 9, 17, 25. Nothing else changes, which suits a long move.
- **The join:** seamless.
  - before 0.000 / 0.11 / 0.1 dB; after 0.001 / 0.11 / 0.1 dB.
  - Simulated join: level -10.3 / -8.0 dB (the song's own loud downbeat), spectral change 6.39 dB, rank 11 of 32, the same as the song's own change at 96 (6.61).
- Start 64, 32 beats (40.45-59.80 s) is equally good: 6.38 dB vs the song's own 6.75.

**Aru-2, a sweep inside.**
- **Where:** start 224, 32 beats, song 137.19-156.53 s, bars 57-64. 19.33 s.
- **What happens:** texture A; **a rising sweep across reel 9-16** (song beats 232-239, 142.0-146.9 s), then the loop on its own to the end.
  - It gives a slow film one event to move to.
- **The join:** level -8.7 / -7.7 dB. Spectral change 5.00 dB, rank 7 of 32 (median inside 3.79); the song's own change at 224 is 3.93. A good join.

**Aru-3, texture B alone.**
- **Where:** start 296, 24 beats, song 180.72-195.23 s, bars 75-80. 435 frames = 14.50 s.
- **What happens:** the bare loop without the high line, three figures.
- **The join:** level -7.9 / -6.9 dB. Spectral change 6.33 dB, rank 14 of 24, the same as the song's own change at 296 (6.44).
  - But the 4 beats before the start are texture A, so before/after read 0.27 chroma. The join sounds like the song's own A-to-B change, every time round.
- Start 264, 24 beats (161.37-175.88 s) is the same with a 6.73 dB join.

### Longer passages, 24-30 s

**Aru-L1.**
- **Where:** start 96, 48 beats, song 59.80-88.82 s, bars 25-36. 871 frames = 29.03 s.
- **What happens:** six figures of texture A. Cuts every 8 beats.
- **The join:** level -10.4 / -8.0 dB. Spectral change 6.81 dB, rank 12 of 48, close to the song's own change at 96 (6.61).
  - before 0.000 / 0.11 / 0.1 dB. Seamless.

**Aru-L2.**
- **Where:** start 64, 48 beats, song 40.45-69.47 s, bars 17-28. 29.03 s.
- **What happens:** the same texture, earlier.
- **The join:** 6.82 dB, rank 11 of 48 (the song's own change at 64 is 6.75). Seamless.

**Not recommended:** start 216, 48 beats (the whole A section with both sweeps, 132.35-161.37 s). Its join, 9.91 dB (rank 1 of 48), goes from the second sweep straight back to the plain loop.

---

## What was not checked

- **No listening.** Everything here was measured, not heard.
- **Voices** were judged by eye on spectrograms of the harmonic part with bar lines. That is reliable for Seabird's lead and harmony voices. It is weak for Alien Love Call, where a soft voice under synths may be missed.
- **Instruments** are named from their look in the spectrogram (tremolo, gliding synth, gated pad, high keys line). These are best guesses, not identifications.
- **The joins were measured on simulated loops**, not on rendered reels. Check the `-x3.mp4` of a real render.
- **Seabird is a live band:** the grid is a steady fit with about ±12 ms of drift. The 4-beat groups follow the section boundaries, but the song's chords do not mark a strict bar.
