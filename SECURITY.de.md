# Sicherheitsrichtlinie

[English](SECURITY.md) · **Deutsch**

## Unterstützte Versionen

Sicherheitskorrekturen bekommt nur die [neueste Version](https://github.com/gbomacfly/ha-groovelint/releases/latest). Aktualisiere bitte nach Möglichkeit, bevor du ein Problem meldest.

## Eine Schwachstelle melden

Bitte öffne **kein** öffentliches Issue. Öffne auf [GitHub](https://github.com/gbomacfly/ha-groovelint/security) den Reiter **Security** und klicke auf **Report a vulnerability**. Die Meldung sehen nur die Projektverantwortlichen, bis das Problem behoben ist.

Nenne bitte die Version, die Schritte zum Nachstellen und die möglichen Folgen. Eine erste Antwort bekommst du in der Regel innerhalb weniger Tage.

Probleme in groovelint selbst gehören in die [Sicherheitsrichtlinie von groovelint](https://github.com/gbomacfly/groovelint/blob/main/SECURITY.de.md).

## Gut zu wissen

- Die Integration spricht nur mit der Adresse, die du einträgst. Ins Internet wird nichts gesendet.
- Home Assistant speichert die Adresse und den API-Schlüssel unverschlüsselt in seiner Konfiguration. Erzeuge einen Schlüssel nur für Home Assistant, mit dem Recht „Aufgaben starten“ oder „Lesen“. Damit kann er keine Dateien ändern, und du kannst ihn jederzeit löschen.
- Ohne Passwort steht groovelint jedem offen, der es erreichen kann. Das ist gewollt und keine Schwachstelle.
