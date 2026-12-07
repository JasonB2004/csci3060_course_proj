# Expected flow for the five-day Weekly run

Worked out by hand from the requirements before running anything. The Front End
reads the previous day's files at the start of every session, so a session never
sees changes made by an earlier session on the same day. The Back End applies
the sessions in order.

Starting files (`data/day0/`):

| User | Type | Credit |
|---|---|---|
| admin01 | AA | 1000.00 |
| acctmgr01 | AM | 500.00 |
| alice | FS | 200.00 |
| bob | BS | 150.00 |
| sam | SS | 50.00 |
| carol | FS | 300.00 |

Games for sale: Hollow Knight (sam, 15.00), Stardew Valley (sam, 12.50), Celeste (alice, 20.00).
Collection: Hades (carol), Hollow Knight (alice).

## Day 1: new users, first sales
| Session | Who | What | Expected |
|---|---|---|---|
| 01 | admin01 | create dave (FS), create erin (SS), addcredit 100.00 to bob | dave FS 0.00 and erin SS 0.00 added; bob 150 → 250 |
| 02 | bob | buy Hollow Knight from sam (15.00) | bob 250 → 235, sam 50 → 65, Hollow Knight → bob |
| 03 | alice | sell Hades II 30.00; buy Hades II (own sale, same session); buy Stardew Valley from sam (12.50) | Hades II listed; **buy of Hades II rejected by the Front End** (new sale not buyable until the next session); alice 200 → 187.50, sam 65 → 77.50, Stardew Valley → alice |
| 04 | acctmgr01 | create frank (BS); create boss2 (admin); buy | frank BS 0.00 added; **create admin rejected** (AM can't create AA); **buy rejected** (AM can't buy) |

End of day 1:
- Accounts: admin01 1000.00, acctmgr01 500.00, alice 187.50, bob 235.00, sam 77.50, carol 300.00, dave 0.00, erin 0.00, frank 0.00
- Games: Hollow Knight (sam), Stardew Valley (sam), Celeste (alice), Hades II (alice 30.00)
- Collection: Hades/carol, Hollow Knight/alice, Hollow Knight/bob, Stardew Valley/alice
- Back End errors: none

