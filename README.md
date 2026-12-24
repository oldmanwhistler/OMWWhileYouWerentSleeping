# While You Weren't Sleeping

Reduce the duration of comas and other long negative statuses from 0% to 100%. Adds settings for several other mods.

## What You Get

- Mod setting page that lets you reduce the durations of different statuses and comas from 0% to 100% per status.

### Using

- Everything defaults to 100% of the duration with no reduction, and you have to go into mod settings and choose what you want to reduce the duration of.
- Because it's all XML patching, you need to restart the game after settings.
- The duration change will only apply to new statuses, it won't change any existing statuses on pawns (you can use Dev mode for that).

![settings](https://raw.githubusercontent.com/oldmanwhistler/OMWWhileYouWerentSleeping/refs/heads/main/Docs/images/settings1.png)

## Inspiration

I gave up on gene ripping after my first two biotech runs because it is so tedious with all the extended naps everyone is taking. But when there's snow on the ground and hot chocolate in hand, a man's thoughts turn to all the genetic war crimes he's been ignoring.

### 'Tis the Season

"While You Were Sleeping" is technically a Christmas movie so that makes this indirectly a Christmas mod.

Merry Christmas, Happy Holidays and I hope you find some archite capsules under the tree.

## Supported Mods / Hediffs

- RimWorld
  - Psychic Coma
- Anomaly DLC
  - Dark Psychic Shock Coma
  - Resurrection Coma
  - Not supported: Brainwipe Coma, Cube Coma, Void Shock Coma (they do durations differently)
- Biotech DLC
  - Deathless Regeneration Coma
  - Xenogermination Coma
  - Xenogerm Loss Shock (gene loss shock)
  - Xenogerm Replicating (genes regrowing)
  - Scanning Sickness
- Alpha Genes
  - Endoimplantation Coma
  - Gene Removal Coma
  - Xenogermination Coma
- Outland Genetics
  - Endogermination Coma
  - Endogene Loss Shock
  - Endogenes Regrowing
- VRE - Lycanthrope
  - Endogene Loss Shock
  - Endogermination Coma

## Recommended Mods

After I do another genetic war crimes playthrough I'll put some stuff here.

## Technical Details

- XML only, no C# code.
- Safe to add to save. Safe to remove from a save at any time (existing statuses will stay the same, but new statuses will have the default durations). 
- The settings menu and patches were generated from a python script reading hediffs, so no chance for typos.
- [Notes on compatibility with other mods that do similar things](https://github.com/oldmanwhistler/OMWWhileYouWerentSleeping/blob/main/Docs/Compatibility.md)

## Language Support

- English-only. I don't know how to do translations with XML Extensions framework.

## Links

- [Changelog](https://github.com/oldmanwhistler/OMWWhileYouWerentSleeping/blob/main/Docs/CHANGELOG.md)
- [Steam](FIXME)
- [GitHub](https://github.com/oldmanwhistler/OMWWhileYouWerentSleeping)
- [AI Disclosure](https://github.com/oldmanwhistler/OMWWhileYouWerentSleeping/blob/main/Docs/AI.md)
- [MIT License](https://github.com/oldmanwhistler/OMWWhileYouWerentSleeping/blob/main/LICENSE)

![Splash](https://raw.githubusercontent.com/oldmanwhistler/OMWWhileYouWerentSleeping/refs/heads/main/Docs/images/splash-big.png)

keywords: coma duration
