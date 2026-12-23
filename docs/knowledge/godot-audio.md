# GW-09 · Lantern Ford audio

[Issue #224](https://github.com/phongtrieungo/project-crystal-1/issues/224) · [Audio skill](../../.agents/skills/godot-audio/SKILL.md) · [Workflow contract](../../specs/godot-workflow/README.md) · [Chapter field](chapter-01-field.md)

Baseline `6a0226bf1af781043de4cd0e47bff7f3257449f5`. The PR linked from #224 records the tested revision, environment, listening result and external GW-09 report. The bell and caption are synthetic examples with no story or gameplay effect.

## Reproduce

Use a clean Apple Silicon checkout, Python 3, Apple command line tools and the official Godot 4.6.1.stable.official.14d19694e executable in GODOT. Set REPORT to the PR decision JSON.

```sh
git rev-parse HEAD
"$GODOT" --version
work=$(mktemp -d /private/tmp/gw09.XXXXXXXX) || exit 1
python3 -B tests/godot-workflow/verify_audio.py --godot "$GODOT" --listen "$work/mixes"
python3 -B specs/godot-workflow/check.py --case GW-09 "$REPORT"
```

Expect both commands to exit 0. The [runner](../../tests/godot-workflow/verify_audio.py) synthesizes three mono WAVs from sine waves in an isolated ZIP. The [consumer](../../tests/godot-workflow/audio.gd) mounts it in the staged Chapter field with the real C bridge. No source WAVs are available beside the pack. The report checker validates decisions only.

- Omit the bell from the ZIP, double the second return effect and hide the muted caption in separate runs. Expect exit 1 for each fault. Restore the complete pack, one trigger per return and a visible label independent of audio.
- Walk WWNNWWWWWNN from Lantern Ford. Enter Keeper’s Hall, face south and interact to return. Face north and repeat the trip. Expect four transitions, two bell attacks and “Bell · Return to the beacon” on each return. Compare all 18 status, event and serialized state tuples with the three buses muted, separately in Classic and Enhanced. Expect zero muted peak.
- Listen to ford-1.wav and ford-2.wav outside Git. The low ambience should continue under a half-second repeating chord. Listen for two clear high strikes, the music dipping in the Hall and rising in the village, and a smooth final fade. Reject masking, clipping, extra strikes, clicks or gaps at loop points. Delete local captures after review.

The headless Master tap samples the left channel of centered sources. Label visibility in the scene tree cannot establish readability. The missing-pack test stops at preflight. Visual fallback during a load failure, pause and rapid transitions, physical speakers, release exports and production mixing still need separate checks. This workflow change creates no new Mac playtest milestone.
