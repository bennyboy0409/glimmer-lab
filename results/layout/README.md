# Kann eine Vorlage einen großen Drafter schlagen?

27. Dezember 2026 · [Review in einer Datei](REVIEW.md) · [Einzelmessungen](cases.csv) · [Summen](totals.csv) · [Antworten und Token-IDs](records.json) · [Prüfprogramm](check.py) · [Beiträge zum Projekt](../../docs/Contributions.md)

**Bei vier gezielten Umwandlungen von Tabellen in JSON Lines ja.** Der direkte Vorlagenlauf brauchte 19,58 Sekunden für alle vier Aufgaben. Beide DFlash-2-Läufe lagen bei rund 43,5 Sekunden. Alle fünf Arme lieferten bei jeder Aufgabe dieselben Token-IDs einschließlich EOT, dieselben UTF-8-Bytes und denselben Stoppgrund. Die Prüfung aller 88 Zeilen pro Arm bestätigte die Feldreihenfolge, Werte und Datentypen.

## Messung auf der Radeon 8060S

| Schnittstelle | Verfahren | Decode-Token/s | Gesamtzeit | Ersparnis zur eigenen Basis | Korrekt |
|---|---|---:|---:|---:|---:|
| llama-server | Original | 13,70 | 140,22 s | Referenz | 4/4 |
| llama-server | DFlash-2, maximal 7 | 49,16 | 43,55 s | 68,95 % | 4/4 |
| llama-server | DFlash-2, maximal 15 | 48,69 | 43,48 s | 68,99 % | 4/4 |
| Direkter Aufruf | Original | 13,81 | 138,42 s | Referenz | 4/4 |
| Direkter Aufruf | Eine Musterzeile, bis zu 128 Vorschläge | **129,35** | **19,58 s** | **85,85 %** | **4/4** |

Beide Wege nutzen dieselbe Vulkan-Laufzeit aus LM Studio 2.89.0, dasselbe Muse Glimmer 1.5 30B INT4 Q4_K, Greedy, 8.192 Kontextpositionen und maximal 1.536 Ausgabetokens. Die Eingabematrix wurde für beide Wege auf Vulkan0 gelegt. Modellladen und Aufwärmen liegen außerhalb der Zeitmessung. Es handelt sich um einzelne Durchläufe. Unterschiede in der Reihenfolge, die HTTP-Schnittstelle, das Leeren des Caches und die Behandlung der ersten Ausgabe verhindern einen isolierten Vergleich der Algorithmen. Jede Ersparnis verwendet ausschließlich die eigene Referenz.

Der Server liefert die mit der Decode-Zeit gewichtete Rate aus seinen Timings, einschließlich des Schlusszeichens nach der ersten Vorhersage. Der direkte Aufruf zählt sichtbare Tokens nach dem ersten bis zum Stopp, ohne das Stopptoken als sichtbaren Text zu zählen. Gesamtzeit bedeutet im Server die vollständige lokale Anfrage, im direkten Aufruf die Zeit ab Verarbeitung der vorbereiteten Eingabe bis zum Stopp. Für den direkten Aufruf werden Kontextleerung und die Kontrolle der bereits tokenisierten Eingabe vor der Uhr ausgeführt. Die Wandzeit ist für die praktische Einordnung wichtiger als eine isolierte Spitzenrate.

## Wie der Unterschied entsteht

Die erste vollständige JSON-Zeile zeigt Schlüssel, Trennzeichen und die Zuordnung der Eingabefelder. Das Programm ersetzt die Werte durch Platzhalter, wenn die erste Eingabezeile mindestens drei unterschiedliche Felder hat und jedes genau einmal in der Vorlage vorkommt. Mit den nächsten Datenzeilen baut es einen Vorschlag für die Fortsetzung. Die bereits bestätigten Tokens müssen zum Anfang des Vorschlags passen. Andernfalls verwirft der Decoder die Vorlage. Als Reserve bleibt das bisherige Verfahren mit zwei Beispielzeilen.

Glimmer prüft mit allen Schichten bis zu 128 Vorschläge gemeinsam. Beim ersten Fehler wird die tatsächliche Entscheidung des Zielmodells ausgegeben und der nicht bestätigte Cache-Suffix entfernt. So wurden 1.749 von 1.753 vorgeschlagenen Tokens übernommen. Für den JSON-Pfad ist kein neuronaler Drafter nötig. Das gemessene Forschungsprogramm initialisierte den V22-Kopf vor der Zeitmessung für andere Betriebsarten. Dieser Kopf wurde im gemessenen Vorlagenpfad nie aufgerufen.

| Teilmenge | Server-Original | DFlash-2 · 7 | DFlash-2 · 15 | Direkt-Original | Vorlage |
|---|---:|---:|---:|---:|---:|
| Zwei bekannte Aufgaben | 74,77 s | 24,45 s | 23,31 s | 73,65 s | 10,34 s |
| Zwei neue Formate | 65,45 s | 19,09 s | 20,17 s | 64,77 s | 9,24 s |

Die beiden neuen Aufgaben wurden nach der Entwicklung des Verfahrens und vor ihrer ersten Ausführung festgelegt. Sie ändern Sprache, Feldnamen, Feldreihenfolge, Trennzeichen und Zeilenzahl. Die Aufgaben sind synthetisch und eng verwandt. Vier Aufgaben liefern keine allgemeine Rangfolge für JSON, Programmierung oder freie Generierung. Für rein mechanische Umwandlungen ist auch ein gewöhnlicher Parser eine sinnvolle, hier ungemessene Alternative.

## Was DFlash-2 anders macht

