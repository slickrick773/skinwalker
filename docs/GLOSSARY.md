# The glossary

Menu, DEVICE, GLOSSARY: something to read on the board. Nothing on it is live and nothing on it starts a run.
Four parts: PADS (every pad that is a kind of thing: what it plays, which kind of detector it tests, and what
Lookout should call it), MAKERS (the same for pads under a company's name), TERMS (the words on the screens) and
LORE (a short history of false signals). The words are in `src/glossary_text.h`, the pages in
`src/glossary_page.h`. `tests/glossary_test.py` checks that every pad has its entry, that the radio, the count
and the EXPECT line agree with `src/profiles.h` and `bench/rules/cases.csv`, and that every entry opens by touch
and can be read to its end, both ways up, at full text size.

The voice is Lookout's (2026-12-17): someone who keeps looking over their shoulder. Here that
someone makes the noise instead of listening for it. The mood is in the voice. The facts are not bent for it.

Rules for an entry: our own words; what a thing is, never that something heard nearby is doing it; a date or a
claim about people or a company only with a source below. A joke may not carry a claim. A new pad needs an entry,
or the test fails.

Left out on purpose: where the word skinwalker comes from. It belongs to Navajo belief and is not ours to joke
about. The entry SKINWALKER speaks only of this device.

From Lookout, reworded for a device that sends: ADULT TOYS, GLASSES, FLIPPER and the HIGH makers below, and in
LORE the Rats, the open bands, Bluetooth's name, the tags, the fox hunt and the oven. Lookout's entries about its
own alerts, scans, maps and war driving are not here: they make no sense on an emulator.

Added later on 2026-12-17, from Lookout's entries and the notes in its `src/ble_watchlist.h` and `src/flock_probe.h`,
which say where each fact is from: APPLE TAGS, APPLE DEVICE, the FLOCK pads, PIGVISION, the GLASSES pads, CAMERA BLE,
RECORDER, DRONE ID, DJI BLE and TWO-WAY RADIO.

## LORE and PADS

Read on 2026-12-17, some as pages and some as search summaries: open the source before quoting one anywhere else.
Where sources disagree, the entry says less.

| Entry | Source | Note |
| --- | --- | --- |
| Rats, 1903 | [Royal Institution](https://www.rigb.org/node/6238), [Hackaday](https://hackaday.com/2017/03/02/great-hacks-of-history-the-marconi-radio-hack-1903) | As in Lookout |
| The Martians, 1938 | [Snopes](https://www.snopes.com/war-of-the-worlds/), [NPR](https://www.npr.org/2013/10/30/241797346/75-years-ago-war-of-the-worlds-started-a-panic-or-did-it) | The 2 in 100 is that night's telephone survey |
| Meacons, 1940 | [War History Online](https://warhistory.org/2016/02/06/the-british-meacon-system/), [No. 80 Wing](https://en.wikipedia.org/wiki/No._80_Wing_RAF), [Meaconing](https://en.wikipedia.org/wiki/Meaconing) | |
| Window, 1943 | [RAF Museum](https://collections.rafmuseum.org.uk/collection/object/object-407634), [Chaff](https://en.wikipedia.org/wiki/Chaff_(countermeasure)) | Those raids killed tens of thousands; the entry does not joke |
| The Ghost Army, 1944 | [WWII Museum](https://www.nationalww2museum.org/war/articles/ghost-army-canvas-and-camouflage), [AUSA](https://ausa.org/news/ghost-army-receives-congressional-gold-medal), [PBS](https://www.pbs.org/newshour/show/wwii-ghost-army-soldiers-receive-congressional-gold-medal) | Seven known survivors in March 2024 |
| The wrong tape, 1971 | [History](https://www.history.com/news/america-was-once-tricked-into-believing-nuclear-war-had-begun), [Wikipedia](https://en.wikipedia.org/wiki/Emergency_Broadcast_System) | |
| The drill, 1979 | [National Security Archive](https://nsarchive2.gwu.edu/nukevault/ebb371/), [State Department](https://history.state.gov/historicaldocuments/frus1977-80v04/d167) | A training tape or a test program: disputed, so it says "a test" |
| The open bands, 1985 | [M. Marcus](https://www.marcus-spectrum.com/page4/SSHist.html) | As in Lookout |
| Captain Midnight, 1986 | [Wikipedia](https://en.wikipedia.org/wiki/Captain_Midnight_broadcast_signal_intrusion), [CBS](https://www.cbsnews.com/news/flashback-hacker-interrupts-hbos-film-in-1986) | |
| The mask, 1987 | [WTTW](https://news.wttw.com/2017/11/21/30-years-later-notorious-max-headroom-incident-remains-mystery) | |
| Bluetooth's name, 1996 | [Bluetooth SIG](https://bluetooth.com/about-us/bluetooth-origin/) | As in Lookout |
| The yacht, 2013 | [University of Texas](https://news.utexas.edu/2013/07/30/spoofing-a-superyacht-at-sea/) | |
| Hawaii, 2018 | [NPR](https://www.npr.org/sections/thetwo-way/2018/04/11/601394064/federal-communications-commission-dont-say-this-is-not-a-drill-during-drills), [FCC](https://docs.fcc.gov/public/attachments/DOC-348923A2.pdf) | |
| 2,000 faces, 2022 | [Positive Security](https://positive.security/blog/find-you) | Its own account |
| The pop-ups, 2023 | [9to5Mac](https://9to5mac.com/2023/12/15/the-jig-is-up-flipper-zero-devices-can-no-longer-crash-iphones-running-ios-17-2), [MacRumors](https://www.macrumors.com/2023/12/15/apple-flipper-zero-bug-fix) | |
| FLIPPER | [EFF](https://www.eff.org/deeplinks/2024/03/restricting-flipper-zero-accountability-approach-security-canadian-government), [Malwarebytes](https://www.malwarebytes.com/blog/news/2024/03/canada-revisits-decision-to-ban-flipper-zero) | What the final rule said was not found |
| TILE | [D. Tweney](https://dylan.tweney.com/how-tile-went-from-crowdfunding-to-2m-units-sold-in-two-years/) | First shipped 2014 |
| FIND HUB | [Google](https://blog.google/products/android/android-find-my-device/) | |
| BLE SERIAL | [M. Currey](https://www.martyncurrey.com/hm-10-bluetooth-4ble-modules/) | HMSoft is its default name |
| MESHTASTIC | [Wikipedia](https://en.wikipedia.org/wiki/Meshtastic) | |

From general knowledge, not looked up: the tags of 2021 and 2024, the fox hunt, the oven, who must send a drone
ID, what a Pineapple does, and the three planned radios.

## MAKERS Lookout calls HIGH

Found by Lookout and read there as search summaries; the sources are from its own glossary.

| Maker | Source | Note |
| --- | --- | --- |
| Axon | [PBS](https://www.pbs.org/newshour/economy/company-halts-plans-for-taser-drone-after-9-members-of-its-ethics-board-resign), [NBC](https://www.nbcnews.com/tech/security/axon-halts-plans-taser-drone-9-ethics-board-resign-rcna32124) | Once TASER International: the Bluetooth SIG lists both names |
| Decatur Electronics, 1955 | [Police1](https://www.police1.com/police-products/police-technology/radar/articles/spotlight-decatur-electronics-specializes-in-speed-enforcement-traffic-calming-products-for-le-agencies-75UoFM6DwkFMSugq) | The "first" is its own claim, and the entry says so |
| Digital Ally | [ABC15](https://www.abc15.com/national/axon-wins-patent-infringement-case-brought-by-kansas-competitor) | |
| Digital Barriers | [Intel partner page](https://intel.com/content/www/us/en/partner/showcase/storefront/a5S3b0000004tOwEAI/digital-barriers.html) | Its own account |
| EF Johnson, 1923 | [Wikipedia](https://en.wikipedia.org/wiki/EF_Johnson_Technologies), [Kenwood](https://www.kenwood.com/ca/news/2014/20140203_01.html) | |
| ELSAG | [Police1](https://www.police1.com/police-products/traffic-enforcement/license-plate-readers/press-releases/elsag-north-america-proudly-announces-its-mph-900-license-plate-recognition-system-is-now-deployed-in-all-50-states-OAkTwR1XtpWHfX9T), [Leonardo](https://www.leonardocompany-us.com/hubfs/LPR/2021%20Product%20Sheets%20for%20QR%20Codes/Mobile%20Plate%20Reader%20Product%20Sheet_qr_2021.pdf) | |
| Federal Signal, 1901 | [Federal Signal](https://www.fedsig.com/our-history/), [Wikipedia](https://en.wikipedia.org/wiki/Federal_Signal_Corporation) | |
| Flock Safety, 2017 | [Wikipedia](https://en.wikipedia.org/wiki/Flock_Safety), [Axios](https://www.axios.com/local/chicago/2025/08/26/illinois-flock-safety-cbp-license-plate-data-violations), [ABC7](https://abc7chicago.com/post/flock-safety-license-plate-camera-company-halts-cooperation-federal-agencies-among-investigation-concerns-including-il/17653876/) | The 4,000 cities are its own count |
| Kustom Signals, 1965 | [Kustom](https://kustomsignals.com/blog/kustom-signals-celebrates-60-years-of-innovation-and-service) | Its own account |
| L3 Mobile-Vision, 1987 | [Officer.com](https://officer.com/vehicles-fleet/vehicles-equipment/in-car-video/press-release/21060006/safe-fleet-law-enforcement-safe-fleet-acquires-l3-mobile-vision) | |
| Perceptics, 2019 | [NPR](https://www.npr.org/2019/06/11/731551123/hackers-grabbed-security-camera-images-taken-at-border-crossing-cbp-says), [Wikipedia](https://en.wikipedia.org/wiki/Perceptics) | The agency did not name the contractor; reporters did |
| Pro-Vision, 2003 | [Wikipedia](https://en.wikipedia.org/wiki/Pro-Vision) | |
| Redflex | [US Justice Department, the former chief](https://www.justice.gov/usao-ndil/pr/former-redflex-ceo-sentenced-30-months-corruption-awarding-chicago-s-red-light-camera), [the official](https://www.justice.gov/usao-ndil/pr/former-city-chicago-transportation-official-sentenced-ten-years-corruption-awarding-red) | |
| Samsara | [Samsara](https://www.samsara.com/dashcam), [Merriam-Webster](https://www.merriam-webster.com/dictionary/samsara) | Why the company chose the name was not found |
| Seon Design, 1999 | [School Bus Fleet](https://www.schoolbusfleet.com/news/seon-acquired-by-safe-fleet) | |
| ShotSpotter | [Michigan Advance](https://michiganadvance.com/2025/12/15/detroit-police-officials-overseeing-gunshot-sensors-dont-know-their-locations-and-say-thats-fine/), [EPIC on WIRED's report](https://epic.org/?p=36618), [CBS](https://www.cbsnews.com/chicago/news/mayor-johnson-cancels-controversial-chicago-gunshot-detection-system/) | |
| Stalker Radar, 1989 | [Police Motor Units](https://policemotorunits.com/?p=1907) | Its own account |
| Utility, 2001 | [Police Magazine](https://www.policemag.com/technology/news/15333128/decatur-police-department-to-deploy-utilitys-bodyworn-cameras) | What starts it is its own account |
| VIEVU, 2018 | [NYPD](https://www.nyc.gov/site/nypd/news/pr1021/statement-dcpi-body-worn-camera-issue), [CBS](https://www.cbsnews.com/news/nypd-body-camera-explodes-nearly-3000-devices-recalled/) | |
| WatchGuard Video, 2019 | [Motorola's filing](https://www.sec.gov/Archives/edgar/data/68505/000006850519000025/msi09-28x19q3x10q.htm) | |
| Zepcam, 2009 | [Zepcam](https://zepcam.com/about-us/) | Its own account |

## MAKERS Lookout calls LOW

Read on 2026-12-17. "Summary" means seen in a search summary only.

| Maker | Source | Note |
| --- | --- | --- |
| Airbus D&S, EADS Telecom | [Airbus Defence and Space](https://en.wikipedia.org/wiki/Airbus_Defence_and_Space), [Light Reading, 2003](https://www.lightreading.com/network-technology/nortel-eads-divvy-up-jvs) | |
| AirLink, Sierra Wireless | [Wikipedia](https://en.wikipedia.org/wiki/Sierra_Wireless), [CISA](https://www.cisa.gov/news-events/alerts/2025/12/12/cisa-adds-one-known-exploited-vulnerability-catalog), [Semtech](https://www.semtech.com/company/press/semtech-corporation-completes-acquisition-of-sierra-wireless) | |
| Avigilon Alta | [Motorola Solutions](https://www.motorolasolutions.com/newsroom/press-releases/avigilon-security-suite.html) | |
| Codan, Codan Radio | [Codan](https://codan.com.au/who-is-codan/the-company/), [Critical Comms](https://www.criticalcomms.com.au/content/industry/news/daniels-electronics-gets-rebranded-966833801) | |
| Cradlepoint | [KIVI](https://www.kivitv.com/news/boise-based-cradlepoint-gets-new-owner-in-huge-billion-dollar-deal), [Network World](https://www.networkworld.com/article/969163/cradlepoint-buy-nets-ericsson-5g-infrastructure-for-carriers-enterprises.html) | |
| DJI | [DroneLife](https://dronelife.com/2026/08/18/dji-pentagon-designation-ruling-partially-reversed/), [FCC](https://docs.fcc.gov/public/attachments/DOC-416839A1.txt) | Listed still, and still in court, in August 2026. Some exemptions ran to the end of 2026: look again in 2027 |
| Ekin | [Biometric Update](https://www.biometricupdate.com/201605/ekin-technology-granted-patent-for-all-in-one-lpr-speedometer-and-facial-recognition-scanner) | |
| Elsag Datamat | [Police Magazine](https://www.policemag.com/news/elsag-north-america-formed-by-elsag-datamats-acquisition-of-remington-elsag-law-enforcement-systems) | |
| Gamber-Johnson | [Police1](https://www.police1.com/police-products/vehicle-equipment/mounts/articles/spotlight-gamber-johnson-devoted-to-supporting-technology-to-help-save-the-world-70fyrUZGf3kpFWsg) | Its own account |
| Genetec | [Genetec](https://www.genetec.com/about-us) | Its own account |
| Harris | [Harris Corporation](https://en.wikipedia.org/wiki/Harris_Corporation) | |
| Havis | [Wikipedia](https://en.wikipedia.org/wiki/Havis,_Inc.) | |
| Hytera | [US Justice Department](https://www.justice.gov/usao-ndil/pr/chinese-telecommunications-company-fined-50-million-conspiring-steal-technology), [NTD](https://www.ntd.com/chinese-company-targeted-motorola-trade-secrets-fined-50-million_1131153.html) | The first is a summary. Plea 2025, fine March 2026 |
| Icom | [Icom](https://icomamerica.com/company/company_outline/) | Its own account |
| In Motion Technology | [Sierra's filing](https://www.sec.gov/Archives/edgar/data/0001111863/000115752314000203/a50790641.htm) | |
| Jenoptik | [LTO](https://www.lto.de/recht/nachrichten/n/verfgh-sachsen-lv7-17-blitzer-fotos-messdaten-speicherung-rechtswidrig), [t-online](https://www.t-online.de/nachrichten/panorama/id_86068034/urteil-im-saarland-temposuender-fotos-von-bestimmtem-blitzgeraet-nicht-verwertbar.html) | Saarland only; the company rejects the ruling |
| Kapsch | [Euronews](https://www.euronews.com/2019/06/19/germany-cancels-road-toll-contracts-with-companies-after-eu-court-ruling), [the settlement](https://news.europawire.eu/autoticket-gmbh-finalizes-settlement-agreement-with-germany-receives-eur-243-million-payment/eu-press-release/2023/07/26/12/48/46/119464) | Paid to a joint venture with CTS Eventim |
| Kenwood, JVCKenwood | [Wikipedia](https://en.wikipedia.org/wiki/Kenwood_Corporation), [JVCKenwood](https://jvckenwood.com/en/corporate/history) | |
| Kymeta | [Light Reading](https://www.lightreading.com/5g/bill-gates-leads-85m-funding-round-in-antenna-startup-kymeta) | |
| Lytx | [Willkie](https://complianceconcourse.willkie.com/articles/illinois-judge-approves-4-25-million-class-action-settlement-to-resolve-alleged-bipa-violations/) | Settled, and denied |
| Motorola Solutions | [Wikipedia](https://en.wikipedia.org/wiki/Motorola_Solutions), [TechCrunch](https://techcrunch.com/2019/01/07/motorola-solutions-acquires-vaas-makers-of-automated-license-plate-readers-for-445m) | |
| Neology | [Private Equity Wire](https://privateequitywire.com/one-equity-partners-neology-acquires-3ms-licence-plate-recognition-business/), [EFF](https://eff.org/deeplinks/2015/10/license-plate-readers-exposed-how-public-safety-agencies-responded-massive) | The open cameras were 3M's, before Neology |
| Rosco Vision, Safety Vision | [Firehouse](https://www.firehouse.com/10182870), [School Transportation News](https://stnonline.com/news/rosco-safety-vision-settle-patent-infringement/) | |
| Selex Communications, Selex ES | [Wikipedia](https://en.wikipedia.org/wiki/Selex_ES), [CBS on AP's report](https://www.cbsnews.com/news/wikileaks-western-firms-boosted-syrian-communications-network) | The parent said civil use |
| Sepura | [UK government, 2017](https://www.gov.uk/government/publications/proposed-acquisition-of-sepura-plc-by-hytera-communications-corporation-ltd-public-interest-intervention), [2022](https://www.gov.uk/government/publications/acquisition-of-sepura-ltd-by-epiris-llp-notice-of-final-order) | |
| Simoco, Team Simoco | [Pye Museum](https://www.pyemuseum.org/divisions/communications/pye_telecom/ptcl_intro.php), [Mobile Europe](https://www.mobileeurope.co.uk/976) | Who bought which part in 2002 is disputed, so it is left out |
| Skydio | [ABC7](https://abc7news.com/post/san-francisco-police-department-drone-livestreams-exposed-online-months-wired-investigation-shows/19501550/), [Skydio](https://skydio.com/blog/readylink-security-update-sfpd) | Who was at fault is disputed |
| Tait | [Tait](https://www.taitcommunications.com/about-us/our-history), [the network](https://www.taitcommunications.com/en/about-us/news/feed/2022-news/tait-communications-wins-major-public-safety-radio-network-in-new-zealand) | Its own account |
| Thales | [Wikipedia](https://en.wikipedia.org/wiki/Thales_Group) | |
| Ubicquia | [NBC San Diego](https://www.nbcsandiego.com/news/local/san-diego-city-council-gives-sdpd-final-approval-on-smart-streetlights-license-plate-readers/3355426/), [Times of San Diego](https://timesofsandiego.com/politics/2026/11/16/san-diego-alpr-smart-streetlights-cameras-flock/) | |
| Verkada | [CBS](https://www.cbsnews.com/news/verkada-hack-tesla-nissan-equifax-cloudflare) | |
| Vertex Standard LMR | [iTnews](https://www.itnews.com.au/news/motorola-ties-up-vertex-standard-acquisition-101250), [ARRL](https://www.arrl.org/news/yaesu-s-amateur-radio-division-breaks-with-motorola-changes-name-to-yaesu-musen) | |
