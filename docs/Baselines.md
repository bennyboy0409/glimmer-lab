# Externer Vergleich auf denselben Aufgaben

**Stand vor dem ersten GPU-Lauf.** Die bisherigen Messungen liefen unter HIP. Für den neuen Vergleich liegt lokal die Vulkan-Version von llama-server aus LM Studio 2.89.0 (b4db4eb) vor. Der Server meldete eine Radeon 8060S und unterstützt die benötigten Optionen. Der Ressourcentest stoppte vor dem Laden des Modells. Die DFlash-Gewichte fehlen lokal. Keine Ergebnisse aus diesem Server werden als gemessen ausgewiesen.

[Meta](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B-GGUF/tree/main) liefert einen eigenen DFlash-2-Drafter für das Zielmodell. [Pondhouse](https://www.pondhouse-data.com/blog/muse-glimmer-1-5-local-128gb-benchmark) berichtet für deutsche Prosa bei Temperatur 0 unter Linux/Vulkan 14,4 Token/s ohne Drafter, 16,7 mit n_max 7 und 11,1 mit n_max 15. Die 44,8 Token/s stammen aus englischem Code. Andere Aufgaben, Laufzeiten und Messmethoden verhindern eine Rangfolge gegenüber unseren HIP-Läufen.

## Vorab festgelegter Ablauf

Die 24 Freitexte und zwei JSON-Aufgaben getrennt auswerten. Zuerst ein kurzer Funktionstest mit 32 Tokens, anschließend je ein frischer Server pro Block und Arm in rotierender Reihenfolge. In allen Armen dieselben eingerenderten Prompts, Greedy, keine Wiederverwendung des Prompt-Caches, dieselbe GGUF-Prüfsumme und 8.192 Kontextpositionen. Für DFlash-2 die INT4-Q4_K-Datei aus dem verlinkten Meta-Repository verwenden. Die N-Gramm-Diagnose wurde vor dem Lauf betrachtet. ng3 ist explorativ.

```sh
python benchmark.py --server PATH_TO_LLAMA_SERVER --model TARGET_GGUF --draft DRAFT_GGUF --arms base ng12 ng3 df7 df15 --out ../smoke --smoke
python benchmark.py --server PATH_TO_LLAMA_SERVER --model TARGET_GGUF --draft DRAFT_GGUF --arms base ng12 ng3 df7 df15 --out ../run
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
