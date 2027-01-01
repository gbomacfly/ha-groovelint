# Security Policy

**English** · [Deutsch](SECURITY.de.md)

## Supported versions

Only the [latest release](https://github.com/gbomacfly/ha-groovelint/releases/latest) gets security fixes. Please update before you report a problem, if possible.

## Reporting a vulnerability

Please **do not** open a public issue. Open the **Security** tab on [GitHub](https://github.com/gbomacfly/ha-groovelint/security) and click **Report a vulnerability**. Only the maintainers can see the report until the problem is fixed.

Please include the version, the steps to reproduce it and the possible impact. You should get a first answer within a few days.

Problems in groovelint itself belong in the [security policy of groovelint](https://github.com/gbomacfly/groovelint/blob/main/SECURITY.md).

## Good to know

- The integration only talks to the address that you enter. Nothing is sent to the internet.
- Home Assistant stores the address and the API key unencrypted in its configuration. Create a key only for Home Assistant, with the right "Start tasks" or "Read", so that it can't change files and you can delete it at any time.
- groovelint without a password is open to everyone who can reach it. This is intended and not a vulnerability.
