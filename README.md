# unraid-ca

The Unraid [Community Apps](https://forums.unraid.net/topic/38582-plug-in-community-applications/) templates for
RayvenClaw's apps. Each app keeps its code, image and install guide in its own repository; only the template lives
here.

| App | Template | Install guide |
|---|---|---|
| [predatarr](https://github.com/RayvenClaw/predatarr) | [templates/predatarr.xml](templates/predatarr.xml) | [docs/unraid.md](https://github.com/RayvenClaw/predatarr/blob/main/docs/unraid.md) |
| [CYD-M Hub](https://github.com/RayvenClaw/cydm) | [templates/cydm-hub.xml](templates/cydm-hub.xml) | [wiki/Hub.md](https://github.com/RayvenClaw/cydm/blob/main/wiki/Hub.md) |

## Layout

| Path | What it is |
|---|---|
| `ca_profile.xml` | Who submits the templates. Community Apps reads it from the repository root under this name. |
| `templates/<app>.xml` | One template per app. The file name is the app's `<Name>`. |
| `icons/<app>.png` | The icon of an app whose own repository has no PNG of it. |
| `scripts/validate.py` | Checks the profile and every template; CI runs it with `--online`, which also fetches each icon and screenshot. |

## Add an app

1. Put its template into `templates/`, named after its `<Name>`. Icons and screenshots stay in the app's own
   repository and are linked by their `raw.githubusercontent.com` URL. If it has no PNG icon, put one into `icons/`.
2. Run `python3 scripts/validate.py --online`.
3. Add a row to the table above.

## Before moving here

predatarr's template used to live in the predatarr repository itself. Its history up to 6.1.0 is there.

## License

GPL-3.0-only, see [LICENSE](LICENSE).
