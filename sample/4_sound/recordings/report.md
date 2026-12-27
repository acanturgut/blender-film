# Carrier sound effects

Output measurements use the delivered 48 kHz, 24-bit PCM files. Frames count samples per channel. Peak is absolute sample amplitude. RMS is full-file dBFS across all channels. Loudest gives the centre of the loudest sliding 50 ms window, followed by the time of the highest sample.

Octave values are dB relative to total power, ordered from 31.5 Hz through 16 kHz (31.5, 63, 125, 250, 500, 1k, 2k, 4k, 8k, 16k). The seam columns show the larger change across the wrap and the wrap after a half-length rotation. Each value is followed by the 95th percentile of changes elsewhere. The join uses a level-matched 1.5 s equal-power crossfade. The tests compare adjacent 200 ms windows every 50 ms. Colour is the Hellinger distance between normalised band powers, from 0 to 1. Width compares the ratio of side RMS to total RMS in the two windows. Step is the largest absolute single-sample jump across channels. Source names omit `_01.wav`.

Source % estimates the recording-dependent share in the 150 Hz–6 kHz band. The same seeded mix runs twice, once with all recordings replaced by zeros. The estimate divides the power of the difference by that power plus the muted mix power. It includes processing driven by the recordings, ignores cross terms and is measured before final gain and loop editing. It cannot tell whether a recording depicts the intended object.

