# Three Flume songs: tempo, sections, voices, and passages for a looping reel

Measured, not listened to: see "What was not checked" at the end.

## How to use a passage with moving.py

In the recipe:

```
"song": "music/<song file>",
"beats_file": "beats/<slug>.json",
"song_start_beat": <start>,
"beats": <count>
```

- **Start beats** are indexes into the grid's `beats` list, counted from 0. That is what `song_start_beat` takes.
- **Reel beats** in `events` count from 1. Song beat `b` is reel beat `b - start + 1`.
- **Bars:** every grid starts on a phrase start, and a bar is 4 beats. Bar numbers below count from 1 (bar = beat // 4 + 1).
- **Sound at the wrap:** moving.py's `loop_sound` always crossfades the last 12 ms into the song just before the start beat. So what matters at the wrap is whether the end sounds like what leads into the start. The "before" figures below measure exactly that.
  - garden.py also has `"loop_audio": "after"`, which moving.py does not. None of the passages below rely on it.
- **Short reels:** for 12 or 16 beats, set `poster_beat` and `peak_beat`. Their defaults are 24.5 and 21.
- **Every wrap figure was measured on a simulated loop.** The sound was built the way `loop_sound` builds it (30 fps frame rounding, the 12 ms tail crossfade), played three times over, and measured at the second join. The measures:
  - level 1 s either side of the join;
  - largest sample step at the join, against the 99.9th percentile elsewhere (none of the passages below clicks);
  - spectral change across the join (0.5 s mel profiles), ranked against the same measure at every beat inside the loop, and compared with what the song itself does at that bar line.
- **"Before" / "after":** distances between the 4 beats leading into the start and the 4 leading into the end ("before"), and between the 4 beats from the start and the 4 from the end ("after"). Three numbers each: chroma (0 = same chords), timbre (about 0.3 = near-identical, above 1 = a different texture) and loudness difference in dB.

---

## Insane (Flume, Moon Holiday)

`music/Insane - Flume, Moon Holiday.mp3`, grid `beats/insane-flume.json`

- **Tempo:** 93.998 bpm. A beat is 0.638 s, a bar 2.553 s. 335 beats over 213.9 s.
- **Rhythm:** straight 16ths in the drops.
- **Harmony:** the drops cycle C, E flat, F, C, eight beats each (a 32-beat cycle starting on the drop's first beat).
  - A 16-beat loop always jumps chords.
  - 24 beats (15.3 s) from the second bar of a C block wraps C to C. All the passages below are 24 beats.
- **Where the pulse is reliable:**
  - Tight in the drops, beats 64-127 and 160-319: strong onsets within 7 ms of the grid, median 1 ms.
  - Loose in beats 0-63 and 128-159, where there are no drums. Onsets sit 5-45 ms late and scatter by up to 50 ms, and the 8ths lean swung in places. The grid there is the drops' grid carried through. Do not hang a hard cut on a "beat" in those stretches and expect it to hit anything.

| bars | beats | seconds | what happens | voice | pulse |
|---|---|---|---|---|---|
| 1-8 | 0-31 | 0.1-20.5 | intro: pads, no drums | sung line | loose |
| 9-14 | 32-55 | 20.5-35.8 | build: bass enters, a gliding hook line high up | probably voice | loose |
| 15-16 | 56-63 | 35.8-40.9 | riser; level falls to -30 dB on beats 61-62, the gap before the drop | none | loose |
| 17-32 | 64-127 | 40.9-81.8 | **drop 1 on beat 64** (+15 dB): pumping chords | none seen: instrumental | tight |
| 33-40 | 128-159 | 81.8-102.2 | break: pads, no drums | sung (verse) | loose |
| 41-48 | 160-191 | 102.2-122.6 | half-drop: bass and beat back | sung phrases in bars 41-42 and 45-46 | tight |
| 49-60 | 192-239 | 122.6-153.3 | **drop 2 on beat 192** | instrumental | tight |
| 61-64 | 240-255 | 153.3-163.5 | **lift:** F block without the pumping (240-247), then a riser on C with a 2-3 dB dip (248-255) | instrumental | tight |
| 65-80 | 256-319 | 163.5-204.4 | **re-drop on beat 256**, drop to 319 | instrumental | tight |
| 81-84 | 320-334 | 204.4-213.9 | outro, fades out | none | tight, then gone |

### Passages

**I-1. Drop 1 groove (the cleanest wrap)**

- **Where:** start 100, 24 beats, song 63.92-79.24 s, bars 26-31. 460 frames = 15.33 s.
- **What happens:** instrumental pumping chords. C on reel 1-4, E flat 5-12, F 13-20 (the brightest block), C 21-24. No lift: the chord changes on reel 5 and 13 are the only events.
- **At the wrap:**
  - before 0.038 / 0.63 / 0.3 dB; after 0.074 / 0.65 / 0.7 dB;
  - simulated wrap: level -6.4 / -6.4 dB, spectral change 2.74 dB, smaller than at every beat inside the loop (median 4.05, rank 24 of 24). In practice seamless.

**I-2. Drop 2 groove, late**

- **Where:** start 292, 24 beats, song 186.48-201.80 s, bars 74-79. 15.33 s.
- **What happens:** the same chord cycle: C on reel 1-4, E flat 5-12, F 13-20, C 21-24. Instrumental. It ends 2.6 s before the outro begins.
- **At the wrap:**
  - before 0.029 / 0.58 / 0.3 dB; after 0.090 / 0.76 / 0.4 dB;
  - simulated wrap: level -6.1 / -6.4 dB, spectral change 4.76 dB (median inside 4.43, rank 7 of 24). As ordinary as a bar line.

**I-3. Lift and re-drop inside**

- **Where:** start 240, 24 beats, song 153.29-168.60 s, bars 61-66. 15.33 s.
- **What happens:**
  - reel 1-8: the F block without the pumping;
  - reel 9-16: a riser on C, 2-3 dB quieter;
  - **re-drop on reel 17** (song beat 256, 10.21 s into the loop): the largest change inside the loop, 8.24 dB;
  - reel 17-24: the drop on C.
- **At the wrap:** the loop goes from the C drop back to the unpumped F. That is the move the song itself makes into beat 240 (its own change there: 4.39 dB).
  - before 0.169 / 0.85 / 1.5 dB; after 0.200 / 1.01 / 2.0 dB;
  - simulated wrap: level -6.2 / -5.5 dB, spectral change 4.51 dB (rank 5 of 24, median inside 3.51).
  - Heard as a section change, not a seam. Instrumental throughout.

**Also measured, not recommended:**

- **Start 64, 24 beats** (40.94-56.26 s) starts on drop 1's first hit, and its wrap is smooth (3.79 dB, rank 18 of 24). But the hit only lands as a drop on the first play: on every later wrap it arrives from more drop, so it reads as an ordinary bar line.
- **Start 68, 24 beats** wraps as smoothly as I-1 (2.58 dB, rank 24 of 24) if you want drop 1 earlier.

---

## The Difference (Flume, Toro y Moi)

`music/The Difference - Flume, Toro y Moi.mp3`, grid `beats/the-difference-flume.json`

- **Tempo:** 79.994 bpm. A beat is 0.750 s, a bar 3.000 s. 186 beats over 139.7 s.
- **Rhythm:** straight 16ths.
- **Harmony:** the chorus repeats an 8-beat figure: F sharp for 3 beats, C sharp for 3, G sharp for 2. So 16-beat (12.0 s) loops from a bar on F sharp wrap in key.
- **Where the pulse is reliable:** tight from beat 24 to the end (strong onsets within 3 ms). Loose only in the intro, beats 0-23, where onsets sit about 40 ms late.
- **Voices:** this song is sung nearly all the way through. Only the intro and the closing groove are free of a low sung line.

| bars | beats | seconds | what happens | voice | pulse |
|---|---|---|---|---|---|
| 1-2 | 0-7 | 0.4-6.4 | intro: quiet synth chords (-24 dB) | none | loose |
| 3-6 | 8-23 | 6.4-18.4 | intro: plucked chords, no full beat | none | loose |
| 7-14 | 24-55 | 18.4-42.4 | verse 1: beat in | sung | tight |
| 15-18 | 56-71 | 42.4-54.4 | **chorus 1** (+4 dB on 56, fill on 54-55) | sung | tight |
| 19-26 | 72-103 | 54.4-78.4 | verse 2 (back down to about -14 dB on 72) | sung | tight |
| 27-30 | 104-119 | 78.4-90.4 | **chorus 2** (rises from 102) | sung, with vibrato | tight |
| 31-34 | 120-135 | 90.4-102.4 | bridge, quieter; fill on 134-135 | sung | tight |
| 35-38 | 136-151 | 102.4-114.4 | **chorus 3** | sung | tight |
| 39-46 | 152-183 | 114.4-138.4 | closing groove at full level | no low sung line; a high gliding line in bars 42-44 may be a pitched vocal chop | tight |
| 47 | 184-185 | 138.4-139.7 | last hit, end | none | none |

### Passages

**D-1. Closing groove (best wrap, least voice)**

- **Where:** start 160, 16 beats, song 120.38-132.38 s, bars 41-44. 360 frames = 12.00 s.
- **What happens:** full-level groove, the 8-beat figure twice (F sharp on reel 1-3 and 9-11, C sharp 4-6 and 12-14, G sharp 7-8 and 15-16). No lift.
  - A high gliding line runs through reel 5-16. It may be a chopped vocal; no low sung line is seen.
- **At the wrap:**
  - before 0.034 / 0.52 / 0.3 dB; after 0.015 / 0.36 / 0.1 dB (the best in the song);
  - simulated wrap: level -3.4 / -3.7 dB, spectral change 4.28 dB (median inside 3.06, rank 6 of 16). Smaller than the song's own change at beat 160 (4.57).

**D-2. Closing groove from its first bar**

- **Where:** start 152, 16 beats, song 114.38-126.38 s, bars 39-42. 12.00 s.
- **What happens:** as D-1, starting where the closing section starts. The end of chorus 3's last sung line may reach into reel 1-4.
- **At the wrap:**
  - before 0.072 / 0.69 / 0.4 dB; after 0.011 / 0.38 / 0.1 dB;
  - simulated wrap: level -2.7 / -3.5 dB, spectral change 4.05 dB (rank 7 of 16; the song's own change at beat 152 is 4.13).

**D-3. Lift into a chorus inside (sung)**

- **Where:** start 128, 16 beats, song 96.37-108.38 s, bars 33-36. 12.00 s.
- **What happens:**
  - reel 1-6: the quieter bridge (-11 to -14 dB);
  - reel 7-8: the fill;
  - **chorus 3 lands on reel 9** (song beat 136, 6.0 s into the loop), about +4 dB, and runs to reel 16.
  - Sung throughout.
- **At the wrap:** loud to quiet: level -3.6 dB to -9.1 dB, spectral change 5.51 dB, larger than any beat inside (max 5.41).
  - That is close to the song's own drop-out into the bridge at beat 120 (5.03 dB). So it plays as a section change.
  - The picture should treat reel 1 as a reset.

**Not recommended:** the intro (start 8, 16 beats, 6.37-18.37 s) has no voice, but its pulse is loose and its wrap is poor: 7.06 dB, worse than every beat inside, with level falling from -8.3 to -10.7 dB.

---

## Smoke and Retribution (Flume, Vince Staples, KUCKA)

`music/Smoke and Retribution - Flume, Vince Staples, KUCKA.mp3`, grid `beats/smoke-and-retribution-flume.json`

- **Tempo:** 60.500 bpm. A beat is 0.992 s, a bar 3.967 s. 244 beats over 241.2 s.
  - Kick on beat 1, snare on 2 and 4.
  - Half-beats (121 bpm) are where the rap and hats move.
  - The hats run in swung, triplet-leaning 16ths of this beat. That swing is consistent and intended, not a timing fault.
- **Where the pulse is reliable:**
  - Tight in the verses, the chorus and the outro: strong onsets within 5 ms.
  - **Unreliable in the sung middle section, beats 48-95** (47.6-95.3 s). The strongest onsets scatter from 55 ms early to 35 ms late, and the drums are sparse. Don't cut on the grid there.
  - Loose in the stop-start intro and its return (beats 0-15 and 160-175), where the stabs sit about 19 ms late.
- **Rhythm of the level:** most sections repeat an 8-beat accent pattern: loud on beats 1-3, quieter on 4-8.

| bars | beats | seconds | what happens | voice | pulse |
|---|---|---|---|---|---|
| 1-4 | 0-15 | 0.0-15.9 | intro: stop-start stabs of chopped choir, silences between them, no drums | chopped vocal stabs, no words | loose |
| 5-12 | 16-47 | 15.9-47.6 | **verse 1: drums in on 16** (+20 dB) | rap | tight |
| 13-24 | 48-95 | 47.6-95.3 | sung section: held chords, sparse drums; bars 21-24 quieter (-19 dB) | sung | **unreliable** |
| 25-32 | 96-127 | 95.3-127.0 | verse 2 | rap | tight |
| 33-40 | 128-159 | 127.0-158.7 | **chorus**: steady bass and beat, the clearest pulse in the song | sung line on top | tight |
| 41-44 | 160-175 | 158.7-174.6 | break: the intro's stabs again, no drums | stabs | loose |
| 45-52 | 176-207 | 174.6-206.3 | **verse 3: drop back in on 176** (+21 dB); bar 52 (204-207) a held transition | rap | tight |
| 53-60 | 208-239 | 206.3-238.1 | **outro**: stabs and drums | none | tight |
| 61 | 240-243 | 238.1-241.2 | end | none | none |

### Passages

**S-1. Outro groove (the best wrap of all three songs)**

- **Where:** start 216, 16 beats, song 214.26-230.13 s, bars 55-58. 476 frames = 15.87 s.
- **What happens:** instrumental stabs over the full beat. No lift.
  - Each bar ends in a short gap before its downbeat. The -16.7 dB measured in the last 100 ms before the wrap is that gap, which is the song's own.
- **At the wrap:**
  - before 0.003 / 0.32 / 0.1 dB; after 0.002 / 0.33 / 0.1 dB;
  - simulated wrap: level -7.2 / -5.6 dB, spectral change 7.70 dB (median inside 5.10, max 13.79, rank 4 of 16). Smaller than the song's own change at beat 216 (10.58).
- **Variant:** start 208, 16 beats (206.32-222.19 s) begins on the outro's first bar.
  - before 0.033 / 0.67 / 0.9 dB; after 0.008 / 0.42 / 0.2 dB;
  - wrap 6.18 dB, rank 8 of 16.

**S-2. The stabs arrive inside**

- **Where:** start 204, 12 beats, song 202.36-214.26 s, bars 52-54. 357 frames = 11.90 s.
- **What happens:**
  - reel 1-4: the held transition bar. Verse 3's last words may spill into it; it was not seen clearly either way.
  - **The outro's stabs come in on reel 5** (song beat 208, 4.0 s into the loop).
  - reel 5-12: the outro groove.
  - The level change at reel 5 is small: it is a change of texture, not a jump in loudness.
- **At the wrap:**
  - before 0.089 / 0.90 / 1.5 dB; after 0.089 / 0.83 / 1.4 dB;
  - simulated wrap: level -7.3 / -5.6 dB, spectral change 7.92 dB (rank 3 of 12, max inside 12.90). Smaller than the song's own change at beat 216 (10.58).

**S-3. The big drop inside (rap in the second half)**

- **Where:** start 168, 16 beats, song 166.66-182.52 s, bars 43-46. 15.87 s.
- **What happens:**
  - reel 1-8: the break's stop-start stabs, no drums, level swinging between about -24 and -53 dB;
  - **the drop on reel 9** (song beat 176, 7.93 s into the loop): +21 dB, the largest change inside any of these passages (22.8 dB spectral);
  - reel 9-16: the drums and Vince Staples' verse 3.
- **At the wrap:** loud to quiet: level -10.6 dB to -19.1 dB, spectral change 12.17 dB (rank 3 of 16).
  - That is the same kind of move the song makes itself at beat 160, chorus into break (10.21 dB). It plays as a section change.
  - The picture should rest on reel 1-8 and hit on reel 9.

**Also measured:** the chorus (start 136, 16 beats, 134.92-150.79 s, bars 35-38).

- It has the steadiest pulse in the song, but is sung throughout.
- before 0.063 / 0.84 / 1.0 dB; after 0.018 / 0.54 / 1.2 dB;
- wrap 7.97 dB, rank 4 of 16; the song's own change at 136 is 5.84 and at 152 is 7.58.

---

## What was not checked

- **No listening.** Nothing here was heard. Tempo, grids and timing come from onset envelopes. Sections come from level, novelty and chroma.
- **Voices were not separated with a trained model.** None is installed, and downloading one was out of scope.
  - Voices were judged by eye on spectrograms of each song's harmonic part, 80-5000 Hz, with bar lines. A wobbly, gliding stack with vibrato reads as a voice; flat stepped lines read as synth.
  - That was checked against a pitch tracker and a repeating/non-repeating split. Both are weak for this music: Flume's lead synths glide and get pitch-tracked too.
  - "Rap" is inferred from fast formant movement in sections built on the verse beat. Who sings or raps where was not identified.
  - Chopped vocal samples (Insane's drops, The Difference's closing groove, Smoke's stabs) cannot be told from synths this way.
- **The wraps are measured on a simulated loop**, built like moving.py's `loop_sound`, not on a rendered reel. Render one and check its `-x3.mp4` before calling it final.
- **The bar numbering assumes 4-beat bars from beat 0 of each grid.** Section boundaries fall on multiples of 4 (and 8 or 16) in all three songs, which supports it, but no score was available to confirm it.
