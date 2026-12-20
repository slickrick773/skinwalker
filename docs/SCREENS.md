# The screens: what changed and what stayed (2026-12-17)

Carrying Lookout's new look over: the craft, not the skin. Skinwalker keeps its own wordmark, five places,
line marks and SIGNAL TRAIL theme. No screen had PREVIOUS or NEXT; everything is dragged.
Draw them all with `python3 tests/draw_screens.py <folder> [theme number]`.

| Screen | Changed | Stays |
| --- | --- | --- |
| Boot image | nothing | its own picture, 2 seconds |
| Pads: TRACKERS, HACKER, CAMERAS, FIELD, FLEET | Two across upright and three on its side (were three and four), each 96 high, so names, notes and OPEN are all at full size and no letter is squeezed. Names break between words or after a hyphen. Words in capitals. The nodes mark is not amber any more: grey, bright with one node, green with both | Places, marks, what each pad plays, OPEN strip, order |
| An opened family | The header has the family's name and the back arrow; the BACK pad is gone. Back returns to where the family was opened | One pad a signal |
| A run: sending, quiet, stopping | Time left as minutes and seconds. In an opened family the arrow is grey until the run ends, as the menu mark is elsewhere | The lit pad, STOP, the footer and every start and stop rule |
| Settings, SCREEN | Theme names and dim times in capitals | Rows, themes |
| Settings, SIGNALS | Was EMULATION: that word did not fit its tab upright, so all three tabs were drawn at half size | Rows |
| Settings, DEVICE | New row: GLOSSARY, OPEN | The rest |
| Last Run | nothing but capitals | Rows and UNMEASURED |
| Guided test and Results | RUN AGAIN's button was empty; it says START | Rows |
| Status | nothing | Tiles |
| Nodes | Capitals; the nodes mark as above | Rows, ADD, SWAP, the two-minute end |
| GLOSSARY, the list | New: PADS, MAKERS, TERMS, LORE | |
| GLOSSARY, reading | New: one long page a part, with drawings, opened at the entry tapped | |

The glossary's list, reader, badge and emblems are the kit's own (`docs/KIT_MOVES.md`). They, the kit's newer letters
and its smaller button set reach a board when the pin moves.

Times on every screen are minutes and seconds (3:00), not 180S: in these letters a capital S looks like a 5.

The two pad changes were chosen on 2026-12-17. The themes are Lookout's since 2026-12-17 evening: nine open ones, the first called SIGNAL TRAIL and carrying the trail (the kit's seven, AMBER among them, are gone).

## Letters

Every word on the screens is drawn with the kit's one set of letters, the pads and the footer's labels included.
Skateboard replaced that set in `42d504d`: builds from before the pin moved to `165398e` have the old letters. Not
the kit's letters:

- The SKINWALKER name in the header and in the boot image: pictures, its own wordmark.
- The web installer (`web/`): the browser's own font.
- `wsc5_user_setup.h` turns on two TFT_eSPI fonts (`LOAD_GLCD`, `LOAD_FONT2`). Nothing draws with them.