| Effect | Seconds | Frames | Ch | Peak | RMS | Crest dB | Loudest / peak s | Octaves dB | Level Δ dB / p95 | Colour Δ / p95 | Width Δ / p95 | Step / p95 | Source % | Recordings |
|---|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---|
| `afterburner_light` | 3.000 | 144000 | 1 | 0.8600 | -17.06 | 15.75 | 0.2856 / 0.4262 | -11 -7 -9 -7 -8 -11 -12 -12 -15 -24 | — | — | — | — | 88.7 | jet_lincoln, jet_nimitz |
| `afterburner_loop` | 10.000 | 480000 | 1 | 0.8600 | -16.92 | 15.61 | 2.1443 / 4.3283 | -14 -12 -9 -6 -7 -10 -11 -11 -15 -23 | 0.205 / 0.886 | 0.070 / 0.158 | — | 0.018 / 0.071 | 91.4 | jet_lincoln, jet_nimitz |
| `arresting_trap` | 6.000 | 288000 | 1 | 0.8600 | -18.07 | 16.76 | 0.2347 / 0.2328 | -12 -11 -10 -7 -8 -9 -9 -9 -12 -25 | — | — | — | — | 86.7 | deck_stennis, ship_telegraph, metal_impact, jet_nimitz, steam_release |
| `boots_nonskid_1` | 0.500 | 24000 | 1 | 0.8600 | -18.34 | 17.03 | 0.0656 / 0.0500 | -18 -3 -8 -16 -14 -13 -10 -12 -16 -29 | — | — | — | — | 99.2 | water_fjord, metal_impact, jet_nimitz, water_rocks |
| `boots_nonskid_2` | 0.500 | 24000 | 1 | 0.8600 | -19.91 | 18.60 | 0.0555 / 0.0323 | -16 -6 -4 -12 -12 -11 -13 -13 -17 -33 | — | — | — | — | 99.0 | water_fjord, metal_impact, jet_nimitz, water_rocks |
| `boots_nonskid_3` | 0.500 | 24000 | 1 | 0.8600 | -21.02 | 19.71 | 0.1054 / 0.0990 | -19 -6 -6 -12 -11 -10 -9 -12 -14 -28 | — | — | — | — | 99.4 | water_fjord, metal_impact, jet_nimitz, water_rocks |
| `boots_nonskid_4` | 0.500 | 24000 | 1 | 0.8600 | -18.59 | 17.28 | 0.1064 / 0.0527 | -19 -4 -4 -14 -14 -14 -13 -15 -19 -34 | — | — | — | — | 99.0 | water_fjord, metal_impact, jet_nimitz, water_rocks |
| `bow_wave_loop` | 20.000 | 960000 | 2 | 0.8600 | -19.31 | 18.00 | 1.6523 / 8.8177 | -10 -5 -9 -10 -10 -10 -11 -13 -18 -30 | 0.822 / 2.191 | 0.099 / 0.193 | 0.010 / 0.102 | 0.018 / 0.056 | 99.7 | water_fjord, water_rocks, water_waves |
| `catapult_launch` | 6.000 | 288000 | 1 | 0.8600 | -17.80 | 16.49 | 3.0661 / 3.0584 | -13 -10 -10 -6 -8 -10 -10 -11 -12 -17 | — | — | — | — | 93.1 | deck_stennis, jet_f16, ship_telegraph, jet_lincoln, metal_impact, jet_nimitz, steam_release |
| `catapult_steam_loop` | 10.000 | 480000 | 1 | 0.8600 | -16.13 | 14.82 | 6.9484 / 0.1736 | -94 -61 -29 -16 -14 -10 -5 -8 -6 -11 | 0.087 / 1.039 | 0.058 / 0.112 | — | 0.066 / 0.231 | 100.0 | steam_release |
| `chain_clank_1` | 1.500 | 72000 | 1 | 0.8600 | -19.85 | 18.54 | 0.1666 / 0.1427 | -22 -9 -11 -17 -11 -11 -7 -6 -9 -34 | — | — | — | — | 76.5 | ship_telegraph, metal_impact |
| `chain_clank_2` | 1.500 | 72000 | 1 | 0.8600 | -21.60 | 20.29 | 0.0657 / 0.0478 | -17 -10 -10 -14 -12 -10 -9 -6 -6 -25 | — | — | — | — | 70.4 | ship_telegraph, metal_impact |
| `chain_clank_3` | 1.500 | 72000 | 1 | 0.8600 | -19.52 | 18.21 | 0.1261 / 0.1067 | -19 -11 -10 -14 -11 -12 -6 -5 -14 -43 | — | — | — | — | 82.5 | ship_telegraph, metal_impact |
| `ciws_burst` | 3.000 | 144000 | 1 | 0.8600 | -19.54 | 18.23 | 1.0839 / 0.2599 | -29 -19 -14 -9 -7 -8 -8 -7 -10 -20 | — | — | — | — | 70.2 | deck_stennis, ship_telegraph, metal_impact, jet_nimitz |
| `cloud_punch` | 4.000 | 192000 | 2 | 0.8600 | -17.05 | 15.74 | 2.2111 / 2.2231 | -12 -9 -9 -6 -8 -10 -11 -12 -16 -24 | — | — | — | — | 90.4 | wind_howl, jet_nimitz |
| `deck_ambience_loop` | 30.000 | 1440000 | 2 | 0.8600 | -16.23 | 14.92 | 29.4249 / 28.1387 | -15 -9 -9 -9 -9 -7 -8 -12 -16 -38 | 0.103 / 1.043 | 0.070 / 0.170 | 0.017 / 0.063 | 0.026 / 0.087 | 99.9 | wind_howl, deck_stennis, ship_telegraph, jet_lincoln, metal_impact, jet_nimitz, steam_release |
| `elevator_move` | 10.000 | 480000 | 1 | 0.8600 | -19.96 | 18.65 | 8.5983 / 8.5791 | -13 -6 -6 -12 -11 -10 -9 -10 -30 -61 | — | — | — | — | 97.4 | deck_stennis, heli_blackhawk, ship_telegraph, metal_impact, steam_release |
| `flag_flap_loop` | 10.000 | 480000 | 1 | 0.8600 | -17.89 | 16.58 | 3.2916 / 3.4272 | -34 -18 -11 -7 -7 -6 -8 -14 -31 -70 | 1.713 / 6.327 | 0.085 / 0.254 | — | 0.005 / 0.036 | 100.0 | wind_howl, jet_nimitz |
| `flight_deck_klaxon` | 4.000 | 192000 | 1 | 0.8600 | -13.94 | 12.63 | 1.2625 / 2.2118 | -96 -78 -31 -2 -13 -11 -13 -10 -13 -41 | — | — | — | — | 75.5 | ship_horn, ship_alarm |
| `formation_flyover` | 12.000 | 576000 | 2 | 0.8600 | -19.79 | 18.48 | 7.2159 / 7.1324 | -14 -12 -8 -6 -7 -9 -10 -13 -19 -33 | — | — | — | — | 93.7 | thunder, deck_stennis, jet_f16, jet_lincoln, jet_nimitz |
| `helicopter_loop` | 12.000 | 576000 | 1 | 0.8600 | -13.74 | 12.43 | 7.0970 / 5.9224 | -10 -8 -8 -5 -9 -11 -13 -16 -26 -49 | 0.160 / 1.082 | 0.098 / 0.198 | — | 0.019 / 0.043 | 100.0 | deck_stennis, heli_blackhawk |
| `hull_hum_loop` | 20.000 | 960000 | 1 | 0.8600 | -13.40 | 12.09 | 9.6608 / 9.6508 | -6 -5 -5 -12 -14 -18 -28 -62 -89 -138 | 0.406 / 1.865 | 0.067 / 0.206 | — | 0.003 / 0.011 | 99.7 | heli_blackhawk, jet_lincoln |
| `jbd_raise` | 5.000 | 240000 | 1 | 0.8600 | -18.95 | 17.64 | 4.1529 / 4.1568 | -9 -7 -7 -8 -12 -11 -10 -10 -29 -58 | — | — | — | — | 78.6 | deck_stennis, heli_blackhawk, ship_telegraph, metal_impact, steam_release |
| `jet_flyby_low` | 8.000 | 384000 | 2 | 0.8600 | -22.83 | 21.52 | 3.7421 / 3.7637 | -15 -12 -6 -6 -7 -9 -10 -13 -20 -34 | — | — | — | — | 94.1 | thunder, deck_stennis, jet_f16, jet_lincoln, jet_nimitz |
| `jet_idle_loop` | 15.000 | 720000 | 1 | 0.8600 | -17.78 | 16.47 | 0.2084 / 0.9069 | -15 -12 -9 -9 -9 -7 -7 -10 -15 -33 | 0.102 / 1.220 | 0.082 / 0.165 | — | 0.007 / 0.076 | 100.0 | deck_stennis, jet_lincoln, jet_nimitz |
| `jet_spool_up` | 6.000 | 288000 | 1 | 0.8600 | -17.42 | 16.11 | 5.7720 / 5.8303 | -16 -13 -10 -5 -8 -10 -9 -10 -13 -23 | — | — | — | — | 93.3 | deck_stennis, jet_lincoln, jet_nimitz |
| `ocean_ambience_loop` | 30.000 | 1440000 | 2 | 0.8600 | -19.46 | 18.15 | 17.6836 / 17.5217 | -14 -7 -9 -8 -8 -8 -10 -12 -18 -31 | 0.224 / 1.425 | 0.078 / 0.176 | 0.022 / 0.064 | 0.011 / 0.051 | 100.0 | water_fjord, water_rocks, water_waves |
| `reveal_boom` | 6.000 | 288000 | 2 | 0.8600 | -23.43 | 22.12 | 0.0281 / 0.0104 | -4 -8 -6 -9 -14 -17 -18 -20 -31 -71 | — | — | — | — | 92.2 | thunder, ship_telegraph, metal_impact, jet_nimitz |
| `ship_horn` | 9.000 | 432000 | 1 | 0.8600 | -14.84 | 13.53 | 0.6769 / 3.2597 | -72 -4 -10 -7 -7 -16 -20 -22 -33 -87 | — | — | — | — | 99.7 | ship_horn, steam_release |
| `tow_tractor_loop` | 10.000 | 480000 | 1 | 0.8600 | -16.98 | 15.67 | 3.7311 / 2.6259 | -16 -6 -7 -7 -7 -11 -15 -17 -37 -97 | 0.569 / 1.922 | 0.101 / 0.221 | — | 0.008 / 0.024 | 100.0 | deck_stennis, heli_blackhawk |
| `turboprop_idle_loop` | 12.000 | 576000 | 1 | 0.8600 | -13.77 | 12.46 | 5.7842 / 4.8556 | -16 -11 -8 -6 -7 -10 -10 -14 -25 -49 | 0.379 / 1.042 | 0.043 / 0.194 | — | 0.015 / 0.058 | 100.0 | deck_stennis, heli_blackhawk |
| `wake_churn_loop` | 20.000 | 960000 | 2 | 0.8600 | -19.70 | 18.39 | 14.5695 / 14.3044 | -10 -6 -10 -9 -9 -9 -11 -12 -18 -30 | 0.358 / 1.357 | 0.058 / 0.175 | 0.025 / 0.079 | 0.021 / 0.049 | 99.8 | water_fjord, water_rocks, water_waves |
| `wind_altitude_loop` | 20.000 | 960000 | 2 | 0.8600 | -17.24 | 15.93 | 7.8878 / 7.7416 | -12 -9 -13 -7 -7 -8 -8 -13 -30 -74 | 0.459 / 1.690 | 0.047 / 0.141 | 0.021 / 0.054 | 0.017 / 0.052 | 99.9 | wind_howl, steam_release |

