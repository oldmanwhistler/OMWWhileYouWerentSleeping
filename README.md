# While You Weren't Sleeping

Reduce or increase the duration of comas and other long negative statuses from 0% to 1000%. Supports comas from Anomaly, Biotech, Alpha Genes, Outland Genetics and VRE Lycanthrope.

Individual settings per status so the player as full control for scaling game balance and deciding what is an annoyance to remove.

## What You Get

- Mod setting page that lets you set the durations of different comas and statuses from 0% to 1000% per status.

### Using

- Everything defaults to 100% of the duration with no reduction, and you have to go into mod settings and choose what you want to reduce the duration of.
- You need to restart the game after changing the settings because it's done through XML patching.
- The duration change will only apply to new statuses, it won't change any existing statuses on pawns.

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
  - Not supported: Brainwipe Coma, Cube Coma, Void Shock Coma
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
- Resplice - Core
  - Infusion Coma

## Recommended Mods

- [Inject Genes](https://steamcommunity.com/sharedfiles/filedetails/?id=2918091446) - the main reason why this exists, I don't want to suffer Xenogermination Comas after injecting gene packs one at a time.

After I do another genetic war crimes playthrough I'll put some stuff here.

## Technical Details

- XML only, no C# code.
- Safe to add to save. Safe to remove from a save at any time.
  - Existing statuses on pawns will stay the same. This only changes the duration of new statuses.
- The settings menu and patches were generated from a python script reading hediffs, so no chance for typos.
  - I can easily add any Hediff that uses `HediffCompProperties_Disappears` or `HediffCompProperties_SeverityPerDay` so post a comment if you want me to add support for something.
- [Notes on compatibility with other mods that do similar things](https://github.com/oldmanwhistler/OMWWhileYouWerentSleeping/blob/main/Docs/Compatibility.md)

## Language Support

- English-only. I don't know how to do translations with XML Extensions framework. :(

## Links

- [Changelog](https://github.com/oldmanwhistler/OMWWhileYouWerentSleeping/blob/main/Docs/CHANGELOG.md)
- [Steam](https://steamcommunity.com/sharedfiles/filedetails/?id=3862481368)
- [GitHub](https://github.com/oldmanwhistler/OMWWhileYouWerentSleeping)
- [AI Disclosure](https://github.com/oldmanwhistler/OMWWhileYouWerentSleeping/blob/main/Docs/AI.md)
- [MIT License](https://github.com/oldmanwhistler/OMWWhileYouWerentSleeping/blob/main/LICENSE)

![Splash](https://raw.githubusercontent.com/oldmanwhistler/OMWWhileYouWerentSleeping/refs/heads/main/Docs/images/splash-big.png)

keywords: coma duration, status duration