[Meta](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B-GGUF) stellt das Modell und einen INT4-Drafter bereit. [Inco beschreibt DFlash-2](https://inco.ai/blog/dflash2/) als paralleles Vorschlagsverfahren. In der offenen [Modellimplementierung](https://github.com/ggml-org/llama.cpp/blob/master/src/models/dflash.cpp) und der [Vorschlagslogik](https://github.com/ggml-org/llama.cpp/blob/master/common/speculative.cpp) werden Zielmodellzustände zusammengeführt und Übergänge zwischen möglichen Tokens eines Blocks bewertet. Die verlinkten Entwicklungsquellen können vom installierten Build abweichen. Metas eigene [muse-inference-Laufzeit](https://github.com/meta-models/muse-inference) wurde anhand der Quellen untersucht. Getestet wurde der Windows-Vulkan-Pfad in llama.cpp.

Die [lokal gelesenen GGUF-Metadaten](meta.json) nennen die Ebenen 2, 14, 26, 38 und 50, fünf Drafter-Blöcke, Blockgröße 16, Selektorrang 256 und 16 Kandidaten. 81 gespeicherte Tensoren enthalten 2.772.159.744 Elemente. Eigene Eingabe- und Ausgabematrizen fehlen im Drafter, der entsprechende Pfad kann diese vom Zielmodell übernehmen. V22 now hat 39.342.082 trainierbare Parameter. Das Verhältnis der beiden Zählwerte beträgt rund 70,5 zu 1. Es beschreibt weder Dateigröße noch gleiche Leistungsfähigkeit. Die Vorlage überträgt das Prinzip der gemeinsamen Prüfung vieler Positionen auf eine engere Aufgabe. Sie kombiniert keine DFlash-Gewichte mit V22.

## Fehlversuche und Kontrollen

Die ersten Ladevorgänge wurden kurz vor Abschluss abgebrochen. Ein Versuch mit Memory Mapping unterschritt kurzzeitig die damalige 10-GiB-RAM-Reserve und wurde gestoppt. Erst die GPU-Platzierung der Eingabematrix mit direktem Dateizugriff lieferte einen stabilen Start. Im späteren Vierer-Vergleich galt eine RAM-Reserve von 2 GiB. Freie SSD und Commit-Reserve blieben bei 10 GiB.

Die frühere Variante mit zwei bestätigten Zeilen und 64 Vorschlägen steht in [Pilot](pilot.csv) und [Wiederholung](rep.csv). Für diese Diagnose wurde das einzelne finale Server-EOT bei EOS vor dem Vergleich der sichtbaren Tokens entfernt. Die vier Hauptaufgaben vergleichen die vollständigen ID-Listen einschließlich des explizit gespeicherten EOT.

Der lineare V22-Kopf auf Vulkan wich auf V22R02, V22R03 und V22R06 ab Token 36, 123 und 50 vom direkt gestarteten Original ab. Eine erneute Einzelberechnung bei kleinem Logit-Abstand löste auf V22R02 29 Wiederholungen aus. Der Text wich weiterhin ab Token 36 ab. Für diese Freitextläufe wird keine Ersparnis ausgewiesen. Die Ursache der numerischen Unterschiede ist nicht abschließend geklärt.

## Selbst prüfen

```sh
python results/layout/check.py
python results/layout/inputs.py ../layout-input
python results/layout/analyse_meta.py PATH_TO_DFLASH_GGUF
```

Der erste Aufruf prüft die gespeicherten Vergleiche ohne GPU. Der zweite erzeugt eine neue Eingabemappe. Der dritte liest nur das Verzeichnis und die Metadaten einer separat bezogenen Datei. Die [Umgebungsdaten](environment.json) enthalten Eingabe-IDs, Schalter und Prüfsummen. [Auszug aus dem Versuch](layout_excerpt.cpp) und [eigenständige C++-Fassung für den Tabellenpfad](layout_only.cpp) sind getrennt. Die eigenständige Fassung wurde nach dem Vergleich aus dem Forschungsprogramm abgeleitet. Zur Ausführung benötigt sie passende llama.cpp- und GGML-Header samt Vulkan-Bibliotheken. Die Server- und Direktläufe sind keine Messung der Meta-Linux-Laufzeit.

## HIP-Freitext und Abschluss am 27.12.2026

Drei vollständige Freitexte, jeweils einmal pro Arm, identische Token-IDs, Bytes und Stopps. Original 12,754 Token/s, V22 now 15,678 und Kombination 15,691. Die neue Gewichtung sparte gegenüber V22 0,083 % Decode-Zeit und 0,175 % Gesamtzeit. Sie verfehlte die vorab gesetzte Schwelle von 1 %. V22 bleibt Referenz. [HIP-Einzelfälle](hip_cases.csv) und [Summen](hip_totals.json).

Vier JSON-Lines-Aufgaben mit insgesamt 88 Zeilen, alle fünf Arme korrekt und identisch. Direkte Vorlage 19,583 statt 138,424 s, DFlash-2 mit 15 über Server 43,481 statt 140,223 s. Jeweils eigene Baseline. Der separat extrahierte Quelltext layout_only.cpp wurde vor dem Transport des Rechners nicht eigenständig kompiliert. Gemessen wurde probe.exe. Der [gemessene Programmquelltext](probe.cpp) und die Pläne für [Original](orig4.plan) und [Vorlage](early4.plan) dokumentieren den genauen Zeitmessbereich. Für den vollständigen Mischbetrieb fehlen im öffentlichen Export interne Header und Trainingsgewichte. Die Python-Nachrechnung der Messdaten benötigt diese nicht.