## Checks and limits

The horn uses a fixed 75.1 Hz oscillator. A phase fit from 1 to 4 s gives 75.1000 Hz. The measured second rotor harmonic implies 17.001 blade passes per second. The phase correction targets 204 blade passes in 12 s. Afterburner loop skewness is +0.448. The low flyby moves from -5.6 dB to +6.3 dB right relative to left (3.1–3.6 s and 4.0–4.5 s). The largest channel mean is 5.1e-10 full scale. Every one-shot starts and ends at zero.

The model puts the nearest fighter overhead at 3.70 s and the formation leader at 7.19 s. Exhaust radiation, the other aircraft and sea reflections can move the energy peak away from closest approach. The two klaxon blasts occupy 0.08–1.48 and 1.83–3.35 s. The supplied reference measured as continuous across that interval. The CIWS pressure train starts at 0.22 s, after a quieter mechanical lead-in.

**Nobody has listened to these files.** Waveforms, spectrograms and numerical tests cannot rule out every camera artefact, voice, bird or noticeable loop, or establish the mix balance against the film. The effects share the requested peak range but differ in perceived loudness.

Nimitz has baked-in saturation. The horn source overloads, so both horns use tracked overtones from the recording. The long blast has a new fundamental. The turbine, steam, water and Black Hawk beds come from recordings. Low-frequency weight, exhaust pressure fronts and echoes are designed. The tractor, turboprop, hydraulics, boots, flag, cable and CIWS are approximations assembled from other recordings and synthesis. The bow and wake use open-water layers and filtered near-shore recordings. No isolated carrier wake or four-propeller recording was supplied.

