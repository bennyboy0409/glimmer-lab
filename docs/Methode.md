# Vom Überspringen zum Prüfen

## Warum wir die erste Variante verworfen haben

Ein Router sollte für jedes Token entscheiden, welche Feedforward-Netze entfallen können. Bei 16 Auslassungen stieg der gemessene Durchsatz um 26,68 %. Auf 144 Entwicklungsaufgaben sank die Zahl der richtigen Antworten von 101 auf 57. Kleinere Budgets waren weniger riskant. Aus der Gesamtzahl ließ sich keine verlässliche Grenze für Verluste in einzelnen Kategorien ableiten.

## Wie die Prüfung funktioniert

Nehmen wir eine Liste mit acht Anweisungen, die jeweils mit „Move“ beginnen. Für Potsdam verlangt der Auftrag „Hold“. Das Programm hat aus den bisherigen Zeilen ein Muster abgeleitet und schlägt wieder „Move“ vor. Das vollständige Modell wählt aber „Hold“. Der Vorschlag wird verworfen. Nur der bestätigte Anfang bleibt im Zwischenspeicher.

Die mögliche Ersparnis entsteht, weil mehrere Positionen in einem gemeinsamen Durchlauf geprüft werden können. Für jede Position gilt die kausale Maske. Nach dem ersten Fehler hängen die späteren Vorhersagen vom falschen Text ab und dürfen nicht übernommen werden. Häufige Fehlversuche, zusätzliche Speicherzugriffe und größere Prüfgruppen können den Gewinn aufzehren.

### V12 für strukturierte Texte

Das Ausgabeformat wurde ausdrücklich verlangt. Der [Vorlagenmechanismus](../src/layout.cpp) vergleicht zwei abgeschlossene Ausgabezeilen, abstrahiert Feldwerte und setzt neue Eingabewerte ein. Die [lineare Prüfung](../src/verify_linear.cpp) verarbeitet höchstens zwei zusätzliche Vorschläge. Die Vorlage ist eine programmierte Regel. Auf den beiden JSON-Aufgaben wurden alle 599 aus der Vorlage vorgeschlagenen Tokens angenommen. Weitere Quellen konnten Fehler machen. Andere Formate und freie Prosa müssen separat geprüft werden.

### V22 für freien Text

Der neuronale Kopf erhält den bestätigten Glimmer-Zustand und das aktuelle Token. Die [Gewichtung](../src/token_gate.cpp) moduliert die Zwischenwerte. Zusätzlich stehen Vorschläge aus dem bisherigen Text und einem Ähnlichkeitsspeicher zur Verfügung. Die [Prüfung](../src/verify_tree.cpp) behält den bestätigten Pfad.

Der Zusatzkopf V22 now hat 39.342.082 trainierbare Parameter. Die beiden Vorhersagestufen enthalten 33.048.578 Parameter, die zusätzliche Gewichtung 6.146 × 1.024 = 6.293.504. Das ist die Größe des Vorschlagsnetzes. Das vollständige 30B-Modell bleibt für die Verifikation erforderlich.

## Wo die Messung beginnt

Gesamtzeit ab Eingabeverarbeitung bis zum Stopp, ohne Laden, Programmstart, externe Tokenisierung und Dateiausgabe. Durchsatz ist die Summe der sichtbaren Tokens nach dem ersten je Text geteilt durch die Summe der Zeiten vom ersten Token bis zum Stopp. Der Stopp kostet Zeit und zählt selbst nicht als sichtbares Token. Die Zeiten im Datensatz sind Sekunden.

V22 verwendete acht Blöcke mit je drei Texten. Vier Programme liefen in wechselnder Reihenfolge in 32 Programmstarts. Das Bootstrap-Verfahren zieht ganze Blöcke 20.000-mal mit Zurücklegen. Acht Blöcke auf einem Gerät begrenzen die Übertragbarkeit. Die Publikation der Eingaben beendet ihren Status als unbekannte Aufgaben.

## Spalten und Dateinamen

- original ist die Referenz für freie Texte, big_q8 steht für V19, big_pair und big_now sind V22.
- orig und new vergleichen das Original und V12 auf zwei JSON-Aufgaben. Block 8 ist eine Kennzeichnung für dieses eigene Panel.
- regular folgt der vorab bestimmten Regel der Freitextstudie. Bei JSON werden beide Aufgaben berücksichtigt.
- ids_sha256 bezieht sich auf die dezimalen Token-IDs mit Komma als Trennzeichen. bytes_sha256 bezieht sich auf die unveränderten Ausgabebytes.
