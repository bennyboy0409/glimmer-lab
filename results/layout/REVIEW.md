# Glimmer Lab · Review vom 27. Dezember 2026

[GitHub mit Rohdaten, Prüfprogramm und Quellcode](https://github.com/bennyboy0409/glimmer-lab/tree/main/results/layout)


**Auf vier Tabellenaufgaben erzeugte die verifizierte Vorlage die JSON-Lines-Ausgaben schneller als DFlash-2.** Der direkte Vorlagenlauf brauchte 19,58 Sekunden für alle vier Aufgaben. Beide DFlash-2-Läufe lagen bei rund 43,5 Sekunden. Alle fünf Arme lieferten bei jeder Aufgabe dieselben Token-IDs einschließlich EOT, dieselben UTF-8-Bytes und denselben Stoppgrund. Die Prüfung aller 88 Zeilen pro Arm bestätigte die Feldreihenfolge, Werte und Datentypen.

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

Die [lokal gelesenen GGUF-Metadaten](https://github.com/bennyboy0409/glimmer-lab/blob/main/results/layout/meta.json) nennen die Ebenen 2, 14, 26, 38 und 50, fünf Drafter-Blöcke, Blockgröße 16, Selektorrang 256 und 16 Kandidaten. 81 gespeicherte Tensoren enthalten 2.772.159.744 Elemente. Eigene Eingabe- und Ausgabematrizen fehlen im Drafter, der entsprechende Pfad kann diese vom Zielmodell übernehmen. V22 now hat 39.342.082 trainierbare Parameter. Das Verhältnis der beiden Zählwerte beträgt rund 70,5 zu 1. Es beschreibt weder Dateigröße noch gleiche Leistungsfähigkeit. Die Vorlage überträgt das Prinzip der gemeinsamen Prüfung vieler Positionen auf eine engere Aufgabe. Sie kombiniert keine DFlash-Gewichte mit V22.

## Fehlversuche und Kontrollen

Die ersten Ladevorgänge wurden kurz vor Abschluss abgebrochen. Ein Versuch mit Memory Mapping unterschritt kurzzeitig die damalige 10-GiB-RAM-Reserve und wurde gestoppt. Erst die GPU-Platzierung der Eingabematrix mit direktem Dateizugriff lieferte einen stabilen Start. Im späteren Vierer-Vergleich galt eine RAM-Reserve von 2 GiB. Freie SSD und Commit-Reserve blieben bei 10 GiB.

Die frühere Variante mit zwei bestätigten Zeilen und 64 Vorschlägen steht in [Pilot](https://github.com/bennyboy0409/glimmer-lab/blob/main/results/layout/pilot.csv) und [Wiederholung](https://github.com/bennyboy0409/glimmer-lab/blob/main/results/layout/rep.csv). Für diese Diagnose wurde das einzelne finale Server-EOT bei EOS vor dem Vergleich der sichtbaren Tokens entfernt. Die vier Hauptaufgaben vergleichen die vollständigen ID-Listen einschließlich des explizit gespeicherten EOT.

Der lineare V22-Kopf auf Vulkan wich auf V22R02, V22R03 und V22R06 ab Token 36, 123 und 50 vom direkt gestarteten Original ab. Eine erneute Einzelberechnung bei kleinem Logit-Abstand löste auf V22R02 29 Wiederholungen aus. Der Text wich weiterhin ab Token 36 ab. Für diese Freitextläufe wird keine Ersparnis ausgewiesen. Die Ursache der numerischen Unterschiede ist nicht abschließend geklärt.

## Selbst prüfen

```sh
python results/layout/check.py
python results/layout/inputs.py ../layout-input
python results/layout/analyse_meta.py PATH_TO_DFLASH_GGUF
```

Der erste Aufruf prüft die gespeicherten Vergleiche ohne GPU. Der zweite erzeugt eine neue Eingabemappe. Der dritte liest nur das Verzeichnis und die Metadaten einer separat bezogenen Datei. Die [Umgebungsdaten](https://github.com/bennyboy0409/glimmer-lab/blob/main/results/layout/environment.json) enthalten Eingabe-IDs, Schalter und Prüfsummen. [Auszug aus dem Versuch](https://github.com/bennyboy0409/glimmer-lab/blob/main/results/layout/layout_excerpt.cpp) und [eigenständige C++-Fassung für den Tabellenpfad](https://github.com/bennyboy0409/glimmer-lab/blob/main/results/layout/layout_only.cpp) sind getrennt. Die eigenständige Fassung wurde nach dem Vergleich aus dem Forschungsprogramm abgeleitet. Zur Ausführung benötigt sie passende llama.cpp- und GGML-Header samt Vulkan-Bibliotheken. Die Server- und Direktläufe sind keine Messung der Meta-Linux-Laufzeit.

## HIP-Freitext und Abschluss am 27.12.2026

Drei vollständige Freitexte, jeweils einmal pro Arm, identische Token-IDs, Bytes und Stopps. Original 12,754 Token/s, V22 now 15,678 und Kombination 15,691. Die neue Gewichtung sparte gegenüber V22 0,083 % Decode-Zeit und 0,175 % Gesamtzeit. Sie verfehlte die vorab gesetzte Schwelle von 1 %. V22 bleibt Referenz. [HIP-Einzelfälle](https://github.com/bennyboy0409/glimmer-lab/blob/main/results/layout/hip_cases.csv) und [Summen](https://github.com/bennyboy0409/glimmer-lab/blob/main/results/layout/hip_totals.json).

Vier JSON-Lines-Aufgaben mit insgesamt 88 Zeilen, alle fünf Arme korrekt und identisch. Direkte Vorlage 19,583 statt 138,424 s, DFlash-2 mit 15 über Server 43,481 statt 140,223 s. Jeweils eigene Baseline. Der separat extrahierte Quelltext layout_only.cpp wurde vor dem Transport des Rechners nicht eigenständig kompiliert. Gemessen wurde probe.exe. Der [gemessene Programmquelltext](https://github.com/bennyboy0409/glimmer-lab/blob/main/results/layout/probe.cpp) und die Pläne für [Original](https://github.com/bennyboy0409/glimmer-lab/blob/main/results/layout/orig4.plan) und [Vorlage](https://github.com/bennyboy0409/glimmer-lab/blob/main/results/layout/early4.plan) dokumentieren den genauen Zeitmessbereich. Für den vollständigen Mischbetrieb fehlen im öffentlichen Export interne Header und Trainingsgewichte. Die Python-Nachrechnung der Messdaten benötigt diese nicht.


## Verantwortlichkeiten

This is an AI-assisted research and engineering project led by Benedek. The links document what was implemented and measured. They do not independently authenticate who typed a line of code.

| Benedek’s contribution | Where it affected the work |
|---|---|
| Proposed applying the idea of expert routing to blocks of a dense model and learning which computations can be omitted from full-model runs. | [Routing experiments and failure analysis](https://github.com/bennyboy0409/glimmer-lab/blob/main/docs/Methode.md). Aggressive skipping lost 44 correct answers in 144 development cases. |
| Required comparison to the unchanged model, full responses, separate quality dimensions, and explicit treatment of quality preservation as a hypothesis. | [Frozen replication plan](https://github.com/bennyboy0409/glimmer-lab/blob/main/docs/V22-plan.md) and [HIP records](https://github.com/bennyboy0409/glimmer-lab/tree/main/data/measurements.csv). The per-category quality target remains open. |
| Directed experiments on token features, a dynamic vocabulary, multi-token prediction and flexible verification. | [Token gating](https://github.com/bennyboy0409/glimmer-lab/tree/main/src/token_gate.cpp) and [tree verification](https://github.com/bennyboy0409/glimmer-lab/tree/main/src/verify_tree.cpp). These excerpts illustrate the implementation choices made by the coding agents. |
| Took up the external reviewer's suggestion to benchmark available alternatives. Required all five arms, disclosed mismatches, separate backend baselines and publication regardless of which method won. | [Pre-run commit](https://github.com/bennyboy0409/glimmer-lab/commit/17625587112f03e598a6a3f6d14dd34bfafc00e2) and [all 130 Vulkan measurements](https://github.com/bennyboy0409/glimmer-lab/tree/main/results/vulkan/). |
| Requested a technical comparison of the larger DFlash-2 drafter and our smaller approach, and a test combining block verification with our own work. | [Source analysis and four-task follow-up](https://github.com/bennyboy0409/glimmer-lab/tree/main/results/layout/). The structured branch uses a rule, so its result cannot be credited to a miniature neural network. |

The AI agents translated these directions into mathematical choices, wrote and debugged the code, prepared datasets, trained the prediction heads, operated the benchmarks and produced the statistical analyses and documentation. Benedek directed the research questions, priorities and evaluation decisions. These contributions do not imply sole implementation or invention of speculative decoding.


## JSON Lines · alle 20 Messungen

```csv
id,arm,baseline,wall,decode_seconds,steps,rate,stop,exact,first_token,first_byte,correct,same_server_base,proposed,accepted,sha256
R12DE1,base,base,36.47034120000899,35.097998,480.0,13.675993713373625,eos,True,,,True,True,0,0,03476c9a36157b64b9ccbb0c5961a8bc482d1242e7b97fe8f1b3a038b24e08ec
R12HU6,base,base,38.30017130001215,36.846311,503.99999999999994,13.678438528079512,eos,True,,,True,True,0,0,7f0201544b376af1d576f9f63910e47a585ac815e5af0bbf51392d37de944ddc
TESTEN,base,base,25.431562400015537,24.347217,336.0,13.800345230422023,eos,True,,,True,True,0,0,6b3a60c93b0b329d4b290ed48ec5a014e1fe6a8cf780744e167e63b37c09fed7
TESTDE,base,base,40.02087190002203,38.585522,528.0,13.683888998573092,eos,True,,,True,True,0,0,99d12e343bc781cd96fa9697e49f6754796cea9c78d4fda84cd073536eb1d4d8
R12DE1,df7,base,10.420000100042671,8.993199,480.0,53.373666033632745,eos,True,,,True,True,427,419,03476c9a36157b64b9ccbb0c5961a8bc482d1242e7b97fe8f1b3a038b24e08ec
R12HU6,df7,base,14.034098799980711,12.210522999999998,503.99999999999994,41.27587327750007,eos,True,,,True,True,448,440,7f0201544b376af1d576f9f63910e47a585ac815e5af0bbf51392d37de944ddc
TESTEN,df7,base,7.715642199967988,6.491112,336.0,51.763087742131084,eos,True,,,True,True,308,292,6b3a60c93b0b329d4b290ed48ec5a014e1fe6a8cf780744e167e63b37c09fed7
TESTDE,df7,base,11.37594529998023,9.893737999999999,528.0,53.36708936501048,eos,True,,,True,True,469,461,99d12e343bc781cd96fa9697e49f6754796cea9c78d4fda84cd073536eb1d4d8
R12DE1,df15,base,11.310821700026281,9.895828,480.0,48.50528929969276,eos,True,,,True,True,450,450,03476c9a36157b64b9ccbb0c5961a8bc482d1242e7b97fe8f1b3a038b24e08ec
R12HU6,df15,base,11.99597889999859,10.51067,504.0,47.95127237369264,eos,True,,,True,True,480,472,7f0201544b376af1d576f9f63910e47a585ac815e5af0bbf51392d37de944ddc
TESTEN,df15,base,8.134857599972747,6.909888,336.00000000000006,48.62596904609743,eos,True,,,True,True,315,315,6b3a60c93b0b329d4b290ed48ec5a014e1fe6a8cf780744e167e63b37c09fed7
TESTDE,df15,base,12.03902329999255,10.635918,528.0,49.64310555985858,eos,True,,,True,True,495,495,99d12e343bc781cd96fa9697e49f6754796cea9c78d4fda84cd073536eb1d4d8
R12DE1,orig4,orig4,35.9638131,34.7069655,479,13.801264187155745,eos,True,,,True,True,0,0,03476c9a36157b64b9ccbb0c5961a8bc482d1242e7b97fe8f1b3a038b24e08ec
R12HU6,orig4,orig4,37.6900162,36.3722185,503,13.829236179255878,eos,True,,,True,True,0,0,7f0201544b376af1d576f9f63910e47a585ac815e5af0bbf51392d37de944ddc
TESTEN,orig4,orig4,25.387774,24.3577393,335,13.753328906020437,eos,True,,,True,True,0,0,6b3a60c93b0b329d4b290ed48ec5a014e1fe6a8cf780744e167e63b37c09fed7
TESTDE,orig4,orig4,39.3824736,38.0759062,527,13.840773670148394,eos,True,,,True,True,0,0,99d12e343bc781cd96fa9697e49f6754796cea9c78d4fda84cd073536eb1d4d8
R12DE1,early4,orig4,4.7708622,3.5163072,479,136.22245519390341,eos,True,,,True,True,457,456,03476c9a36157b64b9ccbb0c5961a8bc482d1242e7b97fe8f1b3a038b24e08ec
R12HU6,early4,orig4,5.5696898,3.8959512,503,129.10839334948548,eos,True,,,True,True,480,479,7f0201544b376af1d576f9f63910e47a585ac815e5af0bbf51392d37de944ddc
TESTEN,early4,orig4,4.1889308,3.1171118999999994,335,107.47127814051208,eos,True,,,True,True,313,312,6b3a60c93b0b329d4b290ed48ec5a014e1fe6a8cf780744e167e63b37c09fed7
TESTDE,early4,orig4,5.0533532,3.7266078,527,141.4154717327646,eos,True,,,True,True,503,502,99d12e343bc781cd96fa9697e49f6754796cea9c78d4fda84cd073536eb1d4d8
```


## Freitext · neun HIP-Messungen

```csv
arm,id,exact,first_token,n,stop,total,ttft,decode,rate,calls,sha256
original,V22R02,True,,442,eog,35.9760028,1.5022399,34.473762900000004,12.792337212483408,443,26fa6c8bf406ae284a4cdb6e942e3bbd7d412ef3ceab47dce55c18bf12267e85
original,V22R03,True,,614,eog,48.8961223,0.7999185999999999,48.096203700000004,12.74528866817819,615,2494e2a97416636013a56204e845c37ec6e4aa0f84d339f0e6742d04d9725303
original,V22R06,True,,424,eog,34.2171662,0.9800523,33.237113900000004,12.726736782040511,425,8845ad848b8520bc2f3c4d5e5decb76ff0d3f45a1426606aaf8188b9d77d6fc7
now,V22R02,True,,442,eog,29.5579806,1.3559126,28.202068,15.63715114792291,325,26fa6c8bf406ae284a4cdb6e942e3bbd7d412ef3ceab47dce55c18bf12267e85
now,V22R03,True,,614,eog,37.3085978,0.4787806,36.8298172,16.644122795157397,424,2494e2a97416636013a56204e845c37ec6e4aa0f84d339f0e6742d04d9725303
now,V22R06,True,,424,eog,29.8127232,0.6362612,29.176462,14.497988138520702,342,8845ad848b8520bc2f3c4d5e5decb76ff0d3f45a1426606aaf8188b9d77d6fc7
merged,V22R02,True,,442,eog,29.4485511,1.268496,28.1800551,15.649366136264225,326,26fa6c8bf406ae284a4cdb6e942e3bbd7d412ef3ceab47dce55c18bf12267e85
merged,V22R03,True,,614,eog,37.1614752,0.4833075,36.678167699999996,16.712939561591025,425,2494e2a97416636013a56204e845c37ec6e4aa0f84d339f0e6742d04d9725303
merged,V22R06,True,,424,eog,29.9002107,0.6286704,29.271540299999998,14.450896524908872,343,8845ad848b8520bc2f3c4d5e5decb76ff0d3f45a1426606aaf8188b9d77d6fc7
```


## Vulkan · erster Versuch

```csv
run,key,id,mode,width,limit,stop_type,wall,ttft,n,calls,proposed,accepted,layout,planning,decode,exact,first_token,first_byte,server_equal,sha256
pilot,de_ref,R12DE1,base,0,1536,eos,36.4120584,1.5931929,480,480,0,0,0,0.0010144,13.756910029133488,True,,,True,03476c9a36157b64b9ccbb0c5961a8bc482d1242e7b97fe8f1b3a038b24e08ec
pilot,de_fast,R12DE1,layout,64,1536,eos,7.2812958,1.1818563,480,47,434,433,434,0.0058954,78.53180607824703,True,,,True,03476c9a36157b64b9ccbb0c5961a8bc482d1242e7b97fe8f1b3a038b24e08ec
pilot,hu_fast,R12HU6,layout,64,1536,eos,10.3498597,1.2814728,504,50,455,454,455,0.0049144,55.467417253668344,True,,,True,7f0201544b376af1d576f9f63910e47a585ac815e5af0bbf51392d37de944ddc
pilot,hu_ref,R12HU6,base,0,1536,eos,37.5099017,1.1985644,504,504,0,0,0,0.0010354,13.852422890522405,True,,,True,7f0201544b376af1d576f9f63910e47a585ac815e5af0bbf51392d37de944ddc
pilot,en_ref,V22R02,base,0,1024,eos,31.7586294,0.7151204,428,428,0,0,0,0.000906100000000002,13.754888340747819,True,,,False,2dcce9b612489dbaca46914dd44346f5846c93654f8103da57396f79107775b1
pilot,en_one,V22R02,head,1,1024,eos,27.5139473,0.708833,418,334,310,84,0,0.3224286,15.556732768716452,False,36,155,False,40c961ed58e02ab1d25c9fa9aeb37253dbe98a0ef0b7cd84480eb82863ce198e
pilot,hu_one,V22R03,head,1,1024,eos,27.1201198,0.799942,445,346,315,99,0,0.3375367,16.86918695511244,False,123,423,False,0cf0a6718db83ec12cf1952152d4a67981fcdfb671b47895da421b9824a063ba
pilot,hu_orig,V22R03,base,0,1024,eos,33.8257706,0.8018971,457,457,0,0,0,0.0010395,13.808192427820437,True,,,False,0e08c7cdef0d7630103fd095c3a7868c4718aa9ebb38b7cae56a9ff3e3aa5b76
pilot,de_orig,V22R06,base,0,1024,eos,36.3460155,1.02687,487,487,0,0,0,0.0011078,13.760242302577792,True,,,False,ebea123ce120332fbe9e85d08a38f318e39bf48debb36fc3f0e2dcb30aaf9843
pilot,de_one,V22R06,head,1,1024,eos,28.2680637,0.9794236,411,350,278,61,0,0.335448,15.024566944250184,False,50,210,False,df457b67072907476ec7f74653d5a09357048f01867229f7b15947365ecc3a8e
```


## Vulkan · Wiederholung und Fehlerkontrolle

```csv
run,key,id,mode,width,limit,stop_type,wall,ttft,n,calls,proposed,accepted,layout,planning,decode,exact,first_token,first_byte,server_equal,sha256
rep,hu_ref,R12HU6,base,0,1536,eos,38.2771168,1.6745186,504,504,0,0,0,0.0011831,13.742193853331427,True,,,True,7f0201544b376af1d576f9f63910e47a585ac815e5af0bbf51392d37de944ddc
rep,hu_fast,R12HU6,layout,64,1536,eos,11.1238546,1.2633019,504,50,455,454,455,0.0081146,51.01133935423316,True,,,True,7f0201544b376af1d576f9f63910e47a585ac815e5af0bbf51392d37de944ddc
rep,hu_early,R12HU6,early,128,1536,eos,4.8587177,1.1987118,504,25,480,479,480,0.0049142,137.4314724465335,True,,,True,7f0201544b376af1d576f9f63910e47a585ac815e5af0bbf51392d37de944ddc
rep,de_early,R12DE1,early,128,1536,eos,4.7731892,1.2764701,480,24,457,456,457,0.0052102,136.98555311463252,True,,,True,03476c9a36157b64b9ccbb0c5961a8bc482d1242e7b97fe8f1b3a038b24e08ec
rep,de_fast,R12DE1,layout,64,1536,eos,6.9628352,1.2132854,480,47,434,433,434,0.0083067,83.31087070504199,True,,,True,03476c9a36157b64b9ccbb0c5961a8bc482d1242e7b97fe8f1b3a038b24e08ec
rep,de_ref,R12DE1,base,0,1536,eos,36.125434,1.1909279,480,480,0,0,0,0.0011195,13.711371748862366,True,,,True,03476c9a36157b64b9ccbb0c5961a8bc482d1242e7b97fe8f1b3a038b24e08ec
rep,en_guard,V22R02,guard,1,1024,eos,28.556737,0.7290034,380,308,285,72,0,0.3050144,13.6195065486756,False,36,155,False,307e3acf3456ad8d96c93c692f62390473ee79cc50c3d0ee2ae0689b665ac385
rep,en_ref,V22R02,base,0,1024,eos,31.5902185,0.716261,428,428,0,0,0,0.000969700000000001,13.830426501040561,True,,,False,2dcce9b612489dbaca46914dd44346f5846c93654f8103da57396f79107775b1
```
