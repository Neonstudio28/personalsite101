# Balcony ambient audio sources

Every recording below is released under Creative Commons 0 (CC0 1.0 public domain
dedication); the license was read on each source page. Attribution is not
required, but it is given here. Files in `balcony_output/audio/` are cut, looped
and level-matched from these sources by `work/build_audio.py`. The Freesound
sources were taken from their public MP3 previews, so the shipped files are
lossy re-encodes.

| Shipped file | Used for | Source (author) |
| --- | --- | --- |
| `bed_tokyo_night.mp3` | Quiet city bed: distant traffic, night wind | [TokyoStreetAtNight_120.wav](https://freesound.org/s/42195) (markystar), recorded from a sixth-floor apartment in Shinagawa, Tokyo |
| `insects_kashiwa.mp3` | The crickets and insects of a Japanese evening, placed around the balcony | [Japan_Kashiwa_Insects_Far_and_Upclose.wav](https://freesound.org/people/RutgerMuller/sounds/365257/) (RutgerMuller), Kashiwa, Chiba |
| `train_rumble.wav` | Commuter train passing | [20140813passing_trains.mp3](https://freesound.org/people/Tasshi/sounds/244650/) (Tasshi), Keio Line, Tokyo |
| `crossing_bell.wav` | Level-crossing warning bell (fumikiri) | [Japanese Railroad Crossing – Gate Closing, Train Passing and Opening](https://freesound.org/people/KoimeMatsuchiya/sounds/872621/) (KoimeMatsuchiya) |
| `plane_engine.wav` | Distant aircraft | [PlaneFlyoverDistant.wav](https://freesound.org/people/kingsrow/sounds/348595/) (kingsrow) |
| `cat_purr.wav` | The cat's purr | [Cat Purr & Meow](https://opengameart.org/content/cat-purr-meow) (Kerzoven), `cat_purrsleepy_loop.wav` |
| `cup_1.mp3`, `cup_2.mp3`, `cup_3.mp3` | Ceramic cup and spoon | coffeeCupAndSpoon [02](https://freesound.org/people/kikuchiyo/sounds/214849/), [01](https://freesound.org/people/kikuchiyo/sounds/214850/), [03](https://freesound.org/people/kikuchiyo/sounds/214848/) (kikuchiyo) |
| `breeze.mp3` | Light wind bed | [forest_ambience_steady_breeze_…_loop_m10.wav](https://freesound.org/people/johanwestling/sounds/460178/) (johanwestling) |

### Supplied by the site owner (Pixabay downloads)

These four were downloaded from Pixabay by the site owner and are used under the
Pixabay Content License (free to use, attribution not required); the Pixabay item
number is the last part of each original file name.

| Shipped file | Used for | Original file |
| --- | --- | --- |
| `cicada_japan.wav` | Cicadas in the canopies of the three street trees nearest the balcony | `freesound_community-japanese-cicada-103659.mp3` (first 5.2 s; a handling thump follows) |
| `traffic_street.mp3` | Steady traffic on the road directly below (two lanes) | `freesound_community-tokyo-street-28122.mp3` |
| `traffic_rush.mp3` | Evening-rush traffic waves at the busy junction further along the road | `freesound_community-003093_busy_tokyo_street_evening_rush_3waves_120wav-52529.mp3` (100-232 s: one full traffic-light cycle, lull to surge to lull) |
| `wind_chimes_bells.mp3` | Wind chimes under the pergola, riding the gusts | `tanweraman-wind-chimes-bells-325260.mp3` |
| `school-rooftop.mp3` | Quiet rooftop ambience layered under the balcony sound bed | `school-rooftop.mp3`, supplied directly by the site owner |

The Macintosh startup chime that plays when the laptop is opened is unrelated to
this set and is unchanged.

## How the sound works

`balcony_output/world_audio.js` is a Web Audio engine. Sounds are placed at the
objects they belong to and driven by what those objects do:

- Trains: each of the three trains rumbles from the point of its own body nearest
  the listener. Level and brightness follow distance (so it starts faint and
  dull, swells as it comes in and fades as it leaves), pitch follows its speed,
  and a paused train falls silent.
- Train horn (警笛): synthesised live (a two-tone air horn), not recorded. One pass in
  five, counted across all three trains, blows it as the nose closes in. It sounds
  from the leading cab and its pitch follows a true Doppler shift.
- Crossing bells: ring from the two gate pivots only while the gate arms are down.
- Aircraft: follow each live airliner mesh, with a Doppler shift.
- Wind and leaf rustle are synthesised (filtered noise), not recorded, and follow the gust signal.
- Cat purr, coffee-cup clinks, wind chimes, leaf rustle: anchored to the cat, the
  table, the pergola and the plants. Chimes and rustle share one gust signal, so
  they rise and fall together.
- Crickets: three positioned voices around and below the balcony.
- Traffic: two lanes of street traffic on the road below, and the evening-rush
  junction further along it with its own lull-and-surge traffic-light cycles.
- Cicadas: one voice per street-tree canopy (the three nearest), each with its own
  song cycle and pitch.
- Wind chimes: a continuous chime recording whose level and brightness follow the gusts.
- Only the quiet night, breeze and rooftop beds are listener-wide.

The page opens on an enter screen (入場 · TAP TO ENTER). Browsers only allow audio to
start inside a click, tap or key press, so that tap starts the departure board's hum and
unlocks the scene audio directly in its handler; the downloads carry on underneath. The
scene stays muted (but running) while the board is up, and when every asset has arrived
the board departs by itself and the scene sounds fade in. On iPhone and iPad the same tap
moves the page into the playback audio session (`navigator.audioSession` on iOS 16.4+, a
silent looping `<audio>` element on older iOS), so the scene is heard even with the
ring/silent switch on; see `balcony_output/ios_audio.js`. The **Sound** button turns
it off (the choice is remembered). `?sound=off` starts muted. `?debug=1` exposes
`worldAudio` in `balconySceneStatus()`.