## Source selections

Seconds refer to the supplied recordings. These are selection notes, including candidate material and exclusions. The table lists the takes in each render. The build script contains the exact offsets and playback curves.

- **Aircraft.** Nimitz 1–26 s supplies exhaust. Lincoln 1.7–11.8 s supplies engine body and 15.8–20.8 s covers the launch. The F-16 takeoffs near 6, 16 and 24 s add real moving exhaust. Stennis 11.1–20.3 and 26.3–37.2 s supply turbines. Washington was excluded for overload and abrupt changes. The main Black Hawk bed starts at 16.25 s and stays clear of the dropout near 39 s.
- **Air and sea.** Wind 46–109 s provides gusts with narrow whistles reduced. Steam uses separate sections between 3 and 51 s. Waves 11–62 and 165–236 s supply independent sides. Fjord 3–85 s provides foam. Rocks 26–77 s is mostly low-passed for water weight.
- **Transients and signals.** The drop near 0.07, 0.39 and 0.74 s provides thuds. Telegraph strikes around 1.17, 2.95, 12.8, 17.6 and 20.36 s provide steel. Alarm 1.1–2.2 and 4.88–6 s supplies the warning attacks. Horn 20.25–25.05 s supplies the long blast. Thunder from 1.03–13.4 s supplies rolling returns.

## Rebuild

Turn the recordings into .wav files (48 kHz, stereo, 16 bit) in one folder, then run `python build_fx.py FOLDER` with NumPy installed. Keep the supplied `sfx_packs.json` next to the recording directory to refresh the credits. The render runs serially with a fixed seed per filename.
