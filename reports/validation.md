# Validation report

| Check | Result | Detail |
|---|---|---|
| 1. Every river has a sourced course | PASS | 1077 lines, all WRIS; none hand-drawn |
| 2. Tributaries touch their parent river | PASS | 1020 links; 13 reach the parent through a smaller or out-of-state stream and are flagged as indirect: Hundri (Handri), Baineru Vagu, Kaigallu Eru, Paleti Vagu, Ginnekakota Gedda, Pedagurha Nala, Goddar Vanka, Tummalapalem Vagu, Garisala Vanka, Kaleru Drain, Pedda Vanka, Tottimadugu Vanka, Barhamula Nala |
| 3-4. Flow direction, parent and bank agree with published statements | PASS | 16 of 16 known tributaries match [] |
| 5. Dams stand on the stated river | PASS | 91 reviewed; WRIS point is off its line by more than 0.5 km for: Polavaram Project (1.0 km), Meghadrigedda Reservoir (0.9 km), Gambhiramgedda Reservoir (2.8 km), Lower Sileru Forebay (1.0 km), Tammileru Reservoir (2.7 km) |
| 6. Reservoirs linked to projects | PASS | 108 of 136 reservoir shapes linked; the rest are shown under their own names |
| 7. District intersections computed from geometry | PASS | measured on unsimplified lines; border rivers flagged |
|    Districts: count and total area | PASS | 28 districts, 160,154 sq km against about 1,60,205 sq km for the State after 2014 (reference figure) |
| 8. Basin and administrative boundaries kept apart | PASS | basins built from WRIS watershed units |
| 9. Interstate rivers cross the border | PASS | 18 rivers |
| 10. Sea-going rivers separate from tributaries | PASS | 34: Godavari, Krishna, Pennar (Penna), Ponnaiyar, Palar, Vamsadhara, Gundlakamma, Nagavali, Budameru, Swarnamukhi, Manneru, Sarada, Yeleru, Musi (Prakasam), Kalangi, Araniar, Gosthani, Paleru (Prakasam), Thandava, Kushasthali (Kosasthalaiyar), Bahuda, Champavathi, Upputeru (Nellore), Mahendratanaya (independent), Suddagedda, Garibula Gedda, Peddagedda, Nallamada Vagu, Kandivalasagedda, Naravagedda, Mudugandi Eru, Romperu, Marikavalasa Gedda, Borramma Gedda |
| 11. No duplicate main-river names | PASS | 80 unique; same-name rivers carry a qualifier |
| 12. Missing values left blank | PASS | 61 of 80 main rivers have no published length on record; their measured line length is shown and labelled |