# DFlash-2 und N-Gramm auf der Radeon 8060S

27. Dezember 2026 · [Versuchsplan](../../docs/Baselines.md) · [Code vor dem Hauptlauf](https://github.com/bennyboy0409/glimmer-lab/tree/0a497f986b626073dccfe09ffa34b451963daac2) · [130 Einzelmessungen](measurements.csv) · [Auswertung](summary.json)

**Zwei gezielt strukturierte JSON-Aufgaben dauerten mit DFlash-2 bei maximal sieben Vorschlägen zusammen 22,85 statt 74,39 Sekunden.** Die Antworten stimmten mit dem Vulkan-Original überein. Auf den 24 freien Texten lieferte dagegen jedes der vier Verfahren mindestens eine andere Antwort. Kein Verfahren belegt hier einen Zeitgewinn bei vollständig erhaltener Ausgabe.

## Alle 24 freien Texte

| Arm | Decode-Token/s | Gesamtzeit in s | Abweichungen | Ersparnis zum Vulkan-Original |
|---|---:|---:|---:|---:|
| Vulkan-Original | 13,748 | 877,96 | 0/24 | Referenz |
| N-Gramm 12/48 | 14,200 | 857,72 | 3/24 | zurückgehalten |
| N-Gramm 3/4 | 13,858 | 807,94 | 24/24 | zurückgehalten |
| DFlash-2 · 7 | 11,858 | 1037,61 | 24/24 | zurückgehalten |
| DFlash-2 · 15 | 5,548 | 2110,90 | 24/24 | zurückgehalten |

Die höchste rohe Decode-Rate hatte die längere N-Gramm-Suche. Bei drei Texten änderte sich der Inhalt. Die kurze Suche erzeugte insgesamt 10.917 statt 11.789 vom Server gezählte Tokens. Unterschiedliche Antwortlängen können die Gesamtzeit verschieben. Ein anderer Text kann inhaltlich genauso gut, besser oder schlechter sein. Die Studie prüft Identität und enthält keine unabhängige Benotung dieser Texte.

Das Original, N-Gramm 12/48 und DFlash-2 mit 15 erreichten bei V22R01 das Ausgabelimit. DFlash-2 mit 7 erreichte es bei V22R05. N-Gramm 3/4 beendete alle Texte mit EOS. Alle Limitfälle sind enthalten. Der Server meldete keine Kontextkürzung.

## Zwei JSON-Lines-Aufgaben

| Arm | Decode-Token/s | Gesamtzeit in s | Abweichungen | Ersparnis zum Vulkan-Original |
|---|---:|---:|---:|---:|
| Vulkan-Original | 13,810 | 74,39 | 0/2 | Referenz |
| N-Gramm 12/48 | 13,793 | 74,48 | 0/2 | -0,12 % |
| N-Gramm 3/4 | 20,411 | 51,39 | 0/2 | 30,92 % |
| DFlash-2 · 7 | 49,280 | 22,85 | 0/2 | 69,28 % |
| DFlash-2 · 15 | 49,229 | 22,89 | 0/2 | 69,23 % |

R12DE1 (Deutsch) dauerte mit dem Original 36,36 s und mit DFlash-2 · 7 12,19 s, R12HU6 (Ungarisch) 38,03 s und 10,66 s. Die beiden DFlash-Einstellungen liegen zusammen nur rund 0,04 s auseinander und gewinnen je einen Fall. Zwei Aufgaben mit je einem Durchlauf erlauben keine belastbare Rangfolge zwischen ihnen. Die Aufgaben wurden für wiederkehrende Zeilenmuster entworfen. Die Zahlen gelten weder für allgemeine JSON-Ausgaben noch für Programmierung oder freie Texte.

### Wie viele Vorschläge hat Glimmer übernommen?

| DFlash-2 | Freitext | JSON |
|---|---:|---:|
| 7 | 4.830 / 50.361 (9,59 %) | 860 / 868 (99,08 %) |
| 15 | 4.926 / 99.869 (4,93 %) | 922 / 930 (99,14 %) |

Die Zähler stammen aus `draft_n_accepted` und `draft_n`. Auf Prosa lieferte die größere Prüflänge bei fast doppelt so vielen Vorschlägen nur 96 zusätzliche akzeptierte Tokens über unterschiedlich verlaufende Antworten. Das passt zur geringen Geschwindigkeit. Welche Kosten auf einzelne GPU-Operationen entfallen, wurde hier nicht gemessen.

## Vorab festgelegte Teilmenge von 20 Texten

| Arm | Decode-Token/s | Gesamtzeit in s | Abweichungen | Ersparnis zum Vulkan-Original |
|---|---:|---:|---:|---:|
| Vulkan-Original | 13,737 | 743,55 | 0/20 | Referenz |
| N-Gramm 12/48 | 14,281 | 722,90 | 3/20 | zurückgehalten |
| N-Gramm 3/4 | 13,860 | 661,16 | 20/20 | zurückgehalten |
| DFlash-2 · 7 | 12,102 | 819,10 | 20/20 | zurückgehalten |
| DFlash-2 · 15 | 5,772 | 1711,85 | 20/20 | zurückgehalten |

„Regulär“ wurde anhand der früheren HIP-Serie festgelegt. Die vier damaligen Sonderfälle wurden vor dem Vulkan-Lauf definiert. Die Teilmenge wurde nach Sichtung der neuen Ausgaben nicht verändert.

## Erste abweichende Tokenposition gegenüber Vulkan

Gezählt ab 1. Ein Stern kennzeichnet zusätzlich einen anderen Stoppgrund. Alle hier abweichenden Freitexte unterscheiden sich auch in den UTF-8-Bytes. Die [CSV](measurements.csv) enthält auch die erste Byteposition. In beiden JSON-Fällen stimmen alle Ausgaben überein.

| Text | N-Gramm 12/48 | N-Gramm 3/4 | DFlash-2 · 7 | DFlash-2 · 15 |
|---|---:|---:|---:|---:|
| V22R01 | gleich | 19 ⋆ | 19 ⋆ | 33 |
| V22R02 | gleich | 164 | 168 | 36 |
| V22R03 | gleich | 49 | 7 | 116 |
| V22R04 | gleich | 268 | 88 | 244 |
| V22R05 | gleich | 206 | 147 ⋆ | 34 |
| V22R06 | 50 | 252 | 50 | 50 |
| V22R07 | gleich | 112 | 51 | 120 |
| V22R08 | gleich | 157 | 108 | 61 |
| V22R09 | gleich | 122 | 53 | 53 |
| V22R10 | gleich | 102 | 182 | 51 |
| V22R11 | gleich | 79 | 36 | 79 |
| V22R12 | gleich | 18 | 65 | 18 |
| V22R13 | gleich | 72 | 129 | 159 |
| V22R14 | 139 | 112 | 112 | 112 |
| V22R15 | 96 | 14 | 93 | 93 |
| V22R16 | gleich | 64 | 64 | 64 |
| V22R17 | gleich | 39 | 39 | 39 |
| V22R18 | gleich | 317 | 13 | 13 |
| V22R19 | gleich | 39 | 29 | 29 |
| V22R20 | gleich | 136 | 180 | 13 |
| V22R21 | gleich | 329 | 127 | 14 |
| V22R22 | gleich | 178 | 130 | 130 |
| V22R23 | gleich | 325 | 96 | 219 |
| V22R24 | gleich | 40 | 40 | 34 |

## Wie gemessen wurde

- Windows, Ryzen AI Max+ 395 mit 128 GB und Radeon 8060S, LM Studio Vulkan-Paket 2.89.0, llama-server b4db4eb. Muse Glimmer 1.5 30B INT4 Q4_K und Metas DFlash-2 INT4 Q4_K. SHA-256 und Build-Angaben liegen in `plan.json` im Archiv.
- Identische Prompt-IDs, Greedy, Seed 2226, Kontext 8.192, kein Prompt-Cache. Je 1.024 Ausgabetokens als Obergrenze für Prosa und 1.536 für JSON. Acht Dreierblöcke Prosa und ein Zweierblock JSON mit rotierender Armreihenfolge. Ein frischer Server je Block und Arm mit fünf Aufwärmtokens. Die Reihenfolge ist nicht vollständig ausbalanciert.
- Die Decode-Rate ist das mit `predicted_ms` gewichtete Mittel von `predicted_per_second`. In allen 130 Fällen entspricht die Serverrate rechnerisch `1000 × (predicted_n − 1) / predicted_ms`. Die erste Vorhersage fällt in die Prompt-Verarbeitung. Die Gesamtzeit summiert lokale HTTP-Anfragen einschließlich Eingabeverarbeitung und Antwortübertragung. Laden, Aufwärmen und Neustarts zählen nicht zur Antwortzeit.
- Eine Ersparnis wird nur für ein vollständiges Panel mit identischen Token-IDs, UTF-8-Bytes und Stoppgründen ohne Kontextkürzung ausgewiesen. Sie beträgt 100 × (1 − Zeit des Arms / Zeit des Vulkan-Originals). Negative Werte bedeuten Mehrzeit. Keine nachträgliche Auswahl passender Antworten.
- **HIP und Vulkan bleiben getrennt.** Das Vulkan-Original wich bei 24 von 24 Freitexten von der historischen HIP-Referenz ab. Beide JSON-Ausgaben stimmten überein. Die [HIP-Ergebnisse](../../README.md) verwenden eine eigene Zeitmessung und ein eigenes Original. Es gibt keinen direkten Geschwindigkeitsvergleich von V12 oder V22 mit DFlash-2. Die Ursache der Abweichungen innerhalb von Vulkan ist offen. Es gab keinen vollständigen zweiten Basislauf zur Messung der Eigenstreuung.
- Die Messung beschreibt diese öffentlichen Entwicklungsaufgaben auf einem Gerät. Eine Einzelmessung pro Arm und Aufgabe belegt weder stabile 20 Token/s noch allgemeine Qualitätsgleichheit.

## Vollständigkeit und Unterbrechungen

[Zehn kurze Funktionstests](smoke.json) mit bis zu 32 Tokens liefen vor der Hauptserie. Sie sind getrennt. Die Hauptserie lief mit `--minutes 300` und allen fünf Armen. Einschließlich der Wiederaufnahmen dauerte sie rund zwei Stunden. Das Zeitlimit gilt technisch pro Aufruf.

53 Serverstarts ergaben 45 vollständige Block-Arm-Kombinationen. Acht Starts wurden durch die RAM-Grenze unterbrochen. Bei V22R23 im Block 7 mit DFlash-2 · 15 stoppte die Überwachung während der Antwort. 111 abgeschlossene Fälle wurden bytegleich übernommen. Der ganze betroffene Dreierblock wurde neu gestartet. Die [erste Messung von V22R22](interrupted.json) blieb separat erhalten (49,75 s gegenüber 50,11 s im vollständigen Block, gleiche Tokenfolge). Sie zählt nicht doppelt. Sieben weitere Starts scheiterten beim Laden im JSON-Block, einmal für das Original, zweimal für N-Gramm 12/48 und viermal für N-Gramm 3/4. Die RAM- und Commit-Grenzen blieben bei 10 GiB. Die kleinste im Drei-Sekunden-Protokoll beobachtete SSD-Reserve betrug 17,20 GiB.

## Auswertung reproduzieren

[Messarchiv](records.zip) mit Plan und 130 JSON-Dateien. Die Dateien enthalten Antworttexte, Token-IDs, Server-Timings, Stoppinformationen und Wandzeiten. Rechnerpfade und lokale Serverlogs sind ausgeschlossen. `exact` im Archiv prüft gegen die alte HIP-Referenz. `exact_vs_vulkan` in der CSV prüft gegen das jeweilige Vulkan-Original. Die CSV lässt fehlende Draft-Zähler leer.

Im Repository-Stamm mit Python 3.10 oder höher ausführen.

```sh
python -m zipfile -e results/vulkan/records.zip ../vulkan-public
python summarize.py ../vulkan-public
python summarize.py ../vulkan-public --json
```

Der letzte Befehl erzeugt den Inhalt von [summary.json](summary.json). Archiv-SHA-256 `701111d7fd0cca441cfbfe8da76cdd7ff2bd84ff8857cd658072663cf5789687`.
