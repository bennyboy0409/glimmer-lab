# Externer Vergleich auf denselben Aufgaben

**Abgeschlossen am 27.12.2026.** [Alle fünf Arme, Abweichungen und Messdaten](../results/vulkan/). Der folgende Plan dokumentiert den Stand vor der Messung. Die Präzisierung nach dem Smoke-Test legt die abschließende Decode-Metrik fest.

**Stand vor dem ersten GPU-Lauf.** Die bisherigen Messungen liefen unter HIP. Für den neuen Vergleich liegt lokal die Vulkan-Version von llama-server aus LM Studio 2.89.0 (b4db4eb) vor. Der Server meldete eine Radeon 8060S und unterstützt die benötigten Optionen. Der erste Ressourcentest stoppte vor dem Laden des Modells. Der folgende Plan beschreibt den neuen Versuch.

[Meta](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B-GGUF/tree/main) liefert einen eigenen DFlash-2-Drafter für das Zielmodell. [Pondhouse](https://www.pondhouse-data.com/blog/muse-glimmer-1-5-local-128gb-benchmark) berichtet für deutsche Prosa bei Temperatur 0 unter Linux/Vulkan 14,4 Token/s ohne Drafter, 16,7 mit n_max 7 und 11,1 mit n_max 15. Die 44,8 Token/s stammen aus englischem Code. Andere Aufgaben, Laufzeiten und Messmethoden verhindern eine Rangfolge gegenüber unseren HIP-Läufen.

## Anpassungen vor dem ersten Modellstart

- Für diese begrenzte Serie wurde die SSD-Reserve auf Wunsch des Geräteinhabers von 21 auf 10 GiB gesenkt. Das Zielmodell liegt lokal vor, die zusätzliche Drafter-Datei belegt 1.883.980.192 Bytes. Bei höchstens 10 GiB freiem Speicherplatz wird abgebrochen. Freier RAM und verfügbarer Commit bleiben jeweils bei mindestens 10 GiB. Während des Serverbetriebs werden diese Werte alle drei Sekunden geprüft. Keine automatische Löschung.
- Der Drafter ist Metas dflash-Muse-Glimmer-1.5-30B-INT4-Q4_K.gguf mit SHA-256 f60ab6dee1087d830cea161e8b9aa0190fe4e1dd857a78caa892aa2664f461d2. Zielmodell und Drafter werden vor jedem Studienstart verifiziert.
- Die Decode-Rate pro Arm wird aus den Server-Timings als 1000 × Summe predicted_n / Summe predicted_ms berechnet. Dadurch tragen lange Antworten proportional zur Messzeit bei. Auch bei abweichenden Antworten wird diese Rate gezeigt. Diese Zählweise ist nicht mit der historischen HIP-Rate gleichzusetzen.
- Zum Vulkan-Original werden Aufgaben-ID, Position im Panel sowie erste abweichende Token- und Byteposition ab 1 berichtet. Auch abweichende Stopps, fehlende IDs und Kürzungen sperren die Zeitersparnis des betroffenen Arms im jeweiligen Panel. Abweichungen zur alten HIP-Referenz werden zusätzlich separat aufgeführt. Prosa und JSON bleiben getrennt. Es gibt keine hardwareübergreifenden Gewinnquoten.
- Der 32-Token-Funktionstest umfasst eine Prosa- und eine JSON-Aufgabe je Arm. Er dient der Prüfung der Laufzeit und der Antworten. Abweichungen zur HIP-Historie werden dokumentiert. Die Entscheidung über Ausgabeidentität innerhalb von Vulkan erfolgt gegen die neue Referenz. Die Hauptserie hat ein Zeitlimit von 300 Minuten. Sie enthält alle fünf Arme auch bei negativen Befunden.

## Präzisierung nach dem Smoke-Test, vor der Hauptserie

Im 32-Token-Test meldet der Vulkan-Server beim ersten Text 32 predicted_n, 2.184,575 ms und 14,1904 Token/s. Die ausgegebene Rate entspricht 31 zeitlich erfassten Schritten. Der erste Token gehört bei diesem Build zur Eingabeverarbeitung. Daher wird die direkt gelieferte Rate predicted_per_second je Aufgabe mit deren predicted_ms gewichtet. Die ursprüngliche Formel bleibt im JSON unter count_over_time_tps erhalten. Für die Zeitersparnis gilt unverändert die gemessene Gesamtzeit. Der Vulkan-Basislauf weicht schon bei Token 5 von der früheren HIP-Antwort ab. Maßgeblich für die neuen Paarvergleiche ist ausschließlich das Vulkan-Original.

Der kurze df7-Test lag bei 2,43 Server-Token/s. Ein 185-Sekunden-Timeout könnte lange Antworten gerade bei langsamen Verfahren ausschließen. Deshalb gilt für alle Arme dieselbe Obergrenze von 1.200 Sekunden je HTTP-Anfrage, begrenzt durch die Restzeit der 300-Minuten-Serie. Die Zahl der Tokens, Methodenauswahl und Wertung bleiben gleich. Die kurzen Läufe zählen nicht zur Messreihe.

## Vorab festgelegter Ablauf

Die 24 Freitexte und zwei JSON-Aufgaben getrennt auswerten. Zuerst ein kurzer Funktionstest mit 32 Tokens, anschließend je ein frischer Server pro Block und Arm in rotierender Reihenfolge. In allen Armen dieselben eingerenderten Prompts, Greedy, keine Wiederverwendung des Prompt-Caches, dieselbe GGUF-Prüfsumme und 8.192 Kontextpositionen. Für DFlash-2 die INT4-Q4_K-Datei aus dem verlinkten Meta-Repository verwenden. Die N-Gramm-Diagnose wurde vor dem Lauf betrachtet. ng3 ist explorativ.

```sh
python benchmark.py --server PATH_TO_LLAMA_SERVER --model TARGET_GGUF --draft DRAFT_GGUF --arms base ng12 ng3 df7 df15 --out ../smoke --smoke
python benchmark.py --server PATH_TO_LLAMA_SERVER --model TARGET_GGUF --draft DRAFT_GGUF --arms base ng12 ng3 df7 df15 --out ../run --minutes 300
python summarize.py ../run
```

Ohne Drafter die Option --draft und die beiden df-Arme weglassen. Pro Lauf ein neues Verzeichnis wählen. Die Messung erfordert lokale Dateien, reale Hardware und ausreichend Speicher. STOP im Ausgabeverzeichnis wird zwischen Aufgaben geprüft. Der lokale HTTP-Server wird nur für die Messung gestartet und anschließend beendet. Die Logs können lokale Pfade enthalten und gehören nicht in dieses Repository.

Verglichen wird die Summe der vollständigen Antwortzeiten je Arm gegen den neuen Vulkan-Basislauf. Die Zeiten umfassen den lokalen HTTP-Aufruf. Die Server-Timings werden separat gespeichert. Abweichungen bei Textbytes, sichtbaren IDs, Endverhalten oder abgeschnittenen Kontexten sind auszuweisen. Das Stoppsignal ist im Server nicht immer als Token sichtbar. Ein abweichendes Vulkan-Original verbietet eine Gleichheitsaussage zur HIP-Referenz. Keine Verrechnung von Vulkan-Wandzeit mit historischen HIP-Zeiten.

## Was bereits offline geprüft wurde

Das unabhängige Python-Programm bildet die rückwärts gerichtete Suche von [common_ngram_simple_draft](https://github.com/ggml-org/llama.cpp/blob/master/common/ngram-map.cpp) nach. Prompt und bereits erzeugte Referenz-Tokens bilden die Historie. Erst danach wird der Vorschlag mit der bekannten Fortsetzung verglichen. Eine Gruppe übernimmt den korrekten Anfang und ein weiteres Referenz-Token. Die tatsächliche Server-Implementierung kann Gruppen anders begrenzen.

| Suchlänge / Vorschlagslänge | 20 reguläre Texte, passende Tokens / vorgeschlagene Tokens | 2 JSON-Aufgaben |
|---|---:|---:|
| 12 / 48 | 103 / 288 | keine Vorschläge |
| 3 / 4 | 256 / 1.234 | 390 / 568 |
| 4 / 8 | 187 / 846 | 251 / 1.103 |

Zahlen zählen akzeptierbare Präfixe unter den Annahmen der Diagnose. Dieses Verfahren misst weder Hardwarezeit noch die Leistung eines DFlash-Drafters.


## Nachtrag zum Folgetest

Die obige Serie mit 130 Antworten lief mit 10 GiB RAM-Reserve. Für den späteren [Vier-Aufgaben-Vergleich](../results/layout/) wurde die RAM-Reserve auf Wunsch des Geräteinhabers auf 2 GiB gesenkt. Die SSD- und Commit-Grenzen blieben bei 10 GiB. Der ursprüngliche Code ist im [Stand vor der Hauptserie](https://github.com/bennyboy0409/glimmer-lab/tree/0a497f986b626073dccfe09ffa34b451963daac2) erhalten.