## Day 2: day-1 users act, cross-session probes
| Session | Who | What | Expected |
|---|---|---|---|
| 01 | admin01 | addcredit 200.00 to dave | dave 0 → 200 |
| 02 | dave | addcredit 100.00 (self); buy Celeste from alice (20.00) | **Probe A (credit across sessions):** dave's Front End starts at 0, so its 06 line says 100.00. The real balance must be 200 + 100 = 300, then 300 − 20 = **280.00**. alice 187.50 → 207.50. Celeste → dave |
| 03 | erin | sell Hollow Knight; sell Terraria 9.99 | **Hollow Knight rejected** (name taken); Terraria listed (erin) |
| 04 | bob | buy Celeste from alice | bob 235 → 215, alice 207.50 → 227.50, Celeste → bob |
| 05 | bob | buy Celeste from alice again | **Probe B (double buy):** this Front End run doesn't know about session 04, so it accepts. The Back End must reject it because bob already owns Celeste. No money moves, no duplicate collection row |
| 06 | acctmgr01 | delete frank; delete admin01; addcredit 25.00 to carol | frank removed; **delete admin rejected** (AM can't delete AA); carol 300 → 325 |

End of day 2:
- Accounts: admin01 1000.00, acctmgr01 500.00, alice 227.50, bob 215.00, sam 77.50, carol 325.00, dave 280.00, erin 0.00
- Games: Hollow Knight (sam), Stardew Valley (sam), Celeste (alice), Hades II (alice), Terraria (erin 9.99)
- Collection: day 1 + Celeste/dave, Celeste/bob
- Back End errors: exactly one, for the second Celeste purchase (session 05)

## Day 3: refund, duplicate game name across sessions
| Session | Who | What | Expected |
|---|---|---|---|
| 01 | admin01 | refund 20.00 from alice to bob (Celeste); addcredit 500.00 to erin | alice 227.50 → 207.50, bob 215 → 235; erin 0 → 500. Celeste stays in bob's collection (the 05 line carries no game name) |
| 02 | carol | sell Dead Cells 24.99; buy Terraria from erin (9.99) | Dead Cells listed (carol); carol 325 → 315.01, erin 500 → 509.99, Terraria → carol |
| 03 | dave | sell Dead Cells 19.99; buy Hades II from alice (30.00) | **Probe C (duplicate name):** dave's Front End can't see carol's sale from session 02, so it accepts. The Back End must reject it because the name is already listed. dave 280 → 250, alice 207.50 → 237.50, Hades II → dave |
| 04 | sam | buy; sell Hollow Knight Silksong 40.00 | **buy rejected** (SS can't buy); Silksong listed (sam) |

End of day 3:
- Accounts: admin01 1000.00, acctmgr01 500.00, alice 237.50, bob 235.00, sam 77.50, carol 315.01, dave 250.00, erin 509.99
- Games: Hollow Knight (sam), Stardew Valley (sam), Celeste (alice), Hades II (alice), Terraria (erin), Dead Cells (carol 24.99), Hollow Knight Silksong (sam 40.00)
- Collection: day 2 + Terraria/carol, Hades II/dave
- Back End errors: exactly one, for dave's Dead Cells sale

## Day 4: delete, deleted user still active the same day
| Session | Who | What | Expected |
|---|---|---|---|
| 01 | admin01 | delete sam | sam removed, and so are all of sam's games (Hollow Knight, Stardew Valley, Silksong) |
| 02 | sam | sell Hades III 35.00; sell Celeste | Front End still knows sam (yesterday's file). **Celeste rejected** (name taken). The Back End must skip Hades III because sam no longer exists |
| 03 | bob | buy Stardew Valley from sam (12.50); addcredit 100.00 | The Back End must skip the buy (seller sam deleted), so bob doesn't pay. **Probe A again:** bob's Front End thinks he paid, so its 06 line says 322.50. The real balance must be 235 + 100 = **335.00** |
| 04 | acctmgr01 | create gina (SS); addcredit 30.00 to dave | gina SS 0.00 added; dave 250 → 280 |

End of day 4:
- Accounts: admin01 1000.00, acctmgr01 500.00, alice 237.50, bob 335.00, carol 315.01, dave 280.00, erin 509.99, gina 0.00
- Games: Celeste (alice), Hades II (alice), Terraria (erin), Dead Cells (carol)
- Collection: unchanged from day 3
- Back End errors: two (sam's Hades III sale, and bob's buy from sam)

## Day 5: day-4 user acts, delete removes a same-day sale
| Session | Who | What | Expected |
|---|---|---|---|
| 01 | gina | sell Hollow Knight 15.00 | listed (the name was freed when sam was deleted) |
| 02 | alice | buy Dead Cells from carol (24.99); addcredit 1000.01 | alice 237.50 → 212.51, carol 315.01 → 340.00, Dead Cells → alice; **addcredit rejected** (over $1000 per session) |
| 03 | erin | sell Terraria; addcredit 50.00 | **Terraria rejected** (name taken); erin 509.99 → 559.99 |
| 04 | acctmgr01 | refund 9.99 from erin to carol (Terraria); delete gina; listaccounts | erin 559.99 → 550.00, carol 340.00 → 349.99; gina removed, along with the Hollow Knight she listed in session 01 |
| 05 | admin01 | addcredit 75.00 to bob; create henry (admin) | bob 335 → 410; henry AA 0.00 added |

End of day 5:
- Accounts: admin01 1000.00, acctmgr01 500.00, alice 212.51, bob 410.00, carol 349.99, dave 280.00, erin 550.00, henry 0.00
- Games: Celeste (alice), Hades II (alice), Terraria (erin), Dead Cells (carol)
- Collection: day 3 + Dead Cells/alice
- Back End errors: none
