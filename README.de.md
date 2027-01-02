<h1><img src="assets/logo.png" width="28" alt=""> groovelint für Home Assistant</h1>

[English](README.md) · **Deutsch**

[![CI](https://github.com/gbomacfly/ha-groovelint/actions/workflows/ci.yml/badge.svg)](https://github.com/gbomacfly/ha-groovelint/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/gbomacfly/ha-groovelint)](https://github.com/gbomacfly/ha-groovelint/releases)
[![Marketplace](https://img.shields.io/badge/Marketplace-%C3%BCber%20Link-41BDF5.svg)](https://www.home-assistant.io/integrations/marketplace)
[![Lizenz](https://img.shields.io/badge/Lizenz-Apache--2.0-blue.svg)](LICENSE)

Diese Integration bringt [groovelint](https://github.com/gbomacfly/groovelint) nach Home Assistant: wie viele Probleme deine Musiksammlung hat, ob gerade ein Scan läuft und welche Vorschauen auf dich warten.

![Die Integration in Home Assistant](assets/integration-de.png)

> [!WARNING]
> **Komplett „vibe-gecoded“.** Code, Tests und Texte stammen hier von einer KI
> (Claude, Anthropic). **Kein Mensch hat den Code Zeile für Zeile geprüft.** Nutzung auf
> eigene Gefahr, siehe [LICENSE](LICENSE).

## Voraussetzungen

- Home Assistant 2026.10 oder neuer
- Ein laufendes [groovelint](https://gbomacfly.github.io/groovelint/de/) ab Version 0.14, das Home Assistant erreichen kann

## Installation

### Mit dem Marketplace

[![Dieses Repository im Marketplace öffnen](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=gbomacfly&repository=ha-groovelint&category=integration)

1. Klicke auf den Knopf. Oder öffne **Einstellungen > Marketplace**, klicke oben rechts auf **Über Link hinzufügen** und gib `https://github.com/gbomacfly/ha-groovelint` ein.
2. Installiere **groovelint** und starte Home Assistant neu.

Der Marketplace gehört seit 2026.11 zu Home Assistant und ersetzt HACS. In Home Assistant 2026.10 öffnest du HACS, wählst oben rechts im Menü **Benutzerdefinierte Repositories** und fügst dieselbe Adresse mit dem Typ **Integration** hinzu.

### Von Hand

Kopiere den Ordner `custom_components/groovelint` in den Ordner `custom_components` deiner Home-Assistant-Konfiguration und starte Home Assistant neu.

## Einrichtung

Läuft groovelint als App (Add-on) in Home Assistant, erscheint es von selbst unter **Einstellungen > Geräte & Dienste**. Klicke dort auf **Hinzufügen**.

Sonst:

[![Integration hinzufügen](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=groovelint)

Klicke auf den Knopf oder öffne **Einstellungen > Geräte & Dienste > Integration hinzufügen** und wähle **groovelint**.

| Feld | Bedeutung |
| ---- | --------- |
| Adresse | So öffnest du groovelint im Browser, zum Beispiel `http://192.168.1.10:3230` |
| API-Schlüssel | Nur nötig, wenn groovelint ein Passwort hat. Du erzeugst ihn in groovelint unter **Einstellungen → API** mit dem Recht **Aufgaben starten**. Mit dem Recht **Lesen** gehen die Knöpfe nicht. |
| Zertifikat prüfen | Nur bei `https` wichtig. Schalte es bei einem selbst signierten Zertifikat aus. |

All das änderst du später mit **Neu konfigurieren**.

Steht ein Login wie Authelia vor groovelint, nimm eine Adresse ohne ihn.

## Entitäten

| Entität | Inhalt |
| ------- | ------ |
| Probleme, Alben mit Problemen | Das Ergebnis des letzten Scans |
| Wartende Vorschauen | Vorschauen unter den 100 neuesten Änderungen, die noch niemand angewendet hat |
| Beschäftigt, Fortschritt | Ob ein Scan oder eine andere Aufgabe läuft und wie weit sie ist |
| Fehler | An, wenn die letzte Aufgabe Fehler hatte. Das Attribut `errors` nennt die ersten zehn. |
| Tracks, Alben, Künstler, Genres, Größe, Spielzeit | Deine Sammlung. Die letzten vier brauchen die [Statistik](https://github.com/gbomacfly/groovelint/blob/main/docs/GUIDE.de.md#statistik) von groovelint. |
| Regel … | Wie viele Probleme eine Regel gefunden hat. Diese Sensoren sind am Anfang ausgeschaltet. Schalte die ein, die du brauchst. |
| Knopf **Jetzt scannen** | Startet einen Scan |
| Knopf **Jetzt sichern** | Macht eine Sicherung, wenn in groovelint ein Ordner dafür eingerichtet ist |

Home Assistant fragt groovelint jede Minute und während einer Aufgabe alle 10 Sekunden. Künstler, Genres, Größe und Spielzeit werden nach jeder Aufgabe und jede Stunde erneuert.

Die Integration ändert keine Dateien. Vorschauen wendest du in groovelint an.

## Beispiel: eine Nachricht bei neuen Problemen

Ersetze `notify.mobile_app_handy` durch die Aktion deines Geräts:

```yaml
alias: Neue Probleme in der Musiksammlung
triggers:
  - trigger: state
    entity_id: sensor.groovelint_probleme
    not_from: [unavailable, unknown]
    not_to: [unavailable, unknown]
conditions:
  - condition: template
    value_template: "{{ trigger.to_state.state | int > trigger.from_state.state | int }}"
actions:
  - action: notify.mobile_app_handy
    data:
      title: groovelint
      message: "{{ trigger.to_state.state }} Probleme in der Musiksammlung"
```

Die Entitäts-ID hängt von der Sprache von Home Assistant ab. Deine findest du auf der Seite der Integration.

## Probleme

- **groovelint ist nicht erreichbar:** Öffne die Adresse im Browser. In einem Container ist `localhost` der Container selbst, nimm also die IP-Adresse des Servers.
- **groovelint erlaubt diesen Namen nicht:** Ohne Passwort antwortet groovelint nur auf IP-Adressen und auf Namen, die es kennt. Nimm die IP-Adresse oder trag den Namen in [`GROOVELINT_HOSTS`](https://github.com/gbomacfly/groovelint/blob/main/docs/GUIDE.de.md#hinter-einem-reverse-proxy) ein.
- **Ein Knopf meldet einen Fehler:** Der Schlüssel braucht das Recht **Aufgaben starten**. Du kannst es in groovelint ändern, der Schlüssel bleibt derselbe.
- **Etwas anderes:** Lade auf der Seite der Integration die Diagnosedaten herunter und öffne ein [Issue](https://github.com/gbomacfly/ha-groovelint/issues). Adressen, Schlüssel und Dateinamen stehen nicht darin.

## Entfernen

Lösche groovelint unter **Einstellungen > Geräte & Dienste**, deinstalliere es danach im Marketplace und starte Home Assistant neu.

## Mehr

[Änderungen](CHANGELOG.de.md) · [Mitmachen](CONTRIBUTING.de.md) · [Sicherheit](SECURITY.de.md) · [Barrierefreiheit](ACCESSIBILITY.de.md) · [Verhaltenskodex](CODE_OF_CONDUCT.de.md)

Lizenz: [Apache-2.0](LICENSE)
