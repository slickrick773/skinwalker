// Skinwalker's themes, crew codes and their gate are Lookout's at the pinned Lookout: place for place
// and colour for colour. One name differs by the owner's word: the first is SIGNAL TRAIL here.
// The historical kit pinned by this receiver uses std::snprintf in its keyboard header.
#include <cstdio>
#include "lookout_themes.h"
#include "crew_app.h"
#include "skinwalker_themes.h"
#include <cassert>
#include <cstring>
int main() {
    assert(skinwalkerThemes.size() == lookout::themeChoices.size() && openThemes == lookout::openThemes && crewSixAt == lookout::crewSixAt);
    for (std::size_t i = 0; i < skinwalkerThemes.size(); ++i) {
        const auto& ours = skinwalkerThemes[i]; const auto& theirs = lookout::themeChoices[i];
        if (i) assert(!std::strcmp(ours.id, theirs.id) && !std::strcmp(ours.label, theirs.label) && !std::strcmp(themeLabel(i), lookout::themeLabel(i)));
        else assert(!std::strcmp(ours.label, "SIGNAL TRAIL") && !std::strcmp(theirs.label, "NIGHT OWL"));
        const skateboard::Theme &a = *ours.theme, &b = *theirs.theme;
        assert(a.background == b.background && a.panel == b.panel && a.border == b.border && a.text == b.text &&
               a.accent == b.accent && a.muted == b.muted && a.bright == b.bright && a.accentHigh == b.accentHigh &&
               a.success == b.success && a.warning == b.warning && a.danger == b.danger &&
               a.onAccent == b.onAccent && a.disabled == b.disabled && a.unavailable == b.unavailable);
        for (unsigned crew = 0; crew < 512; ++crew) assert(themeOpen(i, uint16_t(crew)) == lookout::themeOpen(i, uint16_t(crew)));
    }
    assert(crewCodes.size() == lookout::crewCodes.size() && crewHide == lookout::crewHide);
    for (std::size_t i = 0; i < crewCodes.size(); ++i)
        assert(crewCodes[i] == lookout::crewCodes[i] && crewName(i)[0] && !std::strcmp(crewName(i), lookout::crewName(i)) && crewTheme(i) == lookout::crewTheme(i));
    assert(themeFromKitList(7) == 0 && themeFromKitList(2) == 9 && themeFromKitList(200) == 0 && crewCodes.size() == 9 && skinwalkerThemes.size() == 18);
}
